"""Regression cases for replay, test dependencies and isolated runtimes."""

import contextlib
import io
import json
import sqlite3
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from test_full import Project, SKILL
from catalog import inspect_tree, read, save, signature
import changes
import complete
import environment
from executor import run_cases
from measure import compare
import mutants
import targeted
import workflow_cycle


class NativeEvidence(Project):
    def mutation_for_test(self, body, product="return n"):
        self.put("app.py", "def fee(n:int):" + product + "\n")
        self.put("verify-logic.json", dict(rules=[
            dict(text="fee", target="app.py::fee", expect=product.removeprefix("return "))
        ]))
        self.put("test_price.py", "import unittest,app\n" + body)
        self.cli()
        [fn] = read(self.target() / "functions.json").values()
        return fn["mutation"]["state"]

    def test_skipped_inline_assertion_and_short_circuit_are_not_evidence(self):
        self.assertEqual(self.mutation_for_test("""class Price(unittest.TestCase):
 def test_fee(self):
    amount = app.fee(2)
    enabled = False
    if enabled: self.assertEqual(amount, 100)
    self.assertTrue(not enabled or amount == 100)
"""), "NO_TEST")

    def test_positional_and_keyword_assertion_messages_are_not_evidence(self):
        self.assertEqual(self.mutation_for_test("""class Price(unittest.TestCase):
 def test_fee(self):
    amount = app.fee(2)
    code = 200
    self.assertEqual(code, 200, repr(amount))
    self.assertTrue(code, str(amount))
    self.assertEqual(code, 200, msg=amount)
    self.assertEqual(code, 200, repr(app.fee(1)))
    self.assertTrue(code, msg=app.fee(2))
    assert code, amount
"""), "NO_TEST")

    def test_returned_local_in_helper_reaches_outer_assertion(self):
        self.assertEqual(self.mutation_for_test("""def total(n):
    credit = app.fee(n)
    return credit
class Price(unittest.TestCase):
 def test_fee(self):
    self.assertEqual(total(2), 3, "incorrect fee")
""", "return n+1"), "DETECTED")

    def test_ignored_local_in_helper_is_not_evidence(self):
        self.assertEqual(self.mutation_for_test("""def total(n):
    ignored = app.fee(n)
    return n
class Price(unittest.TestCase):
 def test_fee(self):
    self.assertEqual(total(2), 2)
"""), "NO_TEST")

    def test_unused_call_and_asserted_local_result_are_distinct(self):
        self.put("app.py", "def fee(n:int):return n+1\ndef unused(n:int):return n+1\n")
        self.put("verify-logic.json", dict(rules=[
            dict(text=name, target="app.py::"+name, expect="n+1") for name in ("fee", "unused")
        ]))
        self.put("test_app.py", """import unittest, app
class Price(unittest.TestCase):
    def test_price(self):
        ignored = app.unused(7)
        amount = app.fee(4)
        self.assertEqual(amount, 5)
        ignored = 5
        self.assertEqual(ignored, 5)
        result = app.unused(2)
        if result < 0:
            self.assertEqual(result, 0)
""")
        self.cli()
        funcs = {f["name"]: f for f in read(self.target() / "functions.json").values()}
        self.assertEqual(funcs["fee"]["mutation"]["state"], "DETECTED")
        self.assertEqual(funcs["unused"]["mutation"]["state"], "NO_TEST")

    def test_imported_constant_invalidates_transitive_callers_only(self):
        self.put("rates.py", "RATE = 1\n")
        self.put("prices/__init__.py", "")
        self.put("prices/base.py", "from rates import RATE\ndef cost(n:int):return n + RATE\n")
        self.put("prices/display.py", "from .base import RATE\ndef total(n:int):return n + RATE\n")
        self.put("prices/api.py", "from .base import cost\ndef fee(n:int):return cost(n)\n")
        self.put("independent.py", "def stay(n:int):return n+1\n")
        self.cli()
        self.put("rates.py", "RATE = 10\n")
        result = self.cli("full", "--incremental")
        self.assertEqual(result["reused"], 1, result)
        funcs = read(self.target() / "functions.json")
        rows = read(self.target() / "results.json")
        for k, f in funcs.items():
            if f["name"] in ("fee", "cost", "total"):
                values = [s for s in rows[k]["samples"] if "actual" in s and "source" not in s]
                self.assertTrue(values)
                self.assertTrue(all(s["actual"] == s["args"][0] + 10 for s in values))

    def test_only_compatible_implementations_satisfy_abstract_method(self):
        self.put("balance.py", """from abc import ABC, abstractmethod
class Account(ABC):
    @abstractmethod
    def balance(self, n: int) -> int: ...
class Other:
    def balance(self, n: int) -> int: return n
class Wrong(Account):
    def balance(self, n: str) -> int: return 1
class BadResult(Account):
    def balance(self, n: int) -> str: return "bad"
class Middle(Account): pass
class Good(Middle):
    def balance(self, n: int) -> int: return n
""")
        funcs, _ = self.analyze()
        decl = next(f for f in funcs.values() if f.get("declaration"))
        self.assertEqual([funcs[k]["owner"] for k in decl["implementations"]], ["Good"])
        self.put("balance.py", (self.root / "balance.py").read_text().split("class Good")[0])
        funcs, _ = self.analyze()
        self.assertFalse(next(f for f in funcs.values() if f.get("declaration")).get("implementations"))

    def test_abstract_method_resolves_relative_alias_not_unrelated_class(self):
        self.put("src/p/__init__.py", "")
        self.put("src/p/api.py", "from typing import Protocol\nclass API(Protocol):\n def get(self, n:int): ...\n")
        self.put("src/p/service.py", "from .api import API as Base\nclass Good(Base):\n def get(self,n:int): return n\n")
        self.put("src/p/other.py", "class API: pass\nclass Other(API):\n def get(self,n:int): return n\n")
        funcs, _ = self.analyze()
        decl = next(f for f in funcs.values() if f.get("declaration"))
        self.assertEqual([funcs[k]["owner"] for k in decl["implementations"]], ["Good"])

    def test_reexported_abstract_base_has_a_concrete_implementation(self):
        self.put("p/api.py", """from abc import ABC, abstractmethod
class API(ABC):
 @abstractmethod
 def fee(self,n:int)->int: ...
""")
        self.put("p/__init__.py", "from .api import API as PublicAPI\n")
        self.put("p/impl.py", "from p import PublicAPI as Base\nclass Good(Base):\n def fee(self,n:int)->int:return n\n")
        self.put("other.py", "class API: pass\nclass Bad(API):\n def fee(self,n:int)->int:return n\n")
        funcs, _ = self.analyze()
        declaration = next(f for f in funcs.values() if f.get("declaration"))
        self.assertEqual([funcs[k]["owner"] for k in declaration.get("implementations", [])], ["Good"])

    def observe(self, code, args, rule):
        self.put("app.py", code)
        funcs, _ = self.analyze()
        [fid] = funcs
        funcs[fid]["rules"] = [rule]
        key = fid + "/case"
        return run_cases(self.root, inspect_tree(self.root), funcs, {key: args}, "py", "local", 30)[key]

    def test_varargs_preserve_grouping_and_observe_both_mutations(self):
        rule = dict(expect="1", observe=dict(after=[[], [{}]]))
        row = self.observe(
            "def edit(items,*extras):\n items.append(1)\n extras[0]['id']=2\n return 1\n",
            [[], [{}]],
            rule,
        )
        self.assertEqual(row["effects"]["before"], [[], [{}]])
        self.assertEqual(row["effects"]["after"], [[1], [{"id": 2}]])
        self.assertFalse(compare(dict(inputs=["items", "extras"], rules=[rule]), row)[0]["match"])

    def test_varargs_with_stubs_can_verify_call_count(self):
        args = [1, [{"stub": {"next": 4}}]]
        rule = dict(expect="n+4", observe=dict(calls={"next": 1}))
        row = self.observe("def fee(n,*clients):return clients[0].next()+n\n", args, rule)
        func = dict(inputs=["n", "clients"], rules=[rule])
        self.assertEqual([c["match"] for c in compare(func, row)], [True], row)
        self.assertFalse(row.get("observation_error"))
        rule["observe"]["calls"]["next"] = 2
        self.assertFalse(compare(func, row)[0]["match"])

    def test_distinct_stubs_advance_independently_with_aggregate_counts(self):
        args = [{"stub": {"next": {"responses": seq}}} for seq in ([1, 2], [10, 20])]
        row = self.observe(
            "def first(a,b):return [a.next(),b.next(),a.next(),b.next()]\n",
            args,
            dict(observe=dict(calls={"next": 4})),
        )
        self.assertEqual(row.get("actual"), [1, 10, 2, 20], row)
        self.assertEqual(row["effects"]["calls"], {"next": 4})

    def test_generated_rejects_binding_error_of_expected_type(self):
        self.put("app.py", "def f(n):raise TypeError()\n")
        self.put(
            "verify-logic.json", dict(rules=[dict(text="reject", target="app.py::f", raises="TypeError")])
        )
        self.cli()
        script = self.target() / "generated_tests.py"

        def run():
            return subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    str(script),
                    "--scripts",
                    str(SKILL / "scripts"),
                    "--root",
                    str(self.root),
                    "--executor",
                    "local",
                ],
                capture_output=True,
                timeout=45,
            )

        before = run()
        self.assertEqual(before.returncode, 0, before.stderr)
        self.put("app.py", "def f():return 0\n")
        after = run()
        self.assertNotEqual(after.returncode, 0)
        self.assertIn(b"binding", after.stderr)

    def test_module_paths_and_data_invalidate_only_test_verdict(self):
        self.put("app.py", "def fee(n:int):return n+1\n")
        self.put("verify-logic.json", dict(rules=[dict(text="fee", target="app.py::fee", expect="n+1")]))
        self.put("expected.txt", "2")
        test = """import unittest
from pathlib import Path
from app import fee
class T(unittest.TestCase):
 def test_price(self):
    self.assertEqual(fee(1),int(Path("expected.txt").read_text()))
"""
        self.put("test_fee.py", test)
        self.assertTrue(self.cli()["assessments"]["tests"]["passed"])
        self.put("expected.txt", "7")
        current = self.cli("full", "--incremental")
        self.assertEqual(current["reused"], 1)
        self.assertFalse(current["assessments"]["tests"]["passed"])

    def test_unittest_suffix_and_test_folder_modules(self):
        self.put("app.py", "def fee(n:int):return n+1\n")
        self.put("verify-logic.json", dict(rules=[dict(text="fee", target="app.py::fee", expect="n+1")]))
        self.put("tests/__init__.py", "")
        for path in ("fee_test.py", "tests/price.py"):
            with self.subTest(path=path):
                self.put(
                    path,
                    "import unittest,app\nclass T(unittest.TestCase):\n def test_price(self):self.assertEqual(app.fee(1),2)\n",
                )
                self.assertTrue(self.cli()["assessments"]["tests"]["passed"])
                (self.root / path).unlink()

    def test_commonjs_test_imports_native_mjs_helper(self):
        self.put("entry.js", "exports.add = n => n + 2;\n")
        tests = {
            "tests/helper.mjs": "export const expected = 3;\n",
            "tests/entry.test.js": """const test=require('node:test');
const assert=require('node:assert/strict');
const {expected}=require('./helper.mjs');
const {add}=require('../entry.js');
test('sum',()=>assert.equal(add(1),expected));
""",
        }
        for path, src in tests.items():
            self.put(path, src)
        funcs, _ = self.analyze()
        ctx = self.root, inspect_tree(self.root), funcs, dict(executor="local", timeout=30)
        self.assertEqual(mutants.suite(ctx, "js", tests)[0], "PASS")
        self.assertEqual(mutants.suite(ctx, "js", tests, ("entry.js", 21, 22, "-"))[0], "FAIL")

    def test_mjs_product_and_commonjs_test(self):
        self.put("entry.mjs", "export function add(n) {return n+2;}\n")
        self.put(
            "entry.test.js",
            """const test=require('node:test');
const assert=require('node:assert/strict');
const {add}=require('./entry.mjs');
test('sum',()=>assert.equal(add(1),3));
""",
        )
        funcs, _ = self.analyze()
        ctx = self.root, inspect_tree(self.root), funcs, dict(executor="local", timeout=30)
        tests = {"entry.test.js": (self.root / "entry.test.js").read_text()}
        self.assertEqual(mutants.suite(ctx, "js", tests)[0], "PASS")
        edit = mutants.change(next(iter(funcs.values())), (self.root / "entry.mjs").read_text())
        self.assertIsNotNone(edit)
        self.assertEqual(mutants.suite(ctx, "js", tests, edit)[0], "FAIL")


