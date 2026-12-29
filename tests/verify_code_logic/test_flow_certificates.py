"""Cross-check the cardinality certificates against direct enumeration on small grammars."""
from functools import lru_cache
from itertools import product
from pathlib import Path
import runpy
import unittest

tools = runpy.run_path(str(Path(__file__).parent / "continuation/bound_flows.py"))


def reference(graphs, limit):
    """Enumerate choices with the full ordered stack; do not compute components."""
    @lru_cache(None)
    def count(k, stack):
        if stack.count(k) > limit:
            return 0
        values = []
        for op, *children in graphs[k]["nodes"]:
            if op == "seq":
                result = 1
                for i in children:
                    result *= values[i]
            elif op == "alt":
                result = sum(values[i] for i in children)
            elif op == "call" and len(children) > 1:
                result = sum(count(target, stack + (k,)) for target in children[1:])
            else:
                result = 1
            values.append(result)
        return sum(values[i] for _, _, i in graphs[k]["roots"])
    return {k: min(tools["CAP"], count(k, ())) for k in graphs}


def rule(children, optional=True, repeat=False):
    nodes = [["seq"], ["call", "site", *children]]
    if optional:
        nodes.append(["alt", 0, 1])
    if repeat:
        nodes.append(["seq", len(nodes)-1, len(nodes)-1])
    return {"nodes": nodes, "roots": [["exit", "", len(nodes)-1]]}


class FlowCounts(unittest.TestCase):
    def verify(self, graph, depth):
        exact = reference(graph, depth)
        low, high, _ = tools["bounds"](graph, depth)
        for key, n in exact.items():
            self.assertLessEqual(low[key], n)
            self.assertGreaterEqual(high[key], n)
        refined, ceiling, _, _ = tools["refine"](graph, depth)
        self.assertEqual(refined, exact)
        self.assertEqual(ceiling, exact)

    def test_all_three_node_call_relations(self):
        keys = "abc"
        for flags in product((False, True), repeat=9):
            graph = {k: rule([t for j, t in enumerate(keys) if flags[3*i+j]], i != 1, i == 2)
                     for i, k in enumerate(keys)}
            for depth in (0, 1):
                with self.subTest(flags=flags, depth=depth):
                    self.verify(graph, depth)

    def test_symmetric_and_nonuniform_dispatch(self):
        graph = {k: rule(list("abc")) for k in "abc"}
        self.assertTrue(tools["exchangeable"](graph, list(graph)))
        self.verify(graph, 2)
        graph["a"]["nodes"][1].append("a")
        self.assertFalse(tools["exchangeable"](graph, list(graph)))
        self.verify(graph, 2)

    def test_zero_times_unknown_and_saturation(self):
        graph = {"stop": rule(["stop"], optional=False), "large": rule(["large"])}
        nodes = graph["large"]["nodes"]
        for _ in range(10):
            nodes.append(["seq", len(nodes)-1, len(nodes)-1])
        graph["large"]["roots"] = [["exit", "", len(nodes)-1]]
        graph["root"] = {"nodes": [["call", "x", "large"], ["call", "y", "stop"], ["seq", 0, 1]],
                         "roots": [["exit", "", 2]]}
        low, high, _, _ = tools["refine"](graph, 1)
        self.assertEqual(low["large"], 2**1024)
        self.assertEqual(high["large"], 2**1024)
        nodes.append(["seq", len(nodes)-1, len(nodes)-1])
        graph["large"]["roots"] = [["exit", "", len(nodes)-1]]
        low, high, _, _ = tools["refine"](graph, 1)
        self.assertEqual(low["large"], tools["CAP"])
        self.assertEqual((low["root"], high["root"]), (0, 0))

    def test_zero_budget_preserves_interval(self):
        graph = {"a": rule(["b"]), "b": rule(["a", "b"])}
        low, high, _ = tools["bounds"](graph, 1)
        tools["tighten"](graph, 1, low, high, budget=0)
        self.assertLess(low["a"], high["a"])
        for key, n in reference(graph, 1).items():
            self.assertLessEqual(low[key], n)
            self.assertGreaterEqual(high[key], n)


if __name__ == "__main__":
    unittest.main()
