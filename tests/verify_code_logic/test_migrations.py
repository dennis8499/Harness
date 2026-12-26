"""Cross-project negative controls drawn from the Wiki verifier overlays."""

from test_full import Project
from catalog import inspect_tree, read
from executor import run_cases


class Overlay(Project):
    def test_typed_inputs_varargs_and_sequential_service(self):
        self.put(
            "orders.py",
            """from dataclasses import dataclass
from enum import Enum

class Level(Enum):
    GOLD="gold"

@dataclass
class Order:
    amount:int

def summarize(order,level,cutoff,service,*extras,**kw):
    return [order.amount,level.value,cutoff.day,service.next(),service.next(),sum(extras)]
""",
        )
        funcs, _ = self.analyze()
        [key] = [k for k, f in funcs.items() if f["name"] == "summarize"]
        args = [
            {"dataclass": {"type": "Order", "fields": {"amount": 37}}},
            {"enum": {"type": "Level", "value": "gold"}},
            {"date": "2024-02-29"},
            {"stub": {"next": {"responses": [10, 11]}}},
            [3, 4],
        ]
        rows = run_cases(
            self.root, inspect_tree(self.root), funcs, {key + "/sample": args}, "py", "local", 60
        )
        row = rows[key + "/sample"]
        self.assertEqual(row.get("actual"), [37, "gold", 29, 10, 11, 7], row)

    def test_explicit_dynamic_import_and_support_hash(self):
        self.put(
            "reader.py",
            """import runpy
def read():
    return runpy.run_path(".agents/helpers/order.py")["VALUE"]
""",
        )
        self.put(".agents/helpers/order.py", "VALUE=1\n")
        self.put(".agents/helpers/unused.py", "raise RuntimeError()\n")
        self.put(".agents/helpers/private_key.py", "VALUE=99\n")
        first = inspect_tree(self.root)
        self.assertEqual(first["files"][".agents/helpers/order.py"]["role"], "support")
        self.assertNotIn(".agents/helpers/unused.py", first["files"])
        self.assertNotIn(".agents/helpers/private_key.py", first["files"])
        self.put(".agents/helpers/order.py", "VALUE=2\n")
        self.assertNotEqual(first["revision"], inspect_tree(self.root)["revision"])

    def test_green_assertion_is_separate_from_red_case_in_same_module(self):
        self.put("price.py", "def fee(n:int):\n if n>=100: return n-10\n return n\n")
        self.put(
            "verify-logic.json",
            dict(rules=[dict(target="price.py::fee", text="discount", expect="n-10 if n>=100 else n")]),
        )
        self.put(
            "test_price.py",
            """import unittest
from price import fee
class TestPrice(unittest.TestCase):
    def test_edge(self):
        self.assertEqual(fee(99),99)
        self.assertEqual(fee(100),90)
    def test_red(self):
        self.assertEqual(1,2)
""",
        )
        self.cli()
        [f] = read(self.target() / "coverage.json")["functions"]
        self.assertEqual(f["mutation"]["state"], "DETECTED", f["mutation"])
        self.assertNotIn("test_red", str(f["mutation"]))