class Reverification(Project):
    def setUp(self):
        super().setUp()
        self.put("app.py", "def price(n:int,*,tax=0):return n+tax\n")
        self.manifest = self.base / "manifest.json"
        save(self.manifest, dict(version=1, language=dict(reviewed=True, items=[], none="technical test")))
        self.opts = SimpleNamespace(executor="local", dotnet_bundle=None, timeout=30, case_timeout=0)

    def cycle(self, *extra):
        return self.cli("cycle", "--executor", "local", "--evidence", str(self.manifest), *extra)

    def approved(self, rule=None, expected=1, variant=None):
        funcs, _ = self.analyze()
        changes.identify(funcs)
        [fid] = funcs
        funcs[fid]["rules"] = [rule or dict(expect="n")]
        check = dict(expected=expected)
        if rule and "observe" in rule:
            check["observe"] = rule["observe"]
        w = dict(
            target="app.py::price",
            fid=fid,
            actual=3,
            args=[1],
            linked=False,
            checks=[check],
            variant=variant,
        )
        save(self.work / "supplements.json", {})
        save(self.work / "results.json", {fid: dict(samples=[])})
        [group] = targeted.retain(self.work, funcs, [dict(cause="price", files=["app.py"], witnesses=[w])])
        return group

    def verify(self, group):
        result = targeted.verify(self.root, inspect_tree(self.root), self.work, {}, self.opts, group, "v2")
        return read(Path(result["report"]))["samples"][0]

    def test_changed_inherited_keyword_cannot_repair_original(self):
        def tax(n):
            self.put("verify-logic.json", dict(fixtures=[dict(target="app.py::price", kwargs=dict(tax=n))]))

        tax(2)
        group = self.approved()
        tax(0)
        self.assertEqual(self.verify(group)["state"], "UNVERIFIED")

    def test_adding_only_inputs_preserves_the_original_call(self):
        group = self.approved()
        for extra in ({}, dict(kwargs={}, constructor=[], constructor_kwargs={})):
            self.put("verify-logic.json", dict(fixtures=[dict(target="app.py::price", inputs=[[1]], **extra)]))
            self.assertEqual(self.verify(group)["state"], "MATCH")

    def test_only_the_effective_override_is_pinned(self):
        sample = dict(args=[1], kwargs=dict(tax=0))
        fixture = dict(target="app.py::price", kwargs=dict(tax=2), inputs=[sample])
        self.put("verify-logic.json", dict(fixtures=[fixture]))
        group = self.approved(variant=signature(sample)[:20])
        fixture["kwargs"]["tax"] = 5
        self.put("verify-logic.json", dict(fixtures=[fixture]))
        self.assertEqual(self.verify(group)["state"], "MATCH")
        sample["kwargs"]["tax"] = 1
        self.put("verify-logic.json", dict(fixtures=[fixture]))
        self.assertEqual(self.verify(group)["state"], "UNVERIFIED")

    def test_preserve_original_binding_and_concrete_expectation(self):
        self.assertEqual(self.verify(self.approved(expected=4))["state"], "UNVERIFIED")
        group = self.approved()
        self.put("app.py", "def price(other:int):return other\n")
        self.assertEqual(self.verify(group)["state"], "UNVERIFIED")

    def test_replay_uses_approved_observation_even_without_current_rule(self):
        row = self.verify(self.approved(dict(expect="n", observe=dict(calls={}))))
        self.assertEqual(row["state"], "MATCH", row)
        self.assertEqual(row["after"]["effects"]["calls"], {})

    def test_two_timeouts_do_not_confirm_a_counterexample(self):
        group = self.approved()

        def timeout(root, index, funcs, batch, *args, **kwargs):
            return {key: dict(args=v, stage="call", error="VLC_CASE_TIMEOUT") for key, v in batch.items()}

        with patch.object(targeted, "run_cases", side_effect=timeout):
            self.assertEqual(self.verify(group)["state"], "UNVERIFIED")

    def test_stale_binding_does_not_hide_other_counterexample(self):
        group = self.approved(dict(expect="n+1"), expected=2)
        group["controls"].append(dict(group["witnesses"][0], variant="removed"))
        result = targeted.verify(self.root, inspect_tree(self.root), self.work, {}, self.opts, group, "v3")
        self.assertEqual(result["state"], "CONFIRMED")
        rows = read(Path(result["report"]))["samples"]
        self.assertEqual([s["state"] for s in rows], ["CONFIRMED", "UNVERIFIED"])

    def test_replay_rejects_executor_mismatch_before_invocation(self):
        for flags in ([], ["--evidence", str(self.manifest)]):
            with self.subTest(flags=flags):
                self.cli("full", *flags)
                with patch.object(complete, "run_cases") as run:
                    answer = self.cli("replay", "--full", *flags, mode="docker", codes=(2,))
                run.assert_not_called()
                self.assertIn("執行環境", answer["reason"])

    def test_changed_toolchain_restarts_paused_cycle(self):
        paused = self.cycle("--max-batches", "1")
        self.assertEqual(paused["state"], "PAUSED")
        folder = Path(paused["report"]).parent
        for name in read(folder/"coverage.json")["evidence_index"].values():
            self.assertTrue((folder/name).is_file(), name)
        with patch.object(complete, "toolchain", return_value={"python": "changed"}):
            current = self.cycle("--resume")
        self.assertIn("run", current)
        self.assertNotEqual(current["run"], paused["run"])
        self.assertTrue((folder/"coverage.json").is_file())

    def test_upgrade_legacy_approval_uses_original_run_and_control(self):
        self.put("app.py", "def price(n:int,*,tax=0):return n+tax if n>0 else n\n")
        self.put("verify-logic.json", dict(
            rules=[dict(text="price", target="app.py::price", expect="n")],
            fixtures=[dict(target="app.py::price", kwargs={"tax": 2}, inputs=[[1], [0]])],
        ))
        run = self.cycle()
        self.assertEqual(run["state"], "WAITING_APPROVAL", run)
        group = run["next"]["group"]
        self.assertTrue(group["controls"])
        for item in group["witnesses"] + group["controls"]:
            del item["binding"], item["target_key"]
        for item in group["controls"]:
            del item["checks"]
        group["id"] = "FIX-" + signature([group["cause"], group["files"], group["witnesses"]])[:18]
        # Simulate the 2.3.0 approval journal without changing the archived product observations.
        with contextlib.closing(sqlite3.connect(self.work/"iteration.sqlite3")) as db:
            old = json.loads(db.execute("select doc from history").fetchone()[0])
            old.update(groups=[group], decisions=[dict(action="approve", revision=run["revision"],
                quote="fix price", scope=["app.py"], group=group, id=group["id"])])
            old["result"] = run
            db.execute("update history set doc=?", (json.dumps(old),))
            db.commit()
        self.put("app.py", "def price(n:int,*,tax=0):return n\n")
        original = self.target() / "functions.json"

        def missing_original(path):
            if path == original:
                raise FileNotFoundError(path)
            return read(path)

        with patch.object(targeted, "read", side_effect=missing_original):
            missing = self.cycle("--targeted")
        self.assertEqual(missing["targeted"][0]["state"], "UNVERIFIED")
        replay = self.cycle("--targeted")
        self.assertEqual(replay["targeted"][0]["state"], "MATCH", replay)
        self.assertGreater(replay["targeted"][0]["controls"], 0)
        resumed = self.cycle("--resume")
        self.assertNotEqual(resumed["next"].get("action"), "REPLAY_ORIGINAL")
        config = read(self.root/"verify-logic.json")
        config["fixtures"][0]["kwargs"]["tax"] = 3
        self.put("verify-logic.json", config)
        self.assertEqual(self.cycle("--targeted")["targeted"][0]["state"], "UNVERIFIED")

    def test_new_prepared_environment_invalidates_targeted_match(self):
        self.put("app.py", "def price(n:int):return n+1\n")
        self.put("verify-logic.json", dict(rules=[dict(target="app.py::price", text="identity", expect="n")]))
        with patch.object(environment, "HOME", self.base / "cache"):
            initial = self.cycle()
            response = self.base / "approve.json"
            save(response, dict(
                id=initial["next"]["group"]["id"], revision=initial["revision"],
                action="approve", quote="fix identity", scope=["app.py"]
            ))
            self.assertEqual(self.cycle("--file", str(response))["next"]["action"], "FIX_APPROVED")
            self.put("app.py", "def price(n:int):return n\n")
            first = self.cycle("--resume")
            self.assertEqual(first["targeted"][0]["state"], "MATCH")
            key = environment.plan(self.root, inspect_tree(self.root))["lock_id"]
            save(environment.HOME / "prepared" / (key + ".json"), dict(
                key=key, packages={"example": "1"}, image="sha256:" + "1"*64, failures=[]
            ))
            second = self.cycle("--resume")
            self.assertNotEqual(first["revision"], second["revision"])
            self.assertNotEqual(first["run"], second["run"])
            self.assertNotEqual(first["targeted"][0]["report"], second["targeted"][0]["report"])
            self.assertEqual(second["targeted"][0]["revision"], second["revision"])

    def test_legacy_group_keeps_recoverable_witness_when_another_is_missing(self):
        group = self.approved()
        first = group["witnesses"][0]
        first.pop("binding")
        first.pop("target_key")
        group["witnesses"].append(dict(first, args=[2], actual=4, checks=[dict(expected=2)]))
        group["id"] = "FIX-" + signature([group["cause"], group["files"], group["witnesses"]])[:18]
        funcs, _ = self.analyze()
        [fid] = funcs
        funcs[fid]["rules"] = first["rules"]
        folder = self.work/"full"/"legacy"
        save(folder/"functions.json", funcs)
        save(folder/"results.json", {fid: dict(samples=[
            dict(args=[1], actual=3, checks=[dict(match=False, expected=1)], confirmed=True)
        ])})
        save(folder/"coverage.json", dict(complete=True, run="legacy", revision="p"))
        record = dict(root=str(self.root), groups=[group],
                      decisions=[dict(action="approve", id=group["id"], group=group, revision="v")],
                      result=dict(run="legacy", revision="v", project="p"))
        with contextlib.closing(sqlite3.connect(":memory:")) as db:
            db.execute("create table history(id integer primary key, doc text)")
            db.execute("insert into history(doc) values(?)", (json.dumps(record),))
            workflow_cycle.upgrade_approvals(db, self.work, record)
            migrated = record["decisions"][0]["group"]
            result = targeted.verify(self.root, inspect_tree(self.root), self.work, {}, self.opts, migrated, "new")
            self.assertEqual([s["state"] for s in read(Path(result["report"]))["samples"]], ["MATCH", "UNVERIFIED"])
            self.assertEqual(result["state"], "UNVERIFIED")
            self.assertNotIn("binding", first)
            # The original journal must still identify this group if the missing sample is recovered later.
            rows = read(folder/"results.json")
            rows[fid]["samples"].append(dict(args=[2], actual=4, checks=[dict(match=False, expected=2)], confirmed=True))
            save(folder/"results.json", rows)
            workflow_cycle.upgrade_approvals(db, self.work, record)
            self.assertTrue(all("binding" in w for w in record["decisions"][0]["group"]["witnesses"]))

    def test_legacy_scope_uses_archived_overloads_and_check_mappings(self):
        funcs = {t: dict(lang="cs", owner="Rate", name="Fee", path="Rate.cs", p=[["n", t]])
                 for t in ("int", "decimal")}
        changes.identify(funcs)
        label = "Rate.cs::Rate.Fee"
        folder = self.work/"full"/"legacy"
        save(folder/"functions.json", funcs)
        save(folder/"results.json", {k: {} for k in funcs})
        save(folder/"coverage.json", dict(complete=True, run="legacy", revision="p"))
        link = dict(key="a", target="int", suite="s", check=dict(id="fee"), states=["MATCH"],
                    engines={e: dict(status="PASS") for e in workflow_cycle.ENGINES}, samples=[dict(actual=1)])
        save(folder/"supplements.json", dict(links=[link]))
        record = dict(root=str(self.root), original=[label], checks=[["s", "fee", label]], decisions=[],
                      result=dict(run="legacy", revision="v", project="p", report=str(folder/"REPORT.md")))
        with contextlib.closing(sqlite3.connect(":memory:")) as db:
            db.execute("create table history(id integer primary key, doc text)")
            db.execute("insert into history(doc) values(?)", (json.dumps(record),))
            workflow_cycle.upgrade_approvals(db, self.work, record)
        self.assertCountEqual(record["original"], [f["target_key"] for f in funcs.values()])
        self.assertEqual([tuple(c) for c in record["checks"]], [("s", "fee", funcs["int"]["target_key"])])
        save(self.work/"results.json", {k: {} for k in funcs})
        save(self.work/"supplements.json", dict(links=[link]))
        save(self.work/"counterexamples.json", [])
        c = dict(run="new", revision="p", complete=True, state="MATCH", delta={}, blockers=[],
                 assessments={e: dict(passed=True, total=2) for e in ("execution","structure","business","tests")})
        save(self.work/"functions.json", funcs)
        spec = dict(technical={funcs["decimal"]["target_key"]: "helper"})
        self.assertTrue(workflow_cycle.plan_cycle(record, self.work, c, spec, "v2")["complete"])
        save(self.work/"functions.json", {"int": funcs["int"]})
        missing = workflow_cycle.plan_cycle(record, self.work, c, {}, "v3")
        self.assertEqual(missing["next"]["action"], "RESTORE_SCOPE")
        self.assertIn(funcs["decimal"]["target_key"], missing["next"]["targets"][0])


    def test_overloads_have_independent_scope_and_model_status(self):
        funcs = {
            typ: dict(lang="cs", owner="Rate", name="Fee", path="Rate.cs", p=[["n", typ]])
            for typ in ("int", "decimal")
        }
        changes.identify(funcs)
        link = dict(
            key="a",
            target="int",
            suite="s",
            check=dict(id="fee"),
            states=["MATCH"],
            engines={e: dict(status="PASS") for e in workflow_cycle.ENGINES},
            samples=[dict(actual=1)],
        )
        save(self.work / "supplements.json", dict(links=[link]))
        save(self.work / "counterexamples.json", [])
        gates = {e: dict(passed=True, total=2) for e in ("execution", "structure", "business", "tests")}
        c = dict(
            run="a", revision="1", complete=True, state="MATCH", delta={}, blockers=[], assessments=gates
        )
        record = dict(decisions=[])

        def plan():
            save(self.work / "functions.json", funcs)
            save(self.work / "results.json", {k: {} for k in funcs})
            return workflow_cycle.plan_cycle(record, self.work, c, {}, "version")

        result = plan()
        self.assertEqual(len(result["unmodeled"]), 1)
        self.assertIn(funcs["decimal"]["target_key"], result["unmodeled"][0])
        with self.assertRaises(ValueError):
            workflow_cycle.plan_cycle(
                record, self.work, c, dict(technical={"Rate.cs::Rate.Fee": "adapter"}), "version"
            )
        technical = {funcs["decimal"]["target_key"]: "adapter"}
        self.assertTrue(
            workflow_cycle.plan_cycle(record, self.work, c, dict(technical=technical), "version")[
                "complete"
            ]
        )
        funcs.pop("decimal")
        self.assertEqual(plan()["next"]["action"], "RESTORE_SCOPE")

    def test_same_inputs_path_with_new_samples_gets_a_fresh_run(self):
        path = self.base / "inputs.json"
        [key] = self.analyze()[0]

        def update(args):
            save(
                path,
                dict(
                    revision=inspect_tree(self.root)["revision"],
                    cases=[[key + "/" + signature(args)[:20], key, "app.py", args, "return"]],
                ),
            )
            return self.cycle("--inputs", str(path))

        before = update([1234])
        after = update([5678])
        self.assertNotEqual(before["run"], after["run"])
        self.assertIn([5678], [s["args"] for s in read(self.target() / "results.json")[key]["samples"]])

    def test_intervening_full_does_not_replace_cycle_settings(self):
        before = self.cycle("--loop-bound", "2")
        other = self.cli("full", "--loop-bound", "1", "--evidence", str(self.manifest))
        self.assertNotEqual(before["run"], other["run"])
        after = self.cycle("--loop-bound", "2")
        self.assertNotEqual(after["run"], other["run"])
        self.assertEqual(read(self.target() / "coverage.json")["options"]["loop_bound"], 2)

    def test_changed_inputs_after_crash_restart_in_a_separate_folder(self):
        old = self.work / "full/interrupted"
        save(old / "note.txt", "retain")
        save(
            self.work / "in-progress.json",
            dict(format=23, subject="old", answers="old", id=old.name, options={}),
        )
        result = self.cycle("--resume")
        self.assertIn("run", result)
        self.assertNotEqual(result["run"], old.name)
        self.assertEqual((old / "note.txt").read_text(), "retain")
        self.assertFalse((self.work / "in-progress.json").exists())


