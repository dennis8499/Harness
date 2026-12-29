"""Compare the isolated driver's results and the exact inputs used to produce them."""

import ast
import os
import shutil
import subprocess
import unittest
from unittest.mock import patch

from test_full import Project
import test_import_order as order
import test_python_dependencies as dependencies
import catalog
from environment import support_files
from python_links import PythonLinks


FIRST = ".agents/a/rates.py"
SECOND = ".agents/b/rates.py"
RATES = {"rates.py": "RATE=3\n", FIRST: "RATE=5\n", SECOND: "RATE=7\n"}
ADD = "import sys\nsys.path.insert(0, '.agents/a')\n"
BOTH = ADD + "sys.path.insert(0, '.agents/b')\n"
FEE = "from rates import RATE\ndef fee(n:int): return n * RATE\n"


class ImportRegressions(Project):
    def expect(self, code, value=20, *, extra=None, entry="app.py", include=(), tail=FEE):
        files = {**RATES, **(extra or {}), entry: code + "\n" + tail}
        expected = sorted([*include, *{12: [], 20: [FIRST], 28: [SECOND], 44: []}[value]])
        self.assertEqual(order.ImportOrder.observe(self, files, "fee"), ([value], expected))

    def test_module_eviction_and_reinitialization(self):
        for remove in ("del sys.modules['rates']", "sys.modules.pop('rates', None)"):
            with self.subTest(remove=remove):
                self.expect("import rates, sys\n" + remove + "\n" + ADD)
        self.expect("import rates\n" + ADD, 12)
        self.expect(BOTH + "import boot\ndel sys.modules['boot']\nimport boot",
                    12, extra={"boot.py": "import sys\nsys.path.pop(0)\n"})

    def test_eviction_preserves_previously_bound_objects(self):
        boot, other = ".agents/first/boot.py", ".agents/next/boot.py"
        providers = {
            boot: "import sys\ndef select():sys.path.insert(0,'.agents/a')\n",
            other: "import sys\ndef select():sys.path.insert(0,'.agents/b')\n",
        }
        for initial, call in (("import boot as old", "old.select()"),
                              ("from boot import select as first", "first()"),
                              ("old=import_module('boot')", "old.select()")):
            for remove in ("del sys.modules['boot']", "drop=sys.modules.pop\ndrop('boot')"):
                with self.subTest(initial=initial, remove=remove):
                    start = ("import sys\nfrom importlib import import_module\n"
                             "sys.path.insert(0,'.agents/first')\n" + initial +
                             "\nsys.path.insert(0,'.agents/next')\n" + remove + "\nimport boot as new\n")
                    self.expect(start + call, extra=providers, include=(boot, other))
                    self.expect(start + "new.select()", 28, extra=providers, include=(boot, other))

    def test_runtime_guard_does_not_preload_type_only_imports(self):
        for condition, header in (("TYPE_CHECKING", "from typing import TYPE_CHECKING"),
                                  ("check", "from typing import TYPE_CHECKING as check"),
                                  ("t.TYPE_CHECKING", "import typing as t"),
                                  ("False", ""), ("__name__ == '__main__'", "")):
            with self.subTest(condition=condition):
                self.expect(header + "\nif " + condition + ":\n    import rates\n" + ADD)
        self.expect("from typing import TYPE_CHECKING\nif not TYPE_CHECKING:\n    import rates\n" + ADD, 12)
        self.expect("TYPE_CHECKING=True\nif TYPE_CHECKING:\n    import rates\n" + ADD, 12)

    def test_guarded_imports_keep_only_the_runtime_bindings(self):
        for condition in ("TYPE_CHECKING and True", "TYPE_CHECKING is True", "flag", "flag == True"):
            with self.subTest(condition=condition):
                self.expect("from typing import TYPE_CHECKING\nflag=TYPE_CHECKING\n"
                            f"if {condition}:\n    import rates\n" + ADD)
        self.expect("flag=False\nif flag:\n    import rates\n" + ADD)
        self.expect("flag=False\nif not flag:\n    import rates\n" + ADD, 12)
        for where in ("    ", ""):
            with self.subTest(indent=where):
                self.expect(BOTH + "from typing import TYPE_CHECKING\nif not TYPE_CHECKING:\n"
                            "    def select():sys.path.pop(0)\n" + where + "select()")
        self.expect(BOTH + "class T:\n    TYPE_CHECKING=True\ntyping=T()\n"
                    "debug=typing.TYPE_CHECKING\nif debug:sys.path.pop(0)")
        self.expect(BOTH + "if __name__ != '__main__':\n    def select():sys.path.pop(0)\nselect()")
        self.expect(BOTH + "if __name__ == '__main__':\n    pass\n"
                    "else:\n    def select():sys.path.pop(0)\n    select()")

    def test_runpy_uses_the_requested_script_name(self):
        boot = {"boot.py": "import sys\nif __name__=='__main__':\n    sys.path.pop(0)\n"
                           "else:\n    sys.path.insert(0,'.agents/b')\n"}
        for method, name in (("run_module", "boot"), ("run_path", "boot.py")):
            call = BOTH + f"import runpy\nrunpy.{method}('{name}'"
            with self.subTest(method=method):
                self.expect(call + ",run_name='__main__')", extra=boot)
                self.expect(call + ")", 28, extra=boot)
                self.expect(call + ",run_name='other')", 28, extra=boot)

    def test_entry_point_inherits_parent_package_initializers(self):
        for prefix in ("", "src/"):
            with self.subTest(prefix=prefix):
                self.expect("import sys\nsys.path.insert(1,'.agents/a')", entry=prefix + "pkg/work.py",
                            extra={prefix + "pkg/__init__.py": "import sys\nsys.path.insert(0,'extras')\n"})

    def test_relative_class_export_is_not_a_submodule(self):
        base = {"pkg/__init__.py": "from .config import Setup\n",
                "pkg/config.py": "import sys\nclass Setup:\n    @staticmethod\n"
                                 "    def configure(): sys.path.pop(0)\n"}
        for code in ("from . import Setup\nSetup.configure()",
                     "from .inner import one\none.Actor.configure()"):
            with self.subTest(code=code):
                self.expect(BOTH + "import pkg.start", extra={
                    **base, "pkg/start.py": code + "\n", "pkg/inner/__init__.py": "",
                    "pkg/inner/one.py": "from .. import Setup as Actor\n"})

    def test_unpack_path_operations(self):
        for expr in ("sys.path.pop(*(0,))", "pop=sys.path.pop\nargs=(0,)\npop(*args)",
                     "args=[0]\nsys.path.pop(*args)"):
            with self.subTest(expr=expr):
                self.expect(BOTH + expr)
        self.expect("import sys\nargs=(0,'.agents/a')\nsys.path.insert(*args)")

    def test_keyword_expansion_reaches_standard_loaders(self):
        for expr in ("import_module(**{'name':'boot'})", "run_path(**{'path_name':'boot.py'})",
                     "def go(*args,**kw):return import_module(*args,**kw)\ngo(name='boot')",
                     "import cfg\ncfg.go(**{'name':'boot'})"):
            with self.subTest(expr=expr):
                self.expect(BOTH + "from runpy import run_path\nfrom importlib import import_module\n" + expr,
                            extra={"boot.py": "import sys\nsys.path.pop(0)\n",
                                   "cfg.py": "from importlib import import_module\n"
                                             "def go(*args,**kw):return import_module(*args,**kw)\n"})

    def test_literal_module_names_at_call_time(self):
        start = BOTH + "from importlib import import_module as load\n"
        for expr in ("name='boot'\nload(name)\nname='other'",
                     "def go(name):return load(name)\ngo('boot')"):
            with self.subTest(expr=expr):
                self.expect(start + expr, extra={"boot.py": "import sys\nsys.path.pop(0)\n"})

    def test_wrapped_path_input_is_independent_of_provider_order(self):
        for provider in ("a_provider", "z_provider"):
            for forward in ("def go(d):provider.setup(d)\ngo('.agents/a')",
                            "def go(d):provider.setup(d)\nvalue='.agents/a'\ngo(value)",
                            "def go(**opts):provider.setup(**opts)\ngo(d='.agents/a')"):
                with self.subTest(provider=provider, forward=forward):
                    self.expect(f"import {provider} as provider\n" + forward,
                                extra={provider + ".py": "import sys\ndef setup(d):sys.path.insert(0,d)\n"})

    def test_builtin_and_driver_imports_precede_local_files(self):
        for module in ("sys", "json", "re", "ast", "collections", "logging", "copy"):
            with self.subTest(module=module):
                self.expect(ADD + "import " + module,
                            extra={f".agents/a/{module}.py": "import sys\nsys.path.pop(0)\n"})

    def test_imports_honor_the_registry_for_normal_modules(self):
        for publish in ("sys.modules['boot']=cfg", "store=sys.modules\nstore['boot']=cfg",
                        "sys.modules.setdefault('boot',cfg)", "sys.modules.update(boot=cfg)",
                        "sys.modules.update({'boot':cfg})", "d={'boot':cfg}\nsys.modules.update(d)",
                        "d={'boot':None}\nd['boot']=cfg\nsys.modules.update(d)",
                        "from sys import modules\nmodules['boot']=cfg"):
            with self.subTest(publish=publish):
                self.expect(BOTH + "import cfg\n" + publish + "\nimport boot\nboot.select()",
                            extra={"cfg.py": "import sys\ndef select():sys.path.pop(0)\n",
                                   ".agents/b/boot.py": "def select(): pass\n"})
        self.expect(BOTH + "import boot as first, cfg\nsys.modules.setdefault('boot',cfg)\nimport boot\nboot.select()",
                    extra={"boot.py": "import sys\ndef select():sys.path.pop(0)\n",
                           "cfg.py": "def select(): pass\n"})
        for provider in ("cfg.py", "cfg/__init__.py"):
            with self.subTest(provider=provider):
                self.expect(BOTH + "import cfg\nsys.modules['boot']=cfg\nimport boot as saved\n"
                            "del sys.modules['boot']\nimport boot\nsaved.select()",
                            extra={provider: "import sys\ndef select():sys.path.pop(0)\n",
                                   "boot.py": "def select(): pass\n"})

    def test_registry_entries_without_a_project_file_mask_local_modules(self):
        shadow = {".agents/b/boot.py": "import sys\nsys.path.pop(0)\n"}
        for code in ("sys.modules['boot']=sys\nimport boot",
                     "import os\nsys.modules.update(boot=os)\nimport boot",
                     "import math\nsys.modules.setdefault('boot',math)\nimport boot",
                     "sys.modules['boot']=None\ntry:import boot\nexcept ImportError:pass"):
            with self.subTest(code=code):
                self.expect(BOTH + code, 28, extra=shadow)
        self.expect(BOTH + "import os\nsys.modules['boot']=os\nsys.modules.pop('boot')\nimport boot",
                    extra=shadow, include=tuple(shadow))

    def test_republishing_a_registry_entry_captures_the_read(self):
        modules = {"cfg.py": "import sys\ndef select():sys.path.pop(0)\n",
                   "boot.py": "def select():pass\n", "other.py": "def select():pass\n"}
        for expr in ("sys.modules['cfg']", "sys.modules.get('cfg')", "sys.modules.setdefault('cfg')",
                     "sys.modules.pop('cfg')", "store['cfg']", "store.pop('cfg')"):
            with self.subTest(expr=expr):
                prefix = BOTH + "import cfg,other\nfrom sys import modules as store\n"
                self.expect(prefix + f"sys.modules['boot']={expr}\nimport boot\nboot.select()", extra=modules)
                self.expect(prefix + f"saved={expr}\nsys.modules['cfg']=other\n"
                            "sys.modules['boot']=saved\nimport boot\nboot.select()", extra=modules)
                self.expect(prefix + expr + ".select()", extra=modules)
        for method in ("get", "pop", "setdefault"):
            with self.subTest(fallback=method):
                self.expect(BOTH + f"import cfg\nsaved=sys.modules.{method}('unknown',cfg)\n"
                            "sys.modules['boot']=saved\nimport boot\nboot.select()", extra=modules)
        for access in ("sys.modules[k]", "sys.modules.get(k)", "sys.modules.pop(k)"):
            for body in (f"def publish(k):sys.modules['boot']={access}\npublish('cfg')",
                         f"def read(k):return {access}\nsys.modules['boot']=read('cfg')"):
                with self.subTest(helper=body):
                    self.expect(BOTH + "import cfg\n" + body + "\nimport boot\nboot.select()", extra=modules)

    def test_relative_builtin_import_uses_the_calling_package(self):
        for call in ("__import__('boot',globals(),locals(),[],1)",
                     "__import__('boot',globals(),locals(),fromlist=['value'],level=1)",
                     "names=['boot']\n__import__('',globals(),locals(),fromlist=names,level=1)",
                     "names=('boot',)\n__import__('',globals(),locals(),names,1)",
                     "names=['other']\nnames[0]='boot'\n__import__('',globals(),locals(),names,1)",
                     "child='boot'\n__import__('',globals(),locals(),(child,),1)",
                     "__import__('',globals(),locals(),fromlist=('boot',),level=1)"):
            with self.subTest(call=call):
                self.expect(BOTH + "import pkg.worker", extra={
                    "pkg/__init__.py": "", "pkg/worker.py": call + "\n",
                    "pkg/boot.py": "import sys\nsys.path.pop(0)\nvalue=3\n",
                    "boot.py": "pass\n"})

    def test_search_list_distinguishes_paths_from_converted_strings(self):
        start = ADD + "from pathlib import Path\nimport os\n"
        for expr in ("Path('.agents/b')", "str(Path('.agents/b'))", "Path('.agents/b').as_posix()",
                     "os.fspath(Path('.agents/b'))", "os.path.join('.agents','b')"):
            for via in (False, True):
                with self.subTest(expr=expr, variable=via):
                    code = "d=" + expr + "\nsys.path.insert(0,d)" if via else "sys.path.insert(0," + expr + ")"
                    self.expect(start + code, 20 if expr == "Path('.agents/b')" else 28)
        for expr in ("Path('.agents')/'b'", "Path('.agents/b').resolve()", "Path('.agents').joinpath('b')"):
            with self.subTest(forward=expr):
                self.expect(start + f"def choose(d):sys.path.insert(0,d)\nchoose({expr})")
        self.expect(start + "def choose(d):sys.path.insert(0,str(d))\nchoose(Path('.agents/b'))", 28)
        self.expect(start + "sys.path.insert(0,Path('.agents/b'))\nsys.path.pop(0)")

    def test_search_roots_relative_to_the_defining_file(self):
        start = "import sys, os\nfrom pathlib import Path\n"
        for expr in ("os.path.join(os.path.dirname(__file__),'.agents','a')",
                     "os.path.join(os.path.dirname(os.path.abspath(__file__)),'.agents','a')",
                     "str(Path(__file__).resolve().parents[0]/'.agents'/'a')",
                     "str(Path(__file__).with_name('.agents')/'a')",
                     "str(Path(__file__).parent.joinpath('.agents','a'))"):
            with self.subTest(expr=expr):
                self.expect("import pkg", 44, extra={
                    "pkg/__init__.py": start + f"d={expr}\nsys.path.insert(0,d)\n",
                    "pkg/.agents/a/rates.py": "RATE=11\n"}, include=("pkg/.agents/a/rates.py",))
        self.expect("import pkg.worker", 44, extra={
            "pkg/__init__.py": "", "pkg/worker/__init__.py": start +
            "base=Path(__file__).resolve().parents[1]\nsys.path.insert(0,str(base/'.agents'/'a'))\n",
            "pkg/.agents/a/rates.py": "RATE=11\n"}, include=("pkg/.agents/a/rates.py",))

    def test_constructed_search_strings_keep_their_runtime_spelling(self):
        start = BOTH + "from pathlib import Path\nimport os\n"
        for expr, equivalent in (("os.path.join('.agents','a','')", False),
                                 ("os.path.join('.agents','.','a')", False),
                                 ("os.path.abspath('.agents/a')", False),
                                 ("os.path.realpath('.agents/a')", False),
                                 ("os.path.normpath('.agents/a')", os.sep == "/"),
                                 ("str(Path('.agents/a'))", os.sep == "/"),
                                 ("os.fspath(Path('.agents/a'))", os.sep == "/")):
            with self.subTest(expr=expr):
                code = start + f"d={expr}\nsys.path.insert(0,d)\n"
                self.expect(code + "sys.path.remove('.agents/a')", 28 if equivalent else 20)
                self.expect(code + "sys.path.remove(d)", 28)

    def test_path_conversions_capture_the_value_at_each_call(self):
        for template in ("Path('.agents/{}').as_posix()", "Path('.agents/{}').__fspath__()",
                         "Path('.agents/{}/unit.py').parents[0]", "Path('.agents/tmp').with_name('{}')"):
            with self.subTest(template=template):
                start = ("import sys\nfrom pathlib import Path\nd=" + template.format("a") +
                         "\ndef go():sys.path.insert(0,str(d))\n")
                self.expect(start + "go()\nd=" + template.format("b"))
                self.expect(start + "d=" + template.format("b") + "\ngo()", 28)

    def test_context_enters_before_body_and_exits_after_it(self):
        manager = ("import sys\nclass activate:\n"
                   "    def __enter__(self):sys.path.insert(0,'.agents/a')\n"
                   "    def __exit__(self,*args):sys.path.pop(0)\n")
        self.expect(manager + "with activate():\n    from rates import RATE", tail=order.FEE)
        self.expect(manager + "with activate():\n    pass", 12)

    def test_generators_defer_edits_and_suspend_at_yield(self):
        self.expect(ADD + "def go():\n    sys.path.pop(0)\n    yield 1\nitem=go()")
        self.expect(ADD + "item=(sys.path.pop(0) for i in [1])")
        self.expect(BOTH + "def go():\n    sys.path.pop(0)\n    yield 1\n    sys.path.pop(0)\nnext(go())")
        context = ("import sys\nfrom contextlib import contextmanager\n@contextmanager\ndef activate():\n"
                   "    sys.path.insert(0,'.agents/a')\n    try:\n        yield\n"
                   "    finally:\n        sys.path.pop(0)\n")
        self.expect(context + "with activate():\n    from rates import RATE", tail=order.FEE)
        self.expect(context + "with activate():\n    pass", 12)

    def test_iteration_resumes_the_iterator_in_statement_order(self):
        start = BOTH + "def go():\n    sys.path.pop(0)\n    yield 1\n    sys.path.pop(0)\n    yield 2\n"
        for expr in ("for n in go():pass", "data=[n for n in go()]", "data=[*go()]",
                     "it=go()\nnext(it)\nnext(it)", "list(sys.path.pop(0) for _ in [1, 2])"):
            with self.subTest(expr=expr):
                self.expect(start + expr, 12)
        self.expect(start + "for n in go():break")
        self.expect(start + "it=go()\nfor n in it:\n    from rates import RATE", tail=order.FEE)
        self.expect(start + "it=go()\nfor n in it:\n    break\nnext(it)", 12)
        self.expect(start + "it=go()\nnext(it)\nlist(it)", 12)
        self.expect(start + "data=[n for n in [] if next(go())]", 28)

    def test_generator_delegation_and_repeated_construction(self):
        for expr in ("def outer():yield from go()\nnext(outer())",
                     "it=(x for x in go())\nnext(it)", "it=go()\nit.__next__()", "next(iter(go()))"):
            with self.subTest(expr=expr):
                self.expect(BOTH + "def go():\n    sys.path.pop(0)\n    yield 1\n" + expr)
        self.expect(BOTH + "list(sys.path.pop(0) for x in [1,2] if False)", 28)
        self.expect(BOTH + "def consume():\n    for x in (1 for y in [1]):sys.path.pop(0)\n"
                    "consume()\nconsume()", 12)
        self.expect(BOTH + "from work import go\nfor x in go():sys.path.pop(0)", 12,
                    extra={"work.py": "def go():\n    yield 1\n    yield 2\n"})

    def test_each_delegated_yield_suspends_before_cleanup(self):
        inner = "def go():\n    yield 1\n    sys.path.pop(0)\n    yield 2\n    sys.path.pop(0)\n"
        for wrapper in ("def outer():yield from go()\nit=outer()", "it=(x for x in go())", "it=go()"):
            for advance, result in (("next(it)", 28), ("next(it)\nnext(it)", 20),
                                    ("next(it)\nlist(it)", 12), ("list(it)", 12)):
                with self.subTest(wrapper=wrapper, advance=advance):
                    self.expect(BOTH + inner + wrapper + "\n" + advance, result)

    def test_decorator_factory_runs_once(self):
        factory = BOTH + "def deco(i):\n    sys.path.pop(i)\n    return lambda fn:fn\n"
        for target in ("def f(): pass", "class C: pass"):
            with self.subTest(target=target):
                self.expect(factory + "@deco(0)\n" + target)

    def test_apply_returned_decorator_after_definition(self):
        factory = ("def deco(i):\n    def apply(f):\n        sys.path.pop(i)\n"
                   "        return f\n    return apply\n")
        for target in ("def f(): pass", "class C: pass"):
            with self.subTest(target=target):
                self.expect(BOTH + factory + "@deco(0)\n" + target)
                self.expect(BOTH + "from boot import deco\n@deco(0)\n" + target,
                            extra={"boot.py": "import sys\n" + factory})

    def test_remove_matches_the_original_search_string(self):
        self.expect(BOTH + "sys.path.insert(0,'.agents/a/')\nsys.path.remove('.agents/a')")
        self.expect(BOTH + "sys.path.insert(0,'.agents/a/')\nsys.path.remove('.agents/a/')", 28)


