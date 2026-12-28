"""Check Python imports against the files actually available to the disposable driver."""
from pathlib import Path
import sys

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "tests/verify_code_logic/test_full.py").is_file())
sys.path.insert(0, str(ROOT / "tests/verify_code_logic"))
from test_full import Project
from catalog import inspect_tree, read
from environment import support_files
from executor import ENVIRONMENT, run_cases


SEARCH = 'import sys\nsys.path.insert(0, ".agents/helpers")\n'
FEE = "def fee(n:int): return n * RATE\n"


class Dependencies(Project):
    def actual(self):
        index = inspect_tree(self.root)
        funcs, _ = self.analyze()
        key = next(k for k, f in funcs.items() if f["name"] == "fee") + "/sample"
        token = ENVIRONMENT.set({"support": support_files(self.root, index)})
        try:
            row = run_cases(self.root, index, funcs, {key: [4]}, "py", "local", 30, False)[key]
        finally:
            ENVIRONMENT.reset(token)
        return row.get("actual", row)

    def test_initializer(self):
        self.put("app.py", SEARCH + "from shop.prices import RATE\n" + FEE)
        self.put(".agents/helpers/shop/__init__.py", "from . import prices\nprices.RATE = 3\n")
        self.put(".agents/helpers/shop/prices.py", "RATE = 1\n")
        self.assertEqual(self.actual(), 12, "package initializer missing")

    def test_relative(self):
        self.put("app.py", SEARCH + "from shop.prices.fee import RATE\n" + FEE)
        self.put(".agents/helpers/shop/__init__.py", "")
        self.put(".agents/helpers/shop/prices/__init__.py", "")
        self.put(".agents/helpers/shop/prices/fee.py", "from .. import rates\nRATE = rates.BASE\n")
        self.put(".agents/helpers/shop/rates.py", "from .constants import BASE\n")
        self.put(".agents/helpers/shop/constants.py", "BASE = 3\n")
        self.assertEqual(self.actual(), 12, "relative support dependency missing")
        old = inspect_tree(self.root)["revision"]
        self.put(".agents/helpers/shop/constants.py", "BASE = 5\n")
        self.assertNotEqual(inspect_tree(self.root)["revision"], old)
        self.assertEqual(self.actual(), 20)

    def test_inherited_search_path(self):
        self.put("app.py", SEARCH + "from shop.prices import RATE\n" + FEE)
        self.put(".agents/helpers/shop/__init__.py", "")
        self.put(".agents/helpers/shop/prices.py", "from shop.rates import RATE\n")
        self.put(".agents/helpers/shop/rates.py", "RATE = 3\n")
        self.assertEqual(self.actual(), 12, "nested absolute dependency missing")
        # An ordinary module may sit between sys.path.insert and the import.
        self.put("bridge.py", "from shop.prices import RATE\n")
        self.put("app.py", SEARCH + "from bridge import RATE\n" + FEE)
        self.assertEqual(self.actual(), 12)

        # Module initialization can also configure subsequent imports.
        self.put("initialize.py", SEARCH)
        self.put("app.py", "import initialize\nfrom shop.prices import RATE\n" + FEE)
        self.assertEqual(self.actual(), 12)
        # Imports in a function body happen after module initialization.
        self.put("app.py", "def fee(n:int):\n    from shop.prices import RATE\n    return n * RATE\n" + SEARCH)
        self.assertEqual(self.actual(), 12)

        # A comma-separated import runs each initializer before the next name.
        self.put("app.py", SEARCH + "import shop, rates\nRATE = rates.RATE\n" + FEE)
        self.put(".agents/helpers/shop/__init__.py", 'import sys\nsys.path.insert(0, ".agents/earlier")\n')
        self.put(".agents/earlier/rates.py", "RATE = 3\n")
        self.put(".agents/helpers/rates.py", "RATE = 7\n")
        self.assertEqual(self.actual(), 12)

    def test_test_helper(self):
        self.put("app.py", "from test_helpers import RATE\n" + FEE)
        self.put("test_helpers.py", "from test.prices import RATE\n")
        self.put("test/__init__.py", "")
        self.put("test/prices.py", "RATE = 3\n")
        self.put("test_other.py", "raise AssertionError()\n")
        self.assertEqual(self.actual(), 12, "referenced test helper missing")
        index = inspect_tree(self.root)
        self.assertEqual(index["files"]["test_helpers.py"]["role"], "test")
        self.assertNotIn("test_other.py", support_files(self.root, index))
        self.put("app.py", 'import sys\nsys.path.insert(0, "test/support")\nfrom prices import RATE\n' + FEE)
        self.put("test/support/prices.py", "RATE = 3\n")
        self.assertEqual(self.actual(), 12)
        self.assertEqual(support_files(self.root, inspect_tree(self.root)), ["test/support/prices.py"])

    def test_import_from_path(self):
        result = self.rate_after_change('import sys\nsys.path.insert(0, "lib")\nfrom rates import RATE\n')
        self.assertEqual(self.sample(), 15, "incremental result kept old rate")
        self.check_fresh(result)

    def test_run_path(self):
        result = self.rate_after_change('import runpy\nRATE = runpy.run_path("lib/rates.py")["RATE"]\n')
        self.assertEqual(self.sample(), 15, "run path result kept old rate")
        self.check_fresh(result)

    def rate_after_change(self, imports):
        self.put("app.py", imports + FEE)
        self.put("lib/rates.py", "RATE = 3\n")
        self.put("other.py", "def untouched(n:int): return n + 2\n")
        self.put("verify-logic.json", dict(rules=[
            dict(text="triple", target="app.py::fee", expect="n*3"),
            dict(text="add two", target="other.py::untouched", expect="n+2")]))
        self.cli()
        self.assertEqual(self.sample(), 9)
        self.put("lib/rates.py", "RATE = 5\n")
        return self.cli("full", "--incremental")

    def check_fresh(self, incremental):
        self.assertGreaterEqual(incremental["reused"], 1)
        self.assertEqual(incremental["state"], "CONFIRMED")
        self.assertEqual(self.cli()["state"], incremental["state"])
        self.assertEqual(self.sample(), 15)

    def sample(self):
        functions = read(self.target() / "functions.json")
        key = next(k for k, f in functions.items() if f["name"] == "fee")
        rows = read(self.target() / "results.json")[key]["samples"]
        return next(r["actual"] for r in rows if r["args"] == [3])

    def test_nested_run_path(self):
        self.put("app.py", 'import runpy\nRATE = runpy.run_path(".agents/helpers/fee.py")["RATE"]\n' + FEE)
        self.put(".agents/helpers/fee.py",
                 'import runpy\nRATE = runpy.run_path(".agents/helpers/rates.py")["RATE"]\n')
        self.put(".agents/helpers/rates.py", "RATE = 3\n")
        self.assertEqual(self.actual(), 12, "nested dynamic dependency missing")
        self.put("app.py", 'import runpy\nRATE = runpy.run_path("tests/support/rates.py")["RATE"]\n' + FEE)
        self.put("tests/support/rates.py", "RATE = 3\n")
        self.assertEqual(self.actual(), 12)

        self.put("app.py", 'import runpy\nRATE = runpy.run_path(".agents/helpers")["RATE"]\n' + FEE)
        self.put(".agents/helpers/__main__.py", "from rates import RATE\n")
        self.assertEqual(self.actual(), 12)

    def test_exclusions(self):
        self.put("app.py", SEARCH + "from rates import RATE\n" + FEE)
        self.put(".agents/helpers/rates.py", "RATE = 3\n")
        self.put(".agents/helpers/unused.py", "raise AssertionError()\n")
        self.put(".agents/helpers/private_key.py", "raise AssertionError()\n")
        self.put(".agents/helpers/shop/__init__.py", "raise AssertionError()\n")
        index = inspect_tree(self.root)
        self.assertEqual(support_files(self.root, index), [".agents/helpers/rates.py"], "unrelated file staged")
        self.assertEqual(self.actual(), 12)
        self.put(".agents/helpers/unused.py", "UNUSED = 1\n")
        self.assertEqual(index["revision"], inspect_tree(self.root)["revision"])

    def test_assigned_search_paths(self):
        self.put(".agents/helpers/rates.py", "RATE = 3\n")
        for change in ('sys.path += [".agents/helpers"]', 'sys.path[:0] = [".agents/helpers"]',
                       'sys.path = [".agents/helpers"] + sys.path'):
            self.put("app.py", "import sys\n" + change + "\nfrom rates import RATE\n" + FEE)
            self.assertEqual(self.actual(), 12, "assigned search path missing")

    def test_loader_keywords(self):
        self.put(".agents/helpers/rates.py", "RATE = 3\n")
        self.put("app.py", 'import runpy\nRATE = runpy.run_path(path_name=".agents/helpers/rates.py")["RATE"]\n' + FEE)
        self.assertEqual(self.actual(), 12, "keyword loader target missing")
        self.put("app.py", 'from importlib.util import module_from_spec, spec_from_file_location\n'
                 's = spec_from_file_location("prices", location=".agents/helpers/rates.py")\n'
                 'm = module_from_spec(s)\ns.loader.exec_module(m)\nRATE = m.RATE\n' + FEE)
        self.assertEqual(self.actual(), 12)

        self.put(".agents/helpers/shop/__init__.py", "")
        self.put(".agents/helpers/shop/rates.py", "RATE = 3\n")
        self.put("app.py", SEARCH + 'from importlib import import_module as load\n'
                 'RATE = load(name=".rates", package="shop").RATE\n' + FEE)
        self.assertEqual(self.actual(), 12)

    def test_shadowed(self):
        self.put("app.py", "import sys\nsys.path.append('.agents/helpers')\nfrom rates import RATE\n" + FEE)
        self.put("rates.py", "RATE = 3\n")
        self.put(".agents/helpers/rates.py", "RATE = 7\n")
        index = inspect_tree(self.root)
        self.assertEqual(self.actual(), 12)
        self.assertEqual(support_files(self.root, index), [], "shadowed support tracked")
        self.put(".agents/helpers/rates.py", "RATE = 91\n")
        self.assertEqual(inspect_tree(self.root)["revision"], index["revision"])
        self.assertEqual(self.actual(), 12)
        self.put("app.py", SEARCH + "from rates import RATE\n" + FEE)
        self.assertEqual(self.actual(), 364)
