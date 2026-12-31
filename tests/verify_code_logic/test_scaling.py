"""2.1 regressions for scheduling, grammar equivalence and evidence isolation."""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from test_full import Project, SKILL
import report
from catalog import inspect_tree, read, save
from executor import run_cases
from flow import block, expand, local_trace, parse_files, walks
from languages import Languages, compile_graph
from paths import hits, languages, tasks
from scheduler import product_size, writer

NESTED = """
def collect(value):
    result = []
    if isinstance(value, dict):
        for key, child in value.items():
            if key == "date":
                values = child if isinstance(child, list) else [child]
                for item in values:
                    if isinstance(item, str):
                        try:
                            int(item)
                        except ValueError:
                            continue
                        result.append(item)
            result.extend(collect(child))
    elif isinstance(value, list):
        for child in value:
            result.extend(collect(child))
    return result

def wrapper(v):
    return collect(v)
"""


class RuleLookupCost(unittest.TestCase):
    def test_windows_python_transfer_uses_one_fresh_read_only_source(self):
        import executor
        import tarfile

        with tempfile.TemporaryDirectory() as folder, patch.object(executor, "os") as platform:
            platform.name = "nt"
            root = Path(folder).resolve()
            for i in range(126):
                (root / f"{i}.py").write_bytes(b"hello\r\n")
            dot = root / ".hidden"
            dot.write_bytes(b"one")
            with executor.docker_input(root, "py") as (source, _):
                self.assertEqual(source, root)
            (root / "資料 1.py").write_bytes(b"\xef\xbb\xbf\n\x00")
            for language in ("js", "cs", "java"):
                with executor.docker_input(root, language) as (source, _):
                    self.assertEqual(source, root)
            for content in (b"first", b"changed"):
                dot.write_bytes(content)
                with executor.docker_input(root, "py") as (source, command):
                    self.assertNotEqual(source, root)
                    self.assertIn("/src/input.tar.gz", command)
                    self.assertEqual([p.name for p in source.iterdir()], ["input.tar.gz"])
                    with tarfile.open(source / "input.tar.gz", "r:gz") as archive:
                        actual = {p.name: archive.extractfile(p).read() for p in archive.getmembers()}
                    self.assertEqual(actual, {p.name: p.read_bytes() for p in root.iterdir()})
                self.assertFalse(source.exists())
            platform.name = "posix"
            with executor.docker_input(root, "py") as (source, command):
                self.assertNotIn("tar", command)
                self.assertEqual((source / ".hidden").read_bytes(), b"changed")

    @unittest.skipUnless(os.name == "posix", "POSIX bind mounts")
    def test_docker_bind_preserves_private_source_and_cleans_up(self):
        import executor

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            save(root / "nested" / "case.json", {"count": 3})
            (root / "nested").chmod(0o700)
            tool = root / "tool"
            tool.write_bytes(b"demo")
            tool.chmod(0o700)
            def snapshot():
                return {p: (p.stat().st_mode, p.read_bytes() if p.is_file() else None)
                        for p in (root, *root.rglob("*"))}
            before = snapshot()
            with executor.docker_input(root, "py") as (source, _):
                self.assertNotEqual(source, root)
                self.assertEqual(source.parent.stat().st_mode & 0o077, 0)
                for path in (source, source / "nested", source / "tool"):
                    self.assertEqual(path.stat().st_mode & 0o007, 0o005)
                self.assertEqual((source / "nested/case.json").stat().st_mode & 0o007, 0o004)
                self.assertEqual(read(source / "nested/case.json"), {"count": 3})
                args, _ = executor.docker_prefix(source)
                self.assertIn("--user=65534:65534", args)
                self.assertIn(f"type=bind,src={source},dst=/src,readonly", args)
                self.assertIn("--cap-drop=ALL", args)
            self.assertFalse(source.parent.exists())
            self.assertEqual(before, snapshot())

    @unittest.skipUnless(os.name == "posix", "POSIX bind mounts")
    def test_docker_bind_refuses_links_and_special_files(self):
        from docker_mount import readable_source
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            target = root / "original"
            target.write_bytes(b"private")
            entry = root / "alias"
            entry.symlink_to(target)
            for kind in ("link", "fifo"):
                with self.subTest(kind=kind), self.assertRaises(ValueError), readable_source(root):
                    self.fail("Unsupported file was shared")
                entry.unlink()
                if kind == "link":
                    os.mkfifo(entry)

    def test_fingerprint_rows_are_byte_equivalent_and_expire_with_the_input(self):
        import catalog
        import complete
        fields = ["工具\n版本", {"name": "x", "test": None}]
        for rows in ([], [("商品", {"x": [1, True, None]})], ["\n]\\n", 4, [], {}]):
            block = b",\n".join(catalog.encoded_row(row) for row in rows)
            self.assertEqual(catalog.signature_with_rows(fields, block, b"", block),
                             catalog.signature([*fields, rows, [], rows]))
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "a.py").write_text("def a():return 1\n", encoding="utf8")
            (root / "b.py").write_text("from a import a\ndef b():return a()\n", encoding="utf8")
            index = inspect_tree(root)
            funcs, _ = parse_files(index, root)
            f = next(x for x in funcs.values() if x["name"] == "b")
            items = ("rules", "fixture", "steps", "limits", "suggestions", "contracts")
            expected = catalog.signature(["tool", {},
                [(p, index["files"][p]["sha256"]) for p in sorted(index["files"])],
                [(k, {name: funcs[k].get(name) for name in items}) for k in sorted(funcs)]])
            rows = complete.fingerprint_rows(index, funcs)
            self.assertEqual(complete.fingerprint(index, funcs, f, {}, "tool", rows=rows), expected)
            f["limits"] = [64]
            self.assertNotEqual(complete.fingerprint(index, funcs, f, {}, "tool"), expected)

    def test_large_batch_reuses_only_unchanged_instrumentation(self):
        import executor
        with tempfile.TemporaryDirectory() as folder, patch.object(executor, "_sources", {}):
            base = Path(folder).resolve()
            root = base / "src"
            root.mkdir()
            for i in range(130):
                (root / f"m{i}.py").write_text(f"def value{i}():return {i}\n", encoding="utf8")
            index = inspect_tree(root)
            funcs, _ = parse_files(index, root)
            with patch.object(executor, "trace_source", side_effect=lambda text, *_: text) as trace:
                for i in range(2):
                    executor.stage(base / str(i), root, index, funcs, {}, "py", True)
                self.assertEqual(trace.call_count, 130)
                executor.stage(base / "changed", root, index, funcs, {}, "py", True,
                               mutation=("m1.py", 0, 0, "# mutant\n"))
                self.assertEqual(trace.call_count, 131)
                self.assertTrue((base / "changed/m1.py").read_text("utf8").startswith("# mutant"))
                (root / "m1.py").write_text("pass\n", encoding="utf8")
                with self.assertRaisesRegex(ValueError, "產品來源已變動"):
                    executor.stage(base / "stale", root, index, funcs, {}, "py", True)

    def test_hints_are_encoded_once_per_template_set_without_changing_decisions(self):
        import catalog
        import contracts

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "guide.md").write_text("狀態 測試\n" * 20 + "權限\n", encoding="utf8")
            (root / "app.py").write_text("".join(
                f"def check{i}(x):return x\n" for i in range(40)), encoding="utf8")
            index = inspect_tree(root)
            funcs, gaps = parse_files(index, root, include_modules=True)
            self.assertFalse(gaps)
            for i, f in enumerate(funcs.values()):
                f["templates"] = [["狀態機", "權限與身分"], ["狀態機"], []][i % 3]
            original = catalog.encode
            serialized = 0

            def track(data):
                nonlocal serialized
                text = original(data)
                serialized += text.count('"guide.md"')
                return text

            with patch.object(catalog, "encode", side_effect=track):
                info = contracts.discover(root, index, funcs, {})
            self.assertGreater(len(info["hints"]), 8)
            self.assertLessEqual(serialized, len(info["hints"]) * 2)
            rows = {}
            for k, f in funcs.items():
                refs = [(r["source"], r["content"]) for r in info["hints"]
                        if r["template"] in f["templates"] and r["role"] != "test"]
                expected = catalog.signature([k, f.get("fixture"), [],
                    f.get("body_digest", index["files"][f["path"]]["sha256"]), f["p"], refs])
                self.assertEqual(f["basis"], expected)
                self.assertEqual(f["question"], "Q-" + expected[:14])
                rows[k] = dict(states=["QUESTION"], missing_basis=True)

            class Counted(list):
                reads = 0

                def __iter__(self):
                    self.reads += 1
                    return super().__iter__()

            hints = Counted(info["hints"])
            questions = contracts.follow_up(funcs, dict(hints=hints), rows)
            self.assertEqual(len(questions), len(funcs))
            self.assertLessEqual(hints.reads, 3)
            for question in questions:
                self.assertEqual(question["references"], [
                    h for h in info["hints"] if h["template"] in question["templates"]
                ][:8])


