"""Exercise the comparison setup and four disposable MCP adapters without a model."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PY = [sys.executable, "-I", "-B", "-X", "utf8"]
sys.path.insert(0, str(HERE))
import activation
import skill_comparison as comparison


class Isolated(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()

    def test_default_preview_is_offline(self):
        out = io.StringIO()
        with patch.object(sys, "argv", ["compare"]), patch.object(comparison, "cli_path") as cli, \
                patch.object(comparison, "guide", side_effect=lambda s, arm: "" if arm == "off" else s), \
                redirect_stdout(out):
            comparison.main()
        cli.assert_not_called()
        self.assertEqual(len(out.getvalue().splitlines()), 6)

    def test_entry_links_survive_standalone_installation(self):
        for parent in (ROOT / ".agents/skills", ROOT / "skills"):
            for entry in parent.glob("*/SKILL.md"):
                text = entry.read_text("utf8")
                with self.subTest(skill=entry.parent.name):
                    self.assertRegex(text, r"^---\nname: " + re.escape(entry.parent.name) + r"\ndescription: \S")
                    for link in re.findall(r"\]\(([^)]+)\)", text):
                        if "://" in link or link.startswith("#"):
                            continue
                        path = (entry.parent / link.split("#")[0]).resolve()
                        self.assertTrue(path.is_relative_to(entry.parent) and path.is_file(), link)

    def test_controls_and_budget(self):
        cases = list(comparison.CASES.values())
        self.assertEqual(len(cases) * len(comparison.ARMS), 30)
        self.assertEqual({s for s, _, _ in cases}, {"harness", "verify-code-logic", "html-presentation-design",
                                                  "writing-for-agents", "skill-optimizer"})
        for skill, _, _ in cases:
            self.assertEqual(comparison.guide(skill, "off"), "")
            self.assertIn("name: " + skill + "\n", comparison.guide(skill, "candidate"))
        # A failed invocation still consumes its slot. Do not retry it on resume.
        with patch.object(comparison, "cli_path", return_value="codex"), \
                patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired("codex", 1)) as proc:
            with self.assertRaises(subprocess.TimeoutExpired):
                comparison.run(self.base, "test", "plan", "off")
            with self.assertRaises(FileExistsError):
                comparison.run(self.base, "test", "plan", "off")
        self.assertEqual(proc.call_count, 1)
        self.assertNotIn(comparison.CASES["plan"][2], proc.call_args.kwargs["input"].decode())
        self.assertIn("mcp_servers={}", proc.call_args.args[0])
        args = ["compare", "--live", "--out", str(self.base), "--model", "different", "--arms", "candidate"]
        with patch.object(sys, "argv", args), patch.object(comparison, "run") as run, \
                patch.object(sys, "stderr", io.StringIO()), self.assertRaises(SystemExit):
            comparison.main()
        run.assert_not_called()

    def test_activation_control_has_no_fixture(self):
        for arm in ("none", "new", "old"):
            with self.subTest(arm=arm), patch.object(activation, "cli_path", return_value="codex"), \
                    patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0, b"")) as proc, \
                    redirect_stdout(io.StringIO()):
                self.assertEqual(activation.run(arm, "bug"), 0)
                args = proc.call_args.args[0]
                self.assertIn("mcp_servers={}", args)
                self.assertEqual(any("mcp_servers.fixture." in a for a in args), arm != "none")
                self.assertEqual(b"read_skill" in proc.call_args.kwargs["input"], arm != "none")

    def rpc(self, command, calls):
        requests = [dict(method="tools/list")]
        requests.extend(dict(method="tools/call", params=dict(name=name, arguments=args))
                        for name, args in calls)
        data = "".join(json.dumps(dict(body, id=i, jsonrpc="2.0")) + "\n"
                       for i, body in enumerate(requests))
        result = subprocess.run([*PY, *command], input=data.encode(), cwd=self.base,
                                capture_output=True, timeout=90)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf8", "replace"))
        replies = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual([r["id"] for r in replies], list(range(len(requests))))
        tools = {tool["name"] for tool in replies[0]["result"]["tools"]}
        return tools, [reply["result"] for reply in replies[1:]]

    def test_skill_reads_are_limited_to_the_temporary_copy(self):
        doc = self.base / ".agents/skills/example/SKILL.md"
        doc.parent.mkdir(parents=True)
        doc.write_text("example", encoding="utf8")
        tools, (allowed, denied) = self.rpc([HERE / "activation.py", "serve", self.base], [
            ("read_skill", {"path": ".agents/skills/example/SKILL.md"}),
            ("read_skill", {"path": str(ROOT / "README.md")}),
        ])
        self.assertEqual(tools, {"read_skill"})
        self.assertEqual(allowed["content"][0]["text"], "example")
        self.assertTrue(denied["isError"])
        self.assertEqual(len((self.base / "reads.jsonl").read_text().splitlines()), 1)

    def test_dialogue_needs_ordered_records_even_without_a_skill(self):
        tools, (first, second) = self.rpc([HERE / "live_skill_dialogue.py", "serve", self.base, "H"],
                                          [("next_record", {}), ("next_record", {})])
        self.assertEqual(tools, {"next_record"})
        self.assertIn("context-engineering", first["content"][0]["text"])
        self.assertIn("specification", second["content"][0]["text"])

    def test_harness_observes_a_real_job_without_changing_it(self):
        project = self.base / "project"
        skill = project / ".agents/skills/harness"
        shutil.copytree(ROOT / "skills/harness", skill)
        subprocess.run([*PY, skill / "scripts/workflow.py", "init", "receipt-test", "--title", "order",
                        "--kind", "bugfix"], cwd=project, capture_output=True, check=True, timeout=30)
        def snapshot():
            return {p: p.read_bytes() for p in project.rglob("*") if p.is_file()}
        before = snapshot()
        tools, (audit,) = self.rpc([HERE / "v8/codex_live.py", "--serve", project, "status",
                                    self.base / "log.jsonl"], [("audit", {})])
        self.assertEqual(tools, {"guide", "audit"})
        self.assertFalse(audit["isError"])
        self.assertEqual(json.loads(audit["content"][0]["text"])["result"]["verdict"], "UNVERIFIED")
        self.assertEqual(before, snapshot())

    def test_logic_adapter_reads_fixture_and_refuses_unapproved_edits(self):
        path = self.base / "project/price.py"
        path.parent.mkdir()
        path.write_bytes(b"amount = 91\n")
        tools, (read, edit) = self.rpc([ROOT / "benchmarks/verify_code_logic/live.py", "serve", self.base, "8"],
                                       [("read", {"value": "price.py"}), ("edit", {"value": "fix"})])
        self.assertTrue({"read", "logic", "ask", "edit"} <= tools)
        self.assertIn("amount = 91", read["content"][0]["text"])
        self.assertTrue(edit["isError"])
        self.assertEqual(path.read_bytes(), b"amount = 91\n")


if __name__ == "__main__":
    unittest.main()
