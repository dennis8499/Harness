"""Offline receipt integrity and isolated CLI re-test. No review authority is created."""
from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "skills/harness/scripts"))
import release_check
from review_trust import statement


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(file):
    return json.loads(file.read_bytes())


def require(ok, why):
    if not ok:
        raise ValueError(why)


def check_archive(root):
    work = root / ".harness/specs/receipt-skips"
    gate = read(root / "receipts/gate-target-complete.json")
    audit = read(work / "acceptance.json")
    original = release_check.collect(work, gate, audit)
    result = release_check.validate(original)
    require(result == read(root / "receipts/release-check.json"), "Wrong final report")
    require(result["phases"] == 11 and result["replays"] == 2 and not audit["exclusions"],
            "Insufficient coverage")
    records = read(root / "receipts/host-09.json")
    require(not records["signed"], "Unexpected source")
    for event in records["events"]:
        text = event["answer"]
        require(sha(text.encode()) == event["answer_sha256"], "Changed review")
        lines = text.splitlines()
        envelope = json.loads(lines[1])
        require(lines[0] == event["verdict"] and envelope["dispatch_id"] == event["dispatch"]
                and event["reviewer"] == envelope["by"], "Mismatched dispatch")
        matching = [read(work / r["proof"]) for r in
                    map(json.loads, (work / "progress.jsonl").read_text("utf8").splitlines())
                    if r["event"] in ("plan-review", "implementation-review")
                    and read(work / r["proof"])["delegation"]["dispatch_id"] == event["dispatch"]]
        require(len(matching) == 1 and matching[0]["verdict"] == event["verdict"]
                and statement(work, matching[0], envelope["stage"]) == envelope,
                "Review does not match the original statement")
    for record in original["reviews"]:
        require(any(r["dispatch"] == record["delegation"]["dispatch_id"] and r["verdict"] == "PASS"
                    for r in records["events"]), "No completed review")
    checks = []
    for i, name in enumerate(original["links"]):
        path = work / name
        raw = path.read_bytes()
        require(sha(raw) == path.stem, "Damaged unmodified receipt")
        probe = {"phase": f"{i+1:02d}", "receipt": name}
        # Operate only on a private extracted copy. Require the specific failure.
        for attack in ("missing", "tamper"):
            try:
                if attack == "missing":
                    path.unlink()
                else:
                    path.write_bytes(raw + b" ")
                release_check.collect(work, gate, audit)
            except FileNotFoundError as exc:
                require(attack == "missing" and Path(exc.filename) == path, "Unrelated missing file")
                probe[attack] = "REJECTED missing receipt"
            except ValueError as exc:
                require(attack == "tamper" and str(exc) == "收據內容指紋", "Wrong failure")
                probe[attack] = "REJECTED hash discrepancy"
            else:
                raise AssertionError(f"{name} accepted {attack}")
            finally:
                path.write_bytes(raw)
        # Bypass the raw file check in memory to test the semantic check independently.
        data = deepcopy(original)
        fact = data["phases"][i]["evidence"]["fact"]
        fact["observed"] = fact["counterexample"]["mutated"]
        try:
            release_check.validate(data)
        except ValueError as exc:
            require(str(exc) == "V03 控制組", "Not the intended semantic failure")
            probe["contradiction"] = "REJECTED V03"
            probe["assertion"] = fact["counterexample"]["assertion"]
        else:
            raise AssertionError(f"{name} accepted a contradiction")
        require(release_check.validate(release_check.collect(work, gate, audit)) == result,
                "Restored control did not pass")
        probe["restored"] = "PASS"
        checks.append(probe)
    return dict(result=result, checks=checks,
                trust="Offline integrity only. Check host_live.py against the original Codex host for identity.")


def run_cli(root):
    project = root / "candidate"
    work = root / ".harness/specs/receipt-skips"
    path = project / "tests/v8/check_receipts.py"
    before = read(HERE / "before.json")["checker_sha256"]
    after = read(HERE / "after.json")["checker_sha256"]
    saved = path.read_bytes()
    require(sha(saved) == after, "Different product")
    raw = (work / "evidence/originals" / before).read_bytes()
    require(sha(raw) == before, "Different original")
    outputs = {}
    env = dict(os.environ)
    for key in ("HARNESS_RUNTIME", "HARNESS_RUNTIME_DIR", "HARNESS_HOST_EVENTS", "HARNESS_ALLOWED_SIGNERS"):
        env.pop(key, None)
    try:
        for version, content in (("before", raw), ("after", saved)):
            path.write_bytes(content)
            runtime = root / f"{version}.json"
            proc = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", "-c",
                                   "import sys,unittest;sys.path.insert(0,'.');"
                                   "unittest.main(module=None,argv=['runner','test_receipts','-v'])"],
                                  cwd=project, env=dict(env, HARNESS_RUNTIME=str(runtime)), timeout=150,
                                  capture_output=True, encoding="utf8")
            report = proc.stderr
            signature = "FAILED (failures=7)" if version == "before" else "OK"
            require(proc.returncode == (1 if version == "before" else 0)
                    and "Ran 10 tests" in report and report.rstrip().endswith(signature), report[-750:])
            actual = read(runtime)
            proof = next(json.loads(line)["proof"] for line in (work / "progress.jsonl").read_text("utf8").splitlines()
                         if json.loads(line)["event"] == "check"
                         and json.loads(line).get("stage") == ("red" if version == "before" else "final"))
            expected = read(work / proof)["runtime"]
            index = lambda rows: {(r["test"], r["channel"]): r["observed"] for r in rows}
            require(len(actual) == len(expected) == len(index(actual)) == 50 and index(actual) == index(expected),
                    "Runtime readings changed")
            outputs[version] = dict(exit=proc.returncode, suite=signature, observations=len(actual))
        # Recreate the precise single-site product mutations. Run each designated
        # regression by itself and insist on the expected assertion, not a crash.
        faults = read(work / "plan.json")["checks"][0]["faults"]
        require(len(faults) == 6, "Wrong mutation set")
        outputs["faults"] = {}
        for fault in faults:
            old = fault["old"].encode()
            require(saved.count(old) == 1, "Ambiguous fault site")
            path.write_bytes(saved.replace(old, fault["new"].encode(), 1))
            name = fault["test"]
            bad = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", "-c",
                                  "import sys,unittest;sys.path.insert(0,'.');"
                                  "unittest.main(module=None,argv=['runner',sys.argv[1],'-v'])", name],
                                 cwd=project, env=env, capture_output=True, timeout=80, encoding="utf8")
            require(bad.returncode == 1 and bad.stderr.rstrip().endswith("FAILED (failures=1)")
                    and "AssertionError:" in bad.stderr and fault["message"] in bad.stderr
                    and name.rsplit(".", 1)[1] in bad.stderr, bad.stderr[-600:])
            outputs["faults"][fault["id"]] = dict(test=name, exit=bad.returncode, detected=True)
    finally:
        path.write_bytes(saved)
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-tests", action="store_true", help="Execute the original and corrected Python CLI")
    args = parser.parse_args()
    archive = HERE / "case.zip"
    require(sha(archive.read_bytes()) == (HERE / "case.sha256").read_text("utf8").split()[0],
            "Corrupt or different case archive")
    with TemporaryDirectory(prefix="receipt-check-") as temp:
        root = Path(temp).resolve()
        with ZipFile(archive) as data:
            for name in data.namelist():
                require((root / name).resolve().is_relative_to(root), "Invalid archive path")
            data.extractall(root)
        result = check_archive(root)
        if args.run_tests:
            result["cli"] = run_cli(root)
        print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
