"""A narrowly scoped proof for the two-request integer exercise. No target code is imported."""
from __future__ import annotations

import argparse
import ast
from collections import Counter
import hashlib
from itertools import product
import json
from pathlib import Path
import sqlite3

import z3

# This gate is deliberately exact. Changing the body invalidates the translation below.
FORM = """def receive(start, units, first, second):
    seen = set()
    balance = start
    for tx in (first, second):
        if tx in seen:
            continue
        seen.add(tx)
        balance += units
    return [balance, len(seen)]
"""


def require(ok, why):
    if not ok:
        raise ValueError(why)


def validate(text):
    require(ast.dump(ast.parse(text)) == ast.dump(ast.parse(FORM)), "unsupported program")


def solve(condition):
    solver = z3.Solver()
    solver.set(timeout=5000)
    solver.add(condition)
    result = solver.check()
    require(result != z3.unknown, "unknown solver result")
    return str(result)


def proof():
    start, units, first, second = z3.Ints("start units first second")
    domain = z3.And(start >= 0, units > 0)
    oracle_count = z3.If(first == second, 1, 2)
    expected = start + oracle_count * units
    rows = {}
    for branches in product((False, True), repeat=2):
        seen = z3.EmptySet(z3.IntSort())
        balance = start
        size = 0
        guards = []
        for decision, tx in zip(branches, (first, second)):
            guards.append(z3.IsMember(tx, seen) == decision)
            if not decision:
                # A successful insert increases the cardinality because membership was false.
                seen = z3.SetAdd(seen, tx)
                size += 1
                balance = balance + units
        guard = z3.And(domain, *guards)
        feasible = solve(guard)
        mismatch = solve(z3.And(guard, z3.Or(balance != expected, size != oracle_count)))
        require(mismatch == "unsat", "counterexample to receipt rule")
        rows["".join(str(int(b)) for b in branches)] = dict(feasible=feasible,
                                                            violation=mismatch if feasible == "sat" else None)
    require({k for k, v in rows.items() if v["feasible"] == "sat"} == {"00", "01"}, "partition")
    # A nonempty initial set should invalidate the unreachable-branch argument.
    wrong = z3.SetAdd(z3.EmptySet(z3.IntSort()), first)
    require(solve(z3.And(domain, z3.IsMember(first, wrong))) == "sat", "bad initial-state control")
    for wrong_count in (1, 2):
        require(solve(z3.And(domain, start + wrong_count * units != expected)) == "sat", "mutant survived")
    return rows


def audit(root, report, out):
    src = root / "stock.py"
    index = json.loads((report / "inventory.json").read_bytes())
    digest = hashlib.sha256(src.read_bytes()).hexdigest()
    require(digest == index["files"]["stock.py"]["sha256"], "source drift")
    validate(src.read_text("utf8"))
    for needle, replacement in (("seen = set()", "seen = {first}"), ("+= units", "-= units")):
        try:
            validate(FORM.replace(needle, replacement))
        except ValueError:
            continue
        raise AssertionError("changed product accepted")
    result = proof()
    functions = json.loads((report / "functions.json").read_bytes())
    [(key, fn)] = functions.items()
    require(fn["path"] == "stock.py" and fn["name"] == "receive", "different target")
    loop, = [step["id"] for step in fn["steps"] if step["k"] == "each" and step["fixed"] == 2]
    cond, = [step["id"] for step in fn["steps"] if step.get("expr") == "tx in seen"]
    def branches(values):
        require(len(values) == 5 and values[0] == values[2] == loop + ".1" and
                values[4] == loop + ".0" and all(values[i] in (cond + ".1", cond + ".0") for i in (1, 3)),
                "unsupported trace")
        return values[1][-1] + values[3][-1]
    db = sqlite3.connect((report / "paths.sqlite3").resolve().as_uri() + "?mode=ro", uri=True)
    counts, paths = Counter(), {}
    try:
        for trace, state in db.execute("SELECT trace,state FROM path WHERE fn=? AND grouping='path'", (key,)):
            label = branches(json.loads(trace))
            require(label not in paths and (state == "HIT") == (result[label]["feasible"] == "sat"),
                    "path inconsistency")
            paths[label] = state
        require(set(paths) == set(result), "missing candidate")
        for args, raw in db.execute("SELECT args,record FROM sample WHERE fn=?", (key,)):
            inputs, row = json.loads(args), json.loads(raw)
            require(inputs == row["args"] and all(type(x) is int for x in inputs), "input domain drift")
            a, n, u, v = inputs
            require(branches(row["path"]) == ("01" if u == v else "00"), "wrong branch")
            if a < 0 or n <= 0:
                require(not row.get("checks"), "outside domain unexpectedly approved")
                counts["outside"] += 1
                continue
            size = len({u, v})
            expected = [a + n * size, size]
            require(row.get("checks") and all(r["match"] for r in row["checks"]), "violated rule")
            require(row["actual"] == expected and all(type(i) is int for i in row["actual"]), "wrong value")
            counts["inside"] += 1
    finally:
        db.close()
    require(counts["inside"] > 0, "no applicable observations")
    payload = dict(source=digest, run=report.name, solver=z3.get_version_string(), counts=dict(counts),
                   domain="integers, start >= 0, units > 0, two requests", paths=paths, proof=result,
                   controls=dict(repeat="sat", merge="sat", nonempty_seed="sat", rejected_edits=2))
    with out.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(payload, stream, indent=2)
        stream.write("\n")
    print(payload)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("root", "report", "out"):
        parser.add_argument("--" + field, type=Path, required=True)
    options = parser.parse_args()
    audit(options.root, options.report, options.out)
