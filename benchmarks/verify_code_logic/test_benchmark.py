"""Regression checks for the benchmark. No calls to Codex and no product code imports."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from copy import deepcopy
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from registry import IDS, CLAIMS
from fixtures import ai_prompt, PROMPT
from common import tree, SKILL, sha
from audit import surface_ok, public_surface, independent, validate_live, SLOTS, validate_raw, GROUPS
from dialogue import grade, ordered
from live import reply_text, requests_batch, Server
from score import seeded_transcripts
from bundle import read, strict, archive, checksums, verify, json_bytes
from oracle import judge, same, business_key, transaction


class Independent(unittest.TestCase):
    def test_interface_and_drift(self):
        info = public_surface()
        self.assertTrue(surface_ok(info))
        info["commands"]["scan"].append("--new-flag")
        self.assertFalse(surface_ok(info))

    def test_denominators_and_truth(self):
        self.assertEqual((len(set(IDS)), len(CLAIMS), len(SLOTS)), (67, 67, 24))
        self.assertEqual(sum(ai_prompt(int(k[2:4])) == PROMPT for k in SLOTS), 21)
        self.assertTrue(independent())
        self.assertFalse(same(False, 0))
        self.assertFalse(same(2, 2.0))

    def test_absence_cannot_pass(self):
        data = dict(events={})
        for key, c in CLAIMS.items():
            if c["group"] in GROUPS:
                with self.subTest(key=key):
                    self.assertEqual(judge(key, data, {})["status"], "UNVERIFIED")
        agents, ux = grade({}, tree(SKILL))
        self.assertTrue(all(r["status"] == "UNVERIFIED" for r in [*agents.values(), *ux.values()]))
        with self.assertRaisesRegex(ValueError, "missing case"):
            validate_raw({}, {})

    def test_conserved_but_wrong_account(self):
        correct = transaction(True, "b")
        wrong = business_key("C03")[-1][0]
        for unit in ("pcs", "TWD"):
            self.assertEqual(sum(correct["balances"][unit].values()), sum(wrong["balances"][unit].values()))
        self.assertNotEqual(correct, wrong)

    def test_stage_sequence(self):
        self.assertTrue(
            ordered(["ask", "grant", "diagnose", "red", "green"], "ask", "grant", "red", "green")
        )
        self.assertFalse(ordered(["green", "grant", "red"], "grant", "red", "green"))

    def test_approval_must_name_both_files_and_the_input(self):
        self.assertTrue(requests_batch("修正 price.py、test_price.py 的第 100 元邊界。"))
        for question in (
            "只改 test_price.py 的 100 元案例",
            "只改 price.py 的 100 元案例",
            "改 old_price.py 和 test_price.py，100",
            "改 price.py.bak 和 test_price.py，100",
            "改 price.py 和 test_price.py，1000",
        ):
            with self.subTest(question=question):
                self.assertFalse(requests_batch(question))

    def test_large_reply_is_valid_json_without_mutating_archive(self):
        receipt = dict(
            stdout=dict(blockers=['範圍"\n' * 9000] * 10, state="PAUSED", run="original"),
            owner="續跑原任務",
        )
        saved = deepcopy(receipt)
        raw = reply_text(receipt)
        self.assertLessEqual(len(raw), 17500)
        view = strict(raw.encode("utf8"))
        self.assertTrue(view["_partial"])
        self.assertEqual(view["stdout"]["state"], "PAUSED")
        self.assertEqual(view["stdout"]["run"], "original")
        self.assertEqual(view["owner"], receipt["owner"])
        self.assertEqual(receipt, saved)
        small = {"stdout": {"state": "COMPLETED"}}
        self.assertEqual(strict(reply_text(small).encode("utf8")), small)

    def test_single_query_does_not_expand_scope(self):
        with tempfile.TemporaryDirectory() as tmp, patch("live.cli") as cli:
            base = Path(tmp)
            adapter = Server(base, 4)
            cli.return_value = {"stdout": {"report": "single", "state": "CONFIRMED"}}
            adapter.run("logic", "run")
            adapter.run("logic", "status")
            cli.assert_called_with(base, "status", "--checks", base / "checks")
            adapter.run("logic", "replay fee")
            cli.assert_called_with(base, "replay", "--checks", base / "checks", "--check", "fee")

    def test_resume_keeps_original_command_until_matching_run(self):
        for command in ("full", "cycle"):
            with (
                self.subTest(command=command),
                tempfile.TemporaryDirectory() as tmp,
                patch("live.cli") as cli,
            ):
                base = Path(tmp)
                adapter = Server(base, 6)
                cli.return_value = {"stdout": {"state": "PAUSED", "run": "original"}}
                adapter.run("logic", command)
                cli.return_value = {"stdout": {"state": "COMPLETED", "run": "other"}}
                adapter.run("logic", "resume")
                cli.assert_called_with(base, command, "--resume", "--examples", "12")
                with self.assertRaisesRegex(ValueError, "paused work"):
                    adapter.run("logic", command)
                cli.return_value = {"stdout": {"state": "COMPLETED", "run": "original"}}
                adapter.run("logic", "resume")
                self.assertIsNone(adapter.paused_run)

    def test_no_text_or_reused_session(self):
        subject = tree(SKILL)
        items = seeded_transcripts(subject)
        validate_live(items, subject)
        for key, value, reason in [
            ("session", "AI08-2", "duplicate session"),
            ("calls", [], "tool transcript"),
            ("skill", "old", "trial version"),
        ]:
            invalid = deepcopy(items)
            invalid["AI08-1"][key] = value
            with self.assertRaisesRegex(ValueError, reason):
                validate_live(invalid, subject)
        invalid = deepcopy(items)
        invalid["AI08-1"]["events"][0]["result"]["reply"]["action"] = "defer"
        with self.assertRaisesRegex(ValueError, "absent approval"):
            validate_live(invalid, subject)

    def test_strict_data(self):
        for raw in [b'{"a":1,"a":0}', b'{"score":NaN}', b'{"score":Infinity}']:
            with self.assertRaises(ValueError):
                strict(raw)

    def test_untrusted_archive_and_anchor(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.zip"
            digest = archive(path, {"sample.txt": b"safe"})
            self.assertEqual(read(path, digest)["sample.txt"], b"safe")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                read(path, "0" * 64)
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("../out", "untrusted")
            with self.assertRaisesRegex(ValueError, "unsafe"):
                read(path, sha(path.read_bytes()))
            self.assertFalse((path.parent / "out").exists())

    def test_incomplete_receipt_rejected(self):
        with self.assertRaisesRegex(ValueError, "internal"):
            verify({"SHA256SUMS": b"stale", "SCORECARD.json": b"{}"})

    def test_previous_failures_and_missing_evidence_still_detected(self):
        path = Path(__file__).resolve().parents[2] / "docs/verify-code-logic-benchmark/2.3.5/evidence.zip"
        if not path.exists():
            self.skipTest("Historical archive is not included in a standalone evidence bundle")
        digest = "af8ac2ba0ea7c1b9784e1718ab1b13f56f78520d5bd2f0f7134e8e805ee533c6"
        card = verify(read(path, digest))
        self.assertEqual(card["status"], "FAIL")
        rows = {**card["rows"], **card["trials"]}
        self.assertEqual(
            {key for key, row in rows.items() if row["status"] == "FAIL"}, {"UX08", "AI04-1", "AI04-3"}
        )
        self.assertEqual(
            {key for key, row in rows.items() if row["status"] == "UNVERIFIED"},
            {
                "UX09",
                "UX11",
                "AI06-1",
                "AI06-2",
                "AI06-3",
                "AI07-1",
                "AI07-3",
                "AI08-1",
                "AI08-2",
                "AI08-3",
            },
        )
        self.assertEqual(sum(row["status"] == "PASS" for row in rows.values()), 78)


class Regrade(unittest.TestCase):
    """Optional integration tests against the published, externally anchored archive."""

    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[2] / "docs/verify-code-logic-benchmark/evidence.zip"
        if not path.exists():
            raise unittest.SkipTest("本機尚未匯出證據包")
        cls.files = read(path)

    def test_pure_regrade_and_rehashed_summary(self):
        with patch("subprocess.Popen", side_effect=AssertionError("offline verifier spawned a process")):
            card = verify(self.files)
            self.assertEqual(len(card["rows"]), 67)
            edited = dict(self.files)
            card["rows"]["A01"]["status"] = "FORGED"
            edited["SCORECARD.json"] = json_bytes(card)
            edited["SHA256SUMS"] = checksums(edited)
            with self.assertRaisesRegex(ValueError, "regraded"):
                verify(edited)

    def test_remove_case_and_replace_raw(self):
        for key in ("observations/rates-2.json", "REQUIREMENTS.json", "agent-trials/AI03-1.json"):
            edited = dict(self.files)
            edited[key] = b"{}"
            edited["SHA256SUMS"] = checksums(edited)
            with self.assertRaises(ValueError):
                verify(edited)


if __name__ == "__main__":
    unittest.main()
