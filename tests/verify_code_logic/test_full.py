"""Independent path counts and executable adapters for the 2.0 workflow."""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[2] / "skills/verify-code-logic"
sys.path.insert(0, str(SKILL / "scripts"))
import complete
import logic
from catalog import inspect_tree, read, save
from contracts import discover, evaluate
from executor import run_cases
from flow import block, expand, local_trace, parse_files, walks
from symbolic import Solver, load_solver


class Project(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.z = load_solver()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.root = self.base / "project"
        self.root.mkdir()
        self.work = self.base / "evidence"
        self.env = patch.object(complete, "load_solver", return_value=self.z)
        self.env.start()
        self.addCleanup(self.env.stop)

    def put(self, path, content):
        save(self.root / path, content)

    def analyze(self):
        index = inspect_tree(self.root)
        funcs, gaps = parse_files(index, self.root)
        discover(self.root, index, funcs, {})
        return funcs, gaps

    def cli(self, command="full", *extra, mode="local", codes=(0, 1, 2, 3)):
        class Stdout:
            buffer = io.BytesIO()

        args = ["logic.py", command, "--root", str(self.root), "--work", str(self.work)]
        if command in ("full", "replay", "resolve"):
            args.extend(["--executor", mode])
        with patch.object(sys, "argv", args + list(extra)), contextlib.redirect_stdout(Stdout):
            code = logic.main()
        result = json.loads(Stdout.buffer.getvalue())
        self.assertIn(code, codes, result)
        return result

    def target(self):
        return self.work / "full" / read(self.work / "latest-full.json")["id"]

    def one(self):
        self.put("app.py", "def calc(x: int):\n    if x > 2: return x - 2\n    return 0\n")

    def rule(self, expr):
        self.put("verify-logic.json", dict(rules=[dict(target="app.py::calc", text="amount", expect=expr)]))


class Static(Project):
    def test_aliases_and_domain_specific_probes(self):
        from contracts import validate
        from invariants import infer_from_docs, probe_cases

        fn = dict(inputs=["stock", "qty", "request1", "request2"], rules=[])
        docs = [("docs.md", 7, "Same transaction id increments stock once.")]
        self.assertEqual(next(infer_from_docs(fn, docs))["template"], "idempotent")
        self.assertIn([5, 3, 1, 1], list(probe_cases(fn)))
        fn = dict(inputs=["x", "y"], p=[["x", ""], ["y", ""]], rules=[])
        transfer = dict(text="transfer", template="transfer", unit="kg", to="east", **{"from": "west"})
        fn["rules"] = [validate(transfer, fn)]
        self.assertEqual(next(probe_cases(fn))[0]["kg"]["west"], 5)
        fsm = dict(
            text="order", template="transition", transitions={"paid": {"ship": "sent"}}, otherwise="fail"
        )
        fn["rules"] = [validate(fsm, fn)]
        self.assertEqual(list(probe_cases(fn)), [["paid", "ship"], ["paid", "__unknown__"]])
        with self.assertRaises(ValueError):
            validate(dict(fsm, transitions=[]), fn)

    def test_contracts_and_invariants(self):
        from invariants import oracle

        self.put("view.html", '<input name="title" maxlength="100">')
        self.put("api.ts", "export function ok(title:string){return title.length > 80 ? false : true;}")
        self.put("db.sql", "CREATE TABLE foo (title VARCHAR(50));")
        funcs, _ = self.analyze()
        f = next(iter(funcs.values()))
        self.assertEqual(f["contracts"][0]["probes"], [50, 51, 80, 81, 100, 101])
        self.assertTrue(oracle(dict(template="rollback"), [5, 8, True, True], [5, 0])["match"])
        self.assertFalse(oracle(dict(template="idempotent"), [5, 3, 1, 1], [11, 2])["match"])
        self.assertFalse(oracle(dict(template="unique"), [], [1, 1])["match"])
        self.assertTrue(
            oracle(
                dict(template="amount", arg=0, factor="1", step="0.01", rounding="half_up"), [1.005], 1.01
            )["match"]
        )
        self.assertFalse(
            oracle(dict(template="permission", arg=0, allow=200, deny=403), [False], 200)["match"]
        )
        self.assertTrue(
            oracle(dict(template="effects", field="calls", counts={"sent": 1}), [], {"calls": {"sent": 1}})[
                "match"
            ]
        )
        self.assertTrue(
            oracle(
                dict(template="transition", transitions={"a": {"b": "c"}}, otherwise=0), ["a", "b"], "c"
            )["match"]
        )
        self.assertFalse(oracle(dict(template="before"), [5, 5], True)["match"])
        self.assertTrue(
            oracle(dict(template="length", arg=0, max=1, unit="utf16", allow=200, deny=400), ["😀"], 400)[
                "match"
            ]
        )
        transfer = {"template": "transfer", "from": "a", "to": "b", "unit": "pcs"}
        self.assertFalse(
            oracle(
                transfer,
                [{"pcs": {"a": 3, "b": 0, "c": 0}}, 1],
                {
                    "balances": {"pcs": {"a": 2, "b": 0, "c": 1}},
                    "entries": [["t", "pcs", "a", -1], ["t", "pcs", "c", 1]],
                },
            )["match"]
        )

    def test_function_enumeration_without_signal_or_execution(self):
        self.put(
            "a.py",
            "raise Exception()\nclass X:\n def _p(self,x):\n  def f():return 3\n  return lambda: x\n",
        )
        funcs, gaps = self.analyze()
        self.assertEqual({f["name"] for f in funcs.values()}, {"_p", "f", "lambda"})
        self.assertTrue(gaps)

    def test_branches_do_not_substitute_for_path_coverage(self):
        self.put("a.py", "def f(a: bool,b: bool):\n x=0\n if a:x+=1\n if b:x+=2\n return x\n")
        funcs, _ = self.analyze()
        f = next(iter(funcs.values()))
        paths = [local_trace(p) for p, _, _ in walks(block(f["steps"]), 3)]
        self.assertEqual(len(paths), 4)
        self.assertEqual(set(paths[0] + paths[-1]), set(sum(paths, [])))
        self.assertEqual(len({tuple(p) for p in paths}), 4)

    def test_impossible_path_needs_exact_model(self):
        for typ, unreachable in [(": int", 1), ("", 0)]:
            self.put("f.py", f"def f(a{typ}):\n if a>0:\n  if a<0:return 9\n return 0\n")
            funcs, _ = self.analyze()
            f = next(iter(funcs.values()))
            model = Solver(self.z, f)
            outcomes = [model.check(*walk) for walk in walks(block(f["steps"]), 3)]
            self.assertEqual(sum(row["state"] == "UNREACHABLE" for row in outcomes), unreachable)

    def test_recursion_loops_exception_and_opaque(self):
        self.put(
            "f.py",
            "def f(x):\n if x <= 0:return 0\n return f(x-1)\n"
            "def g(x):\n while x>0:x-=1\n return x\n"
            "def h(x):\n try:return int(x)\n except ValueError:return 0\n finally:x=None\n"
            "def dyn(obj,k):return getattr(obj,k)()\n",
        )
        funcs, _ = self.analyze()
        graphs = {k: block(f["steps"]) for k, f in funcs.items()}
        ids = {v["name"]: k for k, v in funcs.items()}
        self.assertEqual(len(list(expand(ids["f"], graphs, funcs, 3, 3))), 4)
        self.assertEqual(len(list(walks(graphs[ids["g"]], 3))), 4)
        self.assertEqual(len(list(walks(graphs[ids["h"]], 3))), 2)
        self.assertTrue(funcs[ids["dyn"]]["gaps"])

    def test_unicode_offsets_private_methods_nested_ui_and_cross_layer(self):
        self.put("x.ts", "// 😀\nexport function send(x:string){return fetch('/orders', {body:x});}")
        self.put("A.java", 'class A { @PostMapping("/orders") private int add(int x){return x<0?0:x;} }')
        self.put("Q.cs", "class Q { private static int F(int x){if(x<0)return 0;return x;} }")
        self.put("r.py", "def f(x):\n return x\n")
        funcs, gaps = self.analyze()
        self.assertFalse(gaps, gaps)
        by_name = {f["name"]: f for f in funcs.values()}
        self.assertEqual(set(by_name), {"send", "add", "F", "f"})
        self.assertIn(by_name["add"]["id"], by_name["send"]["steps"][-1].get("remote", []))
        for name in ("F", "add"):
            self.assertEqual(len(list(walks(block(by_name[name]["steps"]), 3))), 2)

    def test_bad_source_and_unsupported_file(self):
        self.put("a.py", "def invalid(")
        self.put("b.go", "package pkg")
        _, gaps = self.analyze()
        self.assertEqual({k for k, _ in gaps}, {"a.py", "b.go"})

    def test_expression_language_disallows_execution(self):
        for expr in ("__import__('os')", "(1).__class__", "open('x')", "[x for x in y]"):
            with self.assertRaises(ValueError):
                evaluate(expr, {})
        self.assertEqual(evaluate("a - 10 if a >= 100 else a", {"a": 101}), 91)


class Commands(Project):
    def test_native_assertion_mutations(self):
        self.put(
            "Count.java", "public class Count {public static int count(int x){if(x>=1)return 2;return 0;}}"
        )
        self.put(
            "CountTest.java",
            "public class CountTest { public static void testBoundary(){assert Count.count(1)==2;} }",
        )
        self.put("Score.cs", "class Score {public static int Points(int n){if(n>=1)return 2;return 0;}}")
        self.put(
            "ScoreTests.cs",
            "class AssertionException:Exception {} class ScoreTests {public static void TestOne(){if(Score.Points(1)!=2)throw new AssertionException();}}",
        )
        self.put("age.ts", "export function legal(n:number){if(n>=1)return 2;return 0;}")
        self.put(
            "age.test.ts",
            "import test from 'node:test';import assert from 'node:assert';import {legal} from './age.ts';test('one',()=>assert.strictEqual(legal(1),2));",
        )
        self.put(
            "verify-logic.json",
            dict(
                rules=[
                    dict(target=k, text="boundary", expect="2 if " + v + ">=1 else 0")
                    for k, v in [
                        ("Count.java::count", "x"),
                        ("Score.cs::Points", "n"),
                        ("age.ts::legal", "n"),
                    ]
                ]
            ),
        )
        r = self.cli(mode=os.environ.get("VLC_TEST_EXECUTOR", "local"))
        found = {f["name"]: f["mutation"] for f in read(self.target() / "functions.json").values()}
        self.assertEqual(r["metrics"]["mutation"], dict(hit=3, total=3), found)

    def test_runtime_path_feedback_and_control_flow(self):
        self.put(
            "loops.py",
            """def spin(n: int):
    while n > 0:
        n -= 1
    return n

def choose(k: int):
    match k:
        case 0: return 1
        case _: return 2

def recover(x: int):
    try:
        return 1 // x
    except ZeroDivisionError:
        return 0
    finally:
        x=0
""",
        )
        r = self.cli()
        self.assertEqual(r["metrics"]["functions"]["hit"], 3)
        c = read(Path(r["coverage"]))
        rows = {f["name"]: f for f in c["functions"]}
        self.assertEqual(rows["spin"]["paths"]["path"]["HIT"], 4)
        self.assertEqual(rows["choose"]["paths"]["path"]["HIT"], 2)
        self.assertEqual(rows["recover"]["paths"]["path"]["HIT"], 2)
        self.assertIn("UNVERIFIED", rows["spin"]["states"])

    def test_conflicting_expectations_never_confirm_bug(self):
        self.one()
        self.put(
            "verify-logic.json",
            {
                "rules": [
                    {"target": "app.py::calc", "text": "one", "expect": "0"},
                    {"target": "app.py::calc", "text": "two", "expect": "1"},
                ]
            },
        )
        r = self.cli()
        self.assertEqual(r["questions"], 1)
        self.assertNotIn("CONFIRMED", r["counts"])

    def test_unapproved_inference_is_only_a_question(self):
        self.put("warehouse.py", "def receive(initial,units,first,second):return [initial+2*units,2]\n")
        self.put("rules.md", "同一收貨編號只入庫一次。")
        r = self.cli()
        self.assertNotIn("CONFIRMED", r["counts"])
        self.assertEqual(r["metrics"]["basis"], dict(hit=0, total=1))
        q = read(self.target() / "questions.json")[0]
        case = q["observations"][0]
        self.assertEqual(case["hypotheses"][0]["expected"], [8, 1])
        self.assertEqual(case["actual"], [11, 2])
        response = self.base / "reply.json"
        save(response, {q["id"]: q["suggestions"]})
        self.cli("resolve", "--file", str(response), codes=(1,))

    def test_js_to_python_loopback(self):
        self.put(
            "api.py",
            """class Router:
    def post(self,path):
        return lambda handler:handler

app=Router()

@app.post("/price")
def price(x: int):
    if x>0: return 5
    return 0
""",
        )
        self.put(
            "buyer.ts",
            """export async function submit(x:number) {
            const r=await fetch("/price",{method:"POST",body:JSON.stringify({x})});
            return await r.json();
        }""",
        )
        index = inspect_tree(self.root)
        funcs, _ = self.analyze()
        key = next(k for k, f in funcs.items() if f["name"] == "submit")
        target = next(k for k, f in funcs.items() if f["name"] == "price")
        cases = {key + "/1": [1], key + "/2": [0]}
        rows = run_cases(
            self.root, index, funcs, cases, "js", os.environ.get("VLC_TEST_EXECUTOR", "local"), 90
        )
        self.assertEqual([x.get("actual") for x in rows.values()], [5, 0], rows)
        self.assertIn(">" + target, rows[key + "/1"]["trace"])

    def test_partial_rule_is_measured_per_path(self):
        self.one()
        self.put(
            "verify-logic.json",
            dict(rules=[dict(target="app.py::calc", text="floor", when="x <= 2", expect="0")]),
        )
        r = self.cli()
        self.assertEqual(r["metrics"]["paths"], dict(hit=2, total=2))
        self.assertEqual(r["metrics"]["rules"], dict(hit=1, total=1))
        self.assertEqual(r["metrics"]["basis"], dict(hit=1, total=2))
        self.assertEqual(r["questions"], 1)

    def test_auto_confirm_replay_coverage_and_no_project_mutation(self):
        self.one()
        self.rule("x - 3 if x > 2 else 0")
        before = inspect_tree(self.root)
        r = self.cli(codes=(1,))
        c = read(Path(r["coverage"]))
        self.assertEqual(c["metrics"]["paths"], dict(hit=2, total=2))
        self.assertGreaterEqual(c["functions"][0]["proofs"], 1)
        self.assertEqual(self.cli("coverage"), r)
        self.assertEqual(self.cli("status", "--full"), r)
        self.assertEqual(self.cli("replay", "--full", "--check", "calc", codes=(0,))["state"], "REPRODUCED")
        self.assertEqual(inspect_tree(self.root), before)
        (self.target() / "REPORT.md").write_text("changed")
        self.assertIn("reason", self.cli("coverage", codes=(2,)))

    def test_resolve_rejects_stale_decision_and_reuses_approval(self):
        self.one()
        r = self.cli()
        self.assertEqual(r["questions"], 1)
        question = read(self.target() / "questions.json")[0]["id"]
        decision = self.base / "answer.json"
        save(decision, {question: [dict(text="核定", expect="x-3 if x>2 else 0")]})
        resolved = self.cli("resolve", "--file", str(decision), codes=(1,))
        self.assertEqual(resolved["questions"], 0)
        self.assertEqual(self.cli("full", "--incremental")["reused"], 1)
        self.put("app.py", "def calc(x:int):return x\n")
        self.assertIn("reason", self.cli("resolve", "--file", str(decision), codes=(2,)))
        self.assertEqual(self.cli("full", "--incremental")["questions"], 1)

    def test_paused_resume_fresh_and_incremental(self):
        self.one()
        self.put("lib.py", "def g(y: int):return y+1\n")
        p = self.cli("full", "--max-batches", "1")
        self.assertEqual(p["state"], "PAUSED", p)
        self.assertEqual(p["progress_notice"].splitlines()[0], "【Verify Code Logic｜04 實跑｜已暫停】")
        self.assertNotIn("進行中", p["progress_notice"])
        self.assertIn("已暫停", p["progress_notice"].splitlines()[1])
        self.assertIn(p["run"], p["progress_notice"])
        self.assertIn("full --resume", p["progress_notice"])
        self.assertIn(str(p["observed"]), p["progress_notice"])
        self.assertIsNone(p["metrics"]["paths"]["total"])
        r = self.cli("full", "--resume")
        self.assertEqual(r["run"], p["run"])
        self.assertNotIn("｜已暫停】", r["progress_notice"])
        self.assertIn("續跑", r["progress_notice"])
        self.assertIn(r["run"], r["progress_notice"])
        self.assertNotIn("progress_notice", self.cli("full", "--resume"))
        self.assertNotIn("progress_notice", self.cli("coverage"))
        fresh = self.cli("full")
        self.assertNotIn("progress_notice", fresh)
        self.assertEqual((r["counts"], r["metrics"]), (fresh["counts"], fresh["metrics"]))
        self.put("app.py", "def calc(x: int): return x * 2\n")
        self.assertIn("reason", self.cli("full", "--resume", codes=(2,)))
        self.assertEqual(self.cli("full", "--incremental")["reused"], 1)

    def test_missing_container_never_falls_back(self):
        self.one()
        with patch("executor.invoke", side_effect=FileNotFoundError("docker not found")) as p:
            result = self.cli(mode="docker", codes=(2,))
            self.assertEqual(result["metrics"]["functions"]["hit"], 0)
            self.assertTrue(all(c.args[2] == "docker" for c in p.call_args_list))

    def test_mutation_survives_then_is_detected(self):
        self.one()
        self.rule("x - 2 if x>2 else 0")
        self.put("app.py", "def calc(x: int):\n if x >= 2:return 1\n return 0\n")
        self.rule("1 if x>=2 else 0")
        for case, state in (("3", "GAP"), ("2", "DETECTED")):
            self.put(
                "test_app.py",
                "import unittest\nfrom app import calc\nclass T(unittest.TestCase):\n def test_a(self):self.assertEqual(calc("
                + case
                + "),1)\n",
            )
            result = self.cli()
            f = next(iter(read(self.target() / "functions.json").values()))
            self.assertEqual(f["mutation"]["state"], state, f["mutation"])
            self.assertEqual(result["metrics"]["mutation"]["hit"], int(state == "DETECTED"))

    def test_original_full_demo_without_handwritten_ledger(self):
        shutil.copytree(SKILL / "assets/full", self.root, dirs_exist_ok=True)
        r = self.cli(codes=(1,))
        self.assertEqual(r["counts"]["CONFIRMED"], 2)
        for k, n in [
            ("functions", 7),
            ("branches", 16),
            ("paths", 16),
            ("flows", 5),
            ("rules", 7),
            ("basis", 16),
        ]:
            self.assertEqual(r["metrics"][k], dict(hit=n, total=n), k)
        self.assertEqual(r["metrics"]["mutation"], dict(hit=0, total=1))
        self.assertTrue(
            any(
                s["args"] == [100, True] and s["repeat"] == 91
                for s in read(self.target() / "counterexamples.json")
            )
        )


if __name__ == "__main__":
    unittest.main()
