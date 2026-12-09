import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import workflow
from worktree import inventory, snapshot


GROUP = "git.example.invalid/warehouse"
PRODUCER = """\
import json
import sys

print(json.dumps(json.load(sys.stdin)))
"""
REPORT = """\
from collections import Counter
import json
import sys

print(json.dumps(Counter(json.load(sys.stdin))))
"""
ACCEPTANCE = """\
import json
import subprocess
import sys


def run(path, payload):
    result = subprocess.run([sys.executable, "-B", path], input=payload,
                            text=True, capture_output=True, check=True)
    return result.stdout


mode = sys.argv[1]
payload, expected = {"empty": ("[]", {}), "single": ('["item"]', {"item": 1})}[mode]
if mode == "single":
    payload = run("../stock-events/events.py", payload)
actual = json.loads(run("report.py", payload))
if actual != expected:
    raise SystemExit(f"expected {expected!r}, got {actual!r}")
print(f"ACCEPTED {mode}")
"""


def create_test_repos(root):
    env = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_AUTHOR_NAME": "Workflow Tests", "GIT_AUTHOR_EMAIL": "tests@example.invalid",
           "GIT_COMMITTER_NAME": "Workflow Tests", "GIT_COMMITTER_EMAIL": "tests@example.invalid"}
    files = {"stock-events": {"events.py": PRODUCER},
             "stock-report": {"report.py": REPORT, "acceptance.py": ACCEPTANCE}}
    for name, sources in files.items():
        repo = root / name
        repo.mkdir(parents=True)
        for filename, content in sources.items():
            (repo / filename).write_bytes(content.encode("utf-8"))
        (repo / ".gitignore").write_bytes(b"__pycache__/\n")
        commands = [("init", "-q", "-b", "main"),
                    ("remote", "add", "origin", f"https://{GROUP}/{name}.git"),
                    ("add", "--", "."), ("commit", "-qm", "Workflow test baseline")]
        for args in commands:
            subprocess.run(["git", "-C", str(repo), "-c", "core.autocrlf=false",
                            "-c", "core.fsmonitor=false", *args],
                           env=env, capture_output=True, check=True)
    return root


def draft_plan(work_id, *, single=False):
    repo_ids = ["stock-report"] if single else ["stock-events", "stock-report"]
    check_id, ac, goal = ("empty", "empty", "An empty report has no entries") if single else (
        "single", "business", "A source entry appears in the report")
    files = {"stock-events": "events.py", "stock-report": "report.py"}
    return {
        "id": work_id, "mode": "repo" if single else "group", "group": GROUP, "goal": goal,
        "requirements": [{"id": "R1", "text": goal, "acs": [ac]}],
        "decisions": [goal], "acs": {ac: goal},
        "repos": [{"id": name, "path": "../.." if single else f"../../{name}", "allow": [files[name]]}
                  for name in repo_ids],
        "checks": [{"id": check_id, "repo": "stock-report", "uses": repo_ids, "acs": [ac],
                    "argv": ["{python}", "-B", "acceptance.py", check_id], "expect": f"ACCEPTED {check_id}"}],
    }