class IncrementalRegressions(Project):
    def verify_change(self, header, file):
        self.put("app.py", header + "\n" + order.FEE)
        self.put(file, "RATE=3\n")
        self.put("other.py", "def untouched(n:int): return n + 2\n")
        self.put("verify-logic.json", dict(rules=[
            dict(text="triple", target="app.py::fee", expect="n*3"),
            dict(text="add two", target="other.py::untouched", expect="n+2")]))
        self.cli()
        self.assertEqual(dependencies.Dependencies.sample(self), 9)
        self.put(file, "RATE=5\n")
        result = self.cli("full", "--incremental")
        self.assertEqual(dependencies.Dependencies.sample(self), 15)
        self.assertEqual(result["state"], "CONFIRMED")
        self.assertEqual(result["reused"], 1)
        self.assertEqual(self.cli()["state"], result["state"])
        self.assertEqual(dependencies.Dependencies.sample(self), 15)

    def test_unshadowed_builtin_import_as_a_default(self):
        self.verify_change("def load(import_module=__import__):return import_module('rates')\n"
                           "RATE=load().RATE", "rates.py")

    def test_starred_insert_rechecks_samples(self):
        self.verify_change("import sys\nsys.path.insert(*(0,'lib'))\nfrom rates import RATE", "lib/rates.py")


