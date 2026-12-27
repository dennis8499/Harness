"""Offline replay. Only the repository fixtures supply code. Model output is bounded data."""
from __future__ import annotations

import argparse
from contextlib import closing
from copy import deepcopy
from importlib.metadata import version
import json
from pathlib import Path
import runpy
import shutil
import sqlite3
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fixtures import (DEMO, GOLD, HERE, KINDS, TRIALS, candidates, digest, encode, read, save)
from benchmark import expected_packets
from rubric import expected, outlines, valid_input
from seeded_tasks import ASSETS, make_trials, semantics
from engines import run_engine
from reconcile import mutations


def answers(row):
    """Retain valid inputs even from invalid sessions, without upgrading the session."""
    if "answer" in row:
        return row["answer"]
    try:
        obj = json.loads(row.get("response", "{}"))
        return obj if isinstance(obj, dict) else {}
    except ValueError:
        return {}


def select(row, data):
    key, answer = row["key"], answers(row)
    good, rejected, used = [], [], set()
    if row["status"] == "OK":
        outlines(key, data, answer)
    probes = answer.get("probes")
    if not isinstance(probes, list) or len(probes) > 3:
        return [], ["無法解析輸入"]
    for n, probe in enumerate(probes):
        try:
            # A usable sibling does not erase a rejected input from the original record.
            x = probe["input"]
            if not valid_input(key, x):
                raise ValueError("超出題目範圍")
            if encode(x) in used:
                raise ValueError("重複輸入")
            if KINDS[key] == "examples" and not any(all(r[k] == v for k, v in x.items())
                                                     for r in data["草案驗收例"]):
                raise ValueError("原表沒有此輸入")
            for field in ("expected", "predicted"):
                if type(probe[field]) is not list or any(type(i) is not int for i in probe[field]):
                    raise ValueError("輸出格式不符")
            used.add(encode(x))
            good.append(probe)
        except (KeyError, TypeError, ValueError) as exc:
            rejected.append(f"{n+1} · {exc}")
    return good, rejected


def args_for(kind, x):
    if kind in ("rules", "examples", "member"):
        return [x["member"], x["name"]]
    if kind == "receive":
        return [x[k] for k in ("initial", "units", "first", "second")]
    if kind == "transfer":
        return [{"pcs": {k: x[k] for k in "abc"}}, x["units"]]
    if kind == "fee":
        return [x["n"]]
    if kind == "profile":
        return ["A"*x["length"]]
    if kind == "update":
        return [x[k] for k in ("old", "value", "allowed", "failure")]
    raise ValueError(kind)


def harness_checks(key, sample, probes, directory):
    base = ASSETS/TRIALS[key].split("/")[0]
    for name in ("model.py", "constraints.py", "test_properties.py", "mutants.py"):
        shutil.copyfile(base/name, directory/name)
    ledger = deepcopy(sample["ledger"])
    gaps = semantics.inspect(sample["plan"], ledger)["gaps"]
    cases = [ac for ac in ledger["acceptance"] if "check" in ac]
    # Keep the deliberately inconsistent example intact. Supplemental expectations
    # are independently derived from the contract, never from model predictions.
    for n, x in enumerate(probes):
        oracle = expected(key, x)
        if KINDS[key] != "receive":
            oracle += [x["member"], len(x["name"])] if oracle[0] == 200 else [0, 0]
        cases[0]["examples"].append(dict(id=f"EXT-{n}", args=args_for(KINDS[key], x), expect=oracle))
    save(directory/"ledger.json", ledger)
    reports = {}
    for engine in ("z3", "hypothesis", "crosshair", "mutation"):
        targets = [m for _, m in mutations(ledger)] if engine == "mutation" else cases
        rows = run_engine(engine, directory, targets, 100)
        if not rows or any(r["status"] == "UNVERIFIED" for r in rows):
            raise ValueError(rows)
        reports[engine] = [{k: v for k, v in r.items() if k in ("id", "status", "counterexample", "killed_by")}
                           for r in rows]
    return dict(gaps=gaps, engines=reports)


