"""Produce a joinable replay ledger, keeping failed bindings and incomplete returns explicit."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import zipfile


def digest(obj):
    return hashlib.sha256(json.dumps(obj, allow_nan=False, sort_keys=True).encode()).hexdigest()


def read(p, checksum=None):
    data = p.read_bytes()
    if checksum is not None and hashlib.sha256(data).hexdigest() != checksum:
        raise ValueError(f"changed batch {p.name}")
    return json.loads(data)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def py_observation(row):
    for name in ("unverified", "actual", "exception", "error"):
        if name in row:
            return name, row[name]
    raise ValueError("unknown observation")


def js_observation(row):
    return {k: v for k, v in row.items() if k != "trace"}


def js_status(a, b):
    if digest(js_observation(a)) != digest(js_observation(b)):
        return "different"
    return "returned" if "actual" in a else a.get("stage", "error")


def nondeterminism(name, a, b):
    def timestamp(text):
        value = datetime.fromisoformat(text)
        require(value.tzinfo and value.utcoffset().total_seconds() == 0, "not UTC")
        return value

    if name == "now":
        require(timestamp(a) < timestamp(b), "out of order")
        return "UTC_TIME"
    if name != "capture":
        return "REVIEW"
    dynamic = {"id", "started", "finished"}
    for row in (a, b):
        require(re.fullmatch("[0-9a-f]{32}", row["id"]), "id shape")
        require(timestamp(row["started"]) <= timestamp(row["finished"]), "out of order")
    fixed = lambda row: {k: v for k, v in row.items() if k not in dynamic}
    require(a["id"] != b["id"] and digest(fixed(a)) == digest(fixed(b)), "other difference")
    return "TIME_AND_ID_INCOMPLETE" if "incomplete" in a else "TIME_AND_ID"


def audit(source, report, out):
    project = read(report / "inventory.json")["revision"]
    python = source / "profile-replay"
    node = source / "workflowkit"
    py, js = read(python / "imports.json"), read(node / "workflowkit.json")
    support, typed, host = (read(source / f"{key}.json") for key in ("fixtures-raw", "typed", "js-host"))
    for artifact in (py, js, support, typed, host):
        require(artifact["run"] == report.name and artifact["revision"] == project, "wrong inputs")
    require(support["image"] == typed["image"] == py["image"] and host["image"] == js["image"],
            "image changed")
    db = sqlite3.connect((report / "paths.sqlite3").resolve().as_uri() + "?mode=ro", uri=True)
    try:
        cases = {key: (lang, json.loads(args)) for key, lang, args in db.execute("""
            SELECT key, lang, args FROM sample WHERE
            (lang='py' AND json_extract(record,'$.stage')='import')
            OR (lang='js' AND json_extract(record,'$.indirect') IS NULL)""")}
        names = dict(db.execute("SELECT id, json_extract(doc,'$.name') FROM task"))
        timeouts = {r[0] for r in db.execute("""SELECT key FROM sample
            WHERE json_extract(record,'$.unverified') LIKE '%逾時%' OR
                  lower(json_extract(record,'$.unverified')) LIKE '%timed out%'""")}
    finally:
        db.close()

    data = {}
    controls = Counter()
    residual = Counter()
    summary = {k: Counter() for k in ("py", "js", "py_fixture", "js_host", "types", "timeouts")}

    def enter(key, lang, a, b, status, detail):
        require(key not in data and cases[key][0] == lang, "duplicate or wrong key")
        expected = digest(cases[key][1])
        require(digest(a["args"]) == digest(b["args"]) == expected, "input mismatch")
        observe = py_observation if lang == "py" else js_observation
        data[key] = dict(language=lang, fn=key.partition("/")[0], key=key, args=expected,
                         first=digest(observe(a)), second=digest(observe(b)), initial=status,
                         detail=detail, supplement="", result="", a="", b="", shape="", shape_hash="", shape_detail="", timeout=key in timeouts)
        summary[lang][status] += 1
        if key in timeouts:
            summary["timeouts"][status] += 1

    def supplement(key, category, status, a, b, reason=""):
        item = data[key]
        if category == "types":
            require(item["initial"] == "unverified" and not item["shape"], "shape duplicate")
            item.update(shape=status, shape_hash=digest(a), shape_detail=reason)
            summary[category][status] += 1
            return
        require(item["initial"] in ("import", "unverified") and not item["supplement"],
                "unexpected overlay " + key)
        require(digest(a["args"]) == digest(b["args"]) == item["args"], "supplement arg drift")
        item.update(supplement=category, result=status, a=digest(a), b=digest(b))
        summary[category][status] += 1
        if reason:
            item["detail"] = reason

    for parent, batch in sorted(py["digests"].items()):
        path = python / batch["file"]
        require(path.parent == python, "bad path")
        raw = read(path, batch["sha256"])
        require(raw["parent"] == parent, "scope drift")
        first, second = raw["trials"]
        require(first.keys() == second.keys(), "incomplete replay")
        for key, a in first.items():
            b = second[key]
            outcome, value = py_observation(a)
            if digest(py_observation(a)) != digest(py_observation(b)):
                outcome = "different"
            status = {"actual": "returned", "exception": "raised"}.get(outcome, outcome)
            detail = str(value)[:100] if status == "unverified" else ""
            if status == "different" and "actual" in a and "actual" in b:
                detail = nondeterminism(names[key.partition("/")[0]], a["actual"], b["actual"])
                controls[detail] += 1
            enter(key, "py", a, b, status, detail)
        for category, extra in (("py_fixture", support), ("types", typed)):
            group = extra["groups"].get(parent)
            if not group:
                continue
            require(group["batch"] == batch, "supplement not linked")
            left, right = group["trials"]
            require(left.keys() == right.keys() == group["status"].keys(), "partial supplement")
            for key, status in group["status"].items():
                a, b = left[key], right[key]
                if category == "types":
                    require(a == b and a["status"] == status, "type disagreement")
                    detail = a.get("type") or " ".join(a.get("names", ()))
                else:
                    require(status == (py_observation(a)[0] if digest(py_observation(a)) ==
                                       digest(py_observation(b)) else "different"), "fixture disagreement")
                    detail = a.get("unverified", "")
                supplement(key, category, status, a, b, detail)

    left, right = [read(node / ("js-%d.json" % i), h) for i, h in enumerate(js["sha256"], 1)]
    require(left.keys() == right.keys(), "node drift")
    for key, a in left.items():
        enter(key, "js", a, right[key], js_status(a, right[key]), "")
    left, right = host["trials"]
    require(left.keys() == right.keys() == host["status"].keys(), "incomplete host replay")
    for key, status in host["status"].items():
        require(status == js_status(left[key], right[key]), "host disagreement")
        supplement(key, "js_host", status, left[key], right[key])

    require(summary["py"] == py["outcomes"] and summary["js"] == js["observations"], "wrong counts")
    require(data.keys() == cases.keys() and timeouts <= cases.keys(), "missing inputs")
    for item in data.values():
        if item["initial"] == "unverified":
            if not item["result"] or item["result"] == "unverified":
                residual[item["shape"] or item["detail"]] += 1
    out.mkdir(exist_ok=True, parents=True)
    table = out / "replays.csv"
    with table.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(next(iter(data.values()))), lineterminator="\n")
        writer.writeheader()
        for key, item in sorted(data.items()):
            if str(item["detail"]).lstrip().startswith(("=", "+", "-", "@")):
                item["detail"] = "'" + str(item["detail"])
            writer.writerow(item)
    output = dict(revision=project, run=report.name, rows=len(data), time_checks=controls,
                  residual=residual, results=summary, table=hashlib.sha256(table.read_bytes()).hexdigest())
    (out / "replays.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n",
                                      encoding="utf8", newline="\n")
    entry = zipfile.ZipInfo("replays.csv", (2026, 12, 29, 0, 0, 0))
    with zipfile.ZipFile(out / "replays.zip", "w") as archive:
        archive.writestr(entry, table.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
    print(len(data), summary, residual, controls)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "report", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    opt = parser.parse_args()
    audit(opt.source, opt.report, opt.out)
