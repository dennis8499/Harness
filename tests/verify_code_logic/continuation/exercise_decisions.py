"""Two clean, offline runs of the inventory exercise and the intentionally inconsistent name example."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tempfile


RETRY = r'''
import importlib.util
import io
import itertools
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, "/input")
import stock
import mutants
import test_stock

def native(function):
    before = test_stock.receive
    try:
        test_stock.receive = function
        suite = unittest.defaultTestLoader.loadTestsFromModule(test_stock)
        run = unittest.TextTestRunner(stream=io.StringIO()).run(suite)
        if run.errors or run.skipped or run.testsRun != 2:
            raise ValueError("original exercise suite unavailable")
        return sorted(t._testMethodName for t, _ in run.failures)
    finally:
        test_stock.receive = before

rows = []
for a, b, u, v in itertools.product((0, 1, 5, 10, 25), (1, 3, 9, 12, 30), (1, 2, 3), (1, 2, 3)):
    call = [a, b, u, v]
    rows.append([call, stock.receive(*call), mutants.repeat(*call), mutants.merge(*call)])
print(json.dumps(dict(rows=rows, tests={k:native(f) for k, f in
    (("real",stock.receive), ("repeat",mutants.repeat), ("merge",mutants.merge))})))
'''

PROFILE = r'''
import {readFileSync, writeFileSync} from "node:fs";
import {DatabaseSync} from "node:sqlite";
import {pathToFileURL} from "node:url";

const src = readFileSync("/input/profile.ts", "utf8");
const schema = readFileSync("/input/schema.sql", "utf8");
const html = readFileSync("/input/form.html", "utf8");
const max = Number(html.match(/name="displayName"[^>]*maxlength="(\d+)"/)[1]);
const body = {};
for (const mode of ["real", "wideDB", "shortGuard"]) {
    const file = "/tmp/" + mode + ".ts";
    const sql = mode === "wideDB" ? schema.replace("AND 50", "AND 100") : schema;
    const code = mode === "shortGuard" ? src.replace("length > 100", "length > 50") : src;
    writeFileSync("schema.sql", sql);
    writeFileSync(file, code);
    const {saveName} = await import(pathToFileURL(file));
    const db = new DatabaseSync(":memory:");
    db.exec(sql);
    const rows = [];
    for (let length=0; length<=101; length++) {
        const name="A".repeat(length);
        let ok=true;
        try { db.prepare("INSERT INTO member VALUES (?)").run(name); }
        catch (e) { if (e.errcode !== 275) throw e; ok=false; }
        rows.push([length, length<=max, ok, saveName(name)]);
    }
    db.close();
    body[mode] = rows;
}
console.log(JSON.stringify({max, groups:body}));
'''


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def isolated(image, directory, command, script):
    check(re.fullmatch(r"[\w./-]+@sha256:[0-9a-f]{64}", image), "pinned image required")
    args = ["docker", "run", "--rm", "-i", "--network=none", "--pull=never", "--read-only",
            "--cap-drop=ALL", "--security-opt=no-new-privileges", "--pids-limit=96",
            "--memory=512m", "--user=65534:65534", "--tmpfs", "/tmp:rw,size=64m,mode=1777",
            "--mount", f"type=bind,src={directory},dst=/input,readonly",
            "-e", "HOME=/tmp", "-w", "/tmp", image, *command]
    result = subprocess.run(args, input=script.encode(), capture_output=True, timeout=150)
    check(result.returncode == 0, result.stderr.decode("utf8", "replace")[-1200:])
    return json.loads(result.stdout)


def score_receipts(data):
    check(data["tests"] == {"real": [], "repeat": ["test_duplicate"], "merge": ["test_distinct"]},
          "original tests failed to distinguish the intended mutations")
    domain = {}
    kills = [0, 0]
    for args, observed, repeat, merge in data["rows"]:
        a, b, first, second = args
        count = len({first, second})
        expected = [a + count * b, count]
        check(type(observed) is list and all(type(x) is int for x in observed)
              and observed == expected, ["receipt mismatch", args, observed])
        check((repeat != expected) == (first == second) and
              (merge != expected) == (first != second), "mutation disagrees with oracle")
        kills[0] += repeat != expected
        kills[1] += merge != expected
        domain[tuple(args)] = observed
    check(len(domain) == len(data["rows"]) == 225 and kills == [75, 150], "missing receipt inputs")
    check(domain[5, 3, 1, 1] == [8, 1] and domain[5, 3, 1, 2] == [11, 2], "decision not exercised")
    return dict(status="MATCH", inputs=len(domain), detected=kills, tests=data["tests"])


def score_names(data):
    check(data["max"] == 100, "unexpected form bound")
    for mode, bound, guard in (("real", 50, 100), ("wideDB", 100, 100), ("shortGuard", 50, 50)):
        rows = data["groups"][mode]
        check([x[0] for x in rows] == list(range(102)), "missing or duplicate lengths")
        for size, form_max, sql_ok, response in rows:
            expected = [422, 0] if size == 0 or size > guard else ([200, 1] if sql_ok else [409, 0])
            check(form_max is (size <= 100) and sql_ok is (1 <= size <= bound)
                  and response == expected, [mode, size, "changed observation"])
    conflict = [n for n, form, sql, response in data["groups"]["real"]
                if form and not sql and response == [409, 0]]
    check(conflict == list(range(51, 101)), "inconsistent range changed")
    return dict(status="QUESTION", first=conflict[0], last=conflict[-1], conflicts=len(conflict),
                tested_lengths=102, control_variants=["wideDB", "shortGuard"])


def run(root, report, out):
    inventory = json.loads((report / "inventory.json").read_bytes())
    images = json.loads((report / "environment.json").read_bytes())["images"]
    results = dict(revision=inventory["revision"], digests={})
    for label, source, files, lang, command, script, evaluate in (
        ("retry", "skills/harness/assets/retry", ["stock.py", "mutants.py", "test_stock.py"],
         "py", ["python", "-I", "-B", "-X", "utf8", "-"], RETRY, score_receipts),
        ("name", "skills/verify-code-logic/assets/demo/project", ["form.html", "schema.sql", "profile.ts"],
         "js", ["node", "--experimental-strip-types", "--input-type=module", "-"], PROFILE, score_names)
    ):
        with tempfile.TemporaryDirectory(prefix="case-pair-") as path:
            for filename in files:
                key = f"{source}/{filename}"
                raw = (root / key).read_bytes()
                digest = sha256(raw).hexdigest()
                check(inventory["files"][key]["sha256"] == digest, "source drift " + key)
                results["digests"][key] = digest
                (Path(path) / filename).write_bytes(raw)
            trials = [isolated(images[lang], Path(path).resolve(), command, script) for _ in range(2)]
        check(json.dumps(trials[0], sort_keys=True) == json.dumps(trials[1], sort_keys=True),
              "non-deterministic exercise")
        results[label] = dict(summary=evaluate(trials[0]), image=images[lang], trials=trials)
        print(label, results[label]["summary"], flush=True)
    with out.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(results, stream, ensure_ascii=False, separators=(",", ":"))
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "report", "out"):
        parser.add_argument("--" + name, required=True, type=Path)
    inputs = parser.parse_args()
    run(inputs.root, inputs.report, inputs.out)
