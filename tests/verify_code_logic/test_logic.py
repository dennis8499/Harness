"""Offline behavior checks and a real end-to-end test using the three example runtimes."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills/verify-code-logic"
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))
from catalog import inspect_tree, local, read, save, strict
from engines import crosshair_result, crosshair_target, execute, layer_differences
import install
from ledger import balance, reconcile, same
import logic
from product import call_adapter, test_result as read_test_result, replica
import report


class Fixture(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="驗證 skill ")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base/"current app"
        self.folder = self.base/"checks"
        self.work = self.base/"工作紀錄"
        shutil.copytree(SKILL/"assets/demo/project", self.root)
        shutil.copytree(SKILL/"assets/demo/checks", self.folder)
        self.ledger = self.folder/"ledger.json"
        self.data = read(self.ledger)
        self.index = inspect_tree(self.root)

    def cli(self, action, *extra, code=0, script=SCRIPTS/"logic.py"):
        result = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", script, action,
                                 "--root", self.root, "--work", self.work, "--checks", self.folder, *extra],
                                cwd=self.base, capture_output=True, timeout=240, encoding="utf-8")
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return strict(result.stdout)


class Inventory(Fixture):
    def test_roles_assertions_secrets_skipped_no_execution(self):
        (self.root/".env.json").write_text("{}")
        (self.root/"vendor").mkdir()
        (self.root/"vendor"/"pkg.py").touch()
        (self.root/"test_blind.py").write_text('from unittest.mock import Mock\n# assert ok\nraise Exception()\n')
        (self.root/"StockTests.cs").write_text('Assert.Equal(1, value);')
        (self.root/"test.txt").write_text("evidence")
        before = install.manifest(self.root)
        self.cli("scan")
        files = read(self.work/"inventory.json")["files"]
        self.assertEqual(files["StockTests.cs"]["assertions"], [1])
        self.assertEqual(files["profile.test.ts"]["assertions"], [5])
        self.assertEqual(files["test_blind.py"]["assertions"], [])
        self.assertTrue(files["test_blind.py"]["mock_lines"])
        self.assertEqual(files["test.txt"]["role"], "doc")
        self.assertNotIn(".env.json", files)
        self.assertNotIn("vendor/pkg.py", files)
        self.assertEqual(before, install.manifest(self.root))

    @unittest.skipUnless(shutil.which("git"), "Git unavailable")
    def test_git_nested_untracked_and_ignored(self):
        subprocess.run(["git", "init", "-q"], cwd=self.base, check=True)
        (self.base/".gitignore").write_text("noise.py\n")
        (self.root/"noise.py").touch()
        self.assertEqual(self.index, inspect_tree(self.root))

    def test_scan_preserves_inputs(self):
        original = self.ledger.read_bytes()
        self.cli("scan")
        self.assertEqual(self.ledger.read_bytes(), original)
        self.cli("status", code=2)
        self.assertFalse((self.work/"latest.json").exists())

    def test_no_project_output_or_outside_paths(self):
        self.work = self.root/"subdir"
        self.cli("scan", code=2)
        self.assertFalse(self.work.exists())
        for path in ("../app", ".", "a//b", "a:/test", "a\\b", "a/../b"):
            with self.assertRaises(ValueError):
                local(self.root, path)


class Reconciliation(Fixture):
    def test_missing_link_or_wrong_source(self):
        for change in (lambda x: x["checks"].pop(),
                       lambda x: x["checks"][0].update(rule="missing"),
                       lambda x: x["checks"][0]["sources"][0].update(line=99),
                       lambda x: x["rules"][0].update(basis=x["checks"][0]["sources"][0]),
                       lambda x: x["checks"][2]["layers"][0].update(max_length=1),
                       lambda x: x["checks"].append(x["checks"][0])):
            data = strict(json.dumps(self.data))
            change(data)
            save(self.ledger, data)
            with self.assertRaises(ValueError):
                reconcile(self.root, self.index, self.folder)

    def test_types_and_json(self):
        self.assertFalse(same([1], [True]))
        self.assertFalse(same({"n": 1}, {"n": 1.0}))
        for invalid in ['{"x":1,"x":0}', '[NaN]', '[1e999]']:
            with self.assertRaises(ValueError):
                strict(invalid)

    def test_unit_transaction_and_account_separation(self):
        before, amount = self.data["checks"][3]["cases"][0]["args"]
        after = self.data["checks"][3]["cases"][0]["expect"]
        balance(before, after)
        for index, value in ((0,"T2"), (1,"kg"), (2,"c"), (3,3), (3,True)):
            invalid = strict(json.dumps(after))
            invalid["entries"][1][index] = value
            with self.assertRaises(ValueError):
                balance(before, invalid)

    def test_contract_values(self):
        a = dict(type="string", required=True, enum=["A","B"], default=0)
        b = dict(a, enum=["B","A"])
        self.assertEqual(layer_differences([a,b])["status"], "PASS")
        b.update(default=False, required=False, type="number", enum=[1,2])
        self.assertEqual(layer_differences([a,b])["conflicts"], ["default","enum","required","type"])

    def test_postconditions_and_timeout(self):
        path = self.folder/"model.py"
        fn, posts = crosshair_target(path, "transfer")
        proc = subprocess.CompletedProcess([], 0, f"{path}:{posts[0]}: info: Confirmed over all paths.\n", "")
        self.assertEqual(crosshair_result(proc, path, fn, posts)["status"], "UNVERIFIED")
        with patch("engines.subprocess.run", side_effect=subprocess.TimeoutExpired("python", 1)):
            result = execute(sys.executable, self.folder, "z3", {}, 1)
        self.assertEqual(result["status"], "UNVERIFIED")

    def test_product_and_oracle_separate(self):
        import types
        rules, checks, adapters = reconcile(self.root, self.index, self.folder)
        rule = rules["R1"]
        rule["basis"] = None
        with patch("logic.analyze", return_value=({}, [dict(args=[5,3,1,1],expected=[8,1])])):
            observed = logic.diagnose(self.root, self.index, self.folder, rule, checks["receive"],
                                      adapters, dict(python="py"), types.SimpleNamespace(timeout=10,examples=10))
        self.assertIn("QUESTION", observed["states"])
        self.assertNotIn("CONFIRMED", observed["states"])
        self.assertTrue(observed["samples"][0]["reproduced"])

    def test_unstable_product_unverified(self):
        import types
        rules, checks, adapters = reconcile(self.root, self.index, self.folder)
        checks["receive"].pop("mutation")
        with patch("logic.analyze", return_value=({}, [dict(args=[5,3,1,1],expected=[8,1])])), \
                patch("product.observe", side_effect=[[[11,2]], [[8,1]]]):
            row = logic.diagnose(self.root, self.index, self.folder, rules["R1"], checks["receive"], adapters,
                                 dict(python="py"), types.SimpleNamespace(timeout=10,examples=10))
        self.assertEqual(row["states"], ["UNVERIFIED"])

    def test_reject_fabricated_adapter_or_test_success(self):
        adapter = {"argv": ["{python}"]}
        for output in ("[]", '[{"id":false,"actual":0}]', '[{"id":0}]'):
            with patch("product.invoke", return_value=subprocess.CompletedProcess([], 0, output, "")):
                with self.assertRaises(ValueError):
                    call_adapter(adapter, "x", [dict(args=[])], self.root, 10)
        fault = self.data["checks"][0]["mutation"]
        for reason in ("error", "skip", "assertion"):
            row = dict(name=fault["test"], outcome="Failed", failure_kind=reason, message="setup")
            with patch("product.invoke", return_value=subprocess.CompletedProcess([], 1, json.dumps(row), "")):
                with self.assertRaises(ValueError):
                    read_test_result(self.root, fault, 10)

    def test_support_cannot_replace_product(self):
        (self.folder/"support"/"stock.py").write_text("pass")
        with self.assertRaises(ValueError):
            with replica(self.root, self.index, self.folder, {}, 5):
                self.fail("overwrote source")


class Execution(Fixture):
    def test_preflight_checks_baseline_without_publishing(self):
        self.data.update(rules=self.data["rules"][:1], checks=self.data["checks"][:1])
        save(self.ledger, self.data)
        self.assertEqual(self.cli("run", "--preflight")["state"], "READY")
        self.assertFalse((self.work/"latest.json").exists())
        runner = self.folder/"support/run_test.py"
        runner.write_text("print('not json')", encoding="utf8")
        result = self.cli("run", "--preflight", code=2)
        self.assertIn("JSON", result["issues"]["receive"])
        self.assertFalse((self.work/"latest.json").exists())

    def test_preflight_reports_ambiguous_quotes(self):
        self.data.update(rules=self.data["rules"][:1], checks=self.data["checks"][:1])
        ref = self.data["checks"][0]["sources"][0]
        ref.pop("line", None)
        source = self.root/ref["path"]
        with source.open("a",encoding="utf-8") as stream:
            stream.write("\n# " + ref["quote"] + "\n")
        save(self.ledger, self.data)
        self.assertIn("候選行", self.cli("run", "--preflight", code=2)["reason"])

    def test_real_z3_unicode_and_literal_escape(self):
        env = logic.environment()
        self.assertIn("python", env, env)
        save(self.folder/"properties.py", r'''
import z3
def constraints_text():
    codes = ["", "　", "林", "李😀", "\0", "a\\b", " 　"]
    terms = [z3.StringVal(x) for x in codes]
    terms.append(z3.Concat(z3.StringVal("\\"), z3.StringVal("u{3000}")))
    return {"unicode": (z3.BoolVal(True), z3.BoolVal(False), terms)}
''')
        output = execute(env["python"], self.folder, "z3", {"name":"text"}, 30)
        self.assertEqual(output["seeds"], [["", "　", "林", "李😀", "\0", "a\\b", " 　", "\\u{3000}"]])

    def test_status_detects_changed_inputs_and_reports(self):
        subject = report.inputs(self.root, self.index, self.folder)
        target, _ = report.publish(self.work, self.index, subject, [], {}, {})
        report.previous(self.work, subject)
        for path in [self.folder/"model.py", self.root/"stock.py", self.root/"test_stock.py"]:
            original = path.read_bytes()
            path.write_bytes(original + b"\n")
            with self.assertRaises(ValueError):
                report.previous(self.work, report.inputs(self.root, inspect_tree(self.root), self.folder))
            path.write_bytes(original)
        (target/"counterexamples.json").write_text("[{}]")
        with self.assertRaises(ValueError):
            report.previous(self.work, subject)

    def test_invalid_oracle_does_not_become_product_bug(self):
        data = self.data
        data.update(rules=data["rules"][:1], checks=data["checks"][:1])
        data["checks"][0]["cases"][0]["expect"] = [0,0]
        save(self.ledger, data)
        result = self.cli("run", "--examples", "3", code=2)
        row = read(Path(result["report"]).with_name("results.json"))["checks"][0]
        self.assertEqual(row["states"], ["UNVERIFIED"])
        self.assertIn("矛盾", row["engines"]["hypothesis"]["reason"])
        self.assertEqual(row["samples"], [])

    def test_installer_preserves_user_edits(self):
        demo = self.base/"sandbox"
        demo.mkdir()
        dest = Path(install.install(demo, check=True)["destination"])
        self.assertFalse(dest.exists())
        self.assertEqual(install.install(demo)["action"], "install")
        self.assertEqual(install.install(demo)["action"], "current")
        (dest/"SKILL.md").write_text("custom")
        with self.assertRaises(ValueError):
            install.install(demo)
        self.assertEqual((dest/"SKILL.md").read_text(), "custom")

    @unittest.skipUnless(shutil.which("node") and shutil.which("dotnet"), "requires Node and .NET SDK")
    def test_standalone_three_languages(self):
        install_root = self.base/"independent"
        install_root.mkdir()
        installed = Path(install.install(install_root)["destination"])
        script = installed/"scripts"/"logic.py"
        self.assertEqual(len(list(installed.parent.iterdir())), 1)
        before = install.manifest(self.root)
        result = self.cli("run", code=1, script=script)
        self.assertEqual(result["counts"], {"CONFIRMED":2, "QUESTION":1, "GAP":3, "MATCH":1}, result)
        target = Path(result["report"]).parent
        data = read(target/"results.json")
        rows = {row["check"]["id"]: row for row in data["checks"]}
        receive = rows["receive"]
        self.assertEqual(receive["engines"]["crosshair"]["status"], "DIFFERENCE")
        self.assertIn("false when calling", str(receive["engines"]["crosshair"]["details"]))
        self.assertEqual(receive["engines"]["hypothesis"]["status"], "DIFFERENCE")
        self.assertEqual(receive["samples"][0]["repeat"], [11, 2])
        self.assertEqual(receive["engines"]["mutation"]["status"], "GAP")
        self.assertEqual(rows["update"]["engines"]["mutation"]["status"], "DETECTED")
        self.assertEqual(rows["update"]["states"], ["MATCH"])
        transfer = rows["transfer"]["samples"][0]
        balance(transfer["args"][0], transfer["actual"])
        self.assertEqual(transfer["actual"]["balances"]["pcs"]["c"], 2)
        self.assertTrue(transfer["reproduced"])
        profile = rows["profile"]
        self.assertNotIn("CONFIRMED", profile["states"])
        self.assertTrue(any(v["args"] == ["A"*51] and v["actual"] == [409,0] and v["reproduced"]
                            for v in profile["samples"]))
        for name in ("z3", "hypothesis", "crosshair", "layers"):
            self.assertEqual(profile["engines"][name]["status"], "DIFFERENCE")
        self.assertIn(["A"*51], profile["engines"]["hypothesis"]["counterexamples"])
        self.assertEqual(self.cli("status", code=1, script=script), result)
        replay = self.cli("replay", script=script)
        self.assertEqual(replay["state"], "REPRODUCED")
        self.assertEqual(replay["results"]["update"]["differences"], 0)
        self.assertEqual(before, install.manifest(self.root))
        (self.root/"test_stock.py").write_text("raise Exception('must not execute')")
        self.cli("status", code=2, script=script)
        self.cli("replay", code=2, script=script)


if __name__ == "__main__":
    unittest.main()
