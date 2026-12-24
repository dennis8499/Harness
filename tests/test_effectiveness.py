"""Scoring is independent of the observed win/loss direction."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import effectiveness as bench
from seeded_tasks import make_trials


class Paired(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trials = make_trials()

    def setUp(self):
        self.records = [dict(key=k, fixture=t["fixture"], arm=arm, model="A", repeat=1,
                             verdict="finding" if arm == "on" and t["bad"] else "clear",
                             evidence="checked", cost=0.5, seconds=3, tests=2)
                        for k, t in self.trials.items() for arm in bench.ARMS]

    def scores(self):
        return bench.compare(self.trials, self.records)["A"]["all"]

    def row(self, key, arm="on"):
        return next(r for r in self.records if r["key"] == key and r["arm"] == arm)

    def test_expected_counts_and_costs_include_clean_controls_and_misses(self):
        scores = self.scores()
        off, on = scores["off"], scores["on"]
        self.assertEqual((off["valid"], on["valid"]), (9, 30))
        for metric, n, d in (("omission", 6, 6), ("assumption", 0, 4), ("interception", 0, 6),
                             ("false_positive", 0, 6), ("recurrence", 3, 6), ("reintroduced", 3, 6)):
            self.assertEqual(off["rates"][metric], dict(numerator=n, denominator=d, value=n/d))
        self.assertEqual(on["rates"]["recurrence"]["value"], 0)
        self.assertEqual(scores["delta"]["omission"], -1)
        self.assertEqual(scores["delta"]["interception"], 1)
        self.assertEqual(on["per_valid"], dict(seconds=4, tests=80/30, cost=20/30))
        self.assertEqual(off["per_valid"]["cost"], 20/9)

    def test_confusion_matrix_and_corrected_identity(self):
        self.row("member/static/comment")["verdict"] = "finding"
        self.row("member/static/forbidden")["verdict"] = "clear"
        self.row("member/followup/FAULT-4")["verdict"] = "clear"
        scores = self.scores()
        self.assertEqual(scores["on"]["rates"]["false_positive"]["value"], 1/6)
        self.assertEqual(scores["on"]["rates"]["static_detection"]["value"], 1/2)
        self.assertEqual(scores["on"]["rates"]["recurrence"]["value"], 1/6)
        self.assertGreater(scores["delta"]["false_positive"], 0)
        self.assertIn("1/member/followup/FAULT-4", scores["on"]["errors"])

    def test_bad_controls_and_crashes_cannot_earn_credit(self):
        self.row("retry/control/product")["verdict"] = "finding"
        self.row("member/fixed/FAULT-2")["verdict"] = "invalid"
        self.row("member/defect/FAULT-7")["verdict"] = "invalid"
        scores = self.scores()
        self.assertEqual(scores["on"]["rates"]["interception"]["denominator"], 3)
        self.assertEqual(scores["on"]["rates"]["recurrence"]["denominator"], 3)
        self.assertTrue(scores["on"]["missing"])
        self.assertIsNone(scores["delta"]["interception"])

    def test_reject_unpaired_or_malformed_submissions(self):
        for change in (dict(fixture="old"), dict(arm="unknown"), dict(model="B"), dict(repeat=2),
                       dict(verdict="ok"), dict(cost=-1), dict(seconds=float("nan")),
                       dict(seconds=True), dict(evidence=" "), dict(tests=-1)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                bench.compare(self.trials, [dict(self.records[0], **change), *self.records[1:]])
        for rows in ([], self.records[:-1], self.records + self.records[:1], self.records[::2]):
            with self.assertRaises(ValueError):
                bench.compare(self.trials, rows)

    def test_unknown_cost_and_empty_denominator_are_not_zero(self):
        self.row("member/control/product")["cost"] = None
        for r in self.records:
            if r["arm"] == "off":
                r["verdict"] = "invalid"
        scores = self.scores()
        self.assertIsNone(scores["off"]["rates"]["omission"]["value"])
        self.assertIsNone(scores["off"]["per_valid"]["seconds"])
        self.assertIsNone(scores["on"]["per_valid"]["cost"])

    def test_repeats_and_models_are_separate(self):
        second = [dict(r, repeat=2) for r in self.records]
        other = [dict(r, model="B", arm="off" if r["arm"] == "on" else "on") for r in self.records]
        scores = bench.compare(self.trials, [*self.records, *second, *other])
        self.assertEqual(scores["A"]["all"]["on"]["valid"], 60)
        self.assertEqual(scores["B"]["all"]["delta"]["interception"], -1)
        self.assertEqual(scores["A"]["retry"]["on"]["rates"]["recurrence"]["denominator"], 4)
        self.assertEqual(scores["B"]["member"]["on"]["rates"]["recurrence"]["denominator"], 4)

    def test_blind_packets_hide_answers_and_allow_fixture_only_scoring(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "round"
            bench.export_tasks(self.trials, root)
            self.assertTrue((root / "on/.agents/skills/harness/SKILL.md").is_file())
            self.assertFalse((root / "off/.agents").exists())
            self.assertFalse((root / "on/.agents/skills/harness/assets").exists())
            for t in self.trials.values():
                name = t["fixture"] + ".json"
                off, on = [root / arm / "tasks" / name for arm in bench.ARMS]
                self.assertEqual(off.read_bytes(), on.read_bytes())
                packet = bench.read_json(on)
                self.assertEqual(set(packet), {"fixture", "task", "inputs"})
                self.assertEqual(packet["fixture"], t["fixture"])
                self.assertNotIn("faults", packet["inputs"])
        expected = self.scores()
        for record in self.records:
            del record["key"]
        self.assertEqual(expected, self.scores())


if __name__ == "__main__":
    unittest.main()
