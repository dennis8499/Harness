"""Join one test result per named case to frozen source lines; never count calls as assertions."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re


def require(ok, why):
    if not ok:
        raise ValueError(why)


def load(p):
    return json.loads(p.read_bytes())


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write_table(p, titles, rows):
    with p.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(titles)
        writer.writerows(rows)


def main(source, report, previous, out):
    out.mkdir(parents=True, exist_ok=True)
    files = load(report / "inventory.json")["files"]
    funcs = load(report / "functions.json")
    keys = defaultdict(list)
    for fid, entry in funcs.items():
        keys[entry["path"], entry["line"], entry["name"]].append(fid)
    harness = "skills/harness"
    # Join against the snapshot's keys, including runs made before the move.
    req = "legacy/verify-requirements"
    if f"{req}/scripts/bootstrap.py" not in files:
        req = "verify-requirements"
    attempts, originals, logs, traces = defaultdict(list), set(), {}, Counter()
    groups = [
        ("h0", "trace-h0", harness, True), ("h1", "trace-h1", harness, True),
        ("h2", "trace-h2", harness, True), ("req", "trace-req", req, True),
        ("bootstrap", "bootstrap-isolated", harness, False),
        ("short-bootstrap", "short-bootstrap", harness, False),
        ("req-short", "req-short", req, False), ("csharp", "csharp-native", harness, False),
        ("csready", "csharp-ready", harness, False)
    ]

    def evidence(tag):
        log = source / (tag + ".log")
        raw = log.read_text("utf8", errors="strict")
        rc = load(source / (tag + ".cmd.json"))["exit"]
        logs[tag] = dict(sha256=digest(log), exit=rc)
        return raw, rc

    for tag, run, project, primary in groups:
        info = load(source / ("calls-" + tag + ".json"))
        raw, rc = evidence(run)
        require(info["success"] == (rc == 0), "runner disagreement " + run)
        require(f'Ran {info["tested"]} tests' in raw, "suite count mismatch " + run)
        passed, excluded = set(info["passed"]), set(info["excluded"])
        require(not passed & excluded and len(passed | excluded) == info["tested"], "missing case")
        for test in passed | excluded:
            key = (project, test)
            if primary:
                require(key not in originals, "duplicate primary")
                originals.add(key)
            line = next((s for s in raw.splitlines() if "(" + test + ")" in s and " ... " in s), "")
            if test in passed:
                status = "PASS"
            elif "skipped" in line:
                status = "SKIP"
            else:
                status = "ERROR"
            attempts[key].append((run, status))
        logs[run].update(trace_sha256=digest(source / ("calls-" + tag + ".json")),
                         tests=info["tested"], excluded=len(excluded))
        for test, name, line, symbol, starts, returns in info["records"]:
            path = project + "/" + name
            if (test not in passed or starts == 0 or path not in files or files[path]["role"] != "product"
                    or symbol.startswith("<")):
                continue
            require(files[path]["sha256"] == info["sources"][name], "source changed " + path)
            matches = keys[path, line, symbol]
            if len(matches) == 1:
                traces[matches[0], project, test, run, "entered"] += starts
                traces[matches[0], project, test, run, "returned"] += returns

    for project, tag, test in (
        (harness, "linux-harness-posix", "test_bootstrap.Setup.test_shared_cache_directory_is_rejected"),
        (req, "linux-requirements-posix", "test_bootstrap.Setup.test_shared_cache_directory_is_rejected"),
        (harness, "linux-link-posix", "test_guards.Regression.test_R12_symlink")
    ):
        raw, rc = evidence(tag)
        require(rc == 0 and "(" + test + ") ... ok" in raw and "Ran 1 test " in raw, tag)
        attempts[project, test].append((tag, "PASS"))

    attempts_table, winners = [], {}
    for key in sorted(originals):
        tries = attempts[key]
        good = [tag for tag, status in tries if status == "PASS"]
        if good:
            winners[key] = good[-1]
        attempts_table.append([*key, tries[0][1], "PASS" if good else "UNVERIFIED",
                               " | ".join(f"{tag} {status}" for tag, status in tries)])
    require(len(originals) == len(winners), [k for k in originals if k not in winners])
    write_table(out / "native.csv", ["範圍", "測試", "初跑", "重驗", "各次執行"], attempts_table)
    hits = []
    for (fid, project, test, run, phase), count in sorted(traces.items()):
        if phase == "entered" and winners.get((project, test)) == run:
            hits.append([fid, funcs[fid]["path"], funcs[fid]["line"], funcs[fid]["name"], test,
                         count, traces[fid, project, test, run, "returned"], run])
    write_table(out / "calls.csv", ["識別碼", "來源", "行號", "函式", "測試", "進入次數", "返回事件", "日誌"], hits)

    vcl, rc = evidence("linux-vcl")
    total = sum(map(int, re.findall(r"(?m)^Ran (\d+) tests? in ", vcl)))
    require(rc == 0 and total and "FAILED (" not in vcl and "skipped=" not in vcl, "VCL failure")
    node, rc = evidence("node-cache")
    require(rc == 0 and "pass 10" in node and "fail 0" in node and "skipped 0" in node, "extension")
    before, after = load(previous), []
    for row in before:
        name = row["test"]
        if row["log"] == "v2310-node-offline.log":
            tag = "node-cache"
            require("✔ " + name in node, name)
        elif row["log"] == "v2310-linux-5.log":
            tag = "linux-vcl"
            prefix = name.split("(")[1].rstrip(")") + "."
            require(any("(" + prefix in line and line.endswith(" ... ok") for line in vcl.splitlines()), name)
        else:
            project = req if row["log"] == "v2310-target-req.log" else harness
            test = name.split("(")[1].rstrip(")")
            tag = winners[project, test]
        after.append(dict(test=name, suite=row["suite"], original=row["original"], prior=row["recheck"],
                          result="PASS", log=tag, sha256=logs[tag]["sha256"]))
    require(len(after) == len({(x["test"], x["suite"]) for x in after}) == 70, "incomplete issue index")
    summary = dict(native=dict(Counter(p for p, t in originals)), first=dict(Counter(r[2] for r in attempts_table)),
                   passed=len(winners), vcl=total, node=10, pairs=len(hits), functions=len({r[0] for r in hits}),
                   linked_tests=len({(r[1].split("/scripts/")[0], r[4]) for r in hits}),
                   previous=len(after), logs=logs)
    for label, data in (("recheck70", after), ("native", summary)):
        (out / (label + ".json")).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                                              encoding="utf8", newline="\n")
    print({k: v for k, v in summary.items() if k != "logs"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "report", "previous", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    main(args.source, args.report, args.previous, args.out)
