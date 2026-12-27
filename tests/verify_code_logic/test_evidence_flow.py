"""Evidence must follow the actual checks, dependencies and invocations."""
from types import SimpleNamespace

from test_full import Project
from catalog import inspect_tree, read, save, signature
from changes import identify
from complete import fingerprint
from executor import run_cases
import targeted
import workflow_cycle


class EvidenceFlow(Project):
    def test_deferred(self):
        self.put("app.py", "def fee(n:int): return n\n")
        funcs, _ = self.analyze()
        identify(funcs)
        [fid] = funcs
        save(self.work / "functions.json", funcs)
        save(self.work / "results.json", {fid: dict(samples=[])})
        record = dict(decisions=[])
        bad = dict(args=[99], actual=8, expected=99)
        ok = dict(args=[0], actual=0, expected=0)

        def plan(rev, samples, failed):
            link = dict(suite="pricing", check=dict(id="fee"), target=fid, key=rev,
                        states=["CONFIRMED" if failed else "MATCH"], samples=samples,
                        engines={e: dict(status="PASS") for e in workflow_cycle.ENGINES})
            save(self.work / "supplements.json", dict(links=[link]))
            counter = [dict(id=fid, source="app.py", origin_check=rev, **bad)] if failed else []
            save(self.work / "counterexamples.json", counter)
            summary = dict(complete=True, run=rev, revision="project", delta={},
                           state=link["states"][0], blockers=[dict(code="difference")] if failed else [],
                           assessments={area: dict(passed=not failed or area != "business", total=1)
                                        for area in ("execution", "structure", "business", "tests")})
            record["result"] = workflow_cycle.plan_cycle(record, self.work, summary, {}, rev)
            return record["result"]

        group = plan("one", [ok, bad], True)["next"]["group"]
        workflow_cycle.apply(record, dict(revision="one", id=group["id"], action="defer",
                                          quote="暫緩修正"), "one", self.root)
        self.assertIn(group["id"], plan("one", [ok, bad], True)["deferred"])
        partial = plan("two", [ok], False)
        self.assertFalse(partial["complete"], "deferred difference vanished")
        self.assertIn(group["id"], partial["deferred"])
        changed = dict(bad, actual=8, expected=8)
        self.assertFalse(plan("changed", [ok, changed], False)["complete"])
        self.assertTrue(plan("three", [ok, dict(bad, actual=99)], False)["complete"])

    def test_module_dependency(self):
        self.put("fee.mjs", "import rates from './rates.mjs'; export function fee(n){return n+rates.RATE;}")

        def version(rate):
            self.put("rates.mjs", "export default {RATE:%d}; export function rate(){return %d;}" % (rate, rate))
            funcs, gaps = self.analyze()
            self.assertFalse(gaps)
            fn = next(f for f in funcs.values() if f["name"] == "fee")
            key = fn["id"] + "/price"
            index = inspect_tree(self.root)
            sample = run_cases(self.root, index, funcs, {key: [5]}, "js", "local", 30, False)
            self.assertEqual(sample[key].get("actual"), 5 + rate, sample)
            return fingerprint(index, funcs, fn, {}, "tools")

        self.assertNotEqual(version(1), version(2), "imported rate absent from cache key")

        for rate in (1, 2):
            version(rate)
            self.cli("full", "--incremental")
            functions = read(self.target() / "functions.json")
            rows = read(self.target() / "results.json")
            [key] = [k for k, f in functions.items() if f["name"] == "fee"]
            samples = [s for s in rows[key]["samples"] if "actual" in s and type(s["args"][0]) in (int, float)]
            self.assertTrue(samples)
            for sample in samples:
                self.assertEqual(sample["actual"], sample["args"][0] + rate)

    def mutation(self, source, body, expect="n"):
        self.put("app.py", source)
        self.put("verify-logic.json", dict(rules=[dict(text="price", target="app.py::fee", expect=expect)]))
        self.put("test_price.py", "import unittest,app\nclass TestPrice(unittest.TestCase):\n def test_price(self):\n" + body)
        self.cli()
        fn = next(f for f in read(self.target() / "functions.json").values() if f["name"] == "fee")
        return fn["mutation"]["state"]

    def test_discarded(self):
        source = "def fee(n:int): return n\ndef total(n:int):\n    fee(n)\n    return 1\n"
        status = self.mutation(source, "    self.assertEqual(app.total(5), 1)\n")
        self.assertEqual(status, "NO_TEST", "discarded call credited")
        self.assertEqual(self.mutation(source, "    app.fee(1); self.assertEqual(1, 1)\n"), "NO_TEST")
        self.assertEqual(self.mutation(source.replace("    fee(n)\n    return 1", "    return fee(n)"),
                                       "    self.assertEqual(app.total(5), 5)\n"), "NO_OPERATOR")

    def test_document_limits(self):
        self.put("app.py", "def fee(name:str): return name.upper()\n")

        def lengths(limit):
            self.put("README.md", f'<input name="name" maxlength="{limit}">')
            self.cli("full", "--incremental")
            [entry] = read(self.target() / "results.json").values()
            return {len(s["args"][0]) for s in entry["samples"] if "actual" in s}

        self.assertTrue({41, 42, 43} <= lengths(42))
        self.assertTrue({66, 67, 68} <= lengths(67), "document boundary missing")

    def test_spanning(self):
        status = self.mutation("def fee(n:int): return n+1\n",
                               "    self.assertEqual(\n        app.fee(1),\n        2,\n    )\n", "n+1")
        self.assertEqual(status, "DETECTED", "multiline assertion lost")
        raises = "    with self.assertRaises(ValueError):\n        app.fee(1)\n"
        self.assertEqual(self.mutation("def fee(n:int): raise ValueError()\n", raises), "NO_OPERATOR")
        ignored = "    with self.assertRaises(ValueError):\n        app.fee(1)\n        raise ValueError()\n"
        self.assertEqual(self.mutation("def fee(n:int): return n\n", ignored), "NO_TEST")

        msg = "    self.assertEqual(\n        1, 1, msg=str(app.fee(1)))\n"
        self.assertEqual(self.mutation("def fee(n:int): return n\n", msg), "NO_TEST")

    def sample(self, source, fixture, args, observe=False):
        self.put("app.py", source)
        self.put("verify-logic.json", dict(fixtures=[dict(target="app.py::A.fee", **fixture)]))
        funcs, _ = self.analyze()
        fn = next(f for f in funcs.values() if f["name"] == "fee")
        if not fn["direct"]:
            return {}
        if observe:
            fn["rules"] = [dict(expect="1", observe=dict(before=["2026-11-01"], after=["2026-11-01"]))]
        key = fn["id"] + "/sample"
        rows = run_cases(self.root, inspect_tree(self.root), funcs, {key: args}, "py", "local", 30)
        return rows[key]

    def test_constructor(self):
        src = "class A:\n def __init__(self, *, tax:int): self.tax=tax\n def fee(self,n:int):return n+self.tax\n"
        cfg = dict(constructor_kwargs=dict(tax=2))
        results = [self.sample(code, cfg, [4]).get("actual") for code in (src, src.replace("*, ", ""))]
        self.assertEqual(results, [6, 6], "keyword constructor ignored")

    def test_variant(self):
        self.put("app.py", "def fee(n:int,*,tax=0): return n+tax\n")
        item = dict(args=[5], kwargs=dict(tax=2))

        def configure(row):
            self.put("verify-logic.json", dict(fixtures=[dict(target="app.py::fee", inputs=[row])]))
            funcs, _ = self.analyze()
            identify(funcs)
            return funcs

        [original] = configure(item).values()
        variant = signature(item)[:20]
        witness = dict(target="app.py::fee", args=[5], actual=9, variant=variant,
                       rules=[dict(expect="n+2")], checks=[dict(expected=7)],
                       binding=targeted.binding(original, variant))
        opts = SimpleNamespace(executor="local", timeout=30, case_timeout=0)

        def status(row):
            funcs = configure(row)
            outcomes = dict(targeted.direct(self.root, inspect_tree(self.root), funcs, "py", opts, {0: witness}))
            return outcomes[0]["state"]

        self.assertEqual(status(dict(item, constructor_kwargs={})), "MATCH", "empty override rejected")
        self.assertEqual(status(dict(item, kwargs=dict(tax=3))), "UNVERIFIED")
        self.assertEqual(status(dict(item, args=[9])), "UNVERIFIED")

    def test_materialized(self):
        src = "class A:\n def fee(self,d): return 1\n"
        row = self.sample(src, {}, [dict(date="2026-11-01")], True)
        effects = row["effects"]
        self.assertEqual(effects["before"], effects["after"], "date encoding changed")
        self.assertEqual(effects["before"], ["2026-11-01"])

    def test_fixture_root(self):
        src = ("class A:\n def __init__(self,folder): self.root=folder\n"
               " def fee(self,path):return [path.parent == self.root, path.read_text(), path]\n")
        cfg = dict(constructor=[dict(tree=dict(id="src", files={"item.txt": "test"}))])
        row = self.sample(src, cfg, [dict(path=dict(root="src", relative="item.txt"))])
        expected = [True, "test", {"fixture": "src", "path": "item.txt"}]
        self.assertEqual(row.get("actual"), expected, "constructor tree lost")
        unknown = self.sample(src, cfg, [dict(path=dict(root="other", relative="item.txt"))])
        self.assertEqual(unknown.get("stage"), "binding")
