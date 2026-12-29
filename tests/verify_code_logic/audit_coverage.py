"""Cross-check a published whole-project result and export one row per function."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sqlite3
from collections import Counter


def require(condition, problem):
    if not condition:
        raise ValueError(problem)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def spreadsheet(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def summarize(report, destination):
    coverage = read(report / "coverage.json")
    index = read(report / "inventory.json")
    revision = coverage["revision"]
    require(index["revision"] == revision, "inventory belongs to another revision")
    require(coverage["complete"] and not coverage["snapshot"], "need the published final result")
    progress = coverage["progress"]
    rows = coverage["functions"]
    require(len(rows) == len({r["id"] for r in rows}), "duplicate function")
    database = report / "paths.sqlite3"
    checks = {}
    con = sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)
    try:
        con.execute("BEGIN")
        meta = {k: json.loads(doc) for k, doc in con.execute(
            "SELECT key,doc FROM meta WHERE key IN ('revision','options','identity','progress')"
        )}
        require(meta["revision"] == revision and meta["identity"]["id"] == coverage["run"], "database drift")
        require(meta["options"] == coverage["options"], "different options")
        require(meta["progress"]["batches"] == progress["batches"], "different checkpoint")
        tasks = {}
        for key, done, doc in con.execute("SELECT id,done,doc FROM task"):
            fn = json.loads(doc)
            require(done and fn["id"] == key, "pending or mismatched task")
            tasks[key] = (fn["path"], fn["line"], fn["name"], fn.get("candidates", {}))
        require(set(tasks) == {r["id"] for r in rows}, "task list differs")
        waiting, observed, processed = con.execute("""
            SELECT count(*) FILTER (WHERE record IS NULL),
                   count(*) FILTER (WHERE json_type(record, '$.actual') IS NOT NULL),
                   count(*) FILTER (WHERE record IS NOT NULL AND json_type(record, '$.indirect') IS NULL)
            FROM sample
        """).fetchone()
        checks.update(pending=0, waiting=waiting, observed=observed, processed=processed, functions_total=len(rows))
        require(not waiting and all(progress[k] == v for k, v in checks.items()), "sample count differs")
    finally:
        con.close()
    counts = Counter(state for r in rows for state in r["states"])
    require(all(coverage["counts"].get(k) == v for k, v in counts.items()), "status count differs")
    deferred = [r for r in rows if any("flow-state-limit" in g for g in r["gaps"])]
    if deferred:
        require(coverage["metrics"]["flows"]["total"] is None, "incomplete flow denominator")
        require(all(r["candidates"].get("flow") is None and "UNVERIFIED" in r["states"] for r in deferred),
                "deferred graph incorrectly classified")
    for row in rows:
        require(tasks[row["id"]] == (row["path"], row["line"], row["name"], row["candidates"]),
                "target differs from database " + row["id"])
        require(row["path"] in index["files"], "not indexed")
    destination.mkdir(parents=True, exist_ok=True)
    table = destination / "targets.csv"
    with table.open("w", encoding="utf-8-sig", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["識別碼", "檔案", "行號", "函式", "狀態", "進入函式", "實際回傳", "函式路徑候選",
                         "跨函式流程候選", "變異判定", "問題編號", "缺證原因"])
        for r in sorted(rows, key=lambda r: (r["path"], r["line"], r["id"])):
            def candidate(name):
                value = r["candidates"].get(name, "")
                return "未知" if value is None else value
            cells = [r["id"], r["path"], r["line"], r["name"], " / ".join(r["states"]), r["entry"],
                     r["observed"], candidate("path"), candidate("flow"),
                     (r.get("mutation") or {}).get("state"), r.get("question_id"), " | ".join(r["gaps"])]
            writer.writerow([spreadsheet(v) for v in cells])
    names = ["REPORT.md", "coverage.json", "inventory.json", "results.json", "blockers.json",
             "supplements.json", "counterexamples.json", "paths.sqlite3"]
    summary = dict(run=coverage["run"], revision=revision, state=coverage["state"], options=coverage["options"],
                   progress=checks, batches=progress["batches"], states=counts,
                   gates=coverage["assessments"], deferred_flow_counts=len(deferred),
                   metrics=coverage["metrics"], supplements=read(report / "supplements.json").get("records", []),
                   sha256={n: digest(report / n) for n in names}, table_sha256=digest(table))
    (destination / "full.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
                                           encoding="utf8", newline="\n")
    return summary


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("report", type=Path, help="Directory containing final coverage.json and paths.sqlite3")
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    result = summarize(args.report.resolve(strict=True), args.out)
    print(result["state"], result["progress"], result["table_sha256"])