class AnalysisCost(Project):
    @classmethod
    def setUpClass(cls):
        cls.z = None

    def test_document_only_skill_tree_needs_no_import_walk(self):
        self.put("app.py", ADD + FEE)
        self.put("rates.py", "RATE=3\n")
        self.put(".agents/skills/example/SKILL.md", "Local instructions\n")
        self.put(".agents/skills/example/.venv/noise.py", "pass\n")
        with patch.object(catalog, "python_references", wraps=catalog.python_references) as references:
            index = catalog.inspect_tree(self.root)
            self.assertEqual(set(index["files"]), {"app.py", "rates.py"})
            references.assert_not_called()
        self.put(FIRST, "RATE=5\n")
        self.assertEqual(support_files(self.root, catalog.inspect_tree(self.root)), [FIRST])

    def test_incomplete_directory_check_keeps_import_discovery_enabled(self):
        with patch.object(catalog.os, "scandir", side_effect=PermissionError()):
            self.assertIsNone(catalog._helper_candidates(self.root, [self.root]))

    @unittest.skipUnless(shutil.which("git"), "Git unavailable")
    def test_ignored_support_tree_under_an_unlisted_parent(self):
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        self.put(".gitignore", "plugins/\n")
        self.put("app.py", ADD.replace(".agents/a", "plugins/.agents/a") + FEE)
        self.put("rates.py", "RATE=3\n")
        with patch.object(catalog, "python_references", wraps=catalog.python_references) as references:
            catalog.inspect_tree(self.root)
            references.assert_not_called()
        self.put("plugins/" + FIRST, "RATE=5\n")
        self.put("plugins/.agents/a/unused.py", "raise AssertionError()\n")
        self.assertEqual(support_files(self.root, catalog.inspect_tree(self.root)), ["plugins/" + FIRST])

    def test_recursive_generator_stops_when_the_frame_cannot_advance(self):
        self.put(FIRST, "RATE=5\n")
        self.put("app.py", "def flatten(rows):\n    for values in rows:\n"
                 "        for row in flatten(values):\n            yield row\n    yield 1\n"
                 "for x in flatten([]):pass\n" + ADD + FEE)
        # Abort a regression before it can allocate an unbounded event queue.
        chain, calls = catalog.chain, 0

        def checked(*iterables):
            nonlocal calls
            calls += 1
            self.assertLess(calls, 40)
            return chain(*iterables)

        with patch.object(catalog, "chain", checked):
            report = catalog.inspect_tree(self.root)
        self.assertEqual(support_files(self.root, report), [FIRST])

    def bounded_walk(self, limit):
        walk = catalog._walk_imports
        visits = []

        def measure(sources, visit, **kwargs):
            def record(file, *args):
                visits.append(file)
                self.assertLessEqual(len(visits), limit)
                return visit(file, *args)
            return walk(sources, record, **kwargs)

        with patch.object(catalog, "_walk_imports", measure):
            return catalog.inspect_tree(self.root)

    def test_unrelated_edit_does_not_rewalk_static_chains(self):
        self.put(".agents/unused.py", "raise AssertionError()\n")
        self.put("separate.py", "import sys\nsys.path.insert(0,'extras')\n")
        count = 40
        for template in ("import {next}\ndef f():return 1\n",
                         "import {next}\ndef f():return {next}.f()\n",
                         "def f():\n    import {next}\n    return {next}.f()\n"):
            with self.subTest(template=template):
                for i in range(count):
                    self.put(f"m{i:02}.py", template.format(next=f"m{i+1:02}") if i+1 < count else "def f():return 1\n")
                report = self.bounded_walk(2 * (count + 1))
                self.assertEqual(len(report["files"]), count + 1)

    def test_deferred_calls_do_not_multiply_the_same_import_tree(self):
        count = 20
        self.put(f"m{count-1:02}.py", "import sys\ndef f():\n    sys.path.insert(0,'.agents/a')\n"
                 "    import rates\n    return rates.RATE\ndef g():return 2\n")
        self.put(FIRST, "RATE=5\n")
        for prefix in ("", "    next((x for x in [1]))\n"):
            with self.subTest(prefix=prefix):
                for i in range(count - 1):
                    self.put(f"m{i:02}.py", "".join(
                        f"def {name}():\n{prefix}    import m{i+1:02}\n    return m{i+1:02}.{name}()\n"
                        for name in ("f", "g")))
                report = self.bounded_walk(4 * count * count)
                self.assertEqual(support_files(self.root, report), [FIRST])

    def test_closed_cycles_do_not_enumerate_every_import_order(self):
        self.put("app.py", ADD + "import m0\n")
        count = 9
        modules = [f".agents/a/m{i}.py" for i in range(count)]
        for i, file in enumerate(modules):
            self.put(file, "".join(
                f"def f{j}():\n    import m{(i+j)%count}\n    return m{(i+j)%count}.f{j}()\n"
                for j in (1, 2)))
        self.put(".agents/a/unused.py", "raise AssertionError()\n")
        report = self.bounded_walk(4 * count)
        self.assertEqual(support_files(self.root, report), modules)
        self.put(".agents/elsewhere/m0.py", "raise AssertionError()\n")
        report = self.bounded_walk(4 * count)
        self.assertEqual(support_files(self.root, report), modules)

    def bounded_imports(self, limit):
        """Count resolved statements, including cache hits within a single visitor."""
        resolver = catalog._resolver
        calls = 0

        def instrument(*args):
            references, resolve, paths = resolver(*args)
            def checked(*args):
                nonlocal calls
                calls += 1
                self.assertLessEqual(calls, limit)
                return references(*args)
            return checked, resolve, paths

        with patch.object(catalog, "_resolver", instrument):
            report = catalog.inspect_tree(self.root)
            return support_files(self.root, report)

    def test_slice_store_does_not_force_replaying_all_deferred_calls(self):
        # A captured empty slice from the caller's insertion is not a published path.
        self.put("app.py", "import sys\nsys.path[:0]=['.agents/a']\nimport relay\n")
        self.put(FIRST, RATES[FIRST])
        self.put(SECOND, RATES[SECOND])
        self.put("relay.py", "import rates\n" + "".join(
            f"def f{i}():\n    f{i+1}()\n    f{i+1}()\n" for i in range(10))
            + "def f10():\n    import rates\n    return rates.RATE\n")
        self.assertEqual(self.bounded_imports(150), [FIRST])

    def test_foreign_file_spec_does_not_replay_a_separate_closed_graph(self):
        self.put("app.py", "import importlib.util as u\n"
                 "def load():\n    s=u.spec_from_file_location('extra','.agents/a/rates.py')\n"
                 "    mod=u.module_from_spec(s)\n    s.loader.exec_module(mod)\n    return mod\n"
                 "extra=load()\nimport relay\n")
        self.put(FIRST, RATES[FIRST])
        self.put("data.py", "value=1\n")
        self.put("relay.py", "import data\n" + "".join(
            f"def f{i}():\n    f{i+1}()\n    f{i+1}()\n" for i in range(10))
            + "def f10():\n    import data\n    return data.value\n")
        self.assertEqual(self.bounded_imports(150), [FIRST])

    def test_guarded_literal_insert_in_cycle_with_other_installed_copies(self):
        self.put("app.py", ADD + "import m0\n")
        count = 8
        modules = [f".agents/a/m{i}.py" for i in range(count)]
        for i, name in enumerate(modules):
            self.put(name, "import sys\nfrom pathlib import Path\n"
                     "here=Path(__file__).resolve().parent\n"
                     "if str(here) not in sys.path:\n    sys.path.insert(0,str(here))\n"
                     "def show(entry):return Path(entry.path)\n" + "".join(
                         f"def f{j}():\n    import m{(i+j)%count}\n    return m{(i+j)%count}.f{j}()\n"
                         for j in (1, 2)))
        self.put(".agents/other/m1.py", "raise AssertionError()\n")
        report = self.bounded_walk(5 * count)
        self.assertEqual(support_files(self.root, report), modules)

    def test_guarded_insert_keeps_a_path_edit_through_a_forwarded_module(self):
        self.put(FIRST, RATES[FIRST])
        self.put(SECOND, RATES[SECOND])
        self.put("a.py", ADD + "import rates\n")
        self.put("b.py", ADD + "import relay\n")
        self.put("relay.py", "import sys, cfg\n"
                 "if '.agents/a' not in sys.path:\n    sys.path.insert(0,'.agents/a')\n"
                 "def work():\n    cfg.choose(sys)\n    import rates\n")
        self.put("cfg.py", "def choose(runtime):runtime.path.insert(0,'.agents/b')\n")
        self.assertEqual(support_files(self.root, catalog.inspect_tree(self.root)), [FIRST, SECOND])

    def test_slice_insert_does_not_hide_an_exported_path(self):
        self.put(SECOND, RATES[SECOND])
        self.put("cfg.py", "path=[]\n")
        self.put("app.py", "import sys, cfg\nsys.path[:0]=['.agents/a']\n"
                 "cfg.path=sys.path\nimport relay\n")
        self.put("relay.py", "import cfg\ndef work():\n"
                 "    cfg.path.insert(0,'.agents/b')\n    import rates\n")
        self.assertEqual(support_files(self.root, catalog.inspect_tree(self.root)), [SECOND])

    def test_covered_imports_still_check_other_search_roots(self):
        self.put(FIRST, RATES[FIRST])
        self.put(SECOND, RATES[SECOND])
        self.put("a.py", ADD + "import relay\n")
        self.put("b.py", BOTH + "import relay\n")
        self.put("relay.py", "def work():\n    import rates\n")
        self.assertEqual(support_files(self.root, catalog.inspect_tree(self.root)), [FIRST, SECOND])

    def test_deferred_import_retains_a_path_published_by_the_entry_point(self):
        self.put(FIRST, RATES[FIRST])
        self.put("cfg.py", "search=[]\n")
        self.put("app.py", "import sys, cfg\ncfg.search=sys.path\nimport relay\n")
        self.put("relay.py", "import cfg\ndef work():\n"
                 "    cfg.search.insert(0,'.agents/a')\n    import rates\n")
        self.assertEqual(support_files(self.root, catalog.inspect_tree(self.root)), [FIRST])

    def test_deferred_calls_use_modules_loaded_before_removing_their_root(self):
        self.put(SECOND, RATES[SECOND])
        self.put(".agents/a/provider.py", "import runpy\ndef fetch(path):runpy.run_path(path)\n")
        self.put("app.py", ADD + "import provider\nsys.path.pop(0)\nimport relay\n")
        self.put("relay.py", "def work():\n    import provider\n    provider.fetch('.agents/b/rates.py')\n")
        self.assertEqual(support_files(self.root, catalog.inspect_tree(self.root)),
                         [".agents/a/provider.py", SECOND])

    def test_deferred_package_children_and_late_path_edits_remain_visible(self):
        self.put(SECOND, RATES[SECOND])
        self.put(".agents/a/pkg/__init__.py", "")
        self.put(".agents/a/pkg/select.py", BOTH)
        self.put("app.py", ADD + "import relay\n")
        self.put("relay.py", "def work():\n    from pkg import select\n    import rates\n")
        self.assertEqual(support_files(self.root, catalog.inspect_tree(self.root)),
                         [".agents/a/pkg/__init__.py", ".agents/a/pkg/select.py", SECOND])

    def test_published_name_can_reach_another_modules_loader(self):
        self.put(SECOND, RATES[SECOND])
        self.put("app.py", "import sys, cfg\nsys.modules['provider']=cfg\nimport relay\n")
        self.put("cfg.py", "import runpy\ndef execute(path):runpy.run_path(path)\n")
        self.put("relay.py", "def work():\n    import provider\n    provider.execute('.agents/b/rates.py')\n")
        self.assertEqual(support_files(self.root, catalog.inspect_tree(self.root)), [SECOND])

    def test_file_specs_in_deferred_calls_with_fixed_and_supplied_locations(self):
        self.put(FIRST, RATES[FIRST])
        self.put(SECOND, RATES[SECOND])
        for signature, call, expected in (("():\n    path='.agents/a/rates.py'", "", FIRST),
                                          ("(path):", "def run():load('.agents/b/rates.py')\n", SECOND)):
            with self.subTest(signature=signature):
                self.put("app.py", "import importlib.util as u\ndef load" + signature + "\n"
                         "    spec=u.spec_from_file_location('rates',path)\n"
                         "    spec.loader.exec_module(u.module_from_spec(spec))\n" + call)
                self.assertEqual(support_files(self.root, catalog.inspect_tree(self.root)), [expected])

    def test_deferred_reads_distinguish_prior_imports_and_registrations(self):
        for prelude in ("import rates\n", "import sys\nsys.modules['rates']=sys\n"):
            with self.subTest(prelude=prelude):
                sources = {"a.py": prelude + ADD + "import relay\n", "b.py": ADD + "import relay\n",
                           "relay.py": "def f():\n    import worker\n    return worker.f()\n",
                           "worker.py": "def f():\n    import rates\n    return rates.RATE\n",
                           "rates.py": "RATE=3\n"}
                for path, text in sources.items():
                    self.put(path, text)
                self.put(FIRST, "RATE=5\n")
                for roots in (["a.py"], ["a.py", "b.py"], ["b.py", "a.py"]):
                    files = dict.fromkeys(sources)
                    referenced = catalog.python_references(self.root, files, roots, discover=True)
                    self.assertEqual(FIRST in referenced, "b.py" in roots)

    def test_deferred_reads_resume_only_the_iterator_used_by_the_callee(self):
        files = {
            "worker.py": "import sys\ndef go():\n    yield 0\n    sys.path.insert(0,'.agents/a')\n"
                         "    yield 1\nit=go()\ndef advance():next(it)\n",
            "rates.py": "RATE=3\n",
            "relay.py": "import worker\ndef f():\n    worker.advance()\n    import rates\n    return rates.RATE\n",
            "a.py": "import worker\nimport relay\n",
            "b.py": "import worker\nworker.advance()\nimport relay\n",
        }
        for path, code in files.items():
            self.put(path, code)
        self.put(FIRST, "RATE=5\n")
        for roots in (["a.py"], ["b.py"], ["a.py", "b.py"], ["b.py", "a.py"]):
            with self.subTest(roots=roots):
                found = catalog.python_references(self.root, dict.fromkeys(files), roots, discover=True)
                self.assertEqual(FIRST in found, "b.py" in roots)
                self.assertEqual("rates.py" in found, "a.py" in roots)

    def test_ordinary_os_path_needs_no_module_variants(self):
        self.put(".agents/unused.py", "raise AssertionError()\n")
        src = ("import os\ndef report():return os.path.basename(label)\n"
               + "".join(f"label='Job {i}'\n" for i in range(40)))
        self.put("app.py", src)
        with patch.object(catalog, "python_aliases", wraps=catalog.python_aliases) as calls:
            report = catalog.inspect_tree(self.root)
        self.assertEqual(support_files(self.root, report), [])
        self.assertLessEqual(calls.call_count, 2)
        links = PythonLinks(["app.py", "other.py"])
        links.scan("app.py", ast.parse(src))
        self.assertEqual(links.dependencies("app.py"), [])

    def test_builtin_base_cannot_call_an_unrelated_project_constructor(self):
        self.put(".agents/unused.py", "raise AssertionError()\n")
        self.put("boot.py", "import sys\nclass Activate:\n    def __init__(self, d):sys.path.insert(0,d)\n")
        self.put("app.py", "class ReportError(Exception):\n    def __init__(self,msg):super().__init__(msg)\n"
                 "def check(items, label):\n    if not items:raise ReportError(label)\n"
                 + "".join(f"check(('one', 'two'),'job-{i}')\n" for i in range(32)))
        with patch.object(catalog, "python_aliases", wraps=catalog.python_aliases) as calls:
            report = catalog.inspect_tree(self.root)
        self.assertEqual(support_files(self.root, report), [])
        self.assertEqual(calls.call_count, 2)

    def test_unrelated_module_with_the_same_function_name(self):
        self.put(".agents/unused.py", "raise AssertionError()\n")
        for boot, data, ref in (
                ("def describe(d):sys.path.insert(0,d)", "def describe(d):return len(d)", "data.describe"),
                ("def outer():\n    def describe(d):sys.path.insert(0,d)\n    return describe",
                 "class Obj:\n    def describe(self,d):return len(d)\nobj=Obj()", "data.obj.describe")):
            with self.subTest(ref=ref):
                self.put("zboot.py", "import sys\n" + boot + "\n")
                self.put("data.py", data + "\n")
                self.put("app.py", f"import data\ndef check(**details):return {ref}(details)\n"
                         + "".join(f"check(job='job-{i}')\n" for i in range(32)))
                with patch.object(catalog, "python_aliases", wraps=catalog.python_aliases) as calls:
                    report = catalog.inspect_tree(self.root)
                self.assertEqual(support_files(self.root, report), [])
                self.assertEqual(calls.call_count, 3)

    def test_returned_attribute_keeps_its_factory_module(self):
        self.put(".agents/unused.py", "raise AssertionError()\n")
        self.put("side.py", "import sys\ndef run(d):sys.path.insert(0,d)\n")
        self.put("app.py", "import subprocess\ndef output(*args):\n"
                 "    result=subprocess.run(['git', *args])\n    return result.stdout\n"
                 + "".join(f"output('job-{i}')\n" for i in range(24)))
        with patch.object(catalog, "python_aliases", wraps=catalog.python_aliases) as calls:
            report = catalog.inspect_tree(self.root)
        self.assertEqual(support_files(self.root, report), [])
        self.assertEqual(calls.call_count, 2)
