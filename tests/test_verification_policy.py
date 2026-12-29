"""Executable examples for the internal verification pilot."""
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _verification_policy as policy
import pilot_verification as pilot


def scan(*, broken=False):
    # Feed known nodes to the comparison independently of the P2 parser.
    def nodes(code):
        for line, text in enumerate(code.splitlines(), 1):
            if text == "import smtplib" and not broken:
                yield "import", "smtplib", line, 1
            if text == "import_module(x)":
                yield "dynamic", "x", line, 1
    return Mock(python_nodes=nodes, forbidden=lambda name, rule: name == rule["forbid"])


def evidence(work):
    check = dict(case_tests={"CASE-01": ["test"]}, runtime=[])
    rows, raw = [], []
    for i in range(8):
        key = f"{work}-{i}"
        check["runtime"].append(dict(test="test", channel=key, expected=i))
        raw.append(dict(test="test", channel=key, observed=i))
        rows.append(dict(channel=key, expected=i, observed=i, result="PASS"))
    features = {"CASE-01": dict(evidence=[dict(test="test", observations=rows)])}
    return check, features, dict(runtime=raw)


def paired():
    keys = ["member/control/plan", "retry/control/product", *range(2, 40)]
    trials = {key: dict(fixture=str(key), kind="control" if i < 10 else "static", bad=i % 2 == 1)
              for i, key in enumerate(keys)}
    rows = [dict(key=key, fixture=str(key), model="offline-python", repeat=r, arm=arm,
                 verdict="finding" if t["kind"] == "static" and t["bad"] else "clear")
            for r in (1, 2) for arm in ("on", "off") for key, t in trials.items()]
    return trials, rows