class TraceLanguage(Project):
    def test_case_budget_limits_python_batch(self):
        opts = dict(batch_size=1024, case_timeout=0.25, timeout=90)
        self.assertIn(product_size(opts, "py"), (251, 252))
        self.assertEqual(product_size(opts, "java"), 1024)
        self.assertEqual(product_size(dict(opts, case_timeout=0), "py"), 1024)
        self.assertEqual(product_size(dict(opts, case_timeout=90), "py"), 1)

    def test_deep_calls_use_iterative_count_and_cursor(self):
        graphs = {
            str(i): dict(nodes=[["call", "site", str(i + 1)]], roots=[["return", "", 0]])
            for i in range(1500)
        }
        graphs["1500"] = dict(nodes=[["seq"]], roots=[["return", "", 0]])
        lang = Languages(graphs, 3)
        self.assertEqual(lang.count("0", "flow"), 1)
        self.assertEqual(len(lang.get("0", "flow", 0)[0]), 3002)

    def test_exhaustive_equivalence(self):
        self.put(
            "a.py",
            """
def leaf(x):
    if x: return 1
    return 0
def recur(n):
    if n: return recur(n-1)
    return 3
def render(xs):
    for x in xs:
        if x: break
        if x < 0: continue
        leaf(x)
    else: leaf(0)
    return recur(2)
def pair(a,b):
    return leaf(a) + leaf(b)
def recover(a):
    try:
        if a: raise ValueError()
    except ValueError:
        return leaf(a)
    else:
        return 1
    finally:
        if a: return 3
def pick(n):
    match n:
        case 1: return 1
        case _: return 0
def combo(a,b,c):
    if a or b and c: return leaf(a)
    return leaf(b)
""",
        )
        fs, _ = self.analyze()
        blocks = {k: block(f["steps"]) for k, f in fs.items()}
        for bound in (0, 1, 2, 3):
            dag = Languages({k: compile_graph(f["steps"], bound) for k, f in fs.items()}, bound)
            for k, f in fs.items():
                with self.subTest(bound=bound, name=f["name"]):
                    raw = list(walks(blocks[k], bound))
                    expected = {(tuple(p), e, v) for p, e, v in raw}
                    found = [dag.get(k, "path", i) for i in range(dag.count(k, "path"))]
                    self.assertEqual({(tuple(p), e, v) for p, e, v in found}, expected)
                    self.assertEqual(len(found), len(expected))
                    self.assertTrue(all(dag.accepts(k, "path", local_trace(p)) for p, _, _ in found))
                    expanded = set(expand(k, blocks, fs, bound, bound))
                    self.assertEqual(dag.count(k, "flow"), len(expanded))
                    self.assertEqual(
                        {tuple(dag.get(k, "flow", i)[0]) for i in range(len(expanded))}, expanded
                    )
                    for trace in expanded:
                        self.assertTrue(dag.accepts(k, "flow", trace))
                        self.assertFalse(dag.accepts(k, "flow", trace[:-1]))

    def test_large_graph_no_cross_product(self):
        self.put("a.py", NESTED)
        fs, _ = self.analyze()
        dag = Languages({k: compile_graph(f["steps"], 3) for k, f in fs.items()}, 3)
        key = next(k for k, f in fs.items() if f["name"] == "collect")
        self.assertEqual(dag.count(key, "path"), 538089)
        total = 3
        for _ in range(3):
            total = 3 + 82 * total + 6562 * total**2 + 531442 * total**3
        self.assertEqual(dag.count(key, "flow"), total)
        self.assertLess(len(dag.graphs[key]["nodes"]), 200)
        for rank in (0, 9, 10000, total // 2, total - 1):
            self.assertTrue(dag.accepts(key, "flow", dag.get(key, "flow", rank)[0]))

    def test_receiver_ownership_injection_and_lambda_trace(self):
        self.put("src/p/__init__.py", "")
        self.put(
            "src/p/types.py",
            """
from typing import Protocol
class Adapter(Protocol):
    def read(self, n): ...
class Other:
    def read(self,n): return -1
    def _value(self,n): return 7
class Local:
    def _value(self,n): return n
    def read(self,n): return self._value(n)
class Gateway:
    def __init__(self, adapter=None):
        self.api = adapter or Local()
    def fetch(self, n):
        return (lambda x: self.api.read(x))(n)
def fetch_any(adapter,n): return adapter.read(n)
""",
        )
        self.put("src/p/app.py", "from p.types import Gateway\ndef go(n):return Gateway().fetch(n)\n")
        fs, _ = self.analyze()

        def candidate_owners(key, call):
            step = next(s for s in fs[key]["steps"] if s.get("name") == call)
            return {fs[c]["owner"] for c in step["targets"]}

        ids = {(f["owner"], f["name"]): k for k, f in fs.items()}
        lam = ids["", "lambda"]
        self.assertEqual(candidate_owners(lam, "self.api.read"), {"Local"})
        self.assertTrue(any("注入" in g for g in fs[lam]["gaps"]))
        self.assertEqual(candidate_owners(ids["Local", "read"], "self._value"), {"Local"})
        self.assertEqual(candidate_owners(ids["", "fetch_any"], "adapter.read"), {"Local", "Other"})
        self.assertFalse(fs[ids["Adapter", "read"]]["direct"])
        case = ids["", "go"] + "/1"
        res = run_cases(self.root, inspect_tree(self.root), fs, {case: [6]}, "py", "local", 10)[case]
        self.assertEqual(res["actual"], 6)
        i, j = res["trace"].index(">" + lam), res["trace"].index("<" + lam)
        self.assertIn(">" + ids["Local", "read"], res["trace"][i:j])

    def test_missing_dependency_and_required_constructor(self):
        self.put("missing.py", "import nonexistent_vlc_package\ndef run():return 1\n")
        self.put(
            "lib.py", "class Service:\n def __init__(self, db): self.db=db\n def call(self):return 1\n"
        )
        self.put("ok.py", "def ok():return 1\n")
        r = self.cli()
        rows = {x["name"]: x for x in read(Path(r["coverage"]))["functions"]}
        self.assertIn("建構子", str(rows["call"]["gaps"]))
        self.assertIn("nonexistent_vlc_package", str(rows["run"]["gaps"]))
        self.assertEqual(rows["ok"]["observed"], 1)

    def test_monitored_python_case_timeout(self):
        self.put("f.py", "import time\ndef pause(t):\n if t: time.sleep(2)\n return 3\n")
        fs, _ = self.analyze()
        k = next(iter(fs))
        if os.environ.get("VLC_TEST_EXECUTOR") != "docker" and os.name == "nt":
            # Unit-level check of the per-case reporting contract. Docker is exercised
            # by the standalone suite when VLC_TEST_EXECUTOR=docker.
            from measure import run_batch

            name = k + "/0"
            with patch(
                "measure.run_cases", return_value={name: dict(error="VLC_CASE_TIMEOUT", trace=[])}
            ):
                r = run_batch((self.root, {}, fs, dict(executor="docker", timeout=10)), {name: [1]}, "py")
                self.assertIn("逾時", r[name]["unverified"])
        else:
            cases = {k + "/0": [1], k + "/1": [0]}
            rows = run_cases(
                self.root,
                inspect_tree(self.root),
                fs,
                cases,
                "py",
                os.environ.get("VLC_TEST_EXECUTOR", "local"),
                30,
                case_timeout=0.2,
            )
            self.assertEqual(rows[k + "/0"]["error"], "VLC_CASE_TIMEOUT")
            self.assertEqual(rows[k + "/1"]["actual"], 3)

    def test_failed_import_once_per_batch_but_lazy_import_per_case(self):
        self.put(
            "broken.py",
            "import builtins\n"
            "builtins.vlc_attempts = getattr(builtins,'vlc_attempts',0)+1\n"
            "import nonexistent_fixture_module\n"
            "def blocked(x):return x\n",
        )
        self.put(
            "healthy.py",
            "import builtins\n"
            "def probe(fail):\n"
            " if fail: import nonexistent_optional_module\n"
            " return builtins.vlc_attempts\n",
        )
        fs, _ = self.analyze()
        ids = {f["name"]: k for k, f in fs.items()}
        blocked, probe = ids["blocked"], ids["probe"]
        cases = {blocked + "/" + str(i): [i] for i in range(50)}
        cases.update({probe + "/fail": [True], probe + "/pass": [False]})
        rows = run_cases(
            self.root,
            inspect_tree(self.root),
            fs,
            cases,
            "py",
            os.environ.get("VLC_TEST_EXECUTOR", "local"),
            30,
        )
        self.assertEqual(len(rows), 52)
        self.assertTrue(
            all("nonexistent_fixture_module" in rows[blocked + "/" + str(i)]["error"] for i in range(50))
        )
        self.assertIn("nonexistent_optional_module", rows[probe + "/fail"]["error"])
        self.assertEqual(rows[probe + "/pass"]["actual"], 1)


class DurableRun(Project):
    def test_recursive_budget_keeps_the_graph_and_reports_unknown_flows(self):
        self.put("x.py", "def f(n:int):\n if n>0:return f(n-1)\n return 0\n"
                 "def clean(n:int):return n+1\n")
        small = self.cli("full", "--flow-state-limit", "1")
        self.assertTrue(small["complete"])
        self.assertIsNone(small["metrics"]["flows"]["total"])
        self.assertGreater(small["observed"], 0)
        self.assertEqual(small["functions_total"], 2)
        self.assertGreater(small["metrics"]["paths"]["total"], 0)
        with closing(sqlite3.connect(small["database"])) as db:
            fs = tasks(db)
            fn = next(f for f in fs.values() if f["name"] == "f")
            self.assertTrue(any("flow-state-limit" in reason for reason in fn["gaps"]))
            self.assertIsNone(fn["candidates"]["flow"])
            lang = languages(db, dict(recursion_bound=3, flow_state_limit=0))
            total = lang.count(fn["id"], "flow")
            self.assertGreater(total, 1)
            self.assertTrue(lang.accepts(fn["id"], "flow", lang.get(fn["id"], "flow", 0)[0]))
        expanded = self.cli("full", "--incremental", "--flow-state-limit", "0")
        self.assertEqual(expanded["metrics"]["flows"]["total"], total)
        self.assertEqual(expanded["reused"], 0)

    def test_graph_count_checkpoint_survives_process_restart(self):
        self.put("x.py", NESTED)
        paused = self.cli("full", "--slice-seconds", "0.000000001", "--max-batches", "6")
        self.assertFalse(paused["complete"])
        self.assertGreater(paused["observed"], 0)
        with closing(sqlite3.connect(paused["database"])) as db:
            states = {
                (k, tuple(json.loads(v))) for k, v in db.execute("select fn,visits from checkpoint")
            }
            self.assertGreater(len(states), 0)
        original = Languages.node_counts
        computed = []

        def record(lang, key, visits):
            if lang.monitor:
                computed.append((key, visits))
            return original(lang, key, visits)

        with patch.object(Languages, "node_counts", record):
            final = self.cli("full", "--resume")
        self.assertTrue(final["complete"])
        self.assertFalse(states.intersection(computed))
        self.assertGreater(final["metrics"]["flows"]["total"], 10**87)

    def test_1225_functions_with_recursive_hotspot(self):
        self.put("a.py", NESTED)
        for offset in range(0, 1223, 32):
            self.put(
                f"module_{offset}.py",
                "".join(f"def f{i}():return {i}\n" for i in range(offset, min(1223, offset + 32))),
            )
        early = self.cli("full", "--batch-size", "1", "--max-batches", "2")
        self.assertEqual(early["functions_total"], 1225)
        self.assertGreater(early["observed"], 0)
        self.assertGreater(early["pending"], 0)
        self.assertIsNone(early["metrics"]["flows"]["total"])
        final = self.cli("full", "--resume")
        self.assertTrue(final["complete"])
        self.assertEqual(final["run"], early["run"])
        self.assertEqual(final["waiting"] + final["pending"], 0)
        self.assertEqual(final["metrics"]["functions"], dict(hit=1225, total=1225))
        self.assertEqual(final["questions"], 1225)
        self.assertLess(final["database_bytes"], 32 * 1024 * 1024)
        self.assertGreater(final["metrics"]["flows"]["total"], 10**87)

    def test_rule_group_priority_preserves_individual_ids(self):
        self.put("a.py", "def write(db): db.commit()\ndef read(n): return n\ndef bad(n): return n\n")
        self.put(
            "verify-logic.json",
            dict(
                rules=[
                    dict(target="a.py::bad", text="one", expect="1"),
                    dict(target="a.py::bad", text="two", expect="2"),
                ]
            ),
        )
        result = self.cli()
        rows = read(self.target() / "questions.json")
        groups = read(self.target() / "question-groups.json")
        self.assertEqual(result["questions"], 3)
        self.assertEqual([x["priority"] for x in rows], [1, 2, 3])
        self.assertEqual({x["id"] for x in rows}, {key for g in groups for key in g["questions"]})

    def test_unavailable_total_retains_grammar_and_live_evidence(self):
        # A small source with more than 10**600 distinct bounded traces.
        self.put("x.py", "def tree(n):\n if n>0: return tree(n-1)+tree(n-1)\n return 0\n")
        r = self.cli("full", "--recursion-bound", "13")
        self.assertTrue(r["complete"])
        self.assertIsNone(r["metrics"]["flows"]["total"])
        self.assertGreater(r["metrics"]["flows"]["hit"], 0)
        page = self.cli("paths", "--check", "tree", "--limit", "1", codes=(0,))
        self.assertIsNone(page["total"])
        self.assertIsNotNone(page["next_cursor"])

    def test_thirty_slices_fair_resume_without_replay(self):
        self.put(
            "app.py",
            "".join(f"def f{i}():\n" + " if True: pass\n" * 8 + f" return {i}\n" for i in range(3)),
        )

        def step(*args):
            return self.cli("full", "--batch-size", "1", "--max-batches", "1", *args, codes=(2,))

        first = step()
        saved = Path(first["report"]).read_bytes()
        ranks = []
        original = Languages.get

        def record(obj, k, g, r):
            ranks.append((k, g, r))
            return original(obj, k, g, r)

        with patch.object(Languages, "get", record):
            for _ in range(29):
                paused = step("--resume")
        self.assertEqual(len(set(ranks)), len(ranks))
        self.assertEqual(len(list(self.work.rglob("paths.sqlite3"))), 1)
        self.assertEqual(Path(first["report"]).read_bytes(), saved)
        self.assertNotEqual(paused["report"], first["report"])
        self.assertEqual(first["run"], paused["run"])
        self.assertGreater(paused["observed"], 0)
        with closing(sqlite3.connect(first["database"])) as db:
            fs = tasks(db)
            self.assertTrue(all(f["frontier"] >= 8 for f in fs.values()))
            hits(db, fs, languages(db, dict(recursion_bound=3)))
            self.assertEqual(db.execute("select sum(done) from task").fetchone()[0], 0)
        bad = self.cli("full", "--resume", "--loop-bound", "2", codes=(2,))
        self.assertIn("reason", bad)
        resumed = self.cli("full", "--resume", "--batch-size", "77", "--slice-seconds", "2")
        fresh = self.cli()
        self.assertEqual(resumed["metrics"], fresh["metrics"])
        self.assertEqual(resumed["counts"], fresh["counts"])
        self.assertTrue(resumed["complete"])

    def test_interleaved_graph_lookup_and_counterexamples(self):
        self.put("large.py", NESTED + "\ndef wrong(x:int):return x+1\n")
        self.put(
            "verify-logic.json", dict(rules=[dict(target="large.py::wrong", text="value", expect="x")])
        )
        r = self.cli("full", "--max-batches", "2", "--batch-size", "1")
        self.assertFalse(r["complete"])
        self.assertGreater(r["pending"], 0)
        self.assertGreater(r["processed"], 0)
        self.assertIsNone(r["metrics"]["paths"]["total"])
        done = self.cli("full", "--resume", codes=(1,))
        self.assertTrue(done["complete"])
        self.assertGreater(done["metrics"]["flows"]["total"], 10**87)
        self.assertGreater(len(read(self.target() / "counterexamples.json")), 0)
        self.assertLess(Path(r["database"]).stat().st_size, 10_000_000)
        first = self.cli("paths", "--check", "collect", "--limit", "2", codes=(0,))
        second = self.cli("paths", "--check", "collect", "--cursor", first["next_cursor"], "--limit", "2")
        self.assertEqual([r["rank"] for r in second["rows"]], [2, 3])
        bad = self.cli("paths", "--check", "wrapper", "--cursor", first["next_cursor"], codes=(2,))
        self.assertIn("reason", bad)
        self.assertTrue(self.cli("coverage", "--hotspots")["hotspots"])

    def test_interrupt_recover_and_immutable_receipt(self):
        self.one()
        import scheduler

        with patch.object(scheduler, "dispatch_one", side_effect=RuntimeError("unexpected shutdown")):
            self.assertIn("reason", self.cli(codes=(2,)))
        state = self.cli("coverage", codes=(2,))
        self.assertEqual(state["state"], "INTERRUPTED")
        self.assertFalse(state["alive"])
        self.assertEqual(state["interrupted_at"]["phase"], "product")
        with writer(self.work):
            self.assertEqual(self.cli("coverage")["state"], "IN_PROGRESS")
            self.assertEqual(self.cli("pause", codes=(0,))["state"], "PAUSE_REQUESTED")
            self.assertIn("reason", self.cli("full", "--resume", codes=(2,)))
        result = self.cli("full", "--resume")
        self.assertTrue(result["complete"])
        self.assertEqual(result["run"], state["run"])
        with closing(sqlite3.connect(result["database"])) as db:
            db.execute("update task set done=0")
            db.commit()
        self.assertIn("reason", self.cli("coverage", codes=(2,)))

    def test_cooperative_pause_real_process(self):
        self.put("a.py", "def f():\n" + " if True: pass\n" * 8 + " return 3\n")
        proc = subprocess.Popen(
            [
                sys.executable,
                "-I",
                "-B",
                "-X",
                "utf8",
                SKILL / "scripts/logic.py",
                "full",
                "--root",
                self.root,
                "--work",
                self.work,
                "--batch-size",
                "1",
                "--executor",
                "local",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            encoding="utf8",
        )
        try:
            end = time.monotonic() + 20
            while (
                not (self.work / "in-progress.json").exists()
                and proc.poll() is None
                and time.monotonic() < end
            ):
                time.sleep(0.02)
            self.assertTrue(self.cli("coverage")["alive"])
            self.assertEqual(self.cli("pause")["state"], "PAUSE_REQUESTED")
            out, err = proc.communicate(timeout=20)
            self.assertEqual(proc.returncode, 2, err)
            self.assertEqual(json.loads(out)["state"], "PAUSED")
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate()
        self.assertEqual(self.cli("coverage")["state"], "PAUSED")
        self.assertTrue(self.cli("full", "--resume")["complete"])

    def test_scoped_reports_and_full_identity(self):
        self.one()
        full = self.cli()
        groups = [self.work / "checks", self.work / "market", self.work / "packaging"]
        for group in groups:
            save(group / "model.py", group.name)
            index = inspect_tree(self.root)
            report.publish(self.work, index, report.inputs(self.root, index, group), [], {}, {}, group)
        for group in groups:
            index = inspect_tree(self.root)
            report.previous(self.work, report.inputs(self.root, index, group), group)
        save(groups[0] / "more" / "data.json", {})
        self.assertEqual(self.cli("coverage"), full)
        with self.assertRaises(ValueError):
            report.previous(self.work, report.inputs(self.root, index, groups[0]), groups[0])

    def test_compressed_child_proof_counts(self):
        self.put(
            "a.py",
            """def child(x:int):
    if x>0:
        if x<0: return 2
    return 0
def parent(x:int):
    return child(x)+child(x)+child(x)+child(x)+child(x)+child(x)
""",
        )
        r = self.cli()
        self.assertEqual(r["metrics"]["flows"]["total"], 2**6)
        page = self.cli("paths", "--check", "parent", "--limit", "729")
        self.assertEqual(sum(x["state"] == "UNREACHABLE" for x in page["rows"]), 3**6 - 2**6)
        self.assertEqual(sum(x["state"] == "HIT" for x in page["rows"]), r["metrics"]["flows"]["hit"])
