"""Regressions found by comparing fresh Python entry points to their staged files."""
from pathlib import Path
from tempfile import mkdtemp

from test_full import Project
from catalog import inspect_tree
from environment import support_files
from executor import ENVIRONMENT, run_cases


FEE = "def fee(n:int): return n * RATE\n"
LOAD = "from rates import RATE\n"
INSERT = "sys.path.insert(0, '.agents/helpers')\n"
HELPER = ".agents/helpers/rates.py"
RATES = {"rates.py": "RATE=3\n", HELPER: "RATE=5\n"}


class ImportOrder(Project):
    def observe(self, files, *names):
        self.root = Path(mkdtemp(dir=self.base))
        for path, source in files.items():
            self.put(path, source)
        index = inspect_tree(self.root)
        selected = support_files(self.root, index)
        funcs, _ = self.analyze()
        token = ENVIRONMENT.set({"support": selected})
        values = []
        try:
            # Each request here starts a separate Python interpreter.
            for name in names:
                key = next(k for k, f in funcs.items() if f["name"] == name) + "/sample"
                row = run_cases(self.root, index, funcs, {key: [4]}, "py", "local", 30, False)[key]
                values.append(row.get("actual", row))
        finally:
            ENVIRONMENT.reset(token)
        return values, selected

    def test_independent_entry_points(self):
        for path in ("app.py", "z.py"):
            with self.subTest(first=path):
                files = RATES | {
                    path: "import rates, bridge\ndef combined(n:int): return bridge.fee(n)\n",
                    "bridge.py": "import sys\n" + INSERT + LOAD + FEE,
                }
                self.assertEqual(self.observe(files, "combined", "fee"), ([12, 20], [HELPER]))

    def test_setup_runs_only_when_invoked(self):
        definition = "import sys\ndef setup():\n    " + INSERT
        for call in ("", "setup()\n"):
            with self.subTest(call=call):
                files = RATES | {"app.py": definition + call + LOAD + FEE}
                self.assertEqual(self.observe(files, "fee"), ([20], [HELPER]) if call else ([12], []))

    def test_positions_include_absent_and_duplicate_directories(self):
        for exists, count in ((False, 1), (True, 1), (True, 2)):
            with self.subTest(exists=exists, count=count):
                paths = "sys.path.insert(0, 'plugins')\n" * count
                paths += f"sys.path.insert({count}, '.agents/helpers')\n"
                files = RATES | {"app.py": "import sys\n" + paths + LOAD + FEE}
                if exists:
                    files["plugins/other.py"] = "VALUE=0\n"
                self.assertEqual(self.observe(files, "fee"), ([20], [HELPER]))

    def test_namespace_package_across_two_directories(self):
        files = {
            "app.py": "import sys\n" + INSERT + "sys.path.append('.agents/other')\nfrom shop.prices import RATE\n" + FEE,
            ".agents/helpers/shop/prices.py": "from .rates import RATE\n",
            ".agents/other/shop/rates.py": "RATE=5\n",
        }
        self.assertEqual(self.observe(files, "fee"),
                         ([20], [".agents/helpers/shop/prices.py", ".agents/other/shop/rates.py"]))

    def test_cached_import_shared_with_siblings(self):
        files = RATES | {
            "app.py": "import sys\n" + INSERT + "import first\nsys.path.insert(0,'.agents/other')\n"
                      "from second import RATE\n" + FEE,
            ".agents/helpers/first.py": "import rates\n",
            ".agents/helpers/second.py": LOAD,
            ".agents/other/rates.py": "RATE=7\n",
        }
        expected = [".agents/helpers/first.py", HELPER, ".agents/helpers/second.py"]
        self.assertEqual(self.observe(files, "fee"), ([20], expected))

    def test_repeated_calls_apply_edits_each_time(self):
        header = ("import sys\ndef setup(): sys.path.insert(0, 'plugins')\n"
                  "def prepare(): setup()\n")
        for count in (1, 2):
            with self.subTest(count=count):
                code = header + "prepare()\n" * count + "sys.path.insert(2, '.agents/helpers')\n"
                files = RATES | {"app.py": code + LOAD + FEE, "plugins/other.py": "VALUE=0\n"}
                self.assertEqual(self.observe(files, "fee"), ([20], [HELPER]) if count == 2 else ([12], []))

    def check_edited_path(self, operation, value):
        other = ".agents/b/rates.py"
        code = "import sys\n" + INSERT + "sys.path.insert(0, '.agents/b')\n" + operation + "\n"
        files = RATES | {"app.py": code + LOAD + FEE, other: "RATE=7\n"}
        expected = {12: [], 20: [HELPER], 28: [other]}
        self.assertEqual(self.observe(files, "fee"), ([value], expected[value]))

    def test_removal_and_reordering(self):
        for operation, value in (
                ("sys.path.pop(0)", 20), ("del sys.path[0]", 20), ("del sys.path[:1]", 20),
                ("sys.path.remove('.agents/b')", 20),
                ("sys.path.clear()\nsys.path.append('.agents/helpers')", 20),
                ("sys.path.append(sys.path.pop(0))", 20),
                ("sys.path.reverse()", 12), ("sys.path.reverse()\nsys.path.reverse()", 28),
                ("sys.path.pop()", 28)):
            with self.subTest(operation=operation):
                self.check_edited_path(operation, value)

    def test_slice_and_element_reads(self):
        for operation, value in (
                ("sys.path = sys.path[1:]", 20), ("sys.path[:1] = []", 20),
                ("sys.path = [sys.path[1], *sys.path]", 20),
                ("sys.path = sys.path[::-1]", 12), ("sys.path = list(reversed(sys.path))", 12),
                ("sys.path[0], sys.path[1] = sys.path[1], sys.path[0]", 20),
                ("sys.path = sys.path.copy()[1:]", 20)):
            with self.subTest(operation=operation):
                self.check_edited_path(operation, value)

    def test_class_initializers(self):
        method = "class Setup:\n    @staticmethod\n    def prepare(): " + INSERT
        instance = "class Setup:\n    def prepare(self): " + INSERT
        for code, value in (
                (method + "Setup.prepare()\n", 20), (method, 12),
                (method + "import rates\nSetup.prepare()\n", 12),
                ("class Setup:\n    @classmethod\n    def prepare(cls): " + INSERT + "Setup.prepare()\n", 20),
                ("class Setup:\n    def __init__(self): " + INSERT + "Setup()\n", 20),
                (instance + "Setup().prepare()\n", 20), (instance + "s=Setup()\ns.prepare()\n", 20),
                ("import bootstrap\nbootstrap.Setup.prepare()\n", 20),
                ("from bootstrap import Setup\nSetup.prepare()\n", 20)):
            with self.subTest(code=code):
                files = RATES | {"app.py": "import sys\n" + code + LOAD + FEE, "bootstrap.py": "import sys\n" + method}
                self.assertEqual(self.observe(files, "fee"), ([value], [HELPER] if value == 20 else []))

    def test_nested_initializers(self):
        outer = "def prepare():\n    def setup(): " + INSERT + "    setup()\n"
        for code, value in (
                (outer + "prepare()\n", 20), (outer, 12),
                ("(lambda: " + INSERT.rstrip() + ")()\n", 20),
                ("def bind(cls):\n    " + INSERT + "    return cls\n@bind\nclass Setup: pass\n", 20),
                ("def setup(): " + INSERT + "for init in (setup,): init()\n", 20),
                ("def setup(): " + INSERT + "def prepare():\n    def setup(): pass\n    setup()\nprepare()\n", 12),
                ("def prepare():\n    setup=lambda: " + INSERT + "    setup()\nprepare()\n", 20),
                ("def prepare():\n    def wrap():\n        def setup(): " + INSERT
                 + "        setup()\n    wrap()\nprepare()\n", 20)):
            with self.subTest(code=code):
                files = RATES | {"app.py": "import sys\n" + code + LOAD + FEE}
                self.assertEqual(self.observe(files, "fee"), ([value], [HELPER] if value == 20 else []))

    def test_augmented_search_path(self):
        for operation, value in (
                ("sys.path[:1] += ['.agents/helpers']", 28), ("sys.path[:1] += []", 28),
                ("sys.path[:1] *= 0", 20), ("sys.path *= 0\nsys.path.append('.agents/helpers')", 20),
                ("sys.path[:1] *= 2\nsys.path.pop(0)", 28),
                ("sys.path = ['.agents/helpers'] * 2 + sys.path", 20),
                ("sys.path.insert(0, '.agents/' + 'helpers')", 20),
                ("sys.path.sort()", 12), ("sys.path.sort(reverse=True)", 20)):
            with self.subTest(operation=operation):
                self.check_edited_path(operation, value)

    def test_saved_search_paths(self):
        for operation, value in (
                ("old=sys.path.copy()\nsys.path.pop(0)\nsys.path=old", 28),
                ("old=sys.path[1:]\nsys.path=old", 20), ("p=sys.path\np.pop(0)", 20),
                ("old=sys.path[:]\nsys.path.pop(0)\nsys.path[:]=old", 28),
                ("old=sys.path[0]\nsys.path.pop(0)\nsys.path.insert(0,old)", 28),
                ("old=sys.path.pop(0)\nsys.path.insert(0,old)", 28),
                ("old=sys.path\nsys.path=['.agents/helpers']\nsys.path=old", 28),
                ("p=sys.path\np=[]", 28)):
            with self.subTest(operation=operation):
                self.check_edited_path(operation, value)

    def test_module_values_survive_into_function(self):
        prefix = "import sys\n" + INSERT + "sys.path.insert(0, '.agents/b')\n"
        for setup, restore in (
                ("old=sys.path.copy()\nsys.path.pop(0)", "sys.path[:]=old"),
                ("old=list(sys.path)\nsys.path.pop(0)", "sys.path[:]=old"),
                ("old=sys.path[0]\nsys.path.pop(0)", "sys.path.insert(0, old)"),
                ("old=sys.path.pop(0)", "sys.path.insert(0, old)"),
                ("old=sys.path\nsys.path=sys.path[1:]", "sys.path=old")):
            with self.subTest(setup=setup):
                code = prefix + setup + "\ndef fee(n:int):\n    " + restore + "\n    " + LOAD + "    return n*RATE\n"
                files = RATES | {"app.py": code, ".agents/b/rates.py": "RATE=7\n"}
                self.assertEqual(self.observe(files, "fee"), ([28], [".agents/b/rates.py"]))

        # An imported initializer and its public function see the same saved list.
        for invoke in ("bootstrap.restore()\n" + LOAD + FEE,
                       "def fee(n:int):\n    bootstrap.restore()\n    " + LOAD + "    return n*RATE\n"):
            with self.subTest(invoke=invoke):
                files = RATES | {
                    "app.py": prefix + "import bootstrap\nsys.path.pop(0)\n" + invoke,
                    "bootstrap.py": "import sys\nold=sys.path.copy()\ndef restore(): sys.path[:]=old\n",
                    ".agents/b/rates.py": "RATE=7\n",
                }
                self.assertEqual(self.observe(files, "fee"), ([28], [".agents/b/rates.py"]))

    def test_copies_and_rebinding(self):
        for operation, value in (
                ("p=sys.path\nsys.path=sys.path.copy()\np.pop(0)", 28),
                ("from sys import path as p\nsys.path=sys.path.copy()\np.pop(0)", 28),
                ("p=sys.path\nsys.path=sys.path.copy()\np.pop(0)\nsys.path=p", 20),
                ("p=sys.path\nsys.path=sys.path[:]\ndel p[:1]", 28),
                ("p=sys.path.copy()\np.pop(0)\nsys.path=p", 20),
                ("p=sys.path.copy()\nq=p\nq.pop(0)\nsys.path=p", 20),
                ("p=sys.path.copy()\nq=p.copy()\nq.pop(0)\nsys.path=p", 28),
                ("p=['.agents/b', '.agents/helpers']\nsys.path=p\np.pop(0)", 20),
                ("p=sys.path\np.pop(0)\nsys.path=sys.path.copy()", 20),
                ("p=sys.path\nsys.path=sys.path[:1]\nsys.path=p\np.pop(0)", 20)):
            with self.subTest(operation=operation):
                self.check_edited_path(operation, value)

    def test_functions_receive_independent_backups(self):
        header = ("import sys\n" + INSERT + "sys.path.insert(0, '.agents/b')\n"
                  "old=sys.path.copy()\nsys.path.pop(0)\n")
        restore = "    sys.path[:]=old\n    " + LOAD + "    return n*RATE\n"
        funcs = "def first(n:int):\n    old.pop(0)\n" + restore + "def second(n:int):\n" + restore
        files = RATES | {"app.py": header + funcs, ".agents/b/rates.py": "RATE=7\n"}
        self.assertEqual(self.observe(files, "first", "second"), ([20, 28], [".agents/b/rates.py", HELPER]))

    def test_imported_search_lists(self):
        header = "import sys\n" + INSERT + "sys.path.insert(0, '.agents/b')\n"
        other = ".agents/b/rates.py"
        for setup, restore, value in (
                ("from bootstrap import old\nsys.path.pop(0)", "sys.path[:]=old", 28),
                ("import bootstrap as boot\nsys.path.pop(0)", "sys.path=boot.old", 28),
                ("from bootstrap import old as p\np.pop(0)", "sys.path[:]=p", 20),
                ("import bootstrap\nbootstrap.old.pop(0)", "sys.path[:]=bootstrap.old", 20),
                ("from bootstrap import old\np=old\np.pop(0)", "sys.path=old", 20),
                ("", "import bootstrap\n    sys.path.pop(0)\n    sys.path=bootstrap.old", 28)):
            with self.subTest(setup=setup, restore=restore):
                app = header + setup + "\ndef fee(n:int):\n    " + restore + "\n    " + LOAD + "    return n*RATE\n"
                files = RATES | {"app.py": app, other: "RATE=7\n", "bootstrap.py": "import sys\nold=sys.path.copy()\n"}
                self.assertEqual(self.observe(files, "fee"), ([value], [other if value == 28 else HELPER]))

        # Imports can expose the same object through another module.
        for operation, value in (
                ("from settings import config\nsys.path.pop(0)\nsys.path=config.old", 28),
                ("from settings import old\nsys.path.pop(0)\nsys.path=old", 28),
                ("import api\nsys.path.pop(0)\nsys.path=api.snapshot", 28),
                ("import api\napi.advance()\nsys.path=api.old", 20)):
            with self.subTest(operation=operation):
                files = RATES | {
                    "app.py": header + operation + "\n" + LOAD + FEE, other: "RATE=7\n",
                    "settings/__init__.py": "from .config import old\n",
                    "settings/config.py": "import sys\nold=sys.path.copy()\n",
                    "api.py": "from settings.config import old\nsnapshot=old\ndef advance(): old.pop(0)\n",
                }
                self.assertEqual(self.observe(files, "fee"), ([value], [other if value == 28 else HELPER]))

    def test_chained_assignments(self):
        for operation in ("p=sys.path=sys.path.copy()\np.pop(0)",
                          "sys.path=p=sys.path.copy()\np.pop(0)",
                          "sys.path=p=q=sys.path[:]\nq.pop(0)",
                          "p=sys.path=sys.path[:]\nsys.path.pop(0)\nsys.path=p",
                          "p=sys.path=['.agents/b','.agents/helpers','.']\np.pop(0)",
                          "p=q=sys.path.copy()\nq.pop(0)\nsys.path=p"):
            with self.subTest(operation=operation):
                self.check_edited_path(operation, 20)

        app = ("import sys\n" + INSERT + "sys.path.insert(0, '.agents/b')\n"
               "def fee(n:int):\n    sys.path=p=sys.path[:]\n    p.pop(0)\n    " + LOAD + "    return n*RATE\n")
        self.assertEqual(self.observe(RATES | {"app.py": app, ".agents/b/rates.py": "RATE=7\n"}, "fee"),
                         ([20], [HELPER]))

    def test_unpacked_search_paths(self):
        for operation, value in (
                ("p,q=sys.path[:],sys.path[1:]\nsys.path=q", 20),
                ("p,q=sys.path[:2]\nsys.path.pop(0)\nsys.path.insert(0,p)", 28),
                ("p,q=sys.path[:2]\nsys.path[:2]=[q,p]", 20),
                ("[p,q]=sys.path[:2]\nsys.path[:2]=[q,p]", 20),
                ("first,*rest=sys.path\nsys.path=rest", 20),
                ("sys.path,p=sys.path[1:],sys.path\nsys.path=p", 28),
                ("sys.path[0],sys.path[1]=sys.path[1],sys.path[0]", 20)):
            with self.subTest(operation=operation):
                self.check_edited_path(operation, value)

    def test_evaluate_before_later_pop(self):
        for operation, value in (
                ("old,x=sys.path.copy(),sys.path.pop(0)\nsys.path[:]=old", 28),
                ("old,x=sys.path[:],sys.path.pop(0)\nsys.path[:]=old", 28),
                ("old,x=sys.path[0],sys.path.pop(0)\nsys.path.insert(0,old)", 28),
                ("old,x=sys.path[1],sys.path.pop(0)\nsys.path.insert(0,old)", 20),
                ("x,old=sys.path.pop(0),sys.path.copy()\nsys.path=old", 20),
                ("old,x=sys.path,sys.path.pop(0)\nsys.path=old", 20),
                ("old,*rest=sys.path[:],sys.path.pop(0)\nsys.path=old", 28),
                ("(old,x),y=(sys.path[:],sys.path.pop(0)),sys.path.pop(0)\nsys.path=old", 28),
                ("sys.path[:2]=[sys.path[0],sys.path.pop(0)]", 28),
                ("sys.path=[*sys.path,sys.path.pop(0)]", 28),
                ("sys.path=sys.path[:]+[sys.path.pop(0)]", 28)):
            with self.subTest(operation=operation):
                self.check_edited_path(operation, value)

    def test_delete_from_distinct_lists(self):
        for deletion in ("p[0],sys.path[0]", "sys.path[0],p[0]", "(p[0],sys.path[0])",
                         "[p[0],sys.path[0]]", "p[:1],sys.path[1]", "q[0],p[0],sys.path[1]"):
            with self.subTest(deletion=deletion):
                self.check_edited_path("p=sys.path[:]\nq=[0,1]\ndel " + deletion + "\nsys.path=p", 20)
        self.check_edited_path("p=sys.path\ndel p[0],sys.path[0]", 12)

    def test_rebind_imported_list(self):
        header = "import sys\n" + INSERT + "sys.path.insert(0, '.agents/b')\nimport bootstrap\n"
        other = ".agents/b/rates.py"
        change = "bootstrap.old=bootstrap.old[1:]\n"
        for operation, value in (
                (change + "sys.path=bootstrap.old", 20),
                (change + "from bootstrap import old\nsys.path=old", 20),
                ("from bootstrap import old\n" + change + "sys.path=old", 28),
                ("p=bootstrap.old\n" + change + "sys.path=p", 28),
                ("sys.path.pop(0)\nbootstrap.old=sys.path.copy()\nsys.path=bootstrap.old", 20),
                ("from bootstrap import old\nbootstrap.old[:1]=[]\nsys.path=old", 20),
                ("del bootstrap.old[0],sys.path[0]\nsys.path=bootstrap.old", 20),
                (change + "bootstrap.restore()", 20),
                (change, 28)):
            with self.subTest(operation=operation):
                files = RATES | {
                    "app.py": header + operation + "\n" + LOAD + FEE, other: "RATE=7\n",
                    "bootstrap.py": "import sys\nold=sys.path.copy()\ndef restore(): sys.path=old\n",
                }
                self.assertEqual(self.observe(files, "fee"), ([value], [other if value == 28 else HELPER]))

        # An earlier import through a forwarding module keeps its value.
        for member in ("old", "snapshot"):
            for early, value in ((True, 28), (False, 20)):
                with self.subTest(member=member, early=early):
                    setup = "import api\n" + change if early else change + "import api\n"
                    files = RATES | {
                        "app.py": header + setup + "sys.path=api." + member + "\n" + LOAD + FEE,
                        "bootstrap.py": "import sys\nold=sys.path.copy()\n",
                        "api.py": "from bootstrap import old\nsnapshot=old\n",
                        other: "RATE=7\n",
                    }
                    self.assertEqual(self.observe(files, "fee"), ([value], [other if value == 28 else HELPER]))

    def check_transferred_list(self, initializer, expected, *, use="api.saved", package=False):
        header = "import sys\n" + INSERT + "sys.path.insert(0, '.agents/b')\n"
        folder = "pkg/" if package else ""
        load = "from pkg import config, api\n" if package else "import config, api\n"
        setter = ("from . " if package else "") + "import config\nconfig.old=config.old[1:]\n"
        other = ".agents/b/rates.py"
        files = RATES | {
            "app.py": header + load + "sys.path=" + use + "\n" + LOAD + FEE,
            folder + "config.py": "import sys\nold=sys.path.copy()\ndef edit(): old.pop(0)\n",
            folder + "api.py": initializer + "\n",
            folder + "setter.py": setter,
            other: "RATE=7\n",
        }
        if package:
            files["pkg/__init__.py"] = ""
        self.assertEqual(self.observe(files, "fee"), ([expected], [other if expected == 28 else HELPER]))

    def test_third_module_edits_a_saved_list(self):
        for source, value in (
                ("import config\ndel config.old[0]", 20),
                ("from config import old\nold[:1]=[]", 20),
                ("import config\np=config.old\np.pop(0)", 20),
                ("from config import old\np=q=old\nq.pop(0)", 20),
                ("import config\ndef apply(): del config.old[0]\napply()", 20),
                ("from config import old\np=old.copy()\ndel p[0]", 28)):
            with self.subTest(source=source):
                self.check_transferred_list(source, value, use="config.old")

    def test_third_module_exposes_a_derived_list(self):
        for source, value in (
                ("import config\nsaved=config.old[1:]", 20),
                ("from config import old\nsaved=old.copy()", 28),
                ("from config import old\nsaved=list(old)", 28),
                ("from config import old\nfirst,*saved=old", 20),
                ("import sys\ndummy=sys.path.copy()\nimport config\nsaved=config.old[1:]", 20),
                ("from config import old\nsaved=old.copy()\nold.pop(0)", 28),
                ("from config import old\nold.pop(0)\nsaved=old.copy()", 20)):
            with self.subTest(source=source):
                self.check_transferred_list(source, value)

    def test_forwarding_binds_before_later_replacement(self):
        for read in ("from config import old as saved", "import config\nsaved=config.old"):
            for write in ("import config\nconfig.old=config.old[1:]", "import setter"):
                with self.subTest(read=read, write=write):
                    self.check_transferred_list(read + "\n" + write, 28)
                    self.check_transferred_list(write + "\n" + read, 20)

    def test_package_relative_transfers(self):
        for source, value in (
                ("from .config import old\nsaved=old[1:]", 20),
                ("from . import config as c\nsaved=c.old.copy()\nsaved.pop(0)", 20),
                ("from . import config\ndel config.old[0]\nsaved=config.old", 20),
                ("from .config import old as saved\nfrom . import setter", 28),
                ("from . import setter\nfrom .config import old as saved", 20),
                ("from . import config\nconfig.edit()\nsaved=config.old", 20),
                ("from .config import edit,old\nedit()\nsaved=old", 20),
                ("from pkg.config import old\nsaved=old.copy()\nold.pop(0)", 28)):
            with self.subTest(source=source):
                self.check_transferred_list(source, value, package=True)

    def check_public_setup(self, code, value, *, relative=False):
        other = ".agents/b/rates.py"
        definition = ("import sys\ndef setup(): sys.path.pop(0)\n"
                      "class Setup:\n    @staticmethod\n    def configure(): setup()\n"
                      "class Init:\n    def __init__(self):setup()\n")
        entry = "import pkg.starter" if relative else code
        files = RATES | {
            "app.py": "import sys\n" + INSERT + "sys.path.insert(0,'.agents/b')\n" + entry + "\n" + LOAD + FEE,
            "config.py": definition,
            "api.py": "from config import setup, Setup, Init\nfrom config import setup as advance\n",
            "top.py": "from api import advance as run\n",
            "gateway.py": "import config as module\napply=module.setup\n",
            "pkg/__init__.py": "from .config import setup, Setup\nfrom .config import setup as advance\n",
            "pkg/config.py": definition,
            other: "RATE=7\n",
        }
        if relative:
            files["pkg/starter.py"] = code + "\n"
            files["pkg/inner/__init__.py"] = ""
            files["pkg/inner/one.py"] = "from .. import setup as perform\n"
        self.assertEqual(self.observe(files, "fee"), ([value], {12: [], 20: [HELPER], 28: [other]}[value]))

    def test_explicit_function_exports(self):
        for code in ("from api import setup\nsetup()", "from api import setup as start\nstart()",
                     "import api\napi.advance()", "from top import run\nrun()",
                     "from top import run\ndef prepare(): run()\nprepare()",
                     "from gateway import module\nmodule.setup()", "import gateway\ngateway.apply()",
                     "from api import Setup\nSetup.configure()", "from api import Init\nInit()"):
            with self.subTest(code=code):
                self.check_public_setup(code, 20)

    def test_package_exports(self):
        for code in ("from pkg import setup\nsetup()", "import pkg as p\np.advance()",
                     "from pkg import config\nconfig.setup()", "from pkg import Setup\nSetup.configure()"):
            with self.subTest(code=code):
                self.check_public_setup(code, 20)
        for code in ("from . import setup\nsetup()", "from . import advance as go\ngo()",
                     "from . import config as c\nc.setup()", "from .inner.one import perform\nperform()"):
            with self.subTest(relative=code):
                self.check_public_setup(code, 20, relative=True)

    def test_exported_call_order(self):
        for code, value in (("from api import setup", 28),
                            ("from api import setup\nsetup()\nsetup()", 12),
                            ("import rates\nfrom top import run\nrun()", 28)):
            with self.subTest(code=code):
                self.check_public_setup(code, value)

    def test_namespace_public_setup(self):
        other = ".agents/b/rates.py"
        code = "import sys\n" + INSERT + "sys.path.insert(0,'.agents/b')\n"
        code += "sys.path.extend(['.agents/tools','.agents/other'])\n"
        api = ".agents/tools/pkg/api.py"
        for origin in (".agents/tools", ".agents/other"):
            config = origin + "/pkg/config.py"
            for entry in ("from pkg import api\napi.setup()", "from pkg.api import start\nstart()",
                          "from pkg.api import setup\nsetup()"):
                with self.subTest(origin=origin, entry=entry):
                    files = RATES | {
                        "app.py": code + entry + "\n" + LOAD + FEE,
                        api: "from .config import setup\nfrom . import config\nstart=config.setup\n",
                        config: "import sys\ndef setup():sys.path.pop(0)\n",
                        other: "RATE=7\n",
                    }
                    self.assertEqual(self.observe(files, "fee"), ([20], sorted((api, config, HELPER))))

    def test_assigned_modules_and_functions(self):
        for code in ("import config\nc=config\nc.setup()",
                     "import config as c\nd=c\nd.setup()",
                     "import config\nc=config\nstart=c.setup\nstart()",
                     "import pkg.config\nc=pkg.config\nc.setup()",
                     "import config\nc, num=config, 1\nc.setup()",
                     "from config import setup\nstart, stop = setup, None\nstart()",
                     "from config import setup\n[start] = [setup]\nstart()",
                     "from config import setup\nsteps = [setup]\nsteps[0]()",
                     "def init():\n    import config\n    c=config\n    c.setup()\ninit()"):
            with self.subTest(code=code):
                self.check_public_setup(code, 20)
        for code, expected in (("import config\nc=config", 28),
                               ("import rates\nimport config\nc=config\nc.setup()", 28),
                               ("import config\nc=config\nc.setup()\nc.setup()", 12)):
            with self.subTest(code=code):
                self.check_public_setup(code, expected)

    def test_assignments_published_by_another_module(self):
        other = ".agents/b/rates.py"
        header = "import sys\n" + INSERT + "sys.path.insert(0,'.agents/b')\n"
        for code in ("from api import c\nc.setup()", "import api\napi.c.setup()",
                     "from api import worker\nworker.configure()", "import api\napi.worker.configure()",
                     "from api import job\njob()", "from api import Bundle\nBundle.run()",
                     "from api import Bundle\nBundle.c.setup()"):
            with self.subTest(code=code):
                files = RATES | {
                    "app.py": header + code + "\n" + LOAD + FEE,
                    "config.py": ("import sys\ndef setup(): sys.path.pop(0)\n"
                                  "class Worker:\n    def configure(self): setup()\n"
                                  "    def __call__(self): self.configure()\n"),
                    "api.py": ("import config\nc=config\nworker=config.Worker()\njob=worker\n"
                               "class Bundle:\n    c=config\n    run=config.setup\n"),
                    other: "RATE=7\n",
                }
                self.assertEqual(self.observe(files, "fee"), ([20], [HELPER]))

    def test_list_through_an_assigned_module(self):
        for code, value in (("import config\nc=config\nc.old.pop(0)\nsaved=c.old", 20),
                            ("import config\nc=config\nsaved=c.old", 28),
                            ("from . import config\nc=config\nsaved=c.old[1:]", 20)):
            with self.subTest(code=code):
                self.check_transferred_list(code, value, package="from ." in code)
        self.check_transferred_list("import config\nc=config", 28, use="api.c.old")
        self.check_transferred_list("import config\nc=config\nc.old.pop(0)", 20, use="api.c.old")

    def test_sys_module_aliases(self):
        for code in ("s=sys\ns.path.pop(0)", "s=sys\ns.path=s.path[1:]",
                     "import sys as s\ns2=s\np=s2.path\np.pop(0)",
                     "from config import sys as s\ns.path.pop(0)",
                     "import config\nconfig.sys.path.pop(0)",
                     "import config as c\ns=c.sys\ns.path.pop(0)"):
            with self.subTest(code=code):
                self.check_public_setup(code, 20)

    def test_saved_path_methods(self):
        for code, value in (("take=sys.path.pop\ntake(0)", 20),
                            ("p=sys.path\nremove=p.pop\nremove(0)", 20),
                            ("take=sys.path.pop\nsys.path.append(take(0))", 20),
                            ("remove=sys.path.pop\nremove(0)\nremove(0)", 12),
                            ("insert=sys.path.insert\ninsert(0,'.agents/helpers')", 20),
                            ("copy=sys.path.copy\nold=copy()\nsys.path.pop(0)\nsys.path=old", 28),
                            ("p=sys.path\nmove=p.pop\nsys.path=sys.path[:]\nmove(0)", 28),
                            ("p=sys.path\nmove=sys.path.pop\nsys.path=sys.path[:]\nmove(0)\nsys.path=p", 20)):
            with self.subTest(code=code):
                self.check_public_setup(code, value)

    def test_assigned_loaders_refresh_samples(self):
        from test_python_dependencies import Dependencies

        for code in ("import sys\ns=sys\ns.path.insert(0,'lib')\n" + LOAD,
                     "from sys import path\nadd=path.insert\nadd(0,'lib')\n" + LOAD,
                     "from runpy import run_path\nread=run_path\nRATE=read('lib/rates.py')['RATE']\n"):
            with self.subTest(code=code):
                case = Dependencies()
                case.z = self.z
                case.setUp()
                try:
                    result = case.rate_after_change(code)
                    self.assertEqual(case.sample(), 15)
                    case.check_fresh(result)
                finally:
                    case.doCleanups()

    def test_reassigned_calls_resolve_at_call_time(self):
        second = ".agents/b/rates.py"
        header = "import sys\n" + INSERT + "sys.path.insert(0,'.agents/b')\nimport config, other\n"
        for code, expected in (
                ("c=config\nc.setup()\nc=other", 20),
                ("c=config\nc.setup()\nc=other\nc.setup()", 20),
                ("c=config\nimport other as c\nc.setup()", 28),
                ("c=config\ndef f():\n    import other as c\n    c.setup()\nf()", 28),
                ("start=config.setup\nstart()\nstart=other.setup", 20),
                ("c=config\ndef f(): c.setup()\nf()\nc=other", 20),
                ("c=config\ndef f(): c.setup()\nc=other\nf()", 28),
                ("c=other\ndef f(): c.setup()\nf()\nc=config\nf()", 20),
                ("c=config\ndef f(): c.setup()\nf()\nc=other\nf()\nc=config\nf()", 12),
                ("from config import setup as go\ndef f(): go()\nf()\nfrom other import setup as go\nf()", 20)):
            with self.subTest(code=code):
                files = RATES | {
                    "app.py": header + code + "\n" + LOAD + FEE,
                    "config.py": "import sys\ndef setup(): sys.path.pop(0)\n",
                    "other.py": "def setup(): pass\n",
                    second: "RATE=7\n",
                }
                self.assertEqual(self.observe(files, "fee"), ([expected], {12: [], 20: [HELPER], 28: [second]}[expected]))

    def test_method_names_do_not_imply_a_path_edit(self):
        second = ".agents/b/rates.py"
        header = "import sys\n" + INSERT + "sys.path.insert(0,'.agents/b')\nimport config\n"
        for code, expected in (
                ("run=config.remove\nrun()", 20),
                ("run=config.copy\nrun()", 20),
                ("from api import action\naction()", 20),
                ("worker=config.Steps()\ntake=worker.remove\ntake()", 20),
                ("p=config.old\ntake=p.pop\ntake(0)\nsys.path=p", 20),
                ("vals=[1]\ntake=vals.pop\ntake(0)", 28),
                ("options={'x':0}\nget=options.pop\nget('x')", 28)):
            with self.subTest(code=code):
                files = RATES | {
                    "app.py": header + code + "\n" + LOAD + FEE,
                    "config.py": ("import sys\nold=sys.path.copy()\n"
                                  "def remove():sys.path.pop(0)\ndef copy():remove()\n"
                                  "class Steps:\n    def remove(self):remove()\n"),
                    "api.py": "import config\naction=config.remove\n",
                    second: "RATE=7\n",
                }
                self.assertEqual(self.observe(files, "fee"), ([expected], [HELPER if expected == 20 else second]))

    def test_literal_loaders_return_the_loaded_module(self):
        load = "from importlib import import_module as load\n"
        for code, expected in (
                (load + "mod=load('config')", 28),
                (load + "mod=load('config')\nmod.setup()", 20),
                (load + "mod=load('config')\nmod.setup()\nmod.setup()", 12),
                (load + "import rates\nload('config').setup()", 28),
                (load + "load(name='.config',package='pkg').setup()", 20),
                (load + "mod=load('pkg')\nmod.advance()", 20),
                ("import importlib\nimportlib.import_module('config').Setup.configure()", 20),
                ("mod=__import__('config')\nmod.setup()", 20),
                ("__import__('pkg.config').config.setup()", 20),
                ("__import__('pkg.config',fromlist=['setup']).setup()", 20)):
            with self.subTest(code=code):
                self.check_public_setup(code, expected)

    def check_binding(self, code, expected):
        second = ".agents/b/rates.py"
        header = "import sys, other\n" + INSERT + "sys.path.insert(0,'.agents/b')\n"
        files = RATES | {
            "app.py": header + code + "\n" + LOAD + FEE,
            "other.py": "path=['x']\ndef setup():pass\n",
            "config.py": "import sys\nold=sys.path.copy()\ndef setup():sys.path.pop(0)\n",
            "tools.py": ("from importlib import import_module as lookup\nimport sys as system\n"
                         "take=system.path.pop\nload=lookup\n"),
            "gateway.py": "import tools\n",
            second: "RATE=7\n",
        }
        self.assertEqual(self.observe(files, "fee"), ([expected], {12: [], 20: [HELPER], 28: [second]}[expected]))

    def test_calls_precede_later_reassignments(self):
        for code in (
                "def setup():sys.path.pop(0)\nstart=setup\nstart()\nstart=other.setup",
                "def setup():sys.path.pop(0)\nstart=setup\nstart()\nfrom other import setup as start",
                "def setup():sys.path.pop(0)\ndef run():\n    f=setup\n    f()\n    f=other.setup\nrun()",
                "class Start:\n    def __init__(self):sys.path.pop(0)\nf=Start\nf()\nf=other.setup",
                "f=lambda:sys.path.pop(0)\nf()\nf=other.setup",
                "def run():\n    f=lambda:sys.path.pop(0)\n    f()\n    f=other.setup\nrun()"):
            with self.subTest(code=code):
                self.check_binding(code, 20)

    def test_calls_read_the_current_path_binding(self):
        definition = "def init():s.path.pop(0)\n"
        for code, expected in (
                ("s=sys\n" + definition + "init()\ns=other", 20),
                ("s=sys\n" + definition + "s=other\ninit()", 28),
                ("s=other\n" + definition + "init()\ns=sys\ninit()", 20),
                ("s=sys\n" + definition + "init()\ns=other\ninit()\ns=sys\ninit()", 12),
                ("import sys as s\n" + definition + "init()\nimport other as s", 20),
                ("from config import sys as s\n" + definition + "init()\ns=other", 20),
                ("s=sys\ndef init():s.path=s.path[1:]\ninit()\ns=other", 20),
                ("s=sys\ndef init():del s.path[0]\ninit()\ns=other", 20),
                ("def run():\n    s=sys\n    def init():s.path.pop(0)\n    init()\n    s=other\nrun()", 20)):
            with self.subTest(code=code):
                self.check_binding(code, expected)

    def test_saved_receiver_precedes_a_new_search_list(self):
        for capture, action, replacement in (("p=sys.path", "p.pop(0)", "p=other.path"),
                                             ("take=sys.path.pop", "take(0)", "take=other.path.pop")):
            for detach, expected in (("", 20), ("sys.path=sys.path[:]\n", 28)):
                with self.subTest(capture=capture, detach=detach):
                    code = capture + "\ndef init():" + action + "\n" + detach + "init()\n" + replacement
                    self.check_binding(code, expected)
        self.check_binding("p=sys.path.copy()\ndef init():p.pop(0)\ninit()\nsys.path=p\np=other.path", 20)

    def test_cross_module_loader_results_and_saved_methods(self):
        for code in (
                "from tools import lookup\nmod=lookup('config')\nmod.setup()",
                "import tools\ntools.load('config').setup()",
                "from importlib import import_module\nm=import_module('config')\nm.old.pop(0)\nsys.path=m.old",
                "from importlib import import_module\nm=import_module('config')\nm.sys.path.pop(0)",
                "import gateway\ngateway.tools.system.path.pop(0)",
                "from tools import take\ntake(0)", "import tools\ntools.take(0)"):
            with self.subTest(code=code):
                self.check_binding(code, 20)

    def test_reexported_paths_and_loaders_select_exact_files(self):
        for code in (
                "from config import sys as s\ns.path.insert(0,'.agents/helpers')\n" + LOAD,
                "import config\nconfig.sys.path.insert(0,'.agents/helpers')\n" + LOAD,
                "from config import shared\nshared.insert(0,'.agents/helpers')\n" + LOAD,
                "from tools import read\nRATE=read('.agents/helpers/rates.py')['RATE']\n",
                "import tools\nRATE=tools.execute('.agents/helpers/rates.py')['RATE']\n"):
            with self.subTest(code=code):
                files = {
                    "app.py": code + FEE,
                    "config.py": "import sys\nshared=sys.path\n",
                    "tools.py": "from runpy import run_path as read\nexecute=read\n",
                    HELPER: "RATE=3\n",
                    ".agents/helpers/unused.py": "RATE=7\n",
                }
                self.assertEqual(self.observe(files, "fee"), ([12], [HELPER]))

    def test_reexported_paths_and_loaders_refresh_samples(self):
        from test_python_dependencies import Dependencies

        for code in (
                "from config import sys as s\ns.path.insert(0,'lib')\n" + LOAD,
                "import config\nconfig.shared.insert(0,'lib')\n" + LOAD,
                "from tools import read\nRATE=read('lib/rates.py')['RATE']\n",
                "import tools\nRATE=tools.execute('lib/rates.py')['RATE']\n"):
            with self.subTest(code=code):
                case = Dependencies()
                case.z = self.z
                case.setUp()
                try:
                    case.put("config.py", "import sys\nfrom sys import path\nshared=path\n")
                    case.put("tools.py", "from runpy import run_path as read\nexecute=read\n")
                    result = case.rate_after_change(code)
                    self.assertEqual(case.sample(), 15)
                    case.check_fresh(result)
                finally:
                    case.doCleanups()

    def test_forwarded_links_are_independent_of_scan_order(self):
        import ast
        from python_links import PythonLinks

        files = {
            "config.py": "import sys as system\nfrom sys import path as saved\ntake=saved.pop\n",
            "tools.py": "from runpy import run_path as read\n",
            "pkg/__init__.py": "from .start import go\n",
            "pkg/start.py": "from tools import read as go\n",
            "entry.py": "from pkg import app\n",
            "other.py": "path=[]\ndef read(key):return key\n",
            "lib/rates.py": "RATE=5\n",
        }
        for code, affected in (
                ("from . import go\ngo('lib/rates.py')", True),
                ("from config import system as s\ns.path[:0]=['lib']", True),
                ("import config\nconfig.take(0)", True),
                ("from config import saved as p\nadd=p.insert\nadd(0,'lib')", True),
                ("import other\nother.path.insert(0,'lib')", False),
                ("from other import read\nread('lib/rates.py')", False),
                ("from tools import read\ndef run(read): read('lib/rates.py')", False),
                ("import config\np=config.saved.copy()\np.pop(0)", False)):
            for descending in (False, True):
                with self.subTest(code=code, descending=descending):
                    files["pkg/app.py"] = code
                    links = PythonLinks(files)
                    for name in sorted(files, reverse=descending):
                        links.scan(name, ast.parse(files[name]))
                    for name in ("pkg/app.py", "entry.py"):
                        self.assertEqual("lib/rates.py" in links.dependencies(name), affected)
                    self.assertNotIn("lib/rates.py", links.dependencies("other.py"))

    def test_redefinitions_preserve_the_body_used_at_each_call(self):
        for code, expected in (
                ("def setup():sys.path.pop(0)\nsetup()\ndef setup():pass", 20),
                ("def setup():pass\nsetup()\ndef setup():sys.path.pop(0)", 28),
                ("def setup():sys.path.pop(0)\nsaved=setup\ndef setup():pass\nsaved()", 20),
                ("def setup():pass\nsaved=setup\ndef setup():sys.path.pop(0)\nsaved()", 28),
                ("def setup():sys.path.pop(0)\ndef run():setup()\nrun()\ndef setup():pass", 20),
                ("def setup():sys.path.pop(0)\nsetup()\ndef setup():sys.path.pop(0)\nsetup()", 12),
                ("def start():\n    def setup():sys.path.pop(0)\n    setup()\n    def setup():pass\nstart()", 20),
                ("class A:\n    def __init__(self):sys.path.pop(0)\nA()\nclass A:\n    def __init__(self):pass", 20),
                ("class A:\n    @staticmethod\n    def setup():sys.path.pop(0)\nA.setup()\n"
                 "class A:\n    @staticmethod\n    def setup():pass", 20)):
            with self.subTest(code=code):
                self.check_binding(code, expected)

    def test_explicit_arguments_override_search_defaults(self):
        for code, expected in (
                ("def go(s=sys):s.path.pop(0)\ngo()", 20),
                ("def go(p=sys.path):p.pop(0)\ngo()", 20),
                ("def go(take=sys.path.pop):take(0)\ngo()", 20),
                ("def go(p):p.pop(0)\ngo(sys.path)", 20),
                ("def go(*, p):del p[0]\ngo(p=sys.path)", 20),
                ("def go(s=sys):s.path.pop(0)\ngo(other)", 28),
                ("def go(sys=sys):sys.path.pop(0)\ngo(other)", 28),
                ("def go(sys=other):sys.path.pop(0)\ngo(sys)", 20),
                ("def go(i=0):del sys.path[i]\ngo()", 20),
                ("def go(i=0):sys.path[:i]=[]\ngo(1)", 20),
                ("def go(p=sys.path):\n    def apply():p.pop(0)\n    apply()\ngo()", 20),
                ("def go(p):p.pop(0)\ngo(sys.path)\ngo(sys.path)", 12),
                ("def go(p):p.pop(0)\nold=sys.path\ngo(old)\nsys.path=sys.path.copy()\ngo(old)", 20),
                ("def go(s=other):s.path.pop(0)\ngo(s=sys)", 20),
                ("def go(p=sys.path.copy()):p.pop(0)\ngo()", 28),
                ("def go(p=sys.path):p.pop(0)\ngo(other.path)\ngo()", 20),
                ("def go(name):sys.path.insert(0,name)\ngo('.agents/helpers')", 20)):
            with self.subTest(code=code):
                self.check_binding(code, expected)

    def test_explicit_arguments_can_forward_setup_calls(self):
        for code, expected in (
                ("def setup():sys.path.pop(0)\ndef go(fn=setup):fn()\ngo()", 20),
                ("def setup():sys.path.pop(0)\ndef go(fn):fn()\ngo(setup)", 20),
                ("import config\ndef go(c=config):c.setup()\ngo()", 20),
                ("import config\ndef go(start=config.setup):start()\ngo()", 20),
                ("import config\ndef go(start):start()\ngo(config.setup)", 20),
                ("import config\ndef go(start=config.setup):start()\ngo(start=other.setup)", 28),
                ("import config\ndef go(start=other.setup):start()\ngo(start=config.setup)\ngo()", 20)):
            with self.subTest(code=code):
                self.check_binding(code, expected)

    def parameterized_imports(self):
        yield 'import sys\ndef init(path=sys.path):path.insert(0,"lib")\ninit()\n' + LOAD
        yield 'import sys\ndef init(s):s.path.insert(0,"lib")\ninit(sys)\n' + LOAD
        yield ('from runpy import run_path\ndef init(loader=run_path):return loader("lib/rates.py")["RATE"]\n'
               'RATE=init()\n')
        yield ('from runpy import run_path\ndef init(loader):return loader("lib/rates.py")["RATE"]\n'
               'RATE=init(loader=run_path)\n')

    def test_parameterized_imports_select_exact_files(self):
        for code in self.parameterized_imports():
            with self.subTest(code=code):
                files = {
                    "app.py": code.replace("lib", ".agents/helpers") + FEE,
                    HELPER: "RATE=3\n",
                    ".agents/helpers/unused.py": "RATE=7\n",
                }
                self.assertEqual(self.observe(files, "fee"), ([12], [HELPER]))

    def test_parameterized_imports_refresh_samples(self):
        from test_python_dependencies import Dependencies

        for code in self.parameterized_imports():
            with self.subTest(code=code):
                case = Dependencies()
                case.z = self.z
                case.setUp()
                try:
                    result = case.rate_after_change(code)
                    self.assertEqual(case.sample(), 15)
                    case.check_fresh(result)
                finally:
                    case.doCleanups()

    def test_parameterized_imports_link_callers_but_not_unrelated_files(self):
        import ast
        from python_links import PythonLinks

        for descending in (False, True):
            for code in self.parameterized_imports():
                with self.subTest(descending=descending, code=code):
                    files = {
                        "app.py": code,
                        "caller.py": "from app import RATE\n",
                        "lib/rates.py": "RATE=5\n",
                        "other.py": ("import sys\ndef alter(p=sys.path.copy()):p.pop(0)\nalter()\n"
                                     "def use(loader):return loader('file')\n"),
                    }
                    links = PythonLinks(files)
                    for name in sorted(files, reverse=descending):
                        links.scan(name, ast.parse(files[name]))
                    for name in ("app.py", "caller.py"):
                        self.assertIn("lib/rates.py", links.dependencies(name))
                    self.assertNotIn("lib/rates.py", links.dependencies("other.py"))

    def test_explicit_arguments_keep_their_original_receiver(self):
        for code, expected in (
                ("def go(p=sys.path):p.pop(0)\nsys.path=sys.path.copy()\ngo()", 28),
                ("def go(f=sys.path.pop):f(0)\nsys.path=sys.path.copy()\ngo()", 28),
                ("def go(s=sys):s.path.pop(0)\nsys.path=sys.path.copy()\ngo()", 20),
                ("old=sys.path\ndef go(p=sys.path):p.pop(0)\nsys.path=sys.path.copy()\ngo()\nsys.path=old", 20),
                ("old=sys.path\ndef go(f=sys.path.pop):f(0)\nsys.path=sys.path.copy()\ngo()\nsys.path=old", 20),
                ("old=sys.path\ndef go(p):p.pop(0)\nsys.path=sys.path.copy()\ngo(old)", 28),
                ("old=sys.path.pop\ndef go(f):f(0)\nsys.path=sys.path.copy()\ngo(old)", 28),
                ("s=sys\ndef go(p=s.path):p.pop(0)\ns=other\ngo()", 20),
                ("s=other\ndef go(p=s.path):p.pop(0)\ns=sys\ngo()", 28),
                ("def go(p=sys.path,i=0):p.pop(i)\ngo(i=1)", 28),
                ("def go(p=sys.path,i=1):p.pop(i)\ngo(i=0)", 20)):
            with self.subTest(code=code):
                self.check_binding(code, expected)

    def test_explicit_arguments_work_across_modules(self):
        setup = ("import sys\ndef advance(p):p.pop(0)\ndef execute(s):s.path.pop(0)\n"
                 "def standard(p=sys.path):p.pop(0)\ndef call(fn):fn()\ndef wrapper(fn):call(fn)\n"
                 "def with_arg(fn, index):fn(index)\n")
        for code in (
                "gateway.advance(sys.path)", "gateway.execute(sys)", "gateway.standard()",
                "def change():sys.path.pop(0)\ngateway.call(change)",
                "gateway.wrapper(lambda:sys.path.pop(0))",
                "from sys import path as roots\ngateway.advance(roots)",
                "import sys as s\ngateway.advance(s.path)",
                "from sys import path as roots\ngateway.with_arg(roots.pop,0)",
                "def go(fn):fn(sys.path)\ngo(gateway.advance)",
                "class Setup:\n    def run(self):sys.path.pop(0)\ndef go(obj):obj.run()\ngo(Setup())"):
            with self.subTest(code=code):
                files = RATES | {
                    "app.py": ("import sys,gateway\n" + INSERT + "sys.path.insert(0,'.agents/b')\n"
                               + code + "\n" + LOAD + FEE),
                    "gateway.py": setup,
                    ".agents/b/rates.py": "RATE=7\n",
                }
                self.assertEqual(self.observe(files, "fee"), ([20], [HELPER]))

    def test_method_receiver_uses_the_access_object(self):
        for code, expected in (
                ("C.go(C(),sys.path)", 20), ("c=C()\nC.go(c,sys.path)", 20),
                ("C.go(None,sys.path)", 20), ("C.go(self=None,p=sys.path)", 20),
                ("C.go(C(),p=sys.path)", 20), ("C.base(C())", 20), ("C.base(C(),other.path)", 28),
                ("C().go(sys.path)", 20), ("c=C()\nc.go(sys.path)", 20),
                ("start=C.go\nstart(C(),sys.path)", 20), ("start=C().go\nstart(sys.path)", 20),
                ("C.static(sys.path)", 20), ("C.auto(sys.path)", 20), ("C().auto(sys.path)", 20),
                ("C().run()", 20), ("C.run(C())", 20), ("C.__init__(None,sys.path)", 20),
                ("C(sys.path)", 20), ("C()(sys.path)", 20), ("C.arg(sys.path)", 20),
                ("def wrap(fn):fn(None,sys.path)\nwrap(C.go)", 20)):
            with self.subTest(code=code):
                self.check_binding(
                    "class C:\n    def __init__(self,p=other.path):del p[:1]\n"
                    "    def go(self,p):p.pop(0)\n    def base(self,p=sys.path):del p[:1]\n"
                    "    def run(self):self.go(sys.path)\n    def arg(p):p.pop(0)\n"
                    "    def __call__(self,p):p.pop(0)\n    @classmethod\n    def auto(cls,p):p.pop(0)\n"
                    "    @staticmethod\n    def static(p):p.pop(0)\n" + code, expected)

    def test_method_receiver_survives_a_module_export(self):
        for code in ("g.C.go(None,sys.path)", "g.C().go(sys.path)", "g.instance.go(sys.path)",
                     "g.bound(sys.path)", "g.unbound(None,sys.path)", "g.C.base(None)",
                     "def run(fn):fn(sys.path)\nrun(g.C().go)",
                     "def run(obj):obj.go(sys.path)\nrun(g.C())"):
            with self.subTest(code=code):
                files = RATES | {
                    "app.py": ("import sys\n" + INSERT + "sys.path.insert(0,'.agents/b')\nimport g\n"
                               + code + "\n" + LOAD + FEE),
                    "g.py": ("import sys\nclass C:\n    def go(self,p):p.pop(0)\n"
                             "    def base(self,p=sys.path):p.pop(0)\n"
                             "instance=C()\nbound=instance.go\nunbound=C.go\n"),
                    ".agents/b/rates.py": "RATE=7\n",
                }
                self.assertEqual(self.observe(files, "fee"), ([20], [HELPER]))

    def test_closure_reads_the_active_local_definition(self):
        for first, second, before, after, expected in (
                ("sys.path.pop(0)", "pass", "run()", "", 20),
                ("pass", "sys.path.pop(0)", "run()", "", 28),
                ("sys.path.pop(0)", "pass", "run()", "run()", 20),
                ("pass", "sys.path.pop(0)", "run()", "run()", 20),
                ("sys.path.pop(0)", "pass", "", "run()", 28),
                ("sys.path.pop(0)", "pass", "", "saved()", 20),
                ("sys.path.pop(0)", "sys.path.pop(0)", "run()", "run()", 12)):
            code = (f"def outer():\n    def go():{first}\n    saved=go\n    def run():go()\n"
                    f"    {before}\n    def go():{second}\n    {after}\nouter()")
            with self.subTest(code=code):
                self.check_binding(code, expected)

    def test_closure_preserves_the_original_call_scope(self):
        for body in (
                "def go():sys.path.pop(0)\ndef run():go()\nrun()\ndef go():pass",
                "def run():go()\ndef go():sys.path.pop(0)\nrun()\ndef go():pass",
                "def go():sys.path.pop(0)\ndef call(fn):fn()\ndef run():call(go)\nrun()\ndef go():pass",
                "import config as go\ndef run():go.setup()\nrun()\nimport other as go",
                "go=lambda:sys.path.pop(0)\ndef run():go()\nrun()\ngo=lambda:None",
                "def go():sys.path.pop(0)\ndef run():\n    def inner():go()\n    inner()\nrun()\ndef go():pass"):
            with self.subTest(body=body):
                outer = "def outer():\n    " + body.replace("\n", "\n    ") + "\nouter()"
                self.check_binding(outer, 20)
                self.check_binding(outer + "\nouter()", 12)

    def test_exported_arguments_keep_the_correct_search_list(self):
        for code, expected in (
                ("def go(p):p.pop(0)\ngo(config.path)", 20),
                ("from config import path\ndef go(p):p.pop(0)\ngo(path)", 20),
                ("def go(p=config.shared):p.pop(0)\ngo()", 20),
                ("def go(s):s.path.pop(0)\ngo(config.sys)", 20),
                ("def go(f):f(0)\ngo(config.sys.path.pop)", 20),
                ("def go(f):f(0)\ngo(config.take)", 20),
                ("def go(p=config.path):p.pop(0)\ngo(other.path)", 28),
                ("def go(p):p.pop(0)\ngo(config.old)", 28),
                ("def go(p):p.pop(0)\ngo(config.old)\nsys.path=config.old", 20),
                ("def go(p=config.sys.path):p.pop(0)\nsys.path=sys.path.copy()\ngo()", 28),
                ("def go(f=config.sys.path.pop):f(0)\nsys.path=sys.path.copy()\ngo()\nsys.path=config.path", 20),
                ("def go(p=config.path):p.pop(0)\nconfig.path=sys.path.copy()\ngo()", 20),
                ("def go(p):p.pop(0)\nconfig.path=sys.path.copy()\ngo(config.path)", 28),
                ("from config import path\nconfig.path=sys.path.copy()\ndef go(p):p.pop(0)\ngo(path)", 20),
                ("def go(p):p.pop(0)\ndef run(s):go(s.path)\nrun(config.sys)", 20)):
            with self.subTest(code=code):
                second = ".agents/b/rates.py"
                files = RATES | {
                    "app.py": ("import sys, other\n" + INSERT + "sys.path.insert(0,'.agents/b')\nimport config\n"
                               + code + "\n" + LOAD + FEE),
                    "config.py": "import sys\nfrom sys import path\nshared=path\nold=path.copy()\ntake=path.pop\n",
                    "other.py": "path=['x']\n",
                    second: "RATE=7\n",
                }
                self.assertEqual(self.observe(files, "fee"), ([expected], {20: [HELPER], 28: [second]}[expected]))

    def exported_system_cases(self):
        for header, name in (("import config", "config.sys"), ("from config import sys as system", "system")):
            yield f'{header}\ndef init(s):s.path.insert(0,"lib")\ninit({name})\n' + LOAD
            yield f'{header}\ndef init(s={name}):s.path.insert(0,"lib")\ninit()\n' + LOAD

    def test_exported_arguments_reach_initialization(self):
        for code in (*self.exported_system_cases(),
                     'import config\ndef init(p):p.insert(0,"lib")\ninit(config.roots)\n' + LOAD,
                     'import config\ndef init(f):f(0,"lib")\ninit(config.sys.path.insert)\n' + LOAD,
                     'import config\ndef load(fn):return fn("lib/rates.py")["RATE"]\nRATE=load(config.read)\n',
                     'from config import read\ndef load(fn=read):return fn("lib/rates.py")["RATE"]\nRATE=load()\n'):
            with self.subTest(code=code):
                files = {
                    "app.py": code.replace("lib", ".agents/helpers") + FEE,
                    "config.py": "import sys\nfrom sys import path as roots\nfrom runpy import run_path as read\n",
                    HELPER: "RATE=3\n",
                    ".agents/helpers/unused.py": "RATE=7\n",
                }
                self.assertEqual(self.observe(files, "fee"), ([12], [HELPER]))

    def test_exported_arguments_refresh_the_affected_sample(self):
        from test_python_dependencies import Dependencies

        for code in self.exported_system_cases():
            with self.subTest(code=code):
                case = Dependencies()
                case.z = self.z
                case.setUp()
                try:
                    case.put("config.py", "import sys\n")
                    result = case.rate_after_change(code)
                    self.assertEqual(case.sample(), 15)
                    case.check_fresh(result)
                finally:
                    case.doCleanups()

    def test_exported_arguments_use_the_provider_in_either_scan_order(self):
        import ast
        from python_links import PythonLinks

        for code in self.exported_system_cases():
            for descending in (False, True):
                with self.subTest(code=code, descending=descending):
                    files = {
                        "app.py": code,
                        "caller.py": "import app\n",
                        "config.py": "import sys\n",
                        "unrelated.py": code.replace("config", "ordinary"),
                        "ordinary.py": "class System:\n    path=[]\nsys=System()\n",
                        "lib/rates.py": "RATE=5\n",
                    }
                    links = PythonLinks(files)
                    for name in sorted(files, reverse=descending):
                        links.scan(name, ast.parse(files[name]))
                    for name in ("app.py", "caller.py"):
                        self.assertIn("lib/rates.py", links.dependencies(name))
                    self.assertNotIn("lib/rates.py", links.dependencies("unrelated.py"))

    def test_explicit_unpacking_preserves_values_and_defaults(self):
        for code, expected in (
                ("def go(p):p.pop(0)\ngo(*(sys.path,))", 20),
                ("def go(p,i):p.pop(i)\ngo(*[sys.path,0])", 20),
                ("def go(*,p):p.pop(0)\ngo(**{'p':sys.path})", 20),
                ("def go(p=sys.path):p.pop(0)\ngo(**{'p':other.path})", 28),
                ("def go(p=sys.path):p.pop(0)\ngo(*())", 20),
                ("def go(p):p.pop(0)\ngo(*(),sys.path)", 20),
                ("def go(p):p.pop(0)\nargs=(sys.path,)\ngo(*args)", 20),
                ("def go(p):p.pop(0)\nkw={'p':sys.path}\ngo(**kw)", 20),
                ("def go(p):p.pop(0)\nargs=(sys.path,)\nsys.path=sys.path.copy()\ngo(*args)", 28),
                ("def go(p):p.pop(0)\nargs=(sys.path,)\nsys.path=sys.path.copy()\ngo(*args)\nsys.path=args[0]", 20),
                ("def go(f):f(0)\ngo(**{'f':sys.path.pop})", 20),
                ("class C:\n    def go(self,p):p.pop(0)\nC.go(*(None,sys.path))", 20),
                ("class C:\n    def go(self,p):p.pop(0)\nC().go(**{'p':sys.path})", 20)):
            with self.subTest(code=code):
                self.check_binding(code, expected)

    def test_explicit_unpacking_tracks_an_exported_module_and_loader(self):
        import ast
        from python_links import PythonLinks

        for code in ('def init(s):s.path.insert(0,"lib")\ninit(**{"s":config.sys})\n' + LOAD,
                     'def init(p):p.insert(0,"lib")\ninit(*(config.roots,))\n' + LOAD,
                     'def read(f):return f("lib/rates.py")["RATE"]\nRATE=read(*(config.load,))\n'):
            with self.subTest(code=code):
                files = {
                    "app.py": "import config\n" + code + FEE,
                    "config.py": "import sys\nfrom sys import path as roots\nfrom runpy import run_path as load\n",
                    "lib/rates.py": "RATE=3\n",
                    "other.py": "def init(p):p.pop(0)\ninit(*(['a'],))\n",
                }
                links = PythonLinks(files)
                for name in sorted(files):
                    links.scan(name, ast.parse(files[name]))
                self.assertIn("lib/rates.py", links.dependencies("app.py"))
                self.assertNotIn("lib/rates.py", links.dependencies("other.py"))
                files[HELPER] = files.pop("lib/rates.py")
                files["app.py"] = files["app.py"].replace("lib", ".agents/helpers")
                self.assertEqual(self.observe(files, "fee"), ([12], [HELPER]))

    def test_method_receiver_reexports_keep_the_constructed_object(self):
        for code in ("run(g.inst)", "from g import inst\nrun(inst)", "obj=g.inst\nrun(obj)",
                     "from bridge import Start\nrun(Start())", "run(bridge.Start())",
                     "run(bridge.Alias())", "run(bridge.g.C())",
                     "def use(fn):fn(sys.path)\nuse(bridge.Start().go)",
                     "def use(c=g.inst):c.go(sys.path)\nuse()"):
            with self.subTest(code=code):
                files = RATES | {
                    "app.py": ("import sys\n" + INSERT + "sys.path.insert(0,'.agents/b')\nimport g,bridge\n"
                               "def run(c):c.go(sys.path)\n" + code + "\n" + LOAD + FEE),
                    "g.py": "class C:\n    def go(self,p):p.pop(0)\ninst=C()\n",
                    "bridge.py": "import g\nfrom g import C as Start\nAlias=Start\n",
                    ".agents/b/rates.py": "RATE=7\n",
                }
                self.assertEqual(self.observe(files, "fee"), ([20], [HELPER]))

    def test_inherited_methods_follow_explicit_bases_and_overrides(self):
        first = "class Base:\n    def apply(self,p):p.pop(0)\n"
        derived = "class D(Base):pass\n"
        for code, expected in (
                (derived + "D().apply(sys.path)", 20),
                (derived + "D.apply(D(),sys.path)", 20),
                (derived + "run=D().apply\nrun(sys.path)", 20),
                (derived + "class E(D):pass\nE().apply(sys.path)", 20),
                (derived + "D().apply(sys.path.copy())", 28),
                (derived + "D()", 28),
                ("class D(Base):\n    def apply(self,p):pass\nD().apply(sys.path)", 28),
                ("class D(Base):\n    def apply(self,p):super().apply(p)\nD().apply(sys.path)", 20),
                ("class D(Base):\n    def start(self,p):self.apply(p)\nD().start(sys.path)", 20),
                (derived + "class R(Base):\n    def apply(self,p):pass\nclass E(D,R):pass\nE().apply(sys.path)", 28),
                ("class S:\n    def apply(self,p):pass\nclass D(Base,S):pass\nD().apply(sys.path)", 20)):
            with self.subTest(code=code):
                self.check_binding(first + code, expected)

    def test_inherited_initializer_preserves_method_arguments(self):
        for code, expected in (
                ("def __init__(self):sys.path.pop(0)", 20),
                ("def __init__(self,p=sys.path):p.pop(0)", 20),
                ("def __init__(self,p=sys.path.copy()):p.pop(0)", 28)):
            with self.subTest(code=code):
                self.check_binding("class B:\n    " + code + "\nclass D(B):pass\nD()", expected)
        for use in ("C(sys.path)", "obj=C(sys.path)", "C(p=sys.path)"):
            with self.subTest(use=use):
                self.check_binding("class B:\n    def __init__(self,p):p.pop(0)\nclass C(B):pass\n" + use, 20)

    def test_method_lookup_crosses_the_imported_class_boundary(self):
        for action in ("D().apply(sys.path)", "D.apply(D(),sys.path)", "D.start(sys.path)",
                       "D().start(sys.path)", "D.run(sys.path)", "D()(sys.path)"):
            with self.subTest(action=action):
                files = RATES | {
                    "app.py": ("import sys\n" + INSERT + "from public import Parent\nclass D(Parent):pass\n"
                               + action + "\n" + LOAD + FEE),
                    "base.py": ("class B:\n    def apply(self,p):p.pop(0)\n"
                                "    def __call__(self,p):p.pop(0)\n"
                                "    @staticmethod\n    def run(p):p.pop(0)\n"
                                "    @classmethod\n    def start(cls,p):p.pop(0)\n"),
                    "public.py": "from base import B as Parent\n",
                }
                self.assertEqual(self.observe(files, "fee"), ([12], []))

    def test_nested_keyword_mappings_override_by_key(self):
        setup = "def go(*,p=sys.path.copy()):p.pop(0)\nopts={'p':sys.path}\n"
        for code, expected in (
                ("go(**{**{'p':sys.path}})", 20),
                ("go(**{**opts})", 20),
                ("a=opts\nb=a\ngo(**b)", 20),
                ("go(**dict(opts))", 20),
                ("go(**dict(**opts))", 20),
                ("go(**({}|opts))", 20),
                ("go(**{**opts,'p':sys.path.copy()})", 28),
                ("go(**{'p':sys.path.copy(),**opts})", 20),
                ("go(**(opts|{'p':sys.path.copy()}))", 28),
                ("go(**dict(opts,p=sys.path.copy()))", 28),
                ("def install(*,p=sys.path):p.pop(0)\ninstall(**{**{'p':sys.path.copy()}})", 28)):
            with self.subTest(code=code):
                self.check_binding(setup + code, expected)

    def test_fixed_mapping_reads_keep_the_original_input(self):
        setup = "def go(p):p.pop(0)\nopts={'p':sys.path}\n"
        for code, expected in (
                ("go(opts['p'])", 20),
                ("arg=opts['p']\ngo(arg)", 20),
                ("data={'opts':opts}\ngo(**data['opts'])", 20),
                ("key='p'\ngo(opts[key])", 20),
                ("opts['p'].pop(0)", 20),
                ("f={'pop':sys.path.pop}\nf['pop'](0)", 20),
                ("def apply(data):go(**data)\napply(opts)", 20),
                ("saved=opts\nopts={'p':sys.path.copy()}\ngo(**saved)", 20),
                ("old=sys.path\nsys.path=sys.path.copy()\ngo(**opts)", 28),
                ("old=sys.path\nsys.path=sys.path.copy()\ngo(**opts)\nsys.path=old", 20)):
            with self.subTest(code=code):
                self.check_binding(setup + code, expected)

    def test_variadic_parameters_bind_fixed_slots_and_keys(self):
        for code, expected in (
                ("def go(*a):a[0].pop(0)\ngo(sys.path)", 20),
                ("def go(*a):a[-1].pop(0)\ngo(sys.path.copy(),sys.path)", 20),
                ("def go(**kw):kw['p'].pop(0)\ngo(p=sys.path)", 20),
                ("def go(**kw):kw['p'].pop(0)\ngo(p=sys.path.copy(),other=sys.path)", 28),
                ("def go(*a):\n    p,q=a\n    q.pop(0)\ngo(sys.path.copy(),sys.path)", 20),
                ("def go(**kw):\n    p=kw['p']\n    p.pop(0)\ngo(p=sys.path)", 20),
                ("def go(*a):a[0](0)\ngo(sys.path.pop)", 20),
                ("def go(**kw):kw['s'].path.pop(0)\ngo(s=sys)", 20),
                ("def go(arg,*a):a[0].pop(arg)\ngo(0,sys.path)", 20),
                ("def go(*,n,**kw):kw['p'].pop(n)\ngo(p=sys.path,n=0)", 20),
                ("class C:\n    def go(self,*a):a[0].pop(0)\nC().go(sys.path)", 20),
                ("def go(*a):a[0].pop(0)\ngo(sys.path)\ngo(sys.path)", 12)):
            with self.subTest(code=code):
                self.check_binding(code, expected)

    def test_variadic_forwarding_preserves_the_calling_scope(self):
        for code, expected in (
                ("def f(p):p.pop(0)\ndef go(*a):f(*a)\ngo(sys.path)", 20),
                ("def f(p):p.pop(0)\ndef go(**kw):f(**kw)\ngo(p=sys.path)", 20),
                ("def f(p,*,n):p.pop(n)\ndef go(*a,**kw):f(*a,**kw)\ngo(sys.path,n=0)", 20),
                ("def go(*a):\n    def inner():a[0].pop(0)\n    inner()\ngo(sys.path)", 20),
                ("def go(*a):\n    def inner(*a):a[0].pop(0)\n    inner(sys.path.copy())\ngo(sys.path)", 28),
                ("def f(p):p.pop(0)\ndef go(**kw):kw['op'](sys.path)\ngo(op=f)", 20),
                ("def f(root):sys.path.insert(0,root)\ndef go(*a):f(*a)\ngo('.agents/helpers')", 20)):
            with self.subTest(code=code):
                self.check_binding(code, expected)

    def mapping_system_cases(self):
        for call in ("init(**{**{'s':config.sys}})", "opts={'s':config.sys}\ninit(**{**opts})",
                     "opts={'s':config.sys}\ndata=opts\ninit(**data)", "init(**dict({'s':config.sys}))",
                     "opts={'s':config.sys}\ninit(s=opts['s'])", "init(**({}|{'s':config.sys}))"):
            yield 'import config\ndef init(*,s):s.path.insert(0,"lib")\n' + call + "\n" + LOAD

    def test_nested_mapping_updates_affected_samples(self):
        from test_python_dependencies import Dependencies

        for code in self.mapping_system_cases():
            with self.subTest(code=code):
                case = Dependencies()
                case.z = self.z
                case.setUp()
                try:
                    case.put("config.py", "import sys\n")
                    result = case.rate_after_change(code)
                    self.assertEqual(case.sample(), 15)
                    case.check_fresh(result)
                finally:
                    case.doCleanups()

    def test_nested_mapping_links_are_independent_of_file_order(self):
        import ast
        from python_links import PythonLinks

        for code in self.mapping_system_cases():
            for reverse in (False, True):
                with self.subTest(code=code, reverse=reverse):
                    files = {
                        "app.py": code,
                        "config.py": "import sys\n",
                        "caller.py": "import app\n",
                        "lib/rates.py": "RATE=5\n",
                        "plain.py": "class Dummy:\n    path=[]\nsys=Dummy()\n",
                        "other.py": code.replace("config", "plain"),
                    }
                    links = PythonLinks(files)
                    for name in sorted(files, reverse=reverse):
                        links.scan(name, ast.parse(files[name]))
                    self.assertIn("lib/rates.py", links.dependencies("app.py"))
                    self.assertIn("lib/rates.py", links.dependencies("caller.py"))
                    self.assertNotIn("lib/rates.py", links.dependencies("other.py"))

    def test_inherited_body_calls_the_actual_receivers_override(self):
        for action, override, expected in (("pass", "p.pop(0)", 20), ("p.pop(0)", "pass", 28)):
            for decorators, call in (("", "B().setup(sys.path)"), ("    @classmethod\n", "B.setup(sys.path)")):
                code = ("class A:\n" + decorators + "    def setup(obj,p):obj.go(p)\n"
                        "    def go(self,p):" + action + "\nclass B(A):\n"
                        + decorators + "    def go(obj,p):" + override + "\n" + call)
                with self.subTest(code=code):
                    self.check_binding(code, expected)

    def test_inherited_callback_and_collected_receiver(self):
        for code in ("class A:\n    def go(self,p):p.pop(0)\nclass B(A):pass\n"
                     "def run(fn):fn(sys.path)\nrun(B().go)",
                     "class A:\n    def go(*args):args[1].pop(0)\nA().go(sys.path)",
                     "class A:\n    def go(*a):a[0].choose()\n    def choose(self):sys.path.pop(0)\nA().go()"):
            with self.subTest(code=code):
                self.check_binding(code, 20)

    def test_collected_arguments_preserve_containers_and_literal_paths(self):
        for code in ("def go(**kw):kw['opts']['p'].pop(0)\ngo(opts={'p':sys.path})",
                     "def go(*args):args[0][0].pop(0)\ngo((sys.path,))",
                     "def go(**kw):kw['p'].insert(0,kw['root'])\ngo(p=sys.path,root='.agents/helpers')",
                     "def go(**kw):sys.path.insert(0,kw['root'])\ngo(root='.agents/helpers')",
                     "opts={'root':'.agents/helpers'}\nsys.path.insert(0,opts['root'])"):
            with self.subTest(code=code):
                self.check_binding(code, 20)

    def test_slice_uses_the_expanded_search_directories(self):
        for setup in ("p=[*sys.path]", "p=[*sys.path,'.agents/b']", "p=(*sys.path,)",
                      "paths=sys.path\np=[*paths]", "p=[*sys.path,*sys.path]"):
            with self.subTest(setup=setup):
                self.check_binding(setup + "\nsys.path=list(p[1:])", 20)

    def test_lookup_uses_the_modified_list_not_its_declaration(self):
        for edit, expected in (("p.reverse()", 20), ("p.pop(0)", 20), ("del p[0]", 20),
                               ("p[0]='.agents/helpers'", 20), ("p.insert(0,'.')", 12), ("pass", 28)):
            for read in ("p[:1]", "[p[0]]", "p[:][-2:]", "p[:1]*2"):
                if read == "p[:][-2:]" and expected == 12:
                    # The extra directory at position zero is omitted by this slice.
                    result = 28
                else:
                    result = expected
                with self.subTest(edit=edit, read=read):
                    self.check_binding("p=['.agents/b','.agents/helpers']\n" + edit + "\nsys.path=" + read, result)

    def test_starred_values_are_read_before_a_later_pop(self):
        for code in ("old,t=(*sys.path[:1],sys.path.pop(0))",
                     "[old,t]=[*sys.path[:1],sys.path.pop(0)]",
                     "p=sys.path\nold,t=(*p[:1],p.pop(0))",
                     "p=sys.path\nold,t=(*p[1:2],p.pop(0))"):
            with self.subTest(code=code):
                expected = 20 if "1:2" in code else 28
                self.check_binding(code + "\nsys.path.insert(0,old)", expected)

    def test_defaults_keep_their_dictionary_and_tuple_members(self):
        for code in ("def go(cfg={'path':sys.path}):cfg['path'].pop(0)\ngo()",
                     "def go(cfg=(sys.path,)):cfg[0].pop(0)\ngo()",
                     "def go(cfg=[sys.path]):cfg[0].pop(0)\ngo()",
                     "cfg={'path':sys.path}\ndef go(p=cfg):p['path'].pop(0)\ngo()",
                     "def go(*,cfg={'a':[sys.path]}):cfg['a'][0].pop(0)\ngo()",
                     "def go(cfg={'drop':sys.path.pop}):cfg['drop'](0)\ngo()",
                     "def go(cfg=({'a':(sys.path,)},)):cfg[0]['a'][0].pop(0)\ngo()",
                     "class Base:\n    def go(self,p={'x':sys.path}):p['x'].pop(0)\n"
                     "class Derived(Base):pass\nDerived().go()"):
            with self.subTest(code=code):
                self.check_binding(code, 20)

    def test_read_default_members_when_defined_and_allow_an_explicit_override(self):
        prefix = "opts={'dirs':sys.path}\ndef go(p=opts):p['dirs'].pop(0)\n"
        for action, expected in (
            ("opts={'dirs':sys.path.copy()}\ngo()", 20),
            ("go({'dirs':sys.path.copy()})", 28),
            ("sys.path=sys.path.copy()\ngo()", 28),
            ("original=sys.path\nsys.path=sys.path.copy()\ngo()\nsys.path=original", 20),
            ("go()\ngo()", 12), ("pass", 28),
        ):
            with self.subTest(action=action):
                self.check_binding(prefix + action, expected)

    def test_nested_containers_survive_argument_forwarding(self):
        for code in ("def outer(c):c['x']['p'].pop(0)\nouter({'x':{'p':sys.path}})",
                     "def outer(*a):a[0]['p'][0].pop(0)\nouter({'p':(sys.path,)})",
                     "def go(p):p.pop(0)\ndef outer(d={'p':sys.path}):go(**d)\nouter()",
                     "def go(p):p.pop(0)\ndef outer(d=(sys.path,)):go(*d)\nouter()"):
            with self.subTest(code=code):
                self.check_binding(code, 20)

    def test_empty_keyword_is_a_key_in_collected_arguments(self):
        for code, expected in (
            ("def go(**kw):kw[''].pop(0)\ngo(**{'':sys.path})", 20),
            ("def go(**kw):kw[''](0)\ngo(**{'':sys.path.pop})", 20),
            ("def go(**kw):kw[''].path.pop(0)\ngo(**{'':sys})", 20),
            ("def go(**kw):kw[''].pop(0)\ngo(**{'':sys.path.copy(),'p':sys.path})", 28),
        ):
            with self.subTest(code=code):
                self.check_binding(code, expected)

    def default_inputs(self):
        for setup in ("def go(d={'s':config.sys}):d['s'].path.insert(0,'lib')",
                      "def go(d=(config.sys,)):d[0].path.insert(0,'lib')",
                      "def go(*,d={'values':[config.sys]}):d['values'][0].path.insert(0,'lib')",
                      "opts={'s':config.sys}\ndef go(d=opts):d['s'].path.insert(0,'lib')"):
            yield "import config\n" + setup + "\ngo()\n" + LOAD

    def test_exported_defaults_refresh_the_affected_sample(self):
        from test_python_dependencies import Dependencies

        for code in self.default_inputs():
            with self.subTest(code=code):
                case = Dependencies()
                case.z = self.z
                case.setUp()
                try:
                    case.put("config.py", "import sys\n")
                    result = case.rate_after_change(code)
                    self.assertEqual(case.sample(), 15)
                    case.check_fresh(result)
                finally:
                    case.doCleanups()

    def test_exported_defaults_bind_only_the_real_module(self):
        import ast
        from python_links import PythonLinks

        for code in self.default_inputs():
            files = {
                "app.py": code,
                "config.py": "import sys\n",
                "caller.py": "import app\n",
                "lib/rates.py": "RATE=5\n",
                "other.py": code.replace("config", "plain"),
                "plain.py": "class Empty:\n    path=[]\nsys=Empty()\n",
            }
            for reverse in (False, True):
                with self.subTest(code=code, reverse=reverse):
                    links = PythonLinks(files)
                    for name in sorted(files, reverse=reverse):
                        links.scan(name, ast.parse(files[name]))
                    for name in ("app.py", "caller.py"):
                        self.assertIn("lib/rates.py", links.dependencies(name))
                    self.assertNotIn("lib/rates.py", links.dependencies("other.py"))

    def test_instance_directory_changes_follow_the_constructed_object(self):
        prefix = ("class Holder:\n    def __init__(self,p):self.dirs=p\n"
                  "    def drop(self):self.dirs.pop(0)\n")
        for code, expected in (
            ("Holder(sys.path).drop()", 20), ("Holder(sys.path.copy()).drop()", 28),
            ("first=Holder(sys.path)\nsecond=Holder(sys.path.copy())\nfirst.drop()", 20),
            ("first=Holder(sys.path)\nsecond=Holder(sys.path.copy())\nsecond.drop()", 28),
            ("obj=Holder(p=sys.path)\nobj.dirs.pop(0)", 20),
            ("obj=Holder(sys.path)\nobj.drop()\nobj.drop()", 12),
            ("obj=Holder(sys.path)\nf=obj.drop\nf()", 20),
            ("obj=Holder(sys.path)\npass", 28),
        ):
            with self.subTest(code=code):
                self.check_binding(prefix + code, expected)

    def test_rebinding_an_instance_field_distinguishes_the_saved_list(self):
        prefix = ("class Holder:\n    def __init__(self):self.dirs=sys.path\n"
                  "    def go(self):self.dirs.pop(0)\na=Holder()\n")
        for code, expected in (
            ("a.go()", 20), ("sys.path=sys.path.copy()\na.go()", 28),
            ("original=sys.path\nsys.path=sys.path.copy()\na.go()\nsys.path=original", 20),
            ("a.dirs=sys.path.copy()\na.go()", 28),
            ("old=a.dirs\na.dirs=sys.path.copy()\nold.pop(0)", 20),
        ):
            with self.subTest(code=code):
                self.check_binding(prefix + code, expected)

    def test_direct_class_attribute_and_instance_override(self):
        prefix = ("class Base:\n    dirs=sys.path\n    def go(self):self.dirs.pop(0)\n"
                  "class Derived(Base):pass\n")
        for code, expected in (
            ("Base().go()", 20), ("Base.dirs.pop(0)", 20), ("Derived().go()", 20),
            ("a=Base()\na.dirs=sys.path.copy()\na.go()", 28),
            ("sys.path=sys.path.copy()\nBase().go()", 28),
        ):
            with self.subTest(code=code):
                self.check_binding(prefix + code, expected)

    def test_initializer_and_nested_method_see_the_same_object(self):
        for code in (
            "class A:\n    def __init__(self,p):self.value=p;self.drop()\n"
            "    def drop(self):self.value.pop(0)\nA(sys.path)",
            "class A:\n    def __init__(self,p):self.value=p\n"
            "    def run(self):self.drop()\n    def drop(self):self.value.pop(0)\nA(sys.path).run()",
            "class A:\n    def __init__(self,p):self.value=p\n"
            "class B(A):\n    def drop(self):self.value.pop(0)\nB(sys.path).drop()",
        ):
            with self.subTest(code=code):
                self.check_binding(code, 20)

    def test_direct_function_results_and_copies(self):
        for result, expected in (("sys.path", 20), ("sys.path.copy()", 28), ("sys.path[:]", 28)):
            for call in ("current().pop(0)", "p=current()\np.pop(0)", "del current()[0]",
                         "def go(p):p.pop(0)\ngo(current())"):
                with self.subTest(result=result, call=call):
                    self.check_binding("def current():return " + result + "\n" + call, expected)

    def test_returned_references_retain_the_list_at_call_time(self):
        prefix = "def current():return sys.path\n"
        for code, expected in (
            ("p=current()\nsys.path=sys.path.copy()\np.pop(0)", 28),
            ("p=current()\nsys.path=sys.path.copy()\np.pop(0)\nsys.path=p", 20),
            ("current().pop(0)\ncurrent().pop(0)", 12),
            ("step=current().pop\nstep(0)", 20),
            ("def get():return current()\nget().pop(0)", 20),
            ("pass", 28),
        ):
            with self.subTest(code=code):
                self.check_binding(prefix + code, expected)

    def test_returned_values_can_come_from_inputs_and_methods(self):
        for code in (
            "def read(p):return p\nread(sys.path).pop(0)",
            "def read(p=sys.path):return p\nread().pop(0)",
            "from sys import path as value\ndef read():return value\nread().pop(0)",
            "class A:\n    def get(self):return sys.path\nA().get().pop(0)",
            "class A:\n    def __init__(self,p):self.path=p\n"
            "    def get(self):return self.path\nA(sys.path).get().pop(0)",
        ):
            with self.subTest(code=code):
                self.check_binding(code, 20)

    def test_shared_container_preserves_all_positions(self):
        for shape, read in (
            ("(cfg,cfg)", "values[0]"), ("(cfg,cfg)", "values[-1]"),
            ("{'left':cfg,'right':cfg}", "values['left']"),
            ("{'left':cfg,'right':cfg}", "values['right']"),
            ("({'a':cfg},[cfg])", "values[0]['a']"),
            ("({'a':cfg},[cfg])", "values[1][0]"),
        ):
            for expr, expected in (("sys.path", 20), ("sys.path.copy()", 28)):
                with self.subTest(shape=shape, read=read, expr=expr):
                    code = ("cfg={'p':" + expr + "}\ndef go(values):" + read + "['p'].pop(0)\ngo(" + shape + ")")
                    self.check_binding(code, expected)

    def test_return_a_copy_and_reinstall_it_after_an_edit(self):
        for expr in ("sys.path.copy()", "sys.path[:]", "list(sys.path)", "[*sys.path]"):
            code = "def get():return " + expr + "\np=get()\np.pop(0)\n"
            for tail, result in (("pass", 28), ("sys.path=p", 20)):
                with self.subTest(expr=expr, tail=tail):
                    self.check_binding(code + tail, result)

    def test_directory_reads_preserve_the_edited_value(self):
        for edit in ("p.pop(0)", "p.reverse()", "del p[0]", "p[:1]=[]", "q=p\nq.pop(0)"):
            for use in ("sys.path=[first]", "sys.path.insert(0,first)", "sys.path=[first]+sys.path",
                        "def go(x):sys.path.insert(0,x)\ngo(first)",
                        "def go(x=first):sys.path.insert(0,x)\ngo()"):
                with self.subTest(edit=edit, use=use):
                    code = "p=['.agents/b','.agents/helpers']\n" + edit + "\nfirst=p[0]\np.clear()\n" + use
                    self.check_binding(code, 20)

    def test_fixed_keys_read_the_written_reference(self):
        for initial, later, result in (("sys.path.copy()", "sys.path", 20), ("sys.path", "sys.path.copy()", 28)):
            start = "cfg={'path':" + initial + "}\n"
            change = "cfg['path']=" + later + "\n"
            define = "def go(d=cfg):d['path'].pop(0)\n"
            for code in (
                    change + define + "go()", define + change + "go()", define + change + "go(cfg)",
                    change + "def go(path):path.pop(0)\ngo(**cfg)",
                    "q=cfg\nq['path']=" + later + "\n" + define + "go()",
                    "cfg.update(path=" + later + ")\n" + define + "go()",
                    "cfg|={'path':" + later + "}\n" + define + "go()",
                    "del cfg['path']\ncfg.setdefault('path'," + later + ")\n" + define + "go()",
                    "def change(d):d['path']=" + later + "\nchange(cfg)\n" + define + "go()"):
                with self.subTest(code=code, initial=initial):
                    self.check_binding(start + code, result)

    def test_mapping_copies_and_earlier_calls_keep_their_contents(self):
        for initial, later, result in (("sys.path", "sys.path.copy()", 20), ("sys.path.copy()", "sys.path", 28)):
            start = "cfg={'path':" + initial + "}\ndef go(d=cfg):d['path'].pop(0)\n"
            update = "cfg['path']=" + later + "\n"
            self.check_binding(start + "go()\n" + update, result)
            self.check_binding(start + "go()\n" + update + "go()", 20)
            for copy in ("dict(cfg)", "cfg.copy()", "{**cfg}", "cfg|{}"):
                with self.subTest(copy=copy, initial=initial):
                    self.check_binding(start + "old=" + copy + "\n" + update + "go(old)", result)

    def test_edited_nested_members_and_positional_containers(self):
        for initial, later, result in (("sys.path.copy()", "sys.path", 20), ("sys.path", "sys.path.copy()", 28)):
            code = "cfg={'path':" + initial + "}\nouter={'cfg':cfg}\ndef go(d):d['path'].pop(0)\n"
            self.check_binding(code + "cfg['path']=" + later + "\ngo(outer['cfg'])", result)
            self.check_binding(code + "outer['cfg']['path']=" + later + "\ngo(cfg)", result)
            self.check_binding("cfg=[" + initial + "]\ncfg[0]=" + later + "\ndef go(d=cfg):d[0].pop(0)\ngo()", result)

    @staticmethod
    def written_inputs():
        for put in ("cfg['s']=config.sys", "cfg.update(s=config.sys)", "ref=cfg\nref['s']=config.sys",
                    "def put(d):d['s']=config.sys\nput(cfg)"):
            yield ("import config\ncfg={}\n" + put + "\ndef init(d=cfg):d['s'].path.insert(0,'lib')\n"
                   "init()\nfrom rates import RATE\n")

    def test_mapping_writes_reach_support_files_and_incremental_runs(self):
        from test_python_dependencies import Dependencies

        for code in self.written_inputs():
            with self.subTest(code=code):
                case = Dependencies()
                case.z = self.z
                case.setUp()
                try:
                    case.put("config.py", "import sys\n")
                    case.put("app.py", code.replace("'lib'", "'.agents/helpers'") + FEE)
                    case.put(HELPER, "RATE=3\n")
                    self.assertEqual(case.actual(), 12)
                finally:
                    case.doCleanups()
            with self.subTest(incremental=code):
                case = Dependencies()
                case.z = self.z
                case.setUp()
                try:
                    case.put("config.py", "import sys\n")
                    result = case.rate_after_change(code)
                    self.assertEqual(case.sample(), 15)
                    case.check_fresh(result)
                finally:
                    case.doCleanups()

    def test_written_keys_distinguish_exported_modules_in_either_order(self):
        import ast
        from python_links import PythonLinks

        for code in self.written_inputs():
            files = {"app.py": code, "config.py": "import sys\n", "caller.py": "import app\n",
                     "lib/rates.py": "RATE=5\n", "other.py": code.replace("config", "plain"),
                     "plain.py": "class Empty:\n    path=[]\nsys=Empty()\n"}
            for reverse in (False, True):
                with self.subTest(code=code, reverse=reverse):
                    links = PythonLinks(files)
                    for name in sorted(files, reverse=reverse):
                        links.scan(name, ast.parse(files[name]))
                    self.assertIn("lib/rates.py", links.dependencies("app.py"))
                    self.assertIn("lib/rates.py", links.dependencies("caller.py"))
                    self.assertNotIn("lib/rates.py", links.dependencies("other.py"))

    def test_pass_whole_lists_or_read_indices_before_a_later_call(self):
        for code in (
                "p=['.agents/b','.agents/helpers']\np.pop(0)\ndef go(x):sys.path=x\ngo(p)",
                "p=['.agents/b','.agents/helpers']\np.pop(0)\ndef go(x=p):sys.path=x\ngo()",
                "p=['.agents/b','.agents/helpers']\np.reverse()\ndef go(x):sys.path.insert(0,x)\ngo(p[0])",
                "p=[]\np.append('.agents/helpers')\nv=p[0]\ndef go(x=v):sys.path.insert(0,x)\ngo()",
                "p=[0]\ni=p[0]\nsys.path.pop(i)", "p=[0]\ndef go(i):sys.path.pop(i)\ngo(p[0])",
                "q=[sys.path.copy(),sys.path]\nq.pop(0)\ndef go(d=q):d[0].pop(0)\ngo()",
                "q=[sys.path.copy(),sys.path]\nq.reverse()\ndef go(d=q):d[0].pop(0)\ngo()",
                "q=[]\nq.append(sys.path)\ndef go(d=q):d[0].pop(0)\ngo()"):
            with self.subTest(code=code):
                self.check_binding(code, 20)

    def test_copied_containers_capture_their_own_keys(self):
        for expr in ("original.copy()", "original|{}", "{**original}", "dict(original)"):
            with self.subTest(expr=expr):
                code = ("original={}\ncfg=" + expr + "\ncfg['p']=sys.path\noriginal['p']=sys.path.copy()\n"
                        "def go(d=cfg):d['p'].pop(0)\ngo()")
                self.check_binding(code, 20)
        self.check_binding("cfg={'p':sys.path.copy()}\ndef go(d=cfg):\n    p=d['p']\n"
                           "    p.pop(0)\n    sys.path=p\ngo()", 20)
        self.check_binding("cfg={}\ncfg['dir']='.agents/helpers'\n"
                           "def go(d=cfg):sys.path.insert(0,d['dir'])\ngo()", 20)

    def test_wrapped_calls_read_the_container_before_and_after_writes(self):
        for body in (
                "def go(d=cfg): d['p'].pop(0)\ndef start(): go()",
                "def go(d): d['p'].pop(0)\ndef start(): go(cfg)",
                "def go(p): p.pop(0)\ndef start(): go(**cfg)",
                "def go(p): p.pop(0)\ndef start(): go(cfg['p'])",
                "def start(): cfg['p'].pop(0)",
                "def start():\n    def go(d=cfg): d['p'].pop(0)\n    go()"):
            for first, last, early, late in (("sys.path", "sys.path.copy()", 20, 28),
                                             ("sys.path.copy()", "sys.path", 28, 20)):
                setup = "cfg={'p':" + first + "}\n" + body + "\n"
                write = "cfg['p']=" + last + "\n"
                for code, value in (("start()\n" + write, early),
                                    (write + "start()", late),
                                    ("start()\n" + write + "start()", 20)):
                    with self.subTest(body=body, first=first, code=code):
                        self.check_binding(setup + code, value)

    def test_saved_element_default_keeps_the_object_at_definition(self):
        for first, last, value in (("sys.path", "sys.path.copy()", 20),
                                   ("sys.path.copy()", "sys.path", 28)):
            for expr in ("cfg['p']", "cfg[1]"):
                with self.subTest(first=first, expr=expr):
                    code = ("cfg={'p':" + first + ",1:" + first + "}\n"
                            "def go(p=" + expr + "): p.pop(0)\ndef start(): go()\n"
                            + expr + "=" + last + "\nstart()")
                    self.check_binding(code, value)

    def test_non_string_mapping_keys_are_distinct_from_sequence_positions(self):
        for key in ("0", "1", "-1", "2000000", "False", "2.5", "None", "('p',1)", "b'p'"):
            for setup in ("cfg={" + key + ":sys.path}", "cfg={}\ncfg[" + key + "]=sys.path"):
                with self.subTest(key=key, setup=setup):
                    self.check_binding(setup + "\ndef go(d=cfg): d[" + key + "].pop(0)\ngo()", 20)
        for op in ("cfg.update({-1:sys.path})", "cfg.setdefault(-1,sys.path)", "cfg|={-1:sys.path}"):
            with self.subTest(op=op):
                self.check_binding("cfg={0:sys.path.copy()}\n" + op + "\ndef go(d): d[-1].pop(0)\ngo(cfg)", 20)
        self.check_binding("cfg={42:sys.path,'a':sys.path.copy()}\n"
                           "def go(d=cfg): d['a'].pop(0)\ngo()", 28)

    def test_integer_mapping_keys_reach_support_and_incremental_runs(self):
        from test_python_dependencies import Dependencies

        for setup in ("cfg={0:config.sys}", "cfg={}\ncfg[0]=config.sys"):
            code = ("import config\n" + setup + "\ndef init(d=cfg):d[0].path.insert(0,'lib')\n"
                    "init()\nfrom rates import RATE\n")
            with self.subTest(support=setup):
                files = {"app.py": code.replace("'lib'", "'.agents/helpers'") + FEE,
                         "config.py": "import sys\n", HELPER: "RATE=3\n"}
                self.assertEqual(self.observe(files, "fee"), ([12], [HELPER]))
            with self.subTest(incremental=setup):
                case = Dependencies()
                case.z = self.z
                case.setUp()
                try:
                    case.put("config.py", "import sys\n")
                    result = case.rate_after_change(code)
                    self.assertEqual(case.sample(), 15)
                    case.check_fresh(result)
                finally:
                    case.doCleanups()

    def test_mapping_keys_keep_python_equality_and_preserve_copies(self):
        for key, other in (("0", "'0'"), ("'0'", "0"), ("False", "'0'")):
            with self.subTest(key=key, other=other):
                self.check_binding("cfg={" + key + ":sys.path," + other + ":sys.path.copy()}\n"
                                   "def go(d=cfg): d[" + key + "].pop(0)\ngo()", 20)
                self.check_binding("cfg={" + key + ":sys.path," + other + ":sys.path.copy()}\n"
                                   "def go(d=cfg): d[" + other + "].pop(0)\ngo()", 28)
        for first, update, read in (("0", "False", "0.0"), ("False", "0.0", "0"), ("0.0", "0", "False")):
            with self.subTest(first=first, update=update, read=read):
                self.check_binding("cfg={" + first + ":sys.path.copy()}\ncfg[" + update + "]=sys.path\n"
                                   "def go(d=cfg): d[" + read + "].pop(0)\ngo()", 20)
                self.check_binding("cfg={" + first + ":sys.path}\nsaved=cfg.copy()\ncfg[" + update + "]=sys.path.copy()\n"
                                   "def go(d=saved): d[" + read + "].pop(0)\ngo()", 20)
        self.check_binding("cfg={0:sys.path,'0':sys.path.copy()}\ndel cfg[0]\n"
                           "cfg.setdefault(False,sys.path.copy())\ndef go(d):d[0].pop(0)\ngo(cfg)", 28)

    def test_mapping_lookups_respect_call_and_default_times(self):
        for body, expected in (
                ("def go(): cfg.get(0).pop(0)", 20),
                ("def go(): cfg.pop(0).pop(0)", 20),
                ("def go(): cfg.setdefault(0,sys.path.copy()).pop(0)", 20),
                ("def get(d):return d[0]\ndef go():get(cfg).pop(0)", 20),
                ("def go(p=cfg.get(0)):p.pop(0)", 28),
                ("class C:\n    def run(self,p=cfg[0]):p.pop(0)\ndef go():C().run()", 28)):
            with self.subTest(body=body):
                self.check_binding("cfg={0:sys.path.copy()}\n" + body + "\ncfg[0]=sys.path\ngo()", expected)

    def test_rebinding_path_or_mapping_does_not_retarget_old_references(self):
        for body in ("def go():cfg[0].pop(0)", "def get():return cfg[0]\ndef go():get().pop(0)",
                     "def pop(p):p.pop(0)\ndef go():pop(cfg[0])"):
            setup = "cfg={0:sys.path}\n" + body + "\n"
            for code, value in (("go()\ncfg={0:sys.path.copy()}", 20),
                                ("go()\ncfg={0:sys.path.copy()}\ngo()", 20),
                                ("sys.path=sys.path.copy()\ngo()\ncfg[0]=sys.path.copy()", 28)):
                with self.subTest(body=body, code=code):
                    self.check_binding(setup + code, value)

    def test_equal_rebindings_do_not_reanalyze_the_module_per_statement(self):
        import ast
        import sys
        from python_links import PythonLinks, python_aliases

        for prefix, step, expected in (
                ("import os\ndef go(): return cfg[0]\n", "cfg={0:os.name}\n", []),
                ("import os\ndef go(): return cfg[1]\n", "cfg={0:os.name,1:1}\ngo()\n", []),
                ("import sys\ndef go(): p.insert(0,'.agents/helpers')\n", "p=sys.path\ngo()\n", [HELPER]),
                ("import sys\ndef go(): cfg[0].insert(0,'.agents/helpers')\n", "cfg={0:sys.path}\ngo()\n", [HELPER])):
            with self.subTest(prefix=prefix, step=step):
                self.root = Path(mkdtemp(dir=self.base))
                text = prefix + step * 20 + LOAD
                self.put("app.py", text)
                self.put(HELPER, "RATE=5\n")
                calls = []

                def count(frame, event, arg):
                    if event == "call" and frame.f_code is python_aliases.__code__:
                        calls.append(1)

                previous = sys.getprofile()
                try:
                    sys.setprofile(count)
                    report = inspect_tree(self.root)
                    links = PythonLinks(["app.py"])
                    links.scan("app.py", ast.parse(text))
                finally:
                    sys.setprofile(previous)
                self.assertEqual(support_files(self.root, report), expected)
                self.assertLessEqual(len(calls), 5)

    def test_same_literal_at_distinct_times_keeps_separate_changes(self):
        setup = "cfg={0:sys.path}\ndef go():cfg[0].pop(0)\n"
        for code in ("cfg[0]=sys.path.copy()\ngo()\ncfg={0:sys.path}\ngo()",
                     "go()\ncfg={0:sys.path}\ncfg[0]=sys.path.copy()\ngo()",
                     "sys.path=sys.path.copy()\ngo()\ncfg={0:sys.path}\ngo()"):
            with self.subTest(code=code):
                self.check_binding(setup + code, 20)
        self.check_binding("p=sys.path\ndef go():p.pop(0)\nsys.path=sys.path.copy()\ngo()\np=sys.path\ngo()", 20)

    def test_old_container_reads_survive_replacement_of_the_search_list(self):
        for expression, edit, result in (("[sys.path]", "cfg[0].pop(0)", 20),
                                         ("(sys.path,)", "cfg[0].pop(0)", 20),
                                         ("{'p':sys.path}", "cfg['p'].pop(0)", 20),
                                         ("{0:sys.path.pop}", "cfg[0](0)", 20),
                                         ("{'p':[sys.path]}", "cfg['p'][0].pop(0)", 20),
                                         ("{0:sys}", "cfg[0].path.pop(0)", 12)):
            with self.subTest(expression=expression):
                setup = "cfg=" + expression + "\n"
                self.check_binding(setup + "def go():" + edit + "\nsys.path=sys.path.copy()\ngo()\n"
                                   + setup + "go()", result)

    def test_literal_directory_reassignment_follows_the_read(self):
        for start, end in (("'.agents/helpers'", "'.agents/b'"),
                           ("Path('.agents/helpers')", "Path('.agents/b')"),
                           ("Path(__file__).parent/'.agents'/'helpers'", "Path(__file__).parent/'.agents'/'b'")):
            first, last = "from pathlib import Path\nd=" + start + "\n", "d=" + end + "\n"
            call = "sys.path.insert(0,str(d))\n"
            go = "def go():" + call
            for code, expected in ((call + last, 20), (go + "go()\n" + last, 20),
                                   (go + last + "go()", 28), ("saved=d\n" + last + "sys.path.insert(0,str(saved))", 20)):
                with self.subTest(start=start, code=code):
                    self.check_binding(first + code, expected)

    def test_run_path_keeps_initial_read_and_later_entry_point(self):
        second = ".agents/b/rates.py"
        first = "import runpy\nd=" + repr(HELPER) + "\n"
        last = "d=" + repr(second) + "\n"
        load = "RATE=runpy.run_path(d)['RATE']\n"
        go = "def go(n:int):\n    global RATE\n    " + load + "    return n*RATE\n"
        for code, names, expected in ((load + last, ("fee",), ([20], [HELPER])),
                                      (go + "go(4)\n" + last, ("fee", "go"), ([20, 28], [second, HELPER])),
                                      (go + last + "go(4)\n", ("fee", "go"), ([28, 28], [second]))):
            with self.subTest(code=code):
                files = RATES | {"app.py": first + code + FEE, second: "RATE=7\n"}
                self.assertEqual(self.observe(files, *names), expected)

    def test_directory_from_mapping_method_is_a_value(self):
        for key in ("0", "'p'"):
            for use in ("cfg[" + key + "]", "cfg.get(" + key + ")", "cfg.pop(" + key + ")",
                        "cfg.setdefault(" + key + ",'.agents/b')"):
                with self.subTest(use=use):
                    self.check_binding("cfg={" + key + ":'.agents/helpers'}\nsys.path.insert(0," + use + ")", 20)
        for method in ("get", "pop", "setdefault"):
            with self.subTest(method=method, missing=True):
                self.check_binding("cfg={}\nsys.path.insert(0,cfg." + method + "(0,'.agents/helpers'))", 20)

    def test_single_path_replacement_does_not_split_all_later_reads(self):
        import ast
        import sys
        from python_links import PythonLinks, python_aliases

        for code, step in (("def go():p.insert(0,'.agents/helpers')", "p=sys.path\ngo()"),
                           ("def go():cfg[0].insert(0,'.agents/helpers')", "cfg={0:sys.path}\ngo()"),
                           ("p=sys.path\ndef go():cfg[0].insert(0,'.agents/helpers')", "cfg={0:p}\ngo()"),
                           ("def go():cfg[0](0,'.agents/helpers')", "cfg={0:sys.path.insert}\ngo()")):
            with self.subTest(code=code, step=step):
                self.root = Path(mkdtemp(dir=self.base))
                text = "import sys\nsys.path=sys.path.copy()\n" + code + "\n" + (step + "\n") * 20 + LOAD
                self.put("app.py", text)
                self.put(HELPER, "RATE=5\n")
                calls = []

                def count(frame, event, arg):
                    if event == "call" and frame.f_code is python_aliases.__code__:
                        calls.append(1)

                previous = sys.getprofile()
                try:
                    sys.setprofile(count)
                    report = inspect_tree(self.root)
                    PythonLinks(["app.py"]).scan("app.py", ast.parse(text))
                finally:
                    sys.setprofile(previous)
                self.assertEqual(support_files(self.root, report), [HELPER])
                self.assertLessEqual(len(calls), 5)

    def test_named_directory_in_earlier_container(self):
        for container in ("{0:%s}", "[%s]", "(%s,)"):
            before = "h='.agents/helpers'\nb='.agents/b'\ncfg=" + (container % "h") + "\n"
            before += "def go():sys.path.insert(0,cfg[0])\n"
            after = "cfg=" + (container % "b") + "\n"
            for order, value in (("go()\n" + after, 20), (after + "go()", 28), ("go()\n" + after + "go()", 28)):
                with self.subTest(container=container, order=order):
                    self.check_binding(before + order, value)

    def test_directory_read_with_explicit_search_receiver(self):
        for setup, use in (("def go(p):p.insert(0,d)", "go(sys.path)"),
                           ("def go(add):add(0,d)", "go(sys.path.insert)"),
                           ("def go(p):\n def f():p.insert(0,d)\n f()", "go(sys.path)"),
                           ("class C:\n def go(self,p):p.insert(0,d)", "C().go(sys.path)")):
            with self.subTest(setup=setup):
                self.check_binding("d='.agents/helpers'\n" + setup + "\n" + use + "\nd='.agents/b'", 20)

    def test_returned_directory_keeps_initial_read(self):
        for init, read in (("%s", "d"), ("[%s]", "d[0]"), ("{0:%s}", "d.get(0)")):
            before = "d=" + (init % "'.agents/helpers'") + "\ndef go():return " + read + "\n"
            after = "d=" + (init % "'.agents/b'") + "\n"
            for code in ("sys.path.insert(0,go())\n" + after,
                         "first=go()\n" + after + "sys.path.insert(0,first)"):
                with self.subTest(code=code):
                    self.check_binding(before + code, 20)

    def test_directory_returned_through_an_imported_helper(self):
        for use in ("sys.path.insert(0,location())\n", "def read():return location()\np=read()\nsys.path[:0]=[p]\n"):
            with self.subTest(use=use):
                files = RATES | {
                    "app.py": "import sys\nfrom source import location\n" + use + LOAD + FEE,
                    "source.py": "d={0:'.agents/helpers'}\ndef location():return d.get(0)\n",
                }
                self.assertEqual(self.observe(files, "fee"), ([20], [HELPER]))

    def test_returned_labels_do_not_trigger_path_analysis_for_callbacks(self):
        import sys
        from python_links import python_aliases

        text = "import os\ndef label():return 'done'\ndef invoke(cb):cb(label())\n"
        text += "".join(f"invoke(lambda name:{i})\n" for i in range(20))
        self.put("app.py", text)
        self.put(HELPER, "RATE=5\n")
        calls = []

        def count(frame, event, arg):
            if event == "call" and frame.f_code is python_aliases.__code__:
                calls.append(1)

        previous = sys.getprofile()
        try:
            sys.setprofile(count)
            report = inspect_tree(self.root)
        finally:
            sys.setprofile(previous)
        self.assertEqual(support_files(self.root, report), [])
        self.assertLessEqual(len(calls), 3)

    def test_run_path_directory_preserves_edits(self):
        main = ".agents/bootstrap/__main__.py"
        with_loader = "import sys,runpy\nsaved=sys.path\nrunpy.run_path('.agents/bootstrap')\n"
        for setup, after, value in (
                (INSERT, "", 20),
                ("sys.path[0]='.agents/helpers'\n", "", 20),
                ("sys.path=['.agents/helpers']+sys.path\n", "", 20),
                (INSERT + "sys.path.insert(0,'.agents/bootstrap')\n", "", 20),
                (INSERT + "sys.path=sys.path.copy()\n", "sys.path=saved\n", 20),
                (INSERT, "saved.remove('.agents/helpers')\n", 12),
                ("", "", 12)):
            with self.subTest(setup=setup, after=after):
                files = RATES | {
                    "app.py": with_loader + after + LOAD + FEE,
                    main: "import sys\n" + setup,
                    ".agents/bootstrap/rates.py": "RATE=7\n",
                }
                selected = [main, HELPER] if value == 20 else [main]
                self.assertEqual(self.observe(files, "fee"), ([value], selected))

    def test_run_module_reuses_package_but_executes_main_each_time(self):
        init, main = ".agents/pkg/shop/__init__.py", ".agents/pkg/shop/__main__.py"
        second = ".agents/b/rates.py"
        header = "import sys,runpy\nsys.path.insert(0,'.agents/pkg')\n"
        run, load = "runpy.run_module('shop')\n", "import shop\n"
        for first, last, setup, body, value in (
                (load, run, INSERT, "", 28), (run, load, INSERT, "", 28),
                (run, run, INSERT, "", 28), (run, run, "", INSERT, 20)):
            with self.subTest(first=first, last=last, body=body):
                files = RATES | {
                    "app.py": header + first + "sys.path.insert(0,'.agents/b')\n" + last + LOAD + FEE,
                    init: "import sys\n" + setup, main: "import sys\n" + body, second: "RATE=7\n",
                }
                chosen = [init, main, HELPER if value == 20 else second]
                self.assertEqual(self.observe(files, "fee"), ([value], sorted(chosen)))

    def test_run_module_does_not_cache_fresh_scripts(self):
        second = ".agents/b/rates.py"
        run, load = "runpy.run_module('rates')\n", "import rates\n"
        read = "RATE=runpy.run_module('rates')['RATE']\n"
        for first, last, value in ((run, load, 28), (run, read, 28), (load, read, 20), (load, load, 20)):
            with self.subTest(first=first, last=last):
                code = "import sys,runpy\n" + INSERT + first + "sys.path.insert(0,'.agents/b')\n" + last
                if last == load:
                    code += "RATE=rates.RATE\n"
                selected = [second, HELPER] if value == 28 else [HELPER]
                self.assertEqual(self.observe(RATES | {"app.py": code + FEE, second: "RATE=7\n"}, "fee"),
                                 ([value], selected))

    def check_file_loader(self, code, expected, *, opened=True, config=None):
        second, boot = ".agents/b/rates.py", ".agents/boot.py"
        header = "import sys,importlib.util as u\nfrom importlib.machinery import SourceFileLoader\n"
        files = RATES | {
            "app.py": header + code + LOAD + FEE,
            boot: "import sys\n" + INSERT,
            "tools.py": "def call(run,m):run(m)\ndef execute(spec,m):spec.loader.exec_module(m)\n",
            second: "RATE=7\n",
        }
        if config:
            files["cfg.py"] = config
        selected = ([boot] if opened else []) + [HELPER if expected == 20 else second]
        self.assertEqual(self.observe(files, "fee"), ([expected], sorted(selected)))

    def test_file_execution_changes_paths_at_call_not_lookup(self):
        switch = "sys.path.insert(0,'.agents/b')\n"
        make = "m=u.module_from_spec(s)\n"
        for setup, run in (
                ("s=u.spec_from_file_location('boot',location='.agents/boot.py')\n",
                 make + "s.loader.exec_module(m)\n"),
                ("l=SourceFileLoader('boot','.agents/boot.py')\ns=u.spec_from_loader('boot',l)\n",
                 make + "l.exec_module(m)\n")):
            for code, expected in ((switch + setup + run, 20), (setup + switch + run, 20),
                                   (setup + run + switch, 28)):
                with self.subTest(code=code):
                    self.check_file_loader(code, expected)
            with self.subTest(unused=setup):
                self.check_file_loader(switch + setup, 28, opened=False)

    def test_file_loader_receiver_passed_to_another_function(self):
        header = ("import tools\ns=u.spec_from_file_location('boot','.agents/boot.py')\n"
                  "m=u.module_from_spec(s)\nsys.path.insert(0,'.agents/b')\n")
        for run in ("tools.execute(s,m)", "tools.call(s.loader.exec_module,m)",
                    "def invoke(v=s):v.loader.exec_module(m)\ninvoke()",
                    "def invoke(c):c[0].loader.exec_module(c[1])\ninvoke((s,m))",
                    "def invoke(w):w.__spec__.loader.exec_module(w)\ninvoke(m)"):
            with self.subTest(run=run):
                self.check_file_loader(header + run + "\n", 20)

    def test_reading_loader_source_does_not_execute_it(self):
        header = "sys.path.insert(0,'.agents/b')\ns=u.spec_from_file_location('boot','.agents/boot.py')\n"
        self.check_file_loader(header + "text=s.loader.get_source('boot')\n", 28)

    def test_loader_location_selected_in_another_module(self):
        setup = ("import importlib.util as u\n"
                 "s=u.spec_from_file_location('boot','.agents/boot.py')\n"
                 "m=u.module_from_spec(s)\nrun=s.loader.exec_module\n")
        switch = "sys.path.insert(0,'.agents/b')\n"
        for before, after, value in (
                ("import cfg\n", "cfg.s.loader.exec_module(cfg.m)\n", 20),
                ("from cfg import s,m\n", "s.loader.exec_module(m)\n", 20),
                ("from cfg import run,m\n", "run(m)\n", 20),
                ("import cfg,tools\n", "tools.execute(cfg.s,cfg.m)\n", 20),
                ("from cfg import s\n", "s.loader.get_source('boot')\n", 28),
                ("import cfg\n", "", 28)):
            with self.subTest(after=after):
                self.check_file_loader(before + switch + after, value, opened=bool(after), config=setup)

    def test_execute_spec_returned_from_factory_or_stored_on_instance(self):
        setup = "s=u.spec_from_file_location('boot','.agents/boot.py')\n"
        run = "m=u.module_from_spec(s)\nsys.path.insert(0,'.agents/b')\n"
        for code in (
                "def get():\n    " + setup + "    return s\ns=get()\n" + run + "s.loader.exec_module(m)\n",
                setup + "class C:pass\nc=C()\nc.s=s\n" + run + "c.s.loader.exec_module(m)\n",
                "from cfg import find\n" + setup.replace("u.spec_from_file_location", "find")
                + run + "s.loader.exec_module(m)\n"):
            with self.subTest(code=code):
                self.check_file_loader(code, 20, config="from importlib.util import spec_from_file_location as find\n")

    def test_load_file_at_supplied_path(self):
        setup = ("import importlib.util as u\n"
                 "def execute(path='.agents/boot.py'):\n"
                 "    s=u.spec_from_file_location('boot',location=path)\n"
                 "    s.loader.exec_module(u.module_from_spec(s))\n")
        start = "import cfg\nsys.path.insert(0,'.agents/b')\n"
        for call in ("cfg.execute()", "cfg.execute('.agents/boot.py')", "cfg.execute(path='.agents/boot.py')"):
            with self.subTest(call=call):
                self.check_file_loader(start + call + "\n", 20, config=setup)
        self.check_file_loader(start, 28, opened=False, config=setup)

    def test_exec_of_saved_loader_code_uses_execution_point(self):
        start = "s=u.spec_from_file_location('boot','.agents/boot.py')\n"
        switch = "sys.path.insert(0,'.agents/b')\n"
        for getter in ("get_code", "get_source"):
            read = f"s.loader.{getter}('boot')"
            with self.subTest(getter=getter):
                self.check_file_loader(start + "data=" + read + "\n" + switch + "exec(data)\n", 20)
                self.check_file_loader(start + switch + "exec(" + read + ")\n", 20)
                self.check_file_loader(start + "data=" + read + "\n" + switch, 28)

    def test_call_function_on_module_created_from_spec(self):
        header = ("import sys,importlib.util as u\n"
                  "s=u.spec_from_file_location('boot','.agents/boot.py')\n"
                  "m=u.module_from_spec(s)\n"
                  "sys.path.insert(0,'.agents/b')\n"
                  "s.loader.exec_module(m)\n")
        for call in ("m.setup()\n", "go=m.setup\ngo()\n", "def get():return m\nget().setup()\n",
                     "class C:pass\nc=C()\nc.m=m\nc.m.setup()\n", ""):
            with self.subTest(call=call):
                self.check_module_setup(header + call, bool(call))

    def check_module_setup(self, code, called, config=None):
        second, boot = ".agents/b/rates.py", ".agents/boot.py"
        files = RATES | {
            "app.py": code + LOAD + FEE,
            boot: "import sys\ndef setup():\n    " + INSERT,
            second: "RATE=7\n",
        }
        if config:
            files["cfg.py"] = config
        paths = [boot, HELPER if called else second]
        self.assertEqual(self.observe(files, "fee"), ([20 if called else 28], sorted(paths)))

    def test_loaded_module_exports_remain_callable(self):
        config = ("import importlib.util as u\n"
                  "s=u.spec_from_file_location('boot','.agents/boot.py')\n"
                  "m=u.module_from_spec(s)\ns.loader.exec_module(m)\n")
        prefix = "import sys,cfg\nsys.path.insert(0,'.agents/b')\n"
        for call in ("cfg.m.setup()\n", "from cfg import m\nm.setup()\n",
                     "def use(x):x.setup()\nuse(cfg.m)\n", ""):
            with self.subTest(call=call):
                self.check_module_setup(prefix + call, bool(call), config)

    def test_cache_import_by_full_name_even_when_files_coincide(self):
        header = "import sys\nsys.path[:0]=['.agents/pkg','.agents/pkg/shop']\n"
        switch = "sys.path.insert(0,'.agents/b')\n"
        init = ".agents/pkg/shop/__init__.py"
        boot, second = ".agents/pkg/shop/boot.py", ".agents/b/rates.py"
        for first, last, value in (
                ("shop.boot", "boot", 20), ("boot", "shop.boot", 20),
                ("shop.boot", "shop.boot", 28), ("shop.boot", "shop.boot as same", 28)):
            with self.subTest(first=first, last=last):
                files = RATES | {
                    "app.py": header + f"import {first}\n" + switch + f"import {last}\n" + LOAD + FEE,
                    init: "", boot: "import sys\n" + INSERT, second: "RATE=7\n",
                }
                paths = [init, boot, HELPER if value == 20 else second]
                self.assertEqual(self.observe(files, "fee"), ([value], sorted(paths)))

    def test_relative_import_reuses_the_absolute_module(self):
        boot = ".agents/pkg/shop/boot.py"
        bridge = ".agents/pkg/shop/bridge.py"
        second = ".agents/b/rates.py"
        files = RATES | {
            "app.py": ("import sys\nsys.path.insert(0,'.agents/pkg')\nimport shop.boot\n"
                       "sys.path.insert(0,'.agents/b')\nimport shop.bridge\n" + LOAD + FEE),
            boot: "import sys\n" + INSERT, bridge: "from . import boot\n", second: "RATE=7\n",
        }
        self.assertEqual(self.observe(files, "fee"), ([28], sorted([boot, bridge, second])))
        init = ".agents/pkg/shop/__init__.py"
        files[init] = ""
        self.assertEqual(self.observe(files, "fee"), ([28], sorted([boot, bridge, second, init])))

    def test_loader_can_be_the_name_of_an_exported_field(self):
        for name in ("entry", "loader", "__loader__", "__spec__"):
            config = ("import importlib.util as u\nfrom importlib.machinery import SourceFileLoader\n"
                      f"{name}=SourceFileLoader('boot','.agents/boot.py')\n"
                      f"s=u.spec_from_loader('boot',{name})\nm=u.module_from_spec(s)\n")
            prefix = "import cfg\nsys.path.insert(0,'.agents/b')\n"
            with self.subTest(name=name):
                self.check_file_loader(prefix + f"cfg.{name}.exec_module(cfg.m)\n", 20, config=config)
                self.check_file_loader(prefix + f"cfg.{name}.get_source('boot')\n", 28, config=config)

    def test_run_module_keeps_the_package_for_relative_imports(self):
        init = ".agents/pkg/shop/__init__.py"
        boot, second = ".agents/pkg/shop/boot.py", ".agents/b/rates.py"
        header = "import sys,runpy\nsys.path.insert(0,'.agents/pkg')\n"
        for module, file in (("shop", "__main__.py"), ("shop.entry", "entry.py")):
            entry = ".agents/pkg/shop/" + file
            run, ordinary = f"runpy.run_module('{module}')\n", "import shop.boot\n"
            for first, last in ((run, ordinary), (ordinary, run)):
                with self.subTest(module=module, first=first):
                    files = RATES | {
                        "app.py": header + first + "sys.path.insert(0,'.agents/b')\n" + last + LOAD + FEE,
                        init: "", boot: "import sys\n" + INSERT,
                        entry: "from . import boot\n", second: "RATE=7\n",
                    }
                    self.assertEqual(self.observe(files, "fee"), ([28], sorted([init, boot, entry, second])))

    def test_spec_uses_declared_parent_for_relative_imports(self):
        init, boot = ".agents/pkg/shop/__init__.py", ".agents/pkg/shop/boot.py"
        second = ".agents/b/rates.py"
        for entry in (".agents/pkg/shop/entry.py", ".agents/entry.py"):
            app = ("import sys,importlib.util as u\nsys.path[:0]=['.agents/b','.agents/pkg']\n"
                   f"s=u.spec_from_file_location(name='shop.entry',location='{entry}')\n"
                   "m=u.module_from_spec(s)\ns.loader.exec_module(m)\n")
            for source in ("from . import boot\n", "import shop.boot\n", ""):
                with self.subTest(entry=entry, source=source):
                    files = RATES | {
                        "app.py": app + LOAD + FEE, entry: source,
                        init: "import sys\n" + INSERT, boot: "", second: "RATE=7\n",
                    }
                    expected = [entry, init, boot, HELPER] if source else [entry, second]
                    self.assertEqual(self.observe(files, "fee"), ([20 if source else 28], sorted(expected)))

    def test_relative_import_from_spec_reuses_loaded_child(self):
        init, boot = ".agents/pkg/shop/__init__.py", ".agents/pkg/shop/boot.py"
        entry, second = ".agents/pkg/shop/entry.py", ".agents/b/rates.py"
        prefix = "import sys,importlib.util as u\nsys.path.insert(0,'.agents/pkg')\n"
        run = (f"s=u.spec_from_file_location('shop.entry','{entry}')\n"
               "m=u.module_from_spec(s)\ns.loader.exec_module(m)\n")
        load = "import shop.boot\n"
        for first, last in ((run, load), (load, run)):
            with self.subTest(first=first):
                files = RATES | {
                    "app.py": prefix + first + "sys.path.insert(0,'.agents/b')\n" + last + LOAD + FEE,
                    init: "", boot: "import sys\n" + INSERT, entry: "from . import boot\n", second: "RATE=7\n",
                }
                self.assertEqual(self.observe(files, "fee"), ([28], sorted([init, boot, entry, second])))

    def check_project_loader_name(self, name, exported):
        boot, second = ".agents/boot.py", ".agents/b/rates.py"
        create = ("import importlib.util as u\ns=u.spec_from_file_location('boot','.agents/boot.py')\n"
                  "m=u.module_from_spec(s)\ns.loader.exec_module(m)\n")
        files = RATES | {boot: f"import sys\ndef {name}():\n    " + INSERT, second: "RATE=7\n"}
        if exported:
            files["cfg.py"] = create
        start = "import cfg\n" if exported else create
        target = "cfg.m" if exported else "m"
        files["app.py"] = ("import sys\n" + start + "sys.path.insert(0,'.agents/b')\n"
                           + f"{target}.{name}()\n" + LOAD + FEE)
        self.assertEqual(self.observe(files, "fee"), ([20], sorted([boot, HELPER])))

    def test_loaded_module_functions_can_share_loader_method_names(self):
        for name in ("get_code", "get_source", "exec_module", "load_module"):
            for exported in (False, True):
                with self.subTest(name=name, exported=exported):
                    self.check_project_loader_name(name, exported)

    def test_distinguish_standard_loaders_from_project_functions(self):
        for name in ("run_path", "run_module", "import_module", "spec_from_file_location",
                     "SourceFileLoader", "__import__"):
            with self.subTest(name=name):
                self.check_project_loader_name(name, False)

    def test_relative_import_uses_the_defining_worker_package(self):
        folder, second = ".agents/pkg/outer/shop/", ".agents/b/rates.py"
        x, y = "import outer.shop.worker as x\n", "import shop.worker as y\n"
        for order in (x + y, y + x):
            for call, value in (("x.setup()", 28), ("y.setup()", 20)):
                with self.subTest(order=order, call=call):
                    packages = {
                        ".agents/pkg/outer/__init__.py": "", folder + "__init__.py": "",
                        folder + "boot.py": "import sys\n" + INSERT,
                        folder + "worker.py": "def setup():\n    from . import boot\n",
                    }
                    app = ("import sys\nsys.path[:0]=['.agents/pkg','.agents/pkg/outer']\n" + order
                           + "import outer.shop.boot\nsys.path.insert(0,'.agents/b')\n" + call + "\n")
                    files = RATES | packages | {"app.py": app + LOAD + FEE, second: "RATE=7\n"}
                    expected = sorted([*packages, second if value == 28 else HELPER])
                    self.assertEqual(self.observe(files, "fee"), ([value], expected))

    def test_namespace_relative_import_keeps_an_already_loaded_child(self):
        boot, other = ".agents/pkg/shop/boot.py", ".agents/b/shop/boot.py"
        bridge, second = ".agents/pkg/shop/bridge.py", ".agents/b/rates.py"
        prefix = "import sys\nsys.path.insert(0,'.agents/pkg')\n"
        for load in ("import shop.boot\n", ""):
            for kind in ("from . import boot\n", "import shop.boot\n"):
                with self.subTest(load=load, kind=kind):
                    app = prefix + load + "sys.path.insert(0,'.agents/b')\nimport shop.bridge\n"
                    files = RATES | {
                        "app.py": app + LOAD + FEE, boot: "import sys\n" + INSERT,
                        other: "import sys\n" + INSERT, bridge: kind, second: "RATE=7\n",
                    }
                    paths = [bridge, boot, second] if load else [bridge, other, HELPER]
                    self.assertEqual(self.observe(files, "fee"), ([28 if load else 20], sorted(paths)))

    def test_resolve_shadowed_and_explicit_builtin_imports(self):
        boot = ".agents/boot.py"
        source = ("import sys,builtins\nsys.path.insert(0,'.agents')\n"
                  "def __import__():\n    " + INSERT + "def run():__import__()\n")
        for step, value, expected in (("run()\n", 20, [HELPER]),
                                      ("builtins.__import__('boot')\n", 28, [".agents/b/rates.py", boot])):
            with self.subTest(step=step):
                files = RATES | {
                    "app.py": source + step + LOAD + FEE, ".agents/b/rates.py": "RATE=7\n",
                    boot: "import sys\nsys.path.insert(0,'.agents/b')\n",
                }
                self.assertEqual(self.observe(files, "fee"), ([value], sorted(expected)))

    def test_standard_loaders_remain_available_after_wildcard_import(self):
        boot = ".agents/boot.py"
        for source in ("from runpy import *\nrun_path('.agents/boot.py')\n",
                       "from importlib import *\nimport_module('boot')\n",
                       "from importlib.util import *\ns=spec_from_file_location('boot','.agents/boot.py')\n"
                       "m=module_from_spec(s)\ns.loader.exec_module(m)\n"):
            with self.subTest(source=source):
                files = RATES | {
                    "app.py": "import sys\nsys.path.insert(0,'.agents')\n" + source + LOAD + FEE,
                    boot: "import sys\n" + INSERT,
                }
                self.assertEqual(self.observe(files, "fee"), ([20], sorted([boot, HELPER])))

    def test_published_file_module_precedes_a_shadowing_file(self):
        boot, shadow = ".agents/pkg/boot.py", ".agents/other/boot.py"
        second, third = ".agents/b/rates.py", ".agents/alt/rates.py"
        prefix = ("import sys,importlib.util as u\nsys.path.insert(0,'.agents/other')\n"
                  f"s=u.spec_from_file_location('boot','{boot}')\nm=u.module_from_spec(s)\n")
        publish = "sys.modules[s.name]=m\n"
        for save, step, value in (
                (publish, "import boot\n", 28),
                (publish, "from boot import setup\nsetup()\n", 20),
                (publish, "del sys.modules[s.name]\nimport boot\n", 44),
                (publish, "sys.modules.pop('boot')\nimport boot\n", 44),
                ("", "import boot\n", 44)):
            with self.subTest(save=save, step=step):
                app = prefix + save + "s.loader.exec_module(m)\nsys.path.insert(0,'.agents/b')\n"
                files = RATES | {
                    "app.py": app + step + LOAD + FEE, second: "RATE=7\n", third: "RATE=11\n",
                    boot: "import sys\ndef setup():\n    " + INSERT,
                    shadow: "import sys\nsys.path.insert(0,'.agents/alt')\n",
                }
                paths = [boot, shadow, third] if value == 44 else [boot, HELPER if value == 20 else second]
                self.assertEqual(self.observe(files, "fee"), ([value], sorted(paths)))

    def test_registered_package_uses_its_own_directory_and_public_name(self):
        package = ".agents/vendor_code/target/__init__.py"
        child = ".agents/vendor_code/target/boot.py"
        prefix = ("import sys,importlib.util as u\n"
                  f"s=u.spec_from_file_location('shop','{package}')\nm=u.module_from_spec(s)\n"
                  "sys.modules[s.name]=m\ns.loader.exec_module(m)\n")
        for code, invoke in (("from . import boot\n", ""), ("", "import shop.boot\n"),
                             ("", "from shop import boot\nsys.path.insert(0,'.agents/b')\nboot.setup()\n")):
            with self.subTest(code=code, invoke=invoke):
                files = RATES | {
                    "app.py": prefix + invoke + LOAD + FEE, package: code,
                    child: "import sys\n" + INSERT + "def setup():\n    " + INSERT,
                    ".agents/b/rates.py": "RATE=7\n",
                }
                self.assertEqual(self.observe(files, "fee"), ([20], sorted([package, child, HELPER])))

    def test_inherited_and_static_calls_keep_the_defining_module(self):
        folder, second = ".agents/pkg/outer/shop/", ".agents/b/rates.py"
        parent = ("def setup():\n    from . import boot\nclass Base:\n"
                  "    def load(self):\n        from . import boot\n")
        worker = ("class Child(Base):\n    def call(self):super().load()\n"
                  "class Settings:\n    run=staticmethod(setup)\n")
        header = ("import sys\nsys.path[:0]=['.agents/pkg','.agents/pkg/outer']\n"
                  "import outer.shop.worker as x\nimport shop.worker as y\n"
                  "import outer.shop.boot\nsys.path.insert(0,'.agents/b')\n")
        for external in (True, False):
            sources = {folder + "boot.py": "import sys\n" + INSERT}
            if external:
                sources[folder + "base.py"] = parent
                sources[folder + "worker.py"] = "from .base import Base,setup\n" + worker
            else:
                sources[folder + "worker.py"] = parent + worker
            for call, value in (("x.Child().load()", 28), ("y.Child().call()", 20),
                                ("x.Child().call()", 28), ("y.Settings.run()", 20)):
                with self.subTest(external=external, call=call):
                    files = RATES | sources | {"app.py": header + call + "\n" + LOAD + FEE, second: "RATE=7\n"}
                    paths = [*sources, HELPER if value == 20 else second]
                    self.assertEqual(self.observe(files, "fee"), ([value], sorted(paths)))
