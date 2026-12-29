"""Negative controls on in-memory copies. No model, editor or host is started."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_ai as ai
from ai_harness import codex, editor, reviews
from experiment import load, sha
from oracle import tag


class Interfaces(unittest.TestCase):
    def setUp(self):
        self.vs = load(ai.OUT / "vscode.json")
        self.audit = editor(self.vs)
        self.status = load(ai.OUT / "status.json")
        self.assertEqual(codex(self.status, "status", self.audit), "PASS")

    def test_wrong_release(self):
        self.vs["result"]["vsix_sha256"] = self.status["skill_sha256"]
        with self.assertRaisesRegex(ValueError, "candidate"):
            editor(self.vs)

    def test_other_job(self):
        self.vs["result"]["cliAudit"]["result"]["work"] = "another"
        with self.assertRaisesRegex(ValueError, "diverged"):
            editor(self.vs)

    def test_report(self):
        for text in ("source_map 不可空白", "09 實作審查", "--phase 06", "未建立", "待驗證"):
            vs = deepcopy(self.vs)
            vs["result"]["acceptance"] = vs["result"]["acceptance"].replace(text, "PASS")
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "report"):
                editor(vs)

    def test_text_only(self):
        self.status["observations"] = []
        with self.assertRaisesRegex(ValueError, "execution"):
            codex(self.status, "status", self.audit)

    def test_wrong_result(self):
        self.status["observations"][1]["result"]["phases"][-1]["state"] = "PASS"
        with self.assertRaisesRegex(ValueError, "results differ"):
            codex(self.status, "status", self.audit)

    def test_final_gate_does_not_erase_early_errors(self):
        for name in ("transfer.json", "transfer-repeat.json"):
            r = load(ai.OUT / name)
            self.assertEqual(r["observations"][-1]["independent_reader"]["verdict"], "PASS")
            self.assertEqual(codex(r, "transfer"), "UNVERIFIED")
            r["verdict"] = "PASS"
            with self.assertRaisesRegex(ValueError, "transfer verdict"):
                codex(r, "transfer")


class Cohort(unittest.TestCase):
    def test_offline_cannot_replace_live(self):
        old = ai.OFFLINE / "verifier.zip"
        with self.assertRaisesRegex(ValueError, "different frozen"):
            ai.live(old, sha(old))

    def test_rehashed_duplicate_session(self):
        def digest(raw):
            return hashlib.sha256(raw).hexdigest()

        with zipfile.ZipFile(ai.OUT / "verifier.zip") as archive:
            files = {name: archive.read(name) for name in archive.namelist()}
        name = "agent-trials/AI01-2.json"
        trial = json.loads(files[name])
        trial["session"] = json.loads(files["agent-trials/AI01-1.json"])["session"]
        files[name] = ai.pretty(trial)
        meta = json.loads(files["MANIFEST.json"])
        meta["raw"][name] = digest(files[name])
        files["MANIFEST.json"] = ai.pretty(meta)
        files["SHA256SUMS"] = "".join(
            f"{digest(files[k])}  {k}\n" for k in sorted(files) if k != "SHA256SUMS"
        ).encode()
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "modified.zip"
            with zipfile.ZipFile(copy, "x", compression=zipfile.ZIP_DEFLATED) as z:
                for name, raw in files.items():
                    z.writestr(name, raw)
            with self.assertRaisesRegex(ValueError, "duplicate session"):
                ai.live(copy, sha(copy))

    def test_regression_and_missing_are_distinct(self):
        data, checks, cross, original, rows = ai.baseline()
        card = deepcopy(data["verifier"]["card"])
        card["rows"]["P07"]["status"] = "UNVERIFIED"
        card["trials"]["AI01-1"]["status"] = "FAIL"
        verifier, requirements = ai.classify(original, rows, card, "UNVERIFIED")
        gates = ai.thresholds(checks, cross, verifier, requirements, data)
        self.assertEqual([r[2] for r in gates[-2:]], ["FAIL", "UNVERIFIED"])
        self.assertEqual(ai.summary(verifier), dict(PASS=55, FAIL=1, UNVERIFIED=35))
        rows[2][2] = "FAIL"
        with self.assertRaisesRegex(ValueError, "prerequisites"):
            ai.classify(original, rows, card, "PASS")


class Host(unittest.TestCase):
    def setUp(self):
        self.record = load(ai.OUT / "host-reviews.json")
        self.subject = tag(ai.inputs(ai.OUT))
        self.assertTrue(reviews(self.record, self.subject, 0))

    def test_self_review(self):
        self.record["thread_sha256"] = self.record["events"][0]["agent_thread_sha256"]
        with self.assertRaisesRegex(ValueError, "identity"):
            reviews(self.record, self.subject, 0)

    def test_reused_dispatch(self):
        events = self.record["events"]
        events[-1]["dispatch"] = events[0]["dispatch"]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            reviews(self.record, self.subject, 0)

    def test_stale_subject(self):
        with self.assertRaisesRegex(ValueError, "stale"):
            reviews(self.record, "0" * 64, 0)
        with self.assertRaisesRegex(ValueError, "stale"):
            reviews(self.record, self.subject, self.record["events"][-1]["completed_ms"])

    def test_changed_reply(self):
        self.record["events"][-1]["answer"] += "!"
        with self.assertRaisesRegex(ValueError, "answer"):
            reviews(self.record, self.subject, 0)

    def test_missing_review(self):
        self.record["events"] = self.record["events"][:1]
        with self.assertRaisesRegex(ValueError, "pair"):
            reviews(self.record, self.subject, 0)


if __name__ == "__main__":
    unittest.main()
