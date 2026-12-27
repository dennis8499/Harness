"""Original evidence must remain attributable across all verification stages."""
import json
import sqlite3
from types import SimpleNamespace
from unittest.mock import patch

from test_full import Project
from catalog import inspect_tree, save, signature
from changes import identify
import environment
import executor
import measure
import mutants
import targeted
import paths
import workflow_cycle as cycle


class EvidenceTests(Project):
    @classmethod
    def setUpClass(cls):
        cls.z = None  # These cases use concrete runs only.

    def functions(self, src, **config):
        self.put("app.py", src)
        if config:
            self.put("verify-logic.json", config)
        funcs, _ = self.analyze()
        identify(funcs)
        for f in funcs.values():
            f["edges"] = [s["id"] + "." + str(i) for s in f["steps"] for i in s.get("choices", [])]
        return funcs

    def test_pending(self):
        funcs = self.functions("def fee(n:int): return n\n")
        [fid] = funcs
        save(self.work / "functions.json", funcs)
        save(self.work / "results.json", {fid: dict(samples=[])})
        ok = dict(args=[0], actual=0, expected=0)
        bad = dict(args=[99], actual=8, expected=99)

        def run(record, rev, samples, failed):
            link = dict(suite="price", check=dict(id="fee"), target=fid, key=rev,
                        states=["CONFIRMED" if failed else "MATCH"], samples=samples,
                        engines={e: dict(status="PASS") for e in cycle.ENGINES})
            save(self.work / "supplements.json", dict(links=[link]))
            counter = [dict(id=fid, source="app.py", origin_check=rev, **bad)] if failed else []
            save(self.work / "counterexamples.json", counter)
            report = dict(complete=True, run=rev, revision="product", delta={},
                          state=link["states"][0], blockers=[dict(code="difference")] if failed else [],
                          assessments={area: dict(passed=not failed or area != "business", total=1)
                                       for area in ("execution", "structure", "business", "tests")})
            record["result"] = cycle.plan_cycle(record, self.work, report, {}, rev)
            return record["result"]

        for blocked in (False, True):
            record = dict(decisions=[])
            first = run(record, "one", [ok, bad], True)
            self.assertEqual(first["state"], "WAITING_APPROVAL")
            if blocked:
                cycle.apply(record, dict(action="blocked", revision="one", quote="waiting",
                                         solution="recheck", key=first["next"]["key"]), "one", self.root)
            partial = run(record, "two", [ok], False)
            self.assertFalse(partial["complete"], "pending witness vanished")
            self.assertEqual(partial["next"]["group"]["id"], first["next"]["group"]["id"])
            self.assertFalse(run(record, "three", [ok, dict(bad, expected=8)], False)["complete"])
            self.assertTrue(run(record, "four", [ok, dict(bad, actual=99)], False)["complete"])

    def batch(self, funcs, name, cases):
        key = next(k for k, f in funcs.items() if f["name"] == name)
        ctx = (self.root, inspect_tree(self.root), funcs, dict(executor="local", timeout=30))
        return measure.run_batch(ctx, {key + "/" + str(i): a for i, a in enumerate(cases)}, "py")

    def test_lazy(self):
        funcs = self.functions(
            "def fee(n:int):\n if n: import missing_review_fee_module\n return n\n")
        [f] = funcs.values()
        f["rules"] = [dict(text="price", expect="n")]
        bad, good = self.batch(funcs, "fee", [[1], [0]]).values()
        self.assertTrue(good["checks"][0]["match"])
        self.assertIn("missing_review_fee_module", bad["error"])
        self.assertFalse(bad.get("confirmed"), "missing module confirmed")
        self.assertIn("unverified", bad)
        self.assertFalse(measure.product_outcome(bad))

    def test_encode(self):
        stages = []
        for lang, code in [
            ("java", "public class Rates { public static Object fee(){return java.util.Map.of();} }"),
            ("cs", "public class Rates { public static object fee(){return typeof(int);} }"),
        ]:
            path = "Rates." + lang
            self.put(path, code)
            fn = dict(path=path, name="fee", owner="Rates", lang=lang, package="", p=[])
            row = executor.run_cases(self.root, inspect_tree(self.root), {"k": fn},
                                     {"k/0": []}, lang, "local", 90, False)["k/0"]
            self.assertIn("error", row)
            stages.append(row.get("stage"))
        self.assertEqual(stages, ["encode", "encode"], "serialization reported as product error")

    def assertions(self, body, test):
        funcs = self.functions("def fee(n:int): return n\ndef total(n:int):\n    " + body + "\n")
        src = "import unittest,app\nclass Price(unittest.TestCase):\n def test_price(self):\n    " + test + "\n"
        self.put("test_price.py", src)
        ctx = (self.root, inspect_tree(self.root), funcs, dict(executor="local", timeout=30))
        evidence = {}
        result, _ = mutants.suite(ctx, "py", {"test_price.py": src}, evidence=evidence)
        self.assertEqual(result, "PASS")
        return {funcs[key]["name"] for key in evidence["seen"]}

    def test_ignored(self):
        test = "self.assertEqual(app.total(1), 1)"
        seen = self.assertions("ignored = fee(n)\n    return 1", test)
        self.assertEqual(seen, {"total"}, "ignored product result credited")
        used = self.assertions("amount = fee(n)\n    return amount", test)
        self.assertEqual(used, {"total", "fee"})

    def test_mapping(self):
        funcs = self.functions("def fee(n:int):return n+1\ndef shipping(n:int):return n\n")
        original = next(f for f in funcs.values() if f["name"] == "fee")
        witness = dict(target="app.py::fee", target_key=original["target_key"], linked=True,
                       adapter=["s", "price"], args=[4], expected=4, actual=5)
        spec = dict(suites=[dict(name="s", checks="checks", targets={"price": dict(target="app.py::shipping")})])
        (self.base / "checks").mkdir()
        opts = SimpleNamespace(evidence=self.base / "suite.json", timeout=30, executor="local", dotnet_bundle=None)
        checks = {"price": dict(id="price", adapter="bridge", sources=[dict(path="app.py", line=2)])}
        with patch.object(targeted, "reconcile", return_value=({}, checks, {"bridge": {}})), \
                patch.object(targeted, "observe", return_value=[4]) as called:
            report = targeted.verify(self.root, inspect_tree(self.root), self.work, spec, opts,
                                     dict(id="g", witnesses=[witness]), "new")
        self.assertEqual(report["state"], "UNVERIFIED", "retargeted check accepted")
        called.assert_not_called()

    def test_legacy(self):
        funcs = self.functions("def fee(n:int):return n\n")
        [fid] = funcs
        rules = funcs[fid]["rules"] = [dict(text="fee", expect="n")]
        w = dict(target="app.py::fee", linked=False, args=[1], actual=3, expected=1,
                 checks=[dict(expected=1)], rules=rules)
        group = dict(cause="fee", files=["app.py"], witnesses=[w], controls=[])
        group["id"] = "FIX-" + signature([group["cause"], group["files"], group["witnesses"]])[:18]
        record = dict(root=str(self.root), groups=[group], result=dict(run="r", revision="v", project="p"),
                      decisions=[dict(action="defer", id=group["id"], group=group, revision="v")])
        folder = self.work / "full/r"
        save(folder / "functions.json", funcs)
        save(folder / "results.json", {fid: dict(samples=[
            dict(args=[1], actual=3, checks=[dict(expected=1, match=False)], confirmed=True)])})
        save(folder / "coverage.json", dict(complete=True, run="r", revision="p"))
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("create table history(id integer primary key, doc text)")
        db.execute("insert into history(doc) values(?)", (json.dumps(record),))
        cycle.upgrade_approvals(db, self.work, record)
        sample = dict(args=[1], actual=1, checks=[dict(expected=1, match=True)])
        restored = record["decisions"][0]["group"]["witnesses"][0]
        matched = cycle.matched(restored, funcs, {fid: dict(samples=[sample])}, [])
        self.assertTrue(matched, "deferred legacy binding missing")
        self.assertFalse(cycle.matched(restored, funcs, {fid: dict(samples=[])}, []))

    def test_nested(self):
        funcs = self.functions("def fee(n:int):return n\ndef total(n:int):return fee(n)\n")
        fid = next(k for k, f in funcs.items() if f["name"] == "fee")
        funcs[fid]["rules"] = [dict(text="fee", expect="n", observe=dict(calls={}))]
        [direct] = self.batch(funcs, "fee", [[4]]).values()
        self.assertTrue(direct["checks"][0]["match"])
        rows = self.batch(funcs, "total", [[4]])
        nested = measure.child_observations(funcs, [(k, json.dumps(row)) for k, row in rows.items()])
        failed = [s for s in nested[fid] if s.get("unverified") or s.get("checks")]
        self.assertEqual(failed, [], "unobserved side effect compared")
        funcs[fid]["rules"].append(dict(text="return", expect="n"))
        [child] = measure.child_observations(funcs, [(k, json.dumps(v)) for k, v in rows.items()])[fid]
        self.assertEqual([r["rule"] for r in child["checks"] if r["match"]], [1])

    def test_keywords(self):
        item = dict(args=[4], constructor_kwargs=dict(tax=2))
        cfg = dict(target="app.py::A.fee", inputs=[item])
        src = "class A:\n def __init__(self,tax:int): self.tax=tax\n def fee(self,n:int):return n+self.tax\n"
        funcs = self.functions(src, fixtures=[cfg])
        key = next(k for k, f in funcs.items() if f["name"] == "fee") + "/0~" + signature(item)[:20]
        row = executor.run_cases(self.root, inspect_tree(self.root), funcs, {key: [4]}, "py", "local", 30)[key]
        self.assertEqual(row.get("actual"), 6, "constructor keyword duplicated")
        funcs = self.functions(src.replace("self,tax", "self,*,tax"), fixtures=[cfg])
        f = next(f for f in funcs.values() if f["name"] == "fee")
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("create table sample(key, fn, args, record, lang)")
        paths.seed(db, f, [4], item)
        self.assertIsNone(db.execute("select record from sample").fetchone()[0])

    def test_support(self):
        self.put("tests/__init__.py", "")
        self.put("tests/helpers.py", "from .rates import RATE\n")
        self.put("tests/rates.py", "RATE = 2\n")
        self.put("tests/test_unused.py", "raise AssertionError()\n")
        funcs = self.functions("from tests import helpers\ndef fee(n:int):return n + helpers.RATE\n")
        support = environment.support_files(self.root, inspect_tree(self.root))
        self.assertEqual(support, ["tests/__init__.py", "tests/helpers.py", "tests/rates.py"], "incomplete support files")
        with patch.object(executor, "ENVIRONMENT", SimpleNamespace(get=lambda: {"support": support})):
            [row] = self.batch(funcs, "fee", [[4]]).values()
        self.assertEqual(row.get("actual"), 6)

    def test_same_line(self):
        seen = self.assertions("return n", "unused=app.fee(1); amount=app.total(1)\n    self.assertEqual(amount,1)")
        self.assertEqual(seen, {"total"}, "same line credit leaked")
        seen = self.assertions("return n", "amount=app.total(1); unused=app.fee(1)\n    self.assertEqual(amount,1)")
        self.assertEqual(seen, {"total"})
