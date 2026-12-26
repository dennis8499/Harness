"""2.2 acceptance fixtures. Each negative control removes one kind of evidence."""

import sys
import subprocess
from unittest.mock import patch
from pathlib import Path

from test_full import Project
from catalog import read, save


class Gates(Project):
    def price(self):
        self.put("price.py", "def fee(n:int):\n if n>=100: return n-10\n return n\n")
        self.put(
            "test_price.py",
            """import unittest
from price import fee
class T(unittest.TestCase):
 def test_edge(self):
    self.assertEqual(fee(99),99)
    self.assertEqual(fee(100),90)
""",
        )
        self.put(
            "verify-logic.json",
            dict(rules=[dict(target="price.py::fee", text="discount", expect="n-10 if n>=100 else n")]),
        )

    def test_fee_evidence_and_negative_controls(self):
        self.price()
        self.assertEqual(self.cli(codes=(0,))["state"], "MATCH")
        record = self.cli("coverage", "--blockers", "--hotspots")
        self.assertEqual(len(record["assessments"]), 4)
        self.assertTrue(all(x["passed"] for x in record["assessments"].values()))
        self.assertFalse(record["blockers"])
        self.put("price.py", "def fee(n:int):\n if n>=100: return n-9\n return n\n")
        self.assertEqual(self.cli(codes=(1,))["state"], "CONFIRMED")
        self.price()
        self.put("verify-logic.json", dict(rules=[]))
        self.assertEqual(self.cli()["questions"], 1)
        self.price()
        self.put(
            "test_price.py",
            (self.root / "test_price.py").read_text().split("self.assertEqual(fee(100)")[0],
        )
        self.assertEqual(self.cli(codes=(3,))["state"], "GAP")
        self.assertTrue(self.cli("coverage", "--blockers")["blockers"])
        with patch("measure.run_cases", side_effect=ValueError("broken trace")):
            self.assertEqual(self.cli(codes=(2,))["state"], "UNVERIFIED")

    def entries(self):
        return {f["name"]: f for f in read(self.target() / "coverage.json")["functions"]}

    def test_preview_explicit_group_and_conflicts(self):
        self.put("m.py", "def first(n:int):return n+1\ndef second(qty:int):return qty+1\n")
        self.cli()
        q = read(self.target() / "questions.json")
        path = self.base / "policy.json"
        group = dict(
            unit="TWD",
            source="Approved example 2",
            rules=[dict(text="extra", when="True", expect="x+1")],
            targets=[dict(id=x["id"], unit="TWD", map={"x": x["inputs"][0]}) for x in q],
        )
        self.assertEqual(len(q), 2)
        old = (self.work / "latest-full.json").read_bytes()
        save(path, dict(groups=[group]))
        r = self.cli("resolve", "--preview", "--file", str(path), codes=(0,))
        self.assertEqual([x["rules"][0]["expect"] for x in r["targets"]], ["n + 1", "qty + 1"])
        self.assertEqual((self.work / "latest-full.json").read_bytes(), old)
        self.assertFalse((self.work / "decisions.json").exists())
        group["targets"][0]["unit"] = "USD"
        save(path, dict(groups=[group]))
        self.assertIn("單位", self.cli("resolve", "--preview", "--file", str(path), codes=(2,))["reason"])
        group["targets"][0]["unit"] = "TWD"
        group["rules"].append(dict(text="conflicting", when="True", expect="x+2"))
        save(path, dict(groups=[group]))
        self.assertEqual(
            len(self.cli("resolve", "--preview", "--file", str(path), codes=(2,))["conflicts"]), 2
        )
        self.assertIn("衝突", self.cli("resolve", "--file", str(path), codes=(2,))["reason"])
        self.assertFalse((self.work / "decisions.json").exists())
        group["rules"].pop()
        save(path, dict(groups=[group]))
        self.assertEqual(self.cli("resolve", "--file", str(path))["questions"], 0)
        self.put("added.py", "def third(n:int):return n+1\n")
        self.assertEqual(self.cli("full", "--incremental")["questions"], 1)

    def test_pure_composition_recheck_missing_contract_and_unknown(self):
        self.put(
            "maths.py",
            "def leaf(x:int):\n if x>=0:return 1\n return 0\n\ndef parent(x:int):\n return leaf(x)+leaf(x)\n",
        )
        self.put(
            "test_maths.py",
            """import unittest
from maths import parent as amount
class T(unittest.TestCase):
 def test_group(self):
    self.assertEqual(amount(0),2)
    self.assertEqual(amount(-1),0)
""",
        )
        rules = [
            dict(target="maths.py::" + n, expect=str(i) + " if x>=0 else 0", text=n)
            for i, n in enumerate(["leaf", "parent"], 1)
        ]
        self.put("verify-logic.json", {"rules": rules})
        self.assertEqual(self.cli()["state"], "MATCH", self.entries())
        f = self.entries()["parent"]
        self.assertEqual(f["paths"]["flow"], dict(HIT=2, PROVEN=2, OPEN=0))
        self.assertTrue(f["mutation"]["assertions"])
        self.assertEqual(f["mutation"]["state"], "NO_OPERATOR")
        self.assertEqual(
            sum(x["state"] == "PROVEN" for x in self.cli("paths", "--check", "parent")["rows"]), 2
        )
        self.assertGreaterEqual(self.cli("replay", "--full", "--proofs", codes=(0,))["proofs"], 2)
        with patch.object(self.z.Solver, "check", return_value=self.z.unknown):
            self.assertNotEqual(self.cli()["state"], "MATCH")
            self.assertFalse(self.entries()["parent"]["certificate"])
        self.put("verify-logic.json", dict(rules=rules[1:]))
        self.assertNotEqual(self.cli("full", "--incremental")["state"], "MATCH")
        self.assertEqual(self.entries()["parent"]["paths"]["flow"]["OPEN"], 2)

    def test_no_operator_unrelated_assertion_and_equivalence(self):
        self.put("a.py", "def identity(n:int):return n+0\ndef unused(n:int):return n\n")
        self.put(
            "test_a.py",
            """import unittest, a
class T(unittest.TestCase):
 def test_id(self):
    a.unused(6)
    self.assertEqual(getattr(a,"iden"+"tity")(4),4)
""",
        )
        self.put(
            "verify-logic.json",
            dict(
                rules=[
                    dict(target="a.py::" + n, text="identity", expect="n") for n in ("identity", "unused")
                ]
            ),
        )
        self.assertEqual(self.cli()["state"], "GAP")
        self.assertEqual(self.entries()["unused"]["mutation"]["state"], "NO_TEST")
        self.assertEqual(self.entries()["identity"]["mutation"]["state"], "EQUIVALENT")
        self.assertGreater(self.cli("replay", "--full", "--proofs", codes=(0,))["proofs"], 1)

    def test_generated_suite_and_build_failure(self):
        self.price()
        from mutants import suite

        def broken(*a, **kw):
            if len(a) > 3 and a[3]:
                return "UNVERIFIED", []
            return suite(*a, **kw)

        with patch("mutants.suite", side_effect=broken):
            self.assertEqual(self.cli()["state"], "UNVERIFIED")
        self.assertEqual(self.entries()["fee"]["mutation"]["state"], "UNVERIFIED")
        scripts = Path(__file__).resolve().parents[2] / "skills" / "verify-code-logic" / "scripts"
        command = [
            sys.executable,
            "-I",
            "-B",
            "-X",
            "utf8",
            str(self.target() / "generated_tests.py"),
            "--root",
            str(self.root),
            "--executor",
            "local",
            "--scripts",
            str(scripts),
        ]
        r = subprocess.run(command, capture_output=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[:300])
        self.put("price.py", "def fee(n:int):\n if n>=100: return n-9\n return n\n")
        self.assertEqual(subprocess.run(command, capture_output=True, timeout=60).returncode, 1)
        self.assertFalse((self.root / "generated_tests.py").exists())

    def test_environment_offline_unusable_and_src(self):
        import environment
        from catalog import inspect_tree

        self.put("pyproject.toml", '[project]\ndependencies=["lxml==6.1.1","jsonschema","PyMuPDF"]\n')
        self.put(
            "src/app.py",
            "import sys\nsys.path.append('tests')\nfrom helpers import value\ndef read():return value()\n",
        )
        self.put("src/gui.py", "import tkinter\n")
        self.put("tests/helpers.py", "def value():return 42\n")
        index = inspect_tree(self.root)
        entry = "sha256:" + "d" * 64
        with (
            patch.object(environment, "HOME", self.base / "home"),
            patch.object(environment, "build") as build,
            patch.object(environment, "docker") as docker,
        ):
            build.return_value = dict(
                packages={"lxml": ["6.1.1", "d" * 64]}, image=entry, failures=["incompatible PyMuPDF"]
            )
            env = environment.plan(self.root, index)
            self.assertTrue(env["problems"])
            build.assert_not_called()
            self.assertEqual(env["support"], ["tests/helpers.py"])
            self.assertEqual(set(env["requirements"]), {"lxml==6.1.1", "jsonschema", "PyMuPDF"})
            docker.side_effect = ValueError("missing")
            checked = environment.plan(self.root, index, True, True)
            self.assertEqual(checked["system"], ["Tk / _tkinter"])
            self.assertIn("incompatible PyMuPDF", checked["problems"])
            self.assertIn("problem", environment.runtime(checked, "docker"))
            self.assertEqual(environment.runtime(checked, "docker")["image"], environment.IMAGES["py"])
            docker.side_effect = None
            docker.return_value = entry
            self.assertEqual(environment.runtime(checked, "docker"), {"image": entry})
            self.assertEqual(environment.plan(self.root, index)["packages"], checked["packages"])
            self.put("requirements.lock", "--extra-index-url https://example.invalid\n")
            self.assertNotEqual(
                environment.plan(self.root, inspect_tree(self.root))["lock_id"], env["lock_id"]
            )
            self.assertTrue(environment.plan(self.root, inspect_tree(self.root), True)["problems"])
            build.assert_called_once()
        self.cli()
        self.assertGreater(self.entries()["read"]["observed"], 0)
        self.assertNotIn("value", self.entries())

    def test_typed_constructor_file_clock_and_two_markets(self):
        self.put(
            "market.py",
            """class East:
 def __init__(self, fee:int):
    self.fee=fee
 def cost(self,amount:int):
    return amount+self.fee
class West:
 def __init__(self, clock, quote):
    self.clock=clock
    self.quote=quote
 def cost(self,amount:int,*,margin):
    return self.clock.now()+int(self.quote.read_text())+amount+margin
""",
        )
        self.put(
            "verify-logic.json",
            dict(
                fixtures=[
                    dict(
                        target="market.py::West.cost",
                        constructor=[dict(stub={"now": 10}), dict(file="3")],
                        kwargs={"margin": 2},
                        inputs=[[9]],
                    )
                ],
                rules=[
                    dict(target="market.py::East.cost", text="east", expect="amount+1"),
                    dict(
                        target="market.py::West.cost",
                        text="west",
                        expect="amount+15",
                        observe={"calls": {"now": 1}},
                    ),
                ],
            ),
        )
        self.cli()
        data = read(self.target() / "results.json")
        found = {
            f["owner"]: data[k]["samples"]
            for k, f in read(self.target() / "functions.json").items()
            if f["name"] == "cost"
        }
        for name in ("East", "West"):
            self.assertTrue(found[name])
            self.assertTrue(
                all(r.get("checks") and r["checks"][0]["match"] for r in found[name]),
                str(found[name][:1])[:330],
            )
        self.assertIn(24, [r["actual"] for r in found["West"]])
        self.assertFalse((self.root / "synthetic0.txt").exists())

    def test_balanced_yield_nested_lambda_and_non_json_return(self):
        self.put(
            "m.py",
            """from contextlib import contextmanager
def serve(n:int):
 @contextmanager
 def reserve_host():
    try:yield 1
    finally:pass
 with reserve_host() as host:
    return (lambda qty:qty+host)(n)
def opaque():return {1,2}
""",
        )
        self.cli()
        funcs = self.entries()
        key = funcs["reserve_host"]["id"]
        data = read(self.target() / "results.json")
        r = data[funcs["serve"]["id"]]["samples"][0]
        self.assertEqual(r["actual"], 1)
        self.assertNotIn("unverified", r)
        self.assertLess(r["trace"].index("~" + key), r["trace"].index("^" + key))
        self.assertTrue(funcs["reserve_host"]["entry"])
        self.assertGreater(funcs["lambda"]["nested"], 0)
        self.assertEqual(data[funcs["opaque"]["id"]]["samples"][0]["stage"], "encode")
        self.assertIn("UNVERIFIED", funcs["opaque"]["states"])
        self.assertEqual(self.cli("replay", "--full", "--check", "serve")["state"], "REPRODUCED")

    def test_exception_code_and_effect_only_difference(self):
        self.put(
            "app.py",
            """class Refused(ValueError):
 code="DENIED"
def reject(x:int):
 raise Refused()
class Repo:
 def __init__(self, db):self.db=db
 def publish(self,n:int):
    self.db.write(n)
    self.db.write(n)
    return n
""",
        )
        rules = [
            dict(target="app.py::reject", text="denied", raises="Refused", code="DENIED"),
            dict(target="app.py::Repo.publish", text="once", expect="n", observe={"calls": {"write": 1}}),
        ]
        fixtures = [dict(target="app.py::Repo.publish", constructor=[dict(stub={"write": None})])]
        self.put("verify-logic.json", dict(rules=rules, fixtures=fixtures))
        self.assertEqual(self.cli()["state"], "CONFIRMED")
        rows = read(self.target() / "counterexamples.json")
        self.assertEqual(set(r["name"] for r in rows), {"publish"})
        self.assertEqual(rows[0]["effects"]["calls"], dict(write=2))
        self.assertEqual(rows[0]["checks"][0]["expected"], rows[0]["actual"])
        self.assertEqual(len(rows[0]["replicas"]), 2)
        self.assertEqual(self.cli("replay", "--full", codes=(0,))["state"], "REPRODUCED")
        rules[0]["raises"] = "KeyError"
        rules[1]["observe"]["calls"]["write"] = 2
        self.put("verify-logic.json", dict(rules=rules, fixtures=fixtures))
        self.assertEqual(self.cli("full", "--incremental")["state"], "CONFIRMED")
        self.assertEqual(set(r["name"] for r in read(self.target() / "counterexamples.json")), {"reject"})

    def test_rollback_after_second_replacement(self):
        src = """def replace(files):
    original=files.copy()
    try:
        files["a"]="new"
        raise OSError()
    except OSError:
        files.update(original)
        return False
"""
        self.put("write.py", src)
        initial = [{"a": "old", "b": "old"}]
        self.put(
            "verify-logic.json",
            dict(
                rules=[
                    dict(
                        target="write.py::replace",
                        text="rollback",
                        when='files == {"a":"old","b":"old"}',
                        expect="False",
                        observe={"before": initial, "after": initial},
                    )
                ],
                fixtures=[dict(target="write.py::replace", inputs=[initial])],
            ),
        )
        self.cli()
        self.assertFalse(read(self.target() / "counterexamples.json"))
        self.put("write.py", src.replace("files.update(original)", "pass"))
        self.assertEqual(self.cli()["state"], "CONFIRMED")
        item = read(self.target() / "counterexamples.json")[0]
        self.assertEqual(item["effects"]["after"][0]["a"], "new")
        self.assertEqual(item["actual"], False)

    def test_external_inputs_historical_tamper_and_resume(self):
        from catalog import inspect_tree, signature

        self.one()
        funcs, _ = self.analyze()
        key = next(iter(funcs))
        args = [6789]
        source = self.base / "cases.json"
        fixed = dict(
            revision=inspect_tree(self.root)["revision"],
            cases=[[key + "/" + signature(args)[:20], key, "app.py", args, "return"]],
        )
        save(source, fixed)
        self.assertEqual(
            self.cli("full", "--inputs", str(source), "--max-batches", "1")["state"], "PAUSED"
        )
        self.assertTrue(self.cli("full", "--resume")["complete"])
        target = self.target()
        self.assertIn(args, [s["args"] for s in read(target / "results.json")[key]["samples"]])
        self.assertEqual(
            self.cli("coverage", "--legacy", "--legacy-version", "2.1")["state"], "HISTORICAL"
        )
        save(target / "proofs.json", dict(false_proof=True))
        self.assertIn("證據", self.cli("coverage", codes=(2,))["reason"])
        marker = read(self.work / "latest-full.json")
        marker["format"] = 21
        save(self.work / "latest-full.json", marker)
        self.assertIn("歷史", self.cli("full", codes=(2,))["reason"])

    def test_large_group_first_last_and_no_duplicate_coverage(self):
        from test_scaling import NESTED

        self.put("nested.py", NESTED)
        self.cli()
        n = 3
        for _ in range(3):
            n = 3 + 82 * n + 6562 * n**2 + 531442 * n**3
        for group, total in [("path", 538089), ("flow", n)]:
            common = ("--check", "collect", "--group", group, "--limit", "2")
            first = self.cli("paths", *common, codes=(0,))
            self.assertEqual(first["total"], total)
            second = self.cli("paths", *common, "--cursor", first["next_cursor"], codes=(0,))
            tail = first["next_cursor"].split(".")[0] + "." + str(total - 2)
            last = self.cli("paths", *common, "--cursor", tail, codes=(0,))
            self.assertEqual(
                [[r["rank"] for r in page["rows"]] for page in (first, second, last)],
                [[0, 1], [2, 3], [total - 2, total - 1]],
            )
            self.assertIsNone(last["next_cursor"])
            counts = self.entries()["collect"]["paths"][group]
            self.assertEqual(
                sum(counts.get(x, 0) for x in ("HIT", "UNREACHABLE", "PROVEN", "OPEN")), total
            )
            self.assertGreater(counts["OPEN"], 0)

    def test_real_file_failure_and_rollback(self):
        self.put(
            "storage.py",
            """class Storage:
    def __init__(self,a,b):
        self.a=a
        self.b=b
    def save(self):
        before=self.a.read_text()
        self.a.write_text("new")
        try:
            self.b.with_name("missing").replace(self.b)
        except FileNotFoundError:
            self.a.write_text(before)
        return [self.a.read_text(),self.b.read_text()]
""",
        )
        name = "storage.py::Storage.save"
        self.put(
            "verify-logic.json",
            dict(
                fixtures=[dict(target=name, constructor=[dict(file="A"), dict(file="B")])],
                rules=[
                    dict(target=name, text="Both files retain the original values", expect='["A","B"]')
                ],
            ),
        )
        self.cli()
        self.assertFalse(read(self.target() / "counterexamples.json"))
        self.assertGreater(self.entries()["save"]["observed"], 0)
        src = (self.root / "storage.py").read_text("utf8")
        self.put("storage.py", src.replace("self.a.write_text(before)", "pass"))
        self.assertEqual(self.cli("full", "--incremental")["state"], "CONFIRMED")
        self.assertEqual(read(self.target() / "counterexamples.json")[0]["actual"], ["new", "B"])

    def test_bounded_self_call_requires_a_proved_base(self):
        self.put("rec.py", "def settle(x:int):\n if x==0:return 1\n return settle(0)\n")
        self.put(
            "verify-logic.json",
            dict(rules=[dict(target="rec.py::settle", text="always one", expect="1")]),
        )
        self.cli("full", "--recursion-bound", "0")
        self.assertFalse(self.entries()["settle"]["certificate"])
        self.cli("full", "--recursion-bound", "1")
        proof = read(self.target() / "proofs.json")[self.entries()["settle"]["id"]]
        self.assertEqual(proof["recursion_bound"], 1)
        self.assertIn("unreachable", [x["kind"] for x in proof["constraints"]])
        self.put("rec.py", "def settle(x:int):\n if x==0:return 2\n return settle(0)\n")
        self.assertEqual(
            self.cli("full", "--incremental", "--recursion-bound", "1")["state"], "CONFIRMED"
        )
        self.assertFalse(self.entries()["settle"]["certificate"])

    def test_expected_exception_can_pass_and_code_change_revokes_it(self):
        self.put("deny.py", "class Denied(ValueError):code=403\ndef deny():raise Denied()\n")
        self.put(
            "test_deny.py",
            "import unittest,deny\nclass T(unittest.TestCase):\n def test_deny(self):self.assertRaises(deny.Denied,deny.deny)\n",
        )
        self.put(
            "verify-logic.json",
            dict(rules=[dict(target="deny.py::deny", text="forbidden", raises="Denied", code=403)]),
        )
        # The constructor call has no known implementation in this fragment.
        self.assertEqual(self.cli()["state"], "UNVERIFIED")
        self.assertTrue(self.cli("coverage")["assessments"]["business"]["passed"])
        self.assertFalse(self.cli("coverage")["assessments"]["structure"]["passed"])
        self.put("deny.py", "class Denied(ValueError):code=403\ndef deny():raise Denied\n")
        self.assertEqual(self.cli()["state"], "MATCH", self.entries())
        self.put("deny.py", "class Denied(ValueError):code=404\ndef deny():raise Denied\n")
        self.assertEqual(self.cli("full", "--incremental")["state"], "CONFIRMED")