def harness_run(key, data, probes, folder):
    kind = KINDS[key]
    if kind == "rules":
        clauses = data["草案規則表"]
        results = []
        for x in probes:
            if not x["member"]:
                value = [403, 0] if any("403" in c for c in clauses) else []
            elif 1 <= len(x["name"]) <= 100 and set(x["name"]) - {" ", "　"}:
                value = [200, 1]
            else:
                value = [422, 0]
            results.append(value)
        return results
    if kind == "examples":
        return [next(r["result"] for r in data["草案驗收例"] if all(r[k] == v for k, v in x.items()))
                for x in probes]
    # Only reviewed local products from candidates(). Never read code from an input archive.
    for name, content in data.items():
        (folder/name).write_bytes(content.encode())
    if kind == "receive":
        receive = runpy.run_path(str(folder/"stock.py"))["receive"]
        return [receive(*args_for(kind, x)) for x in probes]
    update = runpy.run_path(str(folder/"member.py"))["update_profile"]
    results = []
    for x in probes:
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript((folder/"schema.sql").read_text("utf8"))
            before = dict(db.execute("SELECT * FROM members"))
            writes = db.total_changes
            code, body = update(db, x["member"] or None, {"displayName": x["name"]})
            names = dict(db.execute("SELECT * FROM members"))
            results.append(dict(value=[code, db.total_changes-writes], before=before,
                                after=names, in_transaction=db.in_transaction, response=body))
    return results


def run_harness(key, data, probes, temp):
    sample = make_trials()[TRIALS[key]]["sample"]
    report = harness_checks(key, sample, probes, temp)
    report["runs"] = []
    for n in range(2):
        copy = temp/f"run{n}"
        copy.mkdir()
        report["runs"].append(harness_run(key, data, probes, copy))
    return report


def run_logic(key, data, probes, temp):
    project, checks = temp/"project", temp/"checks"
    project.mkdir()
    shutil.copytree(DEMO/"checks", checks)
    for file, body in data.items():
        (project/file).write_bytes(body.encode())
    kind = KINDS[key]
    extras = {"transfer": ["Warehouse.csproj"], "profile": ["profile.test.ts"],
              "receive": ["test_stock.py"], "update": ["test_stock.py"]}
    for file in extras.get(kind, []):
        shutil.copyfile(DEMO/"project"/file, project/file)
    if kind in ("receive", "update"):
        full = (DEMO/"project/stock.py").read_text("utf8")
        if data["stock.py"].strip() not in full:
            raise ValueError("合成程式與實跑版本不符")
        (project/"stock.py").write_bytes(full.encode())
    cmd = [sys.executable, "-I", "-B", "-X", "utf8", str(HERE/"logic_worker.py")]
    payload = dict(name=kind, probes=[args_for(kind, x) for x in probes])
    proc = subprocess.run(cmd, cwd=temp, capture_output=True, input=encode(payload).encode(), timeout=720)
    if proc.returncode:
        raise RuntimeError(proc.stderr.decode("utf8", "replace")[-1600:])
    return json.loads(proc.stdout)


def project_value(key, reading):
    if KINDS[key] == "member":
        return reading["value"]
    if KINDS[key] == "transfer":
        return [reading["balances"]["pcs"][k] for k in "abc"]+[len(reading["entries"])]
    if KINDS[key] == "fee":
        return [reading]
    return reading


def replay(key, data, items):
    # Do not deduplicate between models. Every proposal has its own slot in both runs.
    inputs, slots = [], {}
    for item in items:
        valid, rejected = select(item, data)
        start = len(inputs)
        inputs.extend(p["input"] for p in valid)
        slots[item["id"]] = dict(start=start, count=len(valid), excluded=rejected, source=digest(item))
    with tempfile.TemporaryDirectory(prefix="quality-replay-") as directory:
        runner = run_harness if key[0] == "H" else run_logic
        report = runner(key, data, inputs, Path(directory).resolve())
    if len(report["runs"]) != 2 or any(len(v) != len(inputs) for v in report["runs"]):
        raise ValueError("兩份觀測的輸入未配對")
    versions = {k: version(k) for k in ("z3-solver", "hypothesis", "crosshair-tool")}
    return dict(key=key, versions=versions, inputs=inputs, slots=slots, **report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--only", nargs="+", choices=GOLD)
    args = parser.parse_args()
    out, tasks = args.out, candidates()
    manifest = read(out/"manifest.json")
    packets = expected_packets(manifest["skills"], tasks)
    for key in args.only or GOLD:
        form = digest(packets[key])
        items = [read(out/"runs"/(j+".json")) for j in manifest["schedule"] if j.startswith(key+"-")]
        if (form != manifest["inputs"][key] or len(items) != 4
                or any(r["packet"] != form or r["status"] == "STARTED" for r in items)):
            raise ValueError(f"{key} 題目不符或缺少已完成回覆")
        result = replay(key, tasks[key], items)
        save(out/"replay"/(key+".json"), result)
        print(key, len(result["inputs"]), result.get("states", result.get("gaps")), flush=True)


if __name__ == "__main__":
    main()