class Pilot(unittest.TestCase):
    def raw_count_reason(self, total):
        # Deliberately omit the keys in each reading. Only the count may be examined.
        versions, maps, receipts = {}, {}, {}
        for name, count in (("member", total - 8), ("retry", 8)):
            work = name + "-demo"
            path = "evidence/" + name + ".json"
            tests, faults = pilot.SIZES[name]
            versions[name] = dict(revision="v2", subject=work, tests=tests)
            row = dict(revision="v2", subject=work, work=work)
            maps[name] = dict(row, state="COMPLETE", feature_map={"CASE-01": {
                "evidence": [dict(receipt=path)]}})
            receipts[path] = dict(subject=work, lint=dict(row, state="PASS"), stage="final",
                                  passed=tests, fault_results=[{}] * faults, runtime=[{}] * count)
        delivery = Mock(archived=lambda folder, path: receipts[path])
        modules = dict(delivery=delivery, challenges=Mock(), product_results=Mock())
        with patch.dict(sys.modules, modules), patch.object(pilot, "_read", return_value=maps):
            with self.assertRaises(ValueError) as caught:
                pilot._verify_maps(HERE, versions, {})
        return str(caught.exception)

    @classmethod
    def setUpClass(cls):
        path = HERE.parent / ".harness/specs/harness-seven-layers/scenarios.json"
        # A clean checkout carries only the pilot's inputs. Runtime receipts
        # must still use the actual work's scenarios, never the test fixture.
        if not path.exists() and "HARNESS_RUNTIME" not in os.environ:
            path = HERE / "fixtures/verification-policy.json"
        cls.cases = {row["id"]: row for row in json.loads(path.read_bytes())["scenarios"]}
        cls.readings = []

    @classmethod
    def tearDownClass(cls):
        if path := os.environ.get("HARNESS_RUNTIME"):
            Path(path).write_text(json.dumps(cls.readings, ensure_ascii=False), encoding="utf8")

    def decision(self, number):
        fn, channel = {
            "AC-1": (policy._screen, "可繼續深度驗證"),
            "AC-2": (policy._proof, "本輪證據可採信"),
            "AC-3": (policy._recommend, "自動化驗證通過"),
        }[self.cases[f"CASE-{number:02}"]["ac"]]
        actual = fn(*self.cases[f"CASE-{number:02}"]["args"])
        self.readings.append(dict(test=self.id(), channel=channel, observed=actual))
        return actual

    def test_case_01(self):
        actual = self.decision(1)
        self.assertIs(actual, True, "pilot decision 01 mismatch")
        code = "import smtplib\n" * 2
        result = pilot._static({"a": code}, {"a": "\n" + code}, scan())
        self.assertTrue(result["passed"])
        self.assertEqual([2, 3], [row["line"] for row in result["retained"]])
        self.assertEqual(1, len(pilot._compare_sources({"a": code}, {"a": code + "import smtplib"},
                                                       scan())["added"]))

    def test_case_02(self):
        actual = self.decision(2)
        self.assertIs(actual, False, "pilot decision 02 mismatch")
        code = "import smtplib"
        result = pilot._static({"a": code, "b": code}, {"b": code, "c": code}, scan())
        self.assertFalse(result["passed"])
        new, = result["added"]
        self.assertEqual(("c", 1, "NO-MAIL"), (new["path"], new["line"], new["rule"]))
        self.assertTrue(new["fix"])

    def test_case_03(self):
        actual = self.decision(3)
        self.assertIs(actual, False, "pilot decision 03 mismatch")
        result = pilot._static({}, {"a": "import_module(x)"}, scan())
        self.assertFalse(result["passed"])
        self.assertEqual("dynamic", result["unresolved"][0]["kind"])

    def test_case_04(self):
        actual = self.decision(4)
        self.assertIs(actual, False, "pilot decision 04 mismatch")
        result = pilot._static({}, {}, scan(broken=True))
        self.assertFalse(result["controls"]["forbidden"])
        self.assertFalse(result["passed"])

    def test_case_05(self):
        actual = self.decision(5)
        self.assertIs(actual, True, "pilot decision 05 mismatch")
        for work in ("member", "retry"):
            self.assertEqual([], pilot._readings(work, *evidence(work)))

    def test_case_06(self):
        actual = self.decision(6)
        self.assertIs(actual, False, "pilot decision 06 mismatch")
        version = dict(revision="v2", subject="new")
        row = dict(version, work="member", state="COMPLETE")
        receipt = dict(subject="new", lint=dict(row, state="PASS"), stage="final")
        self.assertTrue(pilot._match_work("member", row, version, receipt))
        self.assertFalse(pilot._match_work("retry", row, version, receipt))
        receipt["lint"]["revision"] = "v1"
        self.assertFalse(pilot._match_work("member", row, version, receipt))

    def test_case_07(self):
        actual = self.decision(7)
        self.assertIs(actual, False, "pilot decision 07 mismatch")
        reason = self.raw_count_reason(15)
        self.readings.append(dict(test=self.id(), channel="15 筆優先回報原始總數",
                                  observed=reason == "原始讀值須為 16 筆，實際 15 筆"))
        self.assertEqual(reason, "原始讀值須為 16 筆，實際 15 筆", "raw count priority")
        check, features, raw = evidence("member")
        raw["runtime"].pop()
        self.assertIn("缺少", pilot._readings("member", check, features, raw)[0])

    def test_case_08(self):
        actual = self.decision(8)
        self.assertIs(actual, False, "pilot decision 08 mismatch")
        check, features, raw = evidence("member")
        rows = features["CASE-01"]["evidence"][0]["observations"]
        rows[0].update(expected=1, observed=1)
        self.assertEqual(2, len(pilot._readings("member", check, features, raw)))
        rows[0].update(expected=0, observed=False)
        self.assertIn("實際 False", pilot._readings("member", check, features, raw)[0])
        rows[0] = rows[1].copy()
        errors = pilot._readings("member", check, features, raw)
        self.assertIn("重複", errors[0])
        self.assertIn("缺少", errors[1])

    def test_case_09(self):
        actual = self.decision(9)
        self.assertIs(actual, False, "pilot decision 09 mismatch")
        faults = [dict(id="FAULT-1", test="test_reject")]
        good = dict(result="PASS", test="test_reject", exit=1)
        pilot._check_faults("member", faults, {"FAULT-1": good})
        for patch in (dict(result="FAILED"), dict(test="unrelated"), dict(exit=2)):
            with self.assertRaisesRegex(ValueError, "member FAULT-1"):
                pilot._check_faults("member", faults, {"FAULT-1": dict(good, **patch)})

    def test_case_10(self):
        actual = self.decision(10)
        self.assertIs(actual, False, "pilot decision 10 mismatch")
        reason = self.raw_count_reason(17)
        self.readings.append(dict(test=self.id(), channel="17 筆優先回報原始總數",
                                  observed=reason == "原始讀值須為 16 筆，實際 17 筆"))
        self.assertEqual(reason, "原始讀值須為 16 筆，實際 17 筆", "extra count priority")
        check, features, raw = evidence("retry")
        raw["runtime"].append(raw["runtime"][0])
        self.assertIn("重複", pilot._readings("retry", check, features, raw)[0])

    def test_case_11(self):
        actual = self.decision(11)
        self.assertIs(actual, True, "pilot decision 11 mismatch")
        self.assertEqual([], pilot._paired_errors(*paired()))

    def test_case_12(self):
        actual = self.decision(12)
        self.assertIs(actual, False, "pilot decision 12 mismatch")
        stages = {}
        stop = pilot._sequence([("static", lambda: dict(passed=False)), ("proof", self.fail)], stages)
        self.assertEqual("static", stop)
        self.assertNotIn("proof", stages)

    def test_case_13(self):
        actual = self.decision(13)
        self.assertIs(actual, False, "pilot decision 13 mismatch")
        def missing():
            raise ValueError("缺收據")
        stages = {}
        self.assertEqual("proof", pilot._sequence([("proof", missing), ("paired", self.fail)], stages))
        self.assertIn("缺收據", stages["proof"]["errors"][0])

    def test_case_14(self):
        actual = self.decision(14)
        self.assertIs(actual, False, "pilot decision 14 mismatch")
        trials, rows = paired()
        removed = rows[:120] + rows[121:]
        with self.assertRaises(ValueError) as caught:
            pilot._paired_errors(trials, removed)
        reason = str(caught.exception)
        missing = "缺少配對（第 2 輪，組別 off，樣本 member/control/plan）"
        duplicate = "重複配對（第 1 輪，組別 on，樣本 retry/control/product）"
        expected = "配對預期 160 筆，實際 159 筆。" + missing
        self.readings.append(dict(test=self.id(), channel="缺件數量與輪次組別樣本相符",
                                  observed=reason == expected))
        self.assertEqual(reason, expected, "missing pair location")
        for records, message in (
            (rows + [rows[1]], "配對預期 160 筆，實際 161 筆。" + duplicate),
            (removed + [rows[1]], "配對預期 160 筆，實際 160 筆。" + missing + "。" + duplicate),
            (rows + [rows[1], rows[0]], "配對預期 160 筆，實際 162 筆。" + duplicate),
            (removed + [{}], "配對預期 160 筆，實際 160 筆。" + missing + "。第 160 筆配對欄位不完整"),
        ):
            with self.assertRaises(ValueError) as caught:
                pilot._paired_errors(trials, records)
            self.assertEqual(str(caught.exception), message)
        two_missing = removed[1:]
        for order in (two_missing, two_missing[::-1]):
            with self.assertRaises(ValueError) as caught:
                pilot._paired_errors(trials, order)
            self.assertEqual(str(caught.exception),
                             "配對預期 160 筆，實際 158 筆。缺少配對（第 1 輪，組別 on，樣本 member/control/plan）")
        self.assertEqual([], pilot._paired_errors(trials, rows[::-1]))
        for patch in (dict(fixture="replaced"), dict(verdict="finding"), dict(verdict="invalid"),
                      dict(model="other"), dict(arm="unknown"), dict(repeat=True), rows[121]):
            changed = rows.copy()
            changed[120] = dict(rows[120], **patch)
            with self.assertRaises(ValueError):
                pilot._paired_errors(trials, changed)

    def test_case_15(self):
        actual = self.decision(15)
        self.assertIs(actual, False, "pilot decision 15 mismatch")
        trials, rows = paired()
        rows[11]["verdict"] = "clear"
        self.assertEqual([dict(repeat=1, key=11, problem="漏判")], pilot._paired_errors(trials, rows))

    def test_case_16(self):
        actual = self.decision(16)
        self.assertIs(actual, False, "pilot decision 16 mismatch")
        trials, rows = paired()
        rows[10]["verdict"] = "finding"
        self.assertEqual([dict(repeat=1, key=10, problem="誤報")], pilot._paired_errors(trials, rows))


if __name__ == "__main__":
    unittest.main()
