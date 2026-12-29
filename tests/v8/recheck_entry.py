"""Replay the original 46 observations against an isolated, checksummed ZIP."""
import argparse
from contextlib import redirect_stderr
import hashlib
import io
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
from unittest.mock import patch
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[2]
CASES = Path(__file__).with_name("entry_cases.json")
PIN = "fcefaf35a2200f5b215b5bdbdd924b801da0d3945a133a875b7b576a7948f69a"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def snapshot(project):
    return {p.relative_to(project): sha(p.read_bytes()) for p in project.rglob("*") if p.is_file()}


def parses(wf, command):
    # Use the product parser but stop before dispatch. The separate revocation
    # regression also executes the read-only command and rechecks all gates.
    class Dispatched(Exception):
        pass

    with patch.object(sys, "argv", ["workflow.py", *shlex.split(command)]), \
            patch.object(wf, "workflow", side_effect=Dispatched), redirect_stderr(io.StringIO()):
        try:
            wf.main()
        except Dispatched:
            return True
        except SystemExit:
            return False
    return False


def observe(wf, name, value):
    with tempfile.TemporaryDirectory() as folder:
        project = Path(folder).resolve()

        def call(command, **args):
            return wf.workflow(project, argparse.Namespace(command=command, work="order", **args))

        call("init", title=value if name == "risk" else "請修正訂單名稱顯示錯誤", kind="bugfix")
        if name == "route":
            before = snapshot(project)
            view = call("guide", message=value, view=None)
            return [view["intent"], before == snapshot(project)]
        if name == "risk":
            view = call("guide", message="$harness status order", view=None)
            return [view["presentation"], len(view.get("phases", [])), view["verdict"]]
        if name != "revoked":
            raise ValueError(name)
        if value:
            call("revoke", quote="先停下來")
        audit = call("audit")
        before = snapshot(project)
        return [audit["verdict"], parses(wf, audit["next"]), before == snapshot(project)]


CONTROLS = [
    ("phase_evidence", 'return "verify"', 'return "continue"',
     "test_v8", "test_guide_distinguishes_actions_from_status_field_names"),
    ("phase_evidence", 'return "詳細"', 'return "標準"',
     "test_v8", "test_default_financial_display_and_unchanged_verdict"),
    ("phase_evidence", 'action=f"status {work.name} --compact"',
     'action=f"authorize {work.name} --source reply"',
     "test_v8", "test_revoked_next_is_executable_read_only_and_keeps_all_gates_closed"),
    ("runtime_evidence", "執行期觀測超過容量限制", "無法讀取執行期觀測",
     "test_recovery65", "test_fragment_size_before_parsing_in_both_directory_orders"),
]


def challenge(skill):
    for module, original, mutant, suite, test in CONTROLS:
        path = skill / "scripts" / (module + ".py")
        body = path.read_bytes()
        if body.count(original.encode()) != 1:
            raise ValueError(f"Changed mutation site in {module}")
        try:
            for changed in (False, True):
                if changed:
                    path.write_bytes(body.replace(original.encode(), mutant.encode()))
                cmd = [sys.executable, "-I", "-B", "-X", "utf8", "-m", "unittest", "discover",
                       "-s", str(skill / "tests"), "-p", suite + ".py", "-k", test, "-v"]
                p = subprocess.run(cmd, cwd=skill, capture_output=True, timeout=120, encoding="utf8")
                log = p.stderr + p.stdout
                ok = (p.returncode == 1 and "AssertionError" in log and "FAILED (failures=" in log
                      and "errors=" not in log) if changed else (p.returncode == 0 and " ... ok" in log)
                if not ok or "Ran 1 test in " not in log or test not in log:
                    raise RuntimeError(log)
        finally:
            path.write_bytes(body)
        yield test


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", action="store_true", help="8.0.0 should produce 20 differences and exit 1")
    parser.add_argument("--mutations", action="store_true", help="challenge four candidate regression tests")
    args = parser.parse_args()
    if args.baseline and args.mutations:
        parser.error("The new regression tests are available in the candidate only")
    data = CASES.read_bytes().replace(b"\r\n", b"\n")
    if sha(data) != PIN:
        raise ValueError("Original checks have changed")
    version = "8.0.0" if args.baseline else json.loads((ROOT / "vscode-extension/package.json").read_bytes())["version"]
    archive = ROOT / "dist" / f"harness-skill-{version}.zip"
    checksum = sha(archive.read_bytes())
    if f"{checksum}  {archive.name}" not in (archive.parent / "SHA256SUMS.txt").read_text().splitlines():
        raise ValueError("Package checksum mismatch")
    rows = []
    with tempfile.TemporaryDirectory() as folder:
        with ZipFile(archive) as bundle:
            bundle.extractall(folder)
        skill = Path(folder) / "skills/harness"
        sys.path.insert(0, str(skill / "scripts"))
        import workflow
        for name, cases in json.loads(data).items():
            for value, expected in cases:
                actual = observe(workflow, name, value)
                rows.append(dict(group=name, input=value, expected=expected, actual=actual, match=actual == expected))
        killed = list(challenge(skill)) if args.mutations else []
    differences = sum(not r["match"] for r in rows)
    print(json.dumps(dict(zip=archive.name, sha256=checksum, cases_sha256=PIN, differences=differences,
                          cases=rows, mutations_detected=killed), ensure_ascii=False, indent=2))
    return int(differences != 0)


if __name__ == "__main__":
    sys.exit(main())
