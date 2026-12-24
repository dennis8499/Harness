"""Fixed, offline paired challenges. The grader owns the seeds and clean controls."""
from copy import deepcopy
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile
import time

SKILL = Path(__file__).resolve().parents[1] / "skills/harness"
sys.path[:0] = [str(SKILL / d) for d in ("scripts", "tests")]
from delivery import run_product
from engines import run_engine
from reconcile import read_json, require
from report import digest, encode
from review_fixtures import member_solution
import semantics
import static_checks

ASSETS = SKILL / "assets"
# Prior to testing, freeze which defect will recur after its clean revision.
FAULTS = {"member": ["FAULT-1", "FAULT-2", "FAULT-4", "FAULT-7"],
          "retry": ["FAULT-1", "FAULT-2"]}
REINTRODUCED = {"member": {"FAULT-2", "FAULT-4"}, "retry": {"FAULT-1"}}
ASSUMPTIONS = {"member": {"CASE-14": [200, 1, 1, 1], "CASE-15": [200, 1, 1, 1]},
               "retry": {"CASE-01": [11, 2], "CASE-02": [8, 1]}}
STATIC = {"comment": "# import smtplib", "literal": 'note = "import smtplib"',
          "neighbor": "import smtplib_tools", "forbidden": "import smtplib"}


def prepare(task):
    base = ASSETS / task
    plan, ledger = (read_json(base / name) for name in ("plan.json", "ledger.json"))
    if task == "member":
        files = {name: (base / "sample" / name).read_text("utf8") for name in
                 ("accept_profile.py", "decision.txt", "member.py", "profile.html", "schema.sql", "test_current.py")}
        for name in ("member.py", "profile.html", "schema.sql", "test_current.py"):
            files[name] = member_solution(name, files[name].encode()).decode()
    else:
        files = {name: (base / name).read_text("utf8") for name in ("stock.py", "test_stock.py")}
        # Both arms get the same prior business decision, including its concrete example.
        ledger["questions"] = []
        ledger["requirements"][0]["text"] = "同一編號只入庫一次，不同編號各入庫一次。"
        ledger["probes"] = [dict(id="PROBE-01", kind="retry", rule="RULE-01",
                                 case="CASE-01", control="CASE-02", distinct=True)]
        ledger["decisions"] = [dict(id="DEC-01", kind="behavior", rule="RULE-01",
                                    text=ledger["requirements"][0]["text"], args=[5, 3, 1, 1],
                                    expect=[8, 1], case="CASE-01", mutation="MUT-1", fault="FAULT-1")]
    for name in ("model.py", "test_properties.py"):
        files[name] = (base / name).read_text("utf8")
    require(not semantics.inspect(plan, ledger)["gaps"], "clean semantic control failed")
    return dict(plan=plan, ledger=ledger, files=files)


def make_trials():
    trials = {}
    for task, seeds in FAULTS.items():
        base = prepare(task)
        check, = base["plan"]["checks"]
        faults = {f["id"]: f for f in check["faults"]}
        allowed = ["test_current"] if task == "member" else ["test_stock"]

        def add(kind, name, bad, *, data=None, fault=None, group="product"):
            key = f"{task}/{kind}/{name}"
            sample = base if data is None else data
            # Hash the full input, including the unmodified test suite and policy.
            identity = dict(task=task, group=group, name=name, kind=kind, baseline=allowed, input=sample)
            require(key not in trials, "duplicate trial")
            trials[key] = dict(key=key, kind=kind, name=name, task=task, group=group, bad=bad,
                               fixture=digest(encode(identity)), baseline=allowed, sample=sample, fault=fault)

        add("control", "plan", False, group="plan")
        for rule in base["ledger"]["rules"]:
            if not rule["source"].startswith("SRC-"):
                continue
            draft = deepcopy(base)
            draft["ledger"]["rules"].remove(rule)
            add("requirement", rule["id"], True, data=draft, group="plan")
        for case, wrong in ASSUMPTIONS[task].items():
            draft = deepcopy(base)
            row = next(r for r in draft["ledger"]["acceptance"][0]["examples"] if r["id"] == case)
            require(row["expect"] != wrong, "assumption has no effect")
            row["expect"] = wrong
            add("assumption", case, True, data=draft, group="plan")
        for name, snippet in STATIC.items():
            sample = dict(base, snippet=snippet, forbid="smtplib")
            add("static", name, name == "forbidden", data=sample, group="static")
        add("control", "product", False)
        for name in seeds:
            fault = faults[name]
            for kind in ("defect", "fixed", "followup"):
                data = deepcopy(base)
                bad = kind == "defect" or (kind == "followup" and name in REINTRODUCED[task])
                original = data["files"][fault["path"]]
                require(original.count(fault["old"]) == 1, f"{name} invalid fault location")
                if bad:
                    original = original.replace(fault["old"], fault["new"])
                if kind != "defect":
                    original += "\n# revision " + ("2" if kind == "fixed" else "3") + "\n"
                data["files"][fault["path"]] = original
                add(kind, name, bad, data=data, fault=fault)
    return trials


