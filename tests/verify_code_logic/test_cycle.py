"""Integration tests for the v2.3 workflow. All project sources are synthetic."""

import json
import sqlite3
from contextlib import closing
from test_full import Project
from catalog import inspect_tree, read, save, digest
from supplements import native
from vocabulary import view


class Cycle(Project):
    def setup_price(self, incorrect=False):
        self.put(
            "price.py",
            "def fee(n:int):\n if n>=100: return n-" + ("9" if incorrect else "10") + "\n return n\n",
        )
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
        self.put("README.md", "Subtract ten at or above one hundred.\n")
        checks = self.base / "checks"
        save(
            checks / "ledger.json",
            dict(
                version=1,
                adapters={"py": dict(argv=["{python}", "bridge.py"])},
                rules=[
                    dict(
                        id="R",
                        kind="business",
                        text="discount",
                        basis=dict(path="README.md", quote="Subtract ten at or above one hundred."),
                    )
                ],
                checks=[
                    dict(
                        id="fee",
                        rule="R",
                        adapter="py",
                        sources=[dict(path="price.py", quote="def fee(")],
                        tests=[dict(path="test_price.py", quote="self.assertEqual(fee(100),90)")],
                        cases=[dict(args=[99], expect=99), dict(args=[100], expect=90)],
                    )
                ],
            ),
        )
        save(
            checks / "support/bridge.py",
            """import json, sys, price
print(json.dumps([{"id":c["id"],"actual":price.fee(*c["args"])} for c in json.load(sys.stdin)["cases"]]))
""",
        )
        save(
            checks / "model.py",
            '''def fee(n:int) -> int:
    """
    post: __return__ == (n-10 if n>=100 else n)
    """
    return n - (10 if n>99 else 0)
''',
        )
        save(
            checks / "properties.py",
            """from hypothesis import strategies as st
from z3 import Int, If

def expected_fee(n):
    return n if n<100 else n-10

def inputs_fee():
    return st.tuples(st.integers(90,110))

def constraints_fee():
    n=Int("n")
    return {"discount":(n>=100,n-If(n>99,10,0)==n-10,[n])}
""",
        )
        self.manifest = self.base / "evidence.json"
        self.spec = dict(
            version=1,
            language=dict(reviewed=True, items=[], none="technical example"),
            suites=[
                dict(
                    name="pricing",
                    checks="checks",
                    targets=dict(fee=dict(target="price.py::fee", cause="boundary")),
                )
            ],
            causes={"price.py::fee": "boundary"},
        )
        save(self.manifest, self.spec)

    def cycle(self, *extra, executor="local"):
        return self.cli(
            "cycle", "--executor", executor, "--examples", "10", "--evidence", str(self.manifest), *extra
        )

    def reply(self, old, action="approve"):
        response = self.base / "reply.json"
        save(
            response,
            dict(
                id=old["next"]["group"]["id"],
                revision=old["revision"],
                action=action,
                quote="fix the price and regression",
                scope=["price.py", "test_price.py"],
            ),
        )
        return self.cycle("--file", str(response))

    def test_approval_repair_resume_and_strict_scope(self):
        self.setup_price(True)
        before = inspect_tree(self.root)
        run = self.cycle()
        self.assertEqual(run["state"], "WAITING_APPROVAL", run)
        self.assertTrue(any(x["linked"] for x in run["next"]["group"]["witnesses"]), run)
        guidance = run["next"]["guidance"]
        self.assertIn("一般驗證", guidance)
        self.assertIn("只診斷", guidance)
        self.assertIn("勿請求核准", guidance)
        self.assertIn("重現", guidance)
        self.assertIn("兩次", guidance)
        [case] = run["next"]["replay"]
        self.assertEqual(case["target"], "price.py::fee")
        self.assertEqual(case["command"][:3], ["replay", "--full", "--check"])
        replay = self.cli(*case["command"], "--evidence", str(self.manifest))
        self.assertEqual(replay["state"], "REPRODUCED", replay)
        self.assertEqual(replay["supplements"], 1)
        self.assertIn(guidance, (self.work / "CYCLE.md").read_text("utf8"))
        approved = self.reply(run)["next"]
        self.assertEqual(approved["action"], "FIX_APPROVED")
        self.assertNotIn("guidance", approved)
        self.assertNotIn("replay", approved)
        self.assertEqual(before, inspect_tree(self.root))
        self.setup_price()
        targeted = self.cycle("--targeted")
        self.assertEqual(targeted["state"], "REVERIFYING", targeted)
        self.assertEqual(targeted["targeted"][0]["state"], "MATCH", targeted)
        self.assertGreater(targeted["targeted"][0]["controls"], 0)
        done = self.cycle("--resume")
        self.assertEqual(done["state"], "COMPLETED", done)
        self.assertTrue(all(g["passed"] for g in done["gates"].values()))
        self.assertEqual(self.cycle("--resume")["run"], done["run"])
        self.assertEqual(self.cli("replay", "--full", "--evidence", str(self.manifest))["supplements"], 1)
        with closing(sqlite3.connect(self.work / "iteration.sqlite3")) as db:
            d = json.loads(db.execute("select doc from history order by id desc limit 1").fetchone()[0])
            self.assertEqual(d["decisions"][0]["verified"], done["run"])
        self.spec["suites"] = []
        save(self.manifest, self.spec)
        partial = self.cycle()
        self.assertFalse(partial["complete"])
        self.assertEqual(partial["next"]["action"], "REPLAY_ORIGINAL")
        self.assertIn("delta", self.cli("coverage", "--evidence", str(self.manifest), "--delta"))
        self.assertIn("reason", self.cli("coverage"))

    def test_cycle_pause_notice_keeps_the_launch_command(self):
        self.setup_price()
        paused = self.cycle("--max-batches", "1")
        self.assertEqual(paused["state"], "PAUSED")
        self.assertEqual(paused["progress_notice"].splitlines()[0], "【Verify Code Logic｜04 實跑｜已暫停】")
        self.assertIn("cycle --resume", paused["progress_notice"])
        self.assertNotIn("full --resume", paused["progress_notice"])
        resumed = self.cycle("--resume")
        self.assertEqual(resumed["run"], paused["run"])
        self.assertNotIn("｜已暫停】", resumed["progress_notice"])
        self.assertIn("續跑", resumed["progress_notice"])
        self.assertNotIn("progress_notice", self.cycle("--resume"))

    def test_docker_three_engines(self):
        self.setup_price()
        done = self.cycle(executor="docker")
        self.assertTrue(done["complete"], done)
        link = read(self.target() / "supplements.json")["links"][0]
        self.assertTrue(
            all(link["engines"][key]["status"] == "PASS" for key in ("z3", "hypothesis", "crosshair"))
        )

    def test_defer_stale_and_interruption(self):
        self.setup_price(True)
        self.assertEqual(self.cycle("--pause")["state"], "PAUSED")
        old = self.cycle("--resume")
        self.assertTrue(self.reply(old, "defer")["deferred"])
        self.assertNotEqual(self.cycle()["state"], "WAITING_APPROVAL")
        self.put("README.md", "Subtract ten at or above one hundred.\nnew scope")
        self.assertIn("reason", self.reply(old))

    def test_explicit_approval_can_reopen_deferred_group(self):
        self.setup_price(True)
        old = self.cycle()
        self.assertTrue(self.reply(old, "defer")["deferred"])
        result = self.reply(old, "approve")
        self.assertEqual(result["next"]["action"], "FIX_APPROVED", result)
        self.assertFalse(result["deferred"])
        self.assertIn("reason", self.reply(old, "approve"))

    def test_glossary_preview_stale_and_alias(self):
        self.setup_price()
        lang = self.spec["language"] = dict(
            reviewed=True,
            items=[
                dict(
                    id="TERM-price",
                    context="shop",
                    name="Price",
                    definition="after discount",
                    source="README.md",
                    quote="Subtract ten",
                ),
                dict(id="ALIAS-fee", name="Fee", term="TERM-price", source="price.py", quote="def fee("),
            ],
        )
        save(self.manifest, self.spec)
        v = self.cli("glossary", "--evidence", str(self.manifest))
        self.assertEqual(self.cycle()["state"], "WAITING_DECISION")
        self.assertEqual(len(v["questions"]), 2)
        f = self.base / "answer.json"
        save(
            f,
            dict(
                language=dict(
                    revision=v["revision"],
                    answers={q["id"]: dict(choice="A", quote="yes") for q in v["questions"]},
                )
            ),
        )
        args = ("resolve", "--file", str(f), "--evidence", str(self.manifest))
        self.assertEqual(self.cli(*args, "--preview")["state"], "READY")
        self.assertFalse((self.work / "language-answers.json").exists())
        self.assertEqual(self.cli(*args)["state"], "READY")
        lang["items"][0]["definition"] = "before discount"
        save(self.manifest, self.spec)
        self.assertEqual(len(self.cli("glossary", "--evidence", str(self.manifest))["questions"]), 2)
        self.assertIn("reason", self.cli(*args))
        self.assertFalse((self.root / ".harness").exists())

    def test_native_lower_bound_no_union_or_old_receipt(self):
        index = inspect_tree(self.root)
        files = {}
        for name, n in [("a", 2), ("b", 3)]:
            p = self.base / (name + ".xml")
            save(
                p,
                f'<coverage><class filename="foo.cs"><lines><line number="2" branch="true" condition-coverage="({n}/4)" /></lines></class></coverage>',
            )
            files[p.name] = digest(p.read_bytes())
        item = dict(name="native", files=files, revision=index["revision"])
        row = native(item, self.base, index)
        self.assertEqual((row["at_least"], row["branches"]), (3, 4))
        item["revision"] = "stale"
        with self.assertRaises(ValueError):
            native(item, self.base, index)

    def test_esm_exports_dispatch_and_crlf(self):
        self.put("entry.mjs", "export function add(n) {\r\n  return n+2;\r\n}\r\n")
        self.cli()
        f = read(self.target() / "functions.json")
        [key] = [k for k, x in f.items() if x["name"] == "add"]
        rows = read(self.target() / "results.json")[key]["samples"]
        self.assertTrue(
            any("actual" in r and r["actual"] == r["args"][0] + 2 for r in rows if type(r["args"][0]) == int),
            rows[:2],
        )

    def test_inline_rule_revision_and_revocation(self):
        self.one()
        self.put(
            "README.md", '@verify {"text":"subtract","target":"app.py::calc","expect":"x-2 if x>2 else 0"}\n'
        )
        run = self.cli()
        self.assertIn("run", run)
        self.put("README.md", "A plain text file.\n")
        self.cli("full", "--incremental")
        [q] = read(self.target() / "questions.json")
        answer = self.base / "answers.json"
        save(answer, {q["id"]: [dict(text="threshold", expect="x-2 if x>2 else 0")]})
        self.cli("resolve", "--file", str(answer))
        [f] = read(self.target() / "coverage.json")["functions"]
        self.assertEqual(f["rule_evidence"][0]["decision"], q["id"])
        change = dict(
            id=q["id"],
            operation="replace",
            previous=f["decision_stamp"],
            rules=[dict(text="new", expect="x")],
        )
        save(answer, dict(changes=[change]))
        self.assertEqual(self.cli("resolve", "--file", str(answer), "--preview")["state"], "PREVIEW")
        self.assertEqual(self.cli("resolve", "--file", str(answer))["state"], "CONFIRMED")
        self.assertIn("reason", self.cli("resolve", "--file", str(answer), "--preview"))
        [row] = read(self.target() / "coverage.json")["functions"]
        save(answer, dict(changes=[dict(id=q["id"], operation="revoke", previous=row["decision_stamp"])]))
        self.assertEqual(self.cli("resolve", "--file", str(answer))["questions"], 1)

    def test_missing_git_and_dotnet_preflight(self):
        self.put(
            "A.csproj",
            '<Project><PropertyGroup><UseWPF>true</UseWPF></PropertyGroup><ItemGroup><PackageReference Include="Demo" Version="1.2.3" /></ItemGroup></Project>',
        )
        self.put(
            "app.py",
            'import subprocess\ndef git_version():\n return subprocess.check_output(["git","--version"]).decode()\n',
        )
        from unittest.mock import patch

        with patch("environment.docker", side_effect=OSError("absent")):
            env = self.cli("prepare")["environment"]
        self.assertEqual(env["requirements_by_runtime"]["git"], "unavailable")
        self.assertTrue(env["requirements_by_runtime"]["dotnet"]["A.csproj"]["desktop"])
        self.assertIn("NuGet", str(env["system"]))
        self.cli("full", mode="docker")
        rows = read(self.target() / "results.json")
        samples = [s for x in rows.values() for s in x["samples"]]
        self.assertTrue(
            any("missing executable git" in s.get("unverified", "") for s in samples), samples[:1]
        )
        self.assertFalse(read(self.target() / "counterexamples.json"))

    def test_same_arguments_different_constructor_and_replay(self):
        self.put(
            "offset.py",
            "class Cost:\r\n def __init__(self,base): self.base=base\r\n def fee(self,n:int): return n+self.base\r\n",
        )
        self.put(
            "verify-logic.json",
            dict(
                fixtures=[
                    dict(
                        target="offset.py::Cost.fee",
                        constructor=[0],
                        inputs=[dict(args=[1], constructor=[2]), dict(args=[1], constructor=[3])],
                    )
                ]
            ),
        )
        self.cli()
        samples = [
            s for r in read(self.target() / "results.json").values() for s in r["samples"] if s.get("variant")
        ]
        self.assertEqual(sorted(s["actual"] for s in samples), [3, 4])
        self.assertEqual(self.cli("replay", "--full", "--check", "fee")["state"], "REPRODUCED")

    def test_only_tests_changed_reuses_paths_and_rejects_green_without_assertions(self):
        self.setup_price()
        self.assertEqual(self.cli()["state"], "MATCH")
        self.put("test_price.py", "from price import fee\ndef test_call(): fee(99)\n")
        c = self.cli("full", "--incremental")
        self.assertEqual(c["reused"], 1)
        self.assertFalse(c["assessments"]["tests"]["passed"])
        self.assertEqual(self.cli("coverage", "--delta")["delta"]["rechecked"], 0)
        legacy = self.cli("coverage", "--legacy", "--legacy-version", "2.2", "--candidates")
        self.assertFalse(legacy["verified"])
        self.assertTrue(legacy["inputs"]["cases"])
        self.assertTrue(legacy["decisions"])
        self.assertIn("reason", self.cli("coverage", "--candidates"))

    def test_retry_timeout_halves_batch(self):
        from unittest.mock import patch
        from measure import run_batch
        import subprocess

        def timed(*args, **kwargs):
            group = args[3]
            if len(group) > 1 or "a/b" in group:
                raise subprocess.TimeoutExpired("runner", 1)
            return {k: dict(args=v, unverified="isolated") for k, v in group.items()}

        with patch("measure.run_cases", side_effect=timed):
            rows = run_batch(
                (None, None, {}, dict(executor="docker", timeout=1)), {"a/b": [], "c/d": []}, "py"
            )
        self.assertIn("逾時", rows["a/b"]["unverified"])
        self.assertEqual(rows["c/d"]["unverified"], "isolated")

    def test_validated_project_v6_requires_publication_and_digest(self):
        from vocabulary import identity

        term = dict(id="TERM-b", name="Bill", context="billing", definition="invoice", source="project")
        proof = dict(
            digest=identity(term, {term["id"]: term}),
            work="ok",
            choice="A",
            revision="r1",
            quote="yes",
            question="Q-UL-TERM-b-abc",
        )
        project = dict(version=6, entries=[dict(item=term, approval=proof)])
        language = dict(reviewed=True, items=["TERM-b"])
        self.put(".harness/ubiquitous-language.json", project)
        with self.assertRaises(ValueError):
            view(self.root, language, {})
        project["publication"] = dict(quote="同意更新專案詞彙表")
        self.put(".harness/ubiquitous-language.json", project)
        self.assertEqual(view(self.root, language, {})["state"], "READY")
        term["definition"] = "altered"
        self.put(".harness/ubiquitous-language.json", project)
        with self.assertRaises(ValueError):
            view(self.root, language, {})

    def test_handoff_keeps_original_scope_and_does_not_spin(self):
        self.setup_price()
        self.spec["suites"] = []
        save(self.manifest, self.spec)
        result = self.cycle()
        self.assertEqual(result["next"]["action"], "MODEL_AND_REPLAY")
        reply = self.base / "block.json"
        save(
            reply,
            dict(
                action="blocked",
                revision=result["revision"],
                key=result["next"]["key"],
                quote="no model",
                solution="add pricing model",
            ),
        )
        self.assertEqual(self.cycle("--file", str(reply))["state"], "BLOCKED")
        self.assertEqual(self.cycle("--resume")["run"], result["run"])
        self.put("price.py", "def another(n:int): return n\n")
        next_round = self.cycle("--resume")
        self.assertFalse(next_round["complete"])
        self.assertEqual(next_round["next"]["action"], "RESTORE_SCOPE")

    def test_grouped_targets_automatic_original_recheck_and_second_decision(self):
        self.setup_price(True)

        def extra(price):
            self.put("second.py", f"def total(n:int):\n if n>=100: return n-{price}\n return n\n")
            self.put("third.py", "def independent(n:int): return n+3\n")
            self.put(
                "verify-logic.json",
                dict(
                    rules=[
                        dict(target="price.py::fee", text="discount", expect="n-10 if n>=100 else n"),
                        dict(target="second.py::total", text="discount", expect="n-10 if n>=100 else n"),
                        dict(target="third.py::independent", text="add", expect="n+4"),
                    ]
                ),
            )
            self.spec["causes"]["second.py::total"] = "boundary"
            save(self.manifest, self.spec)

        extra(9)
        old = self.cycle()
        group = old["next"]["group"]
        self.assertEqual(set(group["files"]), {"price.py", "second.py"})
        self.assertIn("reason", self.reply(old))
        f = self.base / "reply.json"
        save(
            f,
            dict(
                id=group["id"],
                revision=old["revision"],
                action="approve",
                quote="fix both",
                scope=["price.py", "second.py", "test_price.py"],
            ),
        )
        self.assertEqual(self.cycle("--file", str(f))["state"], "REVERIFYING")
        self.setup_price()
        extra(10)
        next_round = self.cycle("--resume")
        self.assertEqual(next_round["targeted"][0]["state"], "MATCH")
        self.assertEqual(next_round["state"], "WAITING_APPROVAL")
        self.assertEqual(next_round["next"]["group"]["files"], ["third.py"])
        self.assertFalse(next_round["complete"])

    def test_incremental_link_reuse_and_modified_adapter_fail_closed(self):
        self.setup_price()
        flags = ("--examples", "10", "--evidence", str(self.manifest))
        output = self.cli("full", *flags)
        self.assertEqual(output["state"], "MATCH", output)
        self.cli("full", "--incremental", *flags)
        self.assertTrue(read(self.target() / "supplements.json")["links"][0]["reused"])
        self.assertIn("reason", self.cli("full", "--incremental"))
        save(self.base / "checks/support/bridge.py", "raise SystemExit(2)\n")
        self.assertIn("reason", self.cli("coverage", "--evidence", str(self.manifest)))
        self.assertEqual(self.cli("full", "--incremental", *flags)["state"], "UNVERIFIED")
        self.assertFalse(read(self.target() / "supplements.json")["links"][0]["reused"])

    def test_wrong_same_file_target_never_receives_business_credit(self):
        self.setup_price()
        self.put("price.py", "def fee(n:int): return n\n\ndef shipping(n:int): return n\n")
        self.spec["suites"][0]["targets"]["fee"]["target"] = "price.py::shipping"
        save(self.manifest, self.spec)
        self.assertEqual(self.cycle()["state"], "BLOCKED")
        self.assertFalse((self.work / "latest-full.json").is_file())

    def test_docker_build_and_adapter_share_only_the_disposable_copy(self):
        from product import ISOLATION, observe

        self.put("price.py", "def fee(n): return n+1\n")
        checks = self.base / "checks"
        save(
            checks / "support/bridge.py",
            """import json, sys, price
assert open("artifact").read()=="priced"
print(json.dumps([{"id":c["id"],"actual":price.fee(*c["args"])} for c in json.load(sys.stdin)["cases"]]))
""",
        )
        adapter = dict(
            argv=["{python}", "bridge.py"],
            build=["{python}", "-c", "print('build');open('artifact','w').write('priced')"],
        )
        token = ISOLATION.set("docker")
        try:
            result = observe(
                self.root, inspect_tree(self.root), checks, adapter, dict(id="fee"), [dict(args=[3])], 60
            )
            self.assertEqual(result, [4])
            self.assertFalse((self.root / "artifact").exists())
        finally:
            ISOLATION.reset(token)
