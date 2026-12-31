"""Cross-check the skill's flow counts against direct enumeration on small grammars."""
from functools import lru_cache
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/verify-code-logic/scripts"))
from languages import CountDeferred, Languages, SAT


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
    return {k: min(10**600, count(k, ())) for k in graphs}


def rule(children, optional=True, repeat=False):
    nodes = [["seq"], ["call", "site", *children]]
    if optional:
        nodes.append(["alt", 0, 1])
    if repeat:
        nodes.append(["seq", len(nodes)-1, len(nodes)-1])
    return {"nodes": nodes, "roots": [["exit", "", len(nodes)-1]]}


class FlowCounts(unittest.TestCase):
    def verify(self, graph, depth):
        engine = Languages(graph, depth)
        self.assertEqual({k: engine.count(k, "flow") for k in graph}, reference(graph, depth))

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
        self.verify(graph, 2)
        graph["a"]["nodes"][1].append("a")
        self.verify(graph, 2)

    def test_zero_times_unknown_and_saturation(self):
        graph = {"stop": rule(["stop"], optional=False), "large": rule(["large"])}
        nodes = graph["large"]["nodes"]
        for _ in range(10):
            nodes.append(["seq", len(nodes)-1, len(nodes)-1])
        graph["large"]["roots"] = [["exit", "", len(nodes)-1]]
        graph["root"] = {"nodes": [["call", "x", "large"], ["call", "y", "stop"], ["seq", 0, 1]],
                         "roots": [["exit", "", 2]]}
        self.assertEqual(Languages(graph, 1).count("large", "flow"), 2**1024)
        nodes.append(["seq", len(nodes)-1, len(nodes)-1])
        graph["large"]["roots"] = [["exit", "", len(nodes)-1]]
        engine = Languages(graph, 1)
        self.assertEqual(engine.count("large", "flow"), SAT)
        self.assertEqual(engine.count("root", "flow"), 0)

    def test_state_limit_defers_instead_of_returning_partial_counts(self):
        graph = {"a": rule(["b"]), "b": rule(["a", "b"])}
        with self.assertRaises(CountDeferred):
            Languages(graph, 1, state_limit=1).count("a", "flow")
        self.verify(graph, 1)


if __name__ == "__main__":
    unittest.main()
