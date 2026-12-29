"""Offline tests for the published 8.0.1 / 2.3.10 experiment. No product runs, credentials or agents."""

import copy
import csv
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks/dual_verification"))
import bench
from assess import score
from challenge import controls
from oracle import SPEC, expected, tag, wire


class Protocol(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = bench.DISTRIBUTION
        cls.data = bench.reconcile(cls.report)
        cls.checks, cls.cross, cls.release = score(cls.data)

    def csv(self, name):
        return list(csv.DictReader(io.StringIO((self.report / name).read_text("utf-8-sig"))))

    def test_lock_and_zip_contents(self):
        self.assertEqual(bench.validate(), bench.PIN)
        self.assertEqual(bench.load(self.report / "manifest.json")["baseline"], bench.PIN)
        self.assertEqual(tag(expected()), self.data["baseline"]["truth"])
        self.assertEqual(len(bench.manifest(self.report)), 64)

    def test_domain_and_minimal_capacity(self):
        sets = expected()
        self.assertEqual(
            {k: len(v) for k, v in sets.items()}, {"crate": 128, "receive": 192, "move": 72, "decision": 36}
        )
        for row in sets["crate"]:
            (n,) = row["args"]
            self.assertTrue(7 * (row["expect"] - 1) < n <= 7 * row["expect"])
        self.assertEqual(sum(r["reserved"] for r in sets["crate"]), 92)
        self.assertNotEqual(wire(True), wire(1))

    def test_receipt_identity(self):
        for row in expected()["receive"]:
            base, qty, x, y = row["args"]
            total, writes = row["expect"]
            self.assertEqual([total, writes], [base + qty, 1] if x == y else [base + 2 * qty, 2])
        for args, outcome in (([5, 3, 1, 1], [8, 1]), ([5, 3, 1, 2], [11, 2])):
            matches = [r for r in self.cross["cases"] if r["variant"] == "receive" and r["args"] == args]
            self.assertEqual([(r["direct"], r["vcl"]) for r in matches], [(outcome, outcome)] * 2)

    def test_approval_and_conflict_controls(self):
        for record in self.data["observations"]:
            self.assertIn("QUESTION", record["results"]["no_rule"]["states"])
            self.assertIn("UNVERIFIED", record["results"]["no_product"]["states"])
            self.assertEqual(set(record["technical"]["approved"].values()), {"technical"})
        for row in self.data["names"]:
            self.assertEqual(row["rows"][50:52], [[200, 1], [409, 0]])
            self.assertEqual(row["rows"][51:101], [[409, 0]] * 50)
            self.assertEqual(row["rows"][101], [422, 0])

    def test_transfer_and_missing_evidence(self):
        for row in expected()["move"]:
            left, right, q = row["args"]
            self.assertEqual(sum(row["expect"]), left + right)
            self.assertEqual(row["expect"] == [left, right], left < q)
        for run, supplement in zip(self.data["observations"], self.data["transfers"], strict=True):
            self.assertEqual(run["results"]["move"]["states"], ["GAP"])
            self.assertEqual(supplement["run"], {"exit": 0, "state": "MATCH"})
            self.assertEqual(len(supplement["samples"]), 72)
        for row in expected()["decision"]:
            a, b, x, y = row["args"]
            if a == b == "Passed" and {x, y} <= {"PASS", "UNVERIFIED"} and "UNVERIFIED" in (x, y):
                self.assertEqual(row["expect"], "UNVERIFIED")

    def test_exact_mutations_and_repetition(self):
        matrix = self.cross["matrix"]
        self.assertEqual(matrix, {"TP": 360, "TN": 1016})
        self.assertTrue(self.cross["stable"])
        self.assertEqual(sum(SPEC["expected_faults"].values()), 360)
        for name, need in SPEC["expected_faults"].items():
            records = [r for r in self.cross["cases"] if r["variant"] == name and r["fault"]]
            self.assertEqual(len(records), 2 * need)
            for row in records:
                self.assertTrue(row["model_ok"] and row["detected"])
                self.assertEqual(row["repeated"], row["direct"])
        spikes = [r for r in self.cross["cases"] if r["variant"] == "spike_box" and r["detected"]]
        self.assertEqual([(r["args"], r["expected"], r["vcl"]) for r in spikes], [([97], 14, 13)] * 2)

    def test_negative_controls_are_specific_and_side_effect_free(self):
        original = tag(self.data)
        results = controls(self.data, self.checks)
        self.assertEqual(results, bench.load(self.report / "controls.json"))
        self.assertEqual(len({r["change"] for r in results}), 20)
        self.assertTrue(all(r["rejected"] for r in results))
        self.assertEqual(original, tag(self.data))

    def test_omitting_empty_and_duplicate_records(self):
        for name in ("no_product", "decision", "floor_box"):
            with self.subTest(name=name):
                d = copy.deepcopy(self.data)
                d["observations"][1]["results"][name]["samples"].clear()
                with self.assertRaisesRegex(ValueError, "input coverage"):
                    score(d)
        d = copy.deepcopy(self.data)
        rows = d["observations"][0]["results"]["crate"]["samples"]
        rows[-1] = rows[0]
        with self.assertRaisesRegex(ValueError, "duplicate input"):
            score(d)

    def test_no_unevidenced_claims(self):
        self.assertEqual([k for k, r in self.checks.items() if r[2] != "PASS"], ["H09"])
        self.assertEqual(len(self.release), 91)
        self.assertEqual(sum(r[2] == "UNVERIFIED" for r in self.release), 35)
        self.assertEqual(sum(r[0].startswith("AI") and r[2] == "UNVERIFIED" for r in self.release), 24)
        self.assertEqual(
            [r["編號"] for r in self.csv("harness.csv") if r["判定"] == "UNVERIFIED"],
            ["R02", "R03", "R05", "R07", "R10"],
        )
        self.assertEqual(bench.load(self.report / "metrics.json")["integrated"], "UNVERIFIED")
        self.assertEqual([r["門檻"] for r in self.csv("thresholds.csv") if r["判定"] != "PASS"], ["G09"])

    def test_output_population(self):
        for name, n in [
            ("stages", 25),
            ("harness", 12),
            ("verifier", 91),
            ("thresholds", 9),
            ("pairs", 1376),
            ("native", 371),
            ("ux", 12),
            ("diagnostics", 28),
        ]:
            self.assertEqual(len(self.csv(name + ".csv")), n, name)
        self.assertEqual({r["編號"] for r in self.csv("stages.csv")}, set(SPEC["stages"]))
        self.assertEqual(
            {r["test"] for r in self.csv("native.csv") if r["host"] == "skipped"}, set(self.data["linux"])
        )
        self.assertEqual({r["真人"] for r in self.csv("ux.csv")}, {"UNVERIFIED"})

    def test_missing_extra_or_changed_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "receipts"
            shutil.copytree(self.report, p)
            marker = p / "extra"
            marker.write_bytes(b"new")
            with self.assertRaisesRegex(ValueError, "added"):
                bench.verify(p)
            marker.unlink()
            body = (p / "pairs.csv").read_bytes()
            (p / "pairs.csv").unlink()
            with self.assertRaisesRegex(ValueError, "missing"):
                bench.verify(p)
            (p / "pairs.csv").write_bytes(body + b" ")
            with self.assertRaisesRegex(ValueError, "modified"):
                bench.verify(p)

    def test_rewritten_checksum_cannot_grant_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "receipts"
            shutil.copytree(self.report, p)
            anchor = bench.sha(p / "manifest.json")
            metrics = bench.load(p / "metrics.json")
            metrics["integrated"] = "PASS"
            (p / "metrics.json").write_bytes(bench.pretty(metrics))
            doc = bench.load(p / "manifest.json")
            doc["files"] = bench.files(p)
            (p / "manifest.json").write_bytes(bench.pretty(doc))
            with self.assertRaisesRegex(ValueError, "manifest hash mismatch"):
                bench.verify(p, anchor)
            with self.assertRaisesRegex(ValueError, "cannot reproduce metrics"):
                bench.verify(p)

    def test_stale_output_is_not_overwritten(self):
        with self.assertRaisesRegex(ValueError, "new output"):
            bench.assemble(self.report, self.report)


if __name__ == "__main__":
    unittest.main(verbosity=2)
