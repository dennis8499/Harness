"""Build a three-run ledger. Keep target gates, extra warnings and supplemental evidence distinct."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import io
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

GATES = ("execution", "structure", "business", "tests")
RECEIPT = "Q-6dcd6efe6721dd"
NAME = "Q-927c9c6cdbd12b"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def get(path):
    return json.loads(path.read_bytes())


def table(titles, entries):
    f = io.StringIO(newline="")
    writer = csv.writer(f, lineterminator="\n")
    writer.writerow(titles)
    for row in entries:
        writer.writerow(["'" + str(x) if str(x).lstrip().startswith(("=", "+", "-", "@")) else x for x in row])
    return f.getvalue().encode("utf-8-sig")


def read_run(path):
    doc = get(path / "coverage.json")
    require(doc["complete"] and doc["run"] == path.name, "incomplete publication")
    targets = {r["id"]: r for r in doc["functions"] if r["classification"] != "declaration"}
    require(len(targets) == len(doc["functions"]), "unexpected inactive or duplicate targets")
    blockers = {g: defaultdict(set) for g in GATES}
    for item in doc["blockers"]:
        for ref in item["targets"]:
            blockers[item["area"]][ref["id"]].add(item["code"])
    for gate, by_id in blockers.items():
        verdict = doc["assessments"][gate]
        require(len(by_id) == verdict["blocked"] and verdict["total"] == len(set(targets) | set(by_id))
                and verdict["met"] == len(set(targets) - set(by_id)), "gate mismatch")
    return doc, targets, blockers


def export_reasons(out, doc, questions):
    items = doc["blockers"]
    with ZipFile(out / "blockers.zip", "w") as archive:
        def add(filename, header, rows):
            raw = table(header, rows)
            info = ZipInfo(filename, (2026, 12, 29, 0, 0, 0))
            archive.writestr(info, raw, compress_type=ZIP_DEFLATED, compresslevel=7)

        add("blockers.csv", ["組別", "範圍", "原因代碼", "狀態", "原因", "建議查核", "關聯輸入數", "關聯目標數"],
            ((i, b["area"], b["code"], b["state"], b["reason"], b["action"], b["inputs"], len(b["targets"]))
             for i, b in enumerate(items, 1)))
        add("sources.csv", ["組別", "目標識別碼", "來源"],
            ((i, t["id"], t["source"]) for i, b in enumerate(items, 1) for t in b["targets"]))
        add("questions.csv", ["規則組別", "優先級", "候選來源", "問題編號"],
            ((i, g["priority"], g["group"], q) for i, g in enumerate(questions, 1) for q in g["questions"]))


def compare(before, resolved, final, out):
    out.mkdir(exist_ok=True, parents=True)
    series = [read_run(folder) for folder in (before, resolved, final)]
    coverage, targets, gates = zip(*series)
    keys = set(targets[0])
    for doc, functions in zip(coverage[1:], targets[1:]):
        require(doc["revision"] == coverage[0]["revision"] and functions.keys() == keys, "changed target set")
        for field in ("loop_bound", "recursion_bound", "flow_state_limit", "timeout", "executor", "examples"):
            require(doc["options"][field] == coverage[0]["options"][field], "changed " + field)
    pending = [{x["id"] for x in get(p / "questions.json")} for p in (before, resolved, final)]
    require(pending[0] - {RECEIPT} == pending[1] == pending[2] and NAME in pending[2], "decision scope")
    groups = get(final / "question-groups.json")
    grouped = [qid for g in groups for qid in g["questions"]]
    require(len(grouped) == len(pending[2]) and set(grouped) == pending[2], "question group mismatch")
    output, changes = [], {}
    for gate in GATES:
        old = keys - set(gates[0][gate])
        new = keys - set(gates[-1][gate])
        changes[gate] = dict(gained=len(new-old), lost=len(old-new), both=len(new & old),
                             still_blocked=len(keys - new - old),
                             outside_targets=len(set(gates[-1][gate]) - keys))
    scope = defaultdict(Counter)
    for key in sorted(keys, key=lambda k: (targets[0][k]["path"], targets[0][k]["line"], k)):
        rows = [items[key] for items in targets]
        row = rows[-1]
        require(all((r["path"], r["line"], r["name"]) == (row["path"], row["line"], row["name"])
                    for r in rows), "target identity drift")
        file = row["path"]
        length = 2 if file.startswith(("skills/", "Reference/")) else 1
        group = "/".join(file.split("/")[:length])
        counts = scope[group]
        counts["total"] += 1
        counts["question"] += row.get("question_id") in pending[-1]
        counts["entry"] += bool(row["entry"])
        values = []
        for gate in GATES:
            values.extend(["+".join(sorted(g[gate].get(key, ()))) or "PASS" for g in gates])
            counts[gate] += key not in gates[-1][gate]
        output.append([key, file, row["line"], row["name"], *values, *(r["observed"] for r in rows),
                       row.get("question_id") if row.get("question_id") in pending[-1] else ""])
    fields = ["識別碼", "檔案", "行號", "函式"]
    for name in ("執行", "結構", "商業", "測試"):
        fields.extend([name + suffix for suffix in ("原始", "決議後", "隔離環境")])
    fields.extend(["原始回傳", "決議後回傳", "隔離環境回傳", "待核定問題"])
    (out/"gates.csv").write_bytes(table(fields, output))
    (out/"scope.csv").write_bytes(table(["目錄", "目標", "進入", "待核定", "執行通過", "結構通過", "商業通過", "測試通過"],
        ((name, c["total"], c["entry"], c["question"], *(c[k] for k in GATES)) for name, c in sorted(scope.items()))))
    export_reasons(out, coverage[-1], groups)
    data = dict(revision=coverage[0]["revision"], targets=len(keys), changes=changes,
                comparisons=[dict(run=d["run"], state=d["state"], gates=d["assessments"], counts=d["counts"],
                                  metrics=d["metrics"], blockers=len(d["blockers"]), questions=len(q))
                             for d, q in zip(coverage, pending)],
                groups=len(groups), counterexamples=len(get(final/"counterexamples.json")))
    (out/"comparison.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                                         encoding="utf8", newline="\n")
    print(changes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("before", "resolved", "final", "out"):
        parser.add_argument("--" + arg, type=Path, required=True)
    opt = parser.parse_args()
    compare(opt.before, opt.resolved, opt.final, opt.out)