class Preparation(unittest.TestCase):
    def test_artifact_location_must_match_public_index(self):
        for field in ("wheels", "sdist"):
            for url, valid in (("https://files.pythonhosted.org/packages/pkg.whl", True),
                               ("https://private.example.invalid/packages/pkg.whl", False),
                               ("https://files.pythonhosted.org.example.invalid/pkg.whl", False),
                               ("file:///local/pkg.whl", False)):
                with self.subTest(field=field, url=url), patch("environment.local") as loc:
                    value = '{url="'+url+'"}'
                    loc.return_value.read_text.return_value = (
                        '[[packages]]\nname="pkg"\nversion="1.2"\n'+field+'='
                        + ('['+value+']' if field=="wheels" else value)
                    )
                    _, specs, issues = environment.requirements(
                        Path.cwd(), dict(files={"pylock.toml": dict(sha256="abc")})
                    )
                    self.assertEqual(specs, ["pkg==1.2"] if valid else [])
                    self.assertEqual(bool(issues), not valid)

    def test_default_index_wheels_and_virtual_project(self):
        lock = """[[package]]
name="project"
source={virtual="."}
[[package]]
name="wheel"
version="1.2"
source={registry="https://pypi.org/simple"}
"""
        with patch("environment.local") as loc:
            loc.return_value.read_text.return_value = lock
            _, specs, problems = environment.requirements(
                Path.cwd(), dict(files={"uv.lock": dict(sha256="abc")})
            )
        self.assertEqual(problems, [])
        self.assertEqual(specs, ["wheel==1.2"])

    def test_lock_sources_fail_closed(self):
        for name, entry in [
            ("uv.lock", 'source={git="https://example.invalid/pkg.git"}'),
            ("uv.lock", 'source={registry="https://repo.invalid/simple"}'),
            ("uv.lock", 'source={editable="../other"}'),
            ("poetry.lock", 'source={type="git", url="https://example.invalid/a"}'),
            ("pylock.toml", 'vcs={type="git",url="https://example.invalid/pkg"}'),
            ("pylock.toml", 'index="https://repo.invalid/simple"'),
            ("pylock.toml", 'directory={path="libs/pkg"}'),
        ]:
            with self.subTest(name=name, entry=entry), patch("environment.local") as loc:
                key = "packages" if name == "pylock.toml" else "package"
                loc.return_value.read_text.return_value = (
                    f'[[{key}]]\nname="localpkg"\nversion="1"\n{entry}\n'
                )
                _, specs, issues = environment.requirements(
                    Path.cwd(), dict(files={name: dict(sha256="abc")})
                )
                self.assertTrue(issues)
                self.assertFalse(specs)

    def test_conflicting_top_level_requirements_cannot_become_ready(self):
        def pip(cmd, **_):
            # The joint install fails, each individual install and pip check could succeed.
            fail = "install" in cmd and len(request.call_args.args[0].splitlines()) > 1
            return SimpleNamespace(
                returncode=int(fail), stderr="ERROR: conflict" if fail else "", stdout=""
            )

        out = io.StringIO()
        with (
            patch.object(sys, "argv", ["install", '["pkg==1","pkg==2"]']),
            patch.object(Path, "write_text") as request,
            patch.object(Path, "read_text", return_value='{"install":[]}'),
            patch.object(subprocess, "run", side_effect=pip),
            contextlib.redirect_stdout(out),
        ):
            exec(environment.INSTALL, {})
        self.assertIn("conflict", str(json.loads(out.getvalue())["failures"]))

    def test_prepare_checks_images_without_python_sources(self):
        files = {name: dict(role="product") for name in ("app.js", "Foo.java", "App.cs")}
        with (
            patch("environment.docker", side_effect=OSError("Docker missing")) as docker,
            patch.object(Path, "is_file", return_value=False),
        ):
            env = environment.plan(Path.cwd(), dict(files=files), check=True)
        self.assertTrue(env["problems"])
        self.assertEqual(
            {c.args[2] for c in docker.call_args_list},
            {environment.IMAGES[k] for k in ("js", "java", "cs")},
        )
