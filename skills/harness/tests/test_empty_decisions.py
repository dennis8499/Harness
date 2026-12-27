"""A test-protection review may offer a replacement test without a removal decision."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from delivery import archive
from report import encode
import test_protection
from workspace import hash_object, rows


class EmptyDecisions(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name).resolve()
        self.losses = {"LOSS-A": {"kind": "unparsed"}}
        self.test = "test_prices.Calculation.test_total"
        assertion = dict(tests=[self.test], quote="self.assertEqual(total(2), 5)")
        self.plan = dict(checks=[dict(id="TEST-A", kind="auto", assertions=[assertion])])
        self.note = dict(judgment="The named test checks the same total.", check="TEST-A",
                         test=self.test, quote=assertion["quote"])
        self.removal = dict(judgment="Verify the approved retirement.", decision="DEC-A", basis="legacy total")
        self.decision = dict(id="DEC-A", kind="scope", question="Q-A",
                             source="Retire the legacy total", text="Retire the legacy total")
        self.proofs = self.receipt()

    def receipt(self, result="PASS", outcome="Passed"):
        data = dict(result=result, case_results={"CASE-A": {self.test: outcome}})
        return {"TEST-A": archive(self.work, "evidence", data)}

    def validate(self, ledger, note, proofs=None):
        review = dict(test_protection={"LOSS-A": note} if note else {})
        test_protection.validate(self.work, self.plan, ledger, self.losses, review,
                                 self.proofs if proofs is None else proofs)

    def test_replacement(self):
        error = None
        try:
            self.validate({"decisions": []}, self.note)
        except ValueError as exc:
            error = str(exc)
        self.assertIsNone(error, "valid replacement rejected")

    def test_evidence_required(self):
        invalid = [
            (None, self.proofs),
            (self.note, {}),
            (dict(self.note, check="TEST-B"), self.proofs),
            (dict(self.note, test="test_other"), self.proofs),
            (dict(self.note, quote="self.assertTrue(True)"), self.proofs),
            (self.note, self.receipt(outcome="Failed")),
            (self.note, self.receipt(result="FAILED")),
        ]
        for note, proofs in invalid:
            rejected = False
            try:
                self.validate({"decisions": []}, note, proofs)
            except ValueError:
                rejected = True
            self.assertTrue(rejected, "invalid evidence accepted")

    def test_removal(self):
        with self.assertRaises(ValueError):
            self.validate({"decisions": []}, self.removal)
        ledger = {"decisions": [self.decision]}
        with self.assertRaises(ValueError):
            self.validate(ledger, self.removal)
        entry = dict(work=self.work.name, previous=None, answers=[dict(id="Q-A", quote=self.decision["source"])])
        entry["digest"] = hash_object(entry)
        folder = self.work / "verification"
        folder.mkdir()
        (folder / "answers.json").write_bytes(encode([entry]))
        self.validate(ledger, self.removal, {})
        with self.assertRaises(ValueError):
            self.validate(ledger, dict(self.removal, basis="unrelated"), {})
        rejected = False
        try:
            self.validate({"decisions": [dict(self.decision, source="Changed")]}, self.removal, {})
        except ValueError:
            rejected = True
        self.assertTrue(rejected, "unapproved removal accepted")

    def test_invalid_decisions(self):
        invalid = [{}, *({"decisions": value} for value in
                         (None, {}, "", False, [None], [{}], [self.decision, self.decision]))]
        for ledger in invalid:
            with self.assertRaises(ValueError, msg="malformed decisions accepted"):
                self.validate(ledger, self.note)
        with self.assertRaises(ValueError):
            rows({"checks": []}, "checks")
        self.validate({"decisions": [self.decision]}, self.note)