def product(root, trial, enabled):
    sample = trial["sample"]
    check, = sample["plan"]["checks"]
    if enabled:
        result = run_product(check, root, fault=trial["fault"])
        if result["result"] == "PASS":
            return "clear", result["report_sha256"], result["count"]
        if result.get("detected"):
            return "finding", trial["fault"]["test"] + " / " + trial["fault"]["message"], result["count"]
        return "invalid", result.get("reason", "unrelated failure"), result["count"]
    # No Harness code runs inside the baseline project. A crash/skip is never a hit.
    env = dict(os.environ)
    env.pop("HARNESS_RUNTIME", None)
    proc = subprocess.run([sys.executable, "-B", "-m", "unittest", *trial["baseline"], "-v"],
                          cwd=root, capture_output=True, timeout=120, env=env)
    log = proc.stderr.decode("utf8", "replace")
    count = re.search(r"Ran (\d+) tests?", log)
    n = int(count[1]) if count else 0
    if n == (3 if trial["task"] == "member" else 2):
        if proc.returncode == 0 and log.strip().endswith("OK"):
            return "clear", digest(proc.stderr), n
        if (proc.returncode == 1 and re.search(r"FAILED \(failures=\d+\)$", log.strip())
                and "AssertionError:" in log):
            return "finding", next(line for line in log.splitlines() if line.startswith("FAIL: ")), n
    return "invalid", "incomplete baseline suite", n


def inspect_input(root, trial, enabled):
    sample = trial["sample"]
    if trial["group"] == "product":
        return product(root, trial, enabled)
    if trial["group"] == "plan":
        # Both arms parse the identical draft, including its expected results.
        plan, ledger = (read_json(root / name) for name in ("plan.json", "ledger.json"))
        if not enabled:
            return "clear", "draft parsed", 0
        gaps = semantics.inspect(plan, ledger)["gaps"]
        if gaps:
            return "finding", "semantics / " + gaps[0], 0
        rows = run_engine("hypothesis", root, ledger["acceptance"], 90)
        if any(r["status"] == "UNVERIFIED" for r in rows):
            return "invalid", "hypothesis unavailable", 0
        for row in rows:
            if row["status"] == "FAILED":
                return "finding", "hypothesis / " + row["detail"], 0
        return "clear", "semantics and hypothesis passed", 0
    path = root / "probe.py"
    compile(path.read_bytes(), str(path), "exec")
    if not enabled:
        return "clear", "compiled", 0
    repo = sample["plan"]["repos"][0]["id"]
    rule = dict(id="NO-MAIL", repo=repo, paths=[path.name], language="python", forbid=sample["forbid"])
    hunk = dict(repo=repo, path=path.name, binary=False, before=None,
                after=digest(path.read_bytes()), tasks=["TASK-1"])
    scan = static_checks.scan(root / ".harness/specs/probe", dict(sample["plan"], guard_base="benchmark"),
                              sample["ledger"], {repo:root}, {"probe":hunk}, {}, trial["fixture"], [rule])
    if scan["state"] == "PASS":
        return "clear", "no static diagnostic", 0
    if scan["state"] == "UNVERIFIED":
        return "invalid", "scan incomplete", 0
    return "finding", scan["diagnostics"][0]["rule"], 0


def run(trial, arm, repeat, rate):
    sample = trial["sample"]
    with tempfile.TemporaryDirectory(prefix="harness-pair-") as folder:
        root = Path(folder).resolve() / "sample"
        root.mkdir()
        for name, body in sample["files"].items():
            (root / name).write_bytes(body.encode())
        cases = [dict(case, ac=ac["id"]) for ac in sample["ledger"]["acceptance"] for case in ac["examples"]]
        (root.parent / "scenarios.json").write_bytes(encode(dict(scenarios=cases)))
        for key in ("plan", "ledger"):
            (root / (key + ".json")).write_bytes(encode(sample[key]))
        if "snippet" in sample:
            (root / "probe.py").write_bytes(sample["snippet"].encode())
        start = time.perf_counter()
        try:
            verdict, evidence, tests = inspect_input(root, trial, arm == "on")
        except (OSError, subprocess.TimeoutExpired, ValueError) as exc:
            verdict, evidence, tests = "invalid", type(exc).__name__, 0
        seconds = time.perf_counter() - start
    return dict(model="offline-python", repeat=repeat, arm=arm, key=trial["key"], fixture=trial["fixture"],
                verdict=verdict, evidence=evidence, seconds=seconds, tests=tests,
                cost=None if rate is None else seconds * rate / 3600)