class WorkflowBoundaries(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.root = create_test_repos(Path(self.scratch.name) / "lab")
        self.repo = self.root / "stock-report"
        self.work = self.repo / "work" / "one"
        spec = draft_plan("one", single=True)
        self.spec = spec
        self.saved = workflow.save_plan(self.work, spec)
        self.receipt = self.work / "receipts" / "case.txt"
        self.receipt.parent.mkdir()
        self.receipt.write_text("controlled test evidence", encoding="utf-8")

    def event(self, kind, actor, **fields):
        return workflow.record(self.work, {"kind": kind, "actor": actor, "source": "receipts/case.txt",
                               "plan": self.saved["plan"], "snapshot": self.saved["snapshot"], **fields})

    def test_plan_binding_and_truncated_evidence(self):
        self.assertEqual("WAITING_APPROVAL", workflow.status(self.work)["delivery"])
        with self.assertRaisesRegex(ValueError, "approval"):
            workflow.run_check(self.work, "empty", "verification", "runner")
        self.event("approval", "fixture-human", decision="approved")
        self.assertEqual("PENDING", workflow.status(self.work)["delivery"])
        self.saved = workflow.save_plan(self.work, self.spec)
        self.assertEqual("WAITING_APPROVAL", workflow.status(self.work)["delivery"])
        self.assertEqual(2, len(workflow.plan_files(self.work)))
        with (self.work / "evidence.jsonl").open("ab") as stream:
            stream.write(b'{"id":')
        with self.assertRaisesRegex(ValueError, "incomplete"):
            workflow.status(self.work)

    def test_receipts_and_dirty_content(self):
        self.event("approval", "fixture-human", decision="approved")
        self.event("implementation", "fixture-author")
        run = workflow.run_check(self.work, "empty", "verification", "fixture-author")
        self.assertEqual("PASS", run["result"])
        with self.assertRaisesRegex(ValueError, "also implemented"):
            self.event("review", "fixture-author", verdict="PASS", findings=[])
        self.assertEqual("BLOCKED", workflow.status(self.work)["delivery"])
        self.event("review", "fixture-reviewer", verdict="PASS", findings=[])
        self.assertEqual("PASS", workflow.status(self.work)["delivery"])
        self.event("retro", "fixture-reviewer", decision="keep")
        self.assertEqual("complete", workflow.status(self.work)["next"])
        self.assertEqual(self.saved["snapshot"], workflow.status(self.work)["snapshot"])
        (self.work / run["source"]["path"]).write_text("altered output", encoding="utf-8")
        self.assertEqual("BLOCKED", workflow.status(self.work)["delivery"])
        (self.repo / "new-product-input.txt").write_text("new", encoding="utf-8")
        current = workflow.status(self.work)
        self.assertNotEqual(self.saved["snapshot"], current["snapshot"])
        self.assertTrue(any("outside approved paths" in i for i in current["issues"]))

    def test_ignored_product_input_existing_dirty_change_and_missing_peer(self):
        product = self.repo / "report.py"
        product.write_bytes(product.read_bytes() + b"\n# existing user's work\n")
        (self.repo / ".gitignore").write_bytes(b"__pycache__/\nsettings.local\n")
        cfg = self.repo / "settings.local"
        cfg.write_bytes(b"v1")
        group_work = self.root / "work" / "group"
        spec = draft_plan("group")
        spec["repos"][1]["inputs"] = ["settings.local"]
        saved = workflow.save_plan(group_work, spec)
        plan, _ = workflow.load_plan(group_work)
        self.assertEqual([], snapshot(plan, group_work)["changes"]["stock-report"])
        cfg.write_bytes(b"v2")
        self.assertNotEqual(saved["snapshot"], snapshot(plan, group_work)["id"])
        missing_work = Path(self.scratch.name) / "missing" / "work" / "group"
        shutil.copytree(group_work, missing_work)
        missing = workflow.status(missing_work)
        self.assertEqual("BLOCKED", missing["delivery"])
        self.assertTrue(any("single [business]" in i and "stock-report" in i for i in missing["issues"]))

    def test_workspace_file_and_foreign_group(self):
        path = self.root / "two.code-workspace"
        path.write_bytes(b'{"folders":[// roots\n{"path":"stock-events"},/* x */{"path":"stock-report"},],}')
        records = inventory(path)
        self.assertEqual(["stock-events", "stock-report"], [Path(r["path"]).name for r in records])
        spec = draft_plan("foreign")
        spec["group"] = "git.example.invalid/other"
        with self.assertRaisesRegex(ValueError, "group"):
            workflow.save_plan(self.root / "work" / "foreign", spec)

    def test_candidate_decision_is_bound_to_the_reviewed_bytes(self):
        self.event("approval", "fixture-human", decision="approved")
        self.event("implementation", "fixture-author")
        workflow.run_check(self.work, "empty", "verification", "fixture-runner")
        self.event("review", "fixture-reviewer", verdict="PASS", findings=[])
        path = self.receipt.with_name("candidate.md")
        path.write_bytes(b"proposed change")
        retro = self.event("retro", "fixture-retro", decision="candidate", next_work="next-work",
                           change="exercise a scope boundary", candidate_source="receipts/candidate.md")
        self.assertEqual("WAITING_APPROVAL", workflow.status(self.work)["adoption"])
        with self.assertRaisesRegex(ValueError, "exact candidate"):
            self.event("adoption", "fixture-human", decision="adopt", candidate="0" * 64)
        self.event("adoption", "fixture-human", decision="decline", candidate=retro["candidate"])
        self.assertEqual("decline", workflow.status(self.work)["adoption"])
        self.assertEqual("PASS", workflow.status(self.work)["delivery"])

    def test_material_question_reopened_after_approval_holds_the_same_snapshot(self):
        self.event("approval", "fixture-human", decision="approved")
        self.event("implementation", "fixture-author")
        workflow.run_check(self.work, "empty", "verification", "fixture-verifier")
        self.event("review", "fixture-reviewer", verdict="PASS", findings=[])
        self.assertEqual("PASS", workflow.status(self.work)["delivery"])
        self.event("discovery", "product-owner", open_questions=["Which billing rule applies to A1?"])
        held = workflow.status(self.work)
        self.assertEqual("WAITING_DECISION", held["delivery"])
        self.assertIn("Which billing rule applies to A1?", held["issues"])
        with self.assertRaisesRegex(ValueError, "decision"):
            self.event("retro", "coordinator", decision="keep")
        with self.assertRaisesRegex(ValueError, "decision"):
            workflow.run_check(self.work, "empty", "verification", "fixture-verifier")
        self.event("discovery", "product-owner", open_questions=[], impact="unchanged")
        self.assertEqual("PASS", workflow.status(self.work)["delivery"])
        self.event("discovery", "product-owner", open_questions=[], impact="replan")
        self.assertEqual("plan-architecture", workflow.status(self.work)["next"])
        self.assertEqual("BLOCKED", workflow.status(self.work)["delivery"])
        with self.assertRaisesRegex(ValueError, "new plan"):
            self.event("approval", "fixture-human", decision="approved")
        workflow.save_plan(self.work, self.spec)
        self.assertEqual("WAITING_APPROVAL", workflow.status(self.work)["delivery"])


class EvidenceSemantics(unittest.TestCase):
    def test_skip_and_empty_discovery_are_missing_evidence(self):
        check = {"type": "unittest", "expect": "OK", "argv": ["suite"], "repo": "app"}
        for text in ("Ran 0 tests in 0s\nOK", "Ran 3 tests in 0s\nOK (skipped=1)"):
            receipt = {"command": ["suite"], "repo": "app", "exit": 0, "stdout": text, "stderr": ""}
            self.assertEqual("BLOCKED", workflow.observation(check, receipt))

    def test_material_question_keeps_discovery_open(self):
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            (work / "answer.txt").write_bytes(b"case owner notes")
            event = {"kind": "discovery", "actor": "analyst", "plan": None, "source": "answer.txt",
                     "open_questions": ["Which behavior does the product need?"]}
            workflow.record(work, event)
            self.assertEqual("WAITING_DECISION", workflow.status(work)["delivery"])
            with self.assertRaisesRegex(ValueError, "unresolved"):
                workflow.save_plan(work, draft_plan("case"))
            event["open_questions"] = []
            workflow.record(work, event)
            self.assertEqual("plan-architecture", workflow.status(work)["next"])


if __name__ == "__main__":
    unittest.main()
