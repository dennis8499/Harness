"""Sandwich the candidate counts on the saved graph. No feasibility claims or changes to the run."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from graphlib import TopologicalSorter
import json
from pathlib import Path
import sqlite3

CAP = 10**600


def components(graph):
    """Iterative Kosaraju. Components are computed independently of the scheduler."""
    reverse = {k: set() for k in graph}
    for src, edges in graph.items():
        for dst in edges:
            reverse[dst].add(src)
    seen, order = set(), []
    for start in graph:
        if start in seen:
            continue
        stack = [(start, False)]
        while stack:
            node, finished = stack.pop()
            if finished:
                order.append(node)
            elif node not in seen:
                seen.add(node)
                stack.append((node, True))
                stack.extend((n, False) for n in graph[node])
    label, parts = {}, {}
    for node in reversed(order):
        if node in label:
            continue
        group = set()
        stack = [node]
        while stack:
            item = stack.pop()
            if item not in label:
                label[item] = node
                group.add(item)
                stack.extend(reverse[item])
        parts[node] = group
    return label, parts


def evaluate(graph, same, outside):
    values = []
    for item in graph["nodes"]:
        op = item[0]
        if op == "alt":
            value = sum(values[i] for i in item[1:])
        elif op == "seq":
            value = 1
            for i in item[1:]:
                value = min(CAP, value * values[i])
        elif op == "call" and len(item) > 2:
            value = sum(same[x] if x in same else outside[x] for x in item[2:])
        else:
            value = 1
        values.append(min(CAP, value))
    return min(CAP, sum(values[i] for _, _, i in graph["roots"]))


def bounds(graphs, recursion):
    """The engine permits K = recursion + 1 visits to each function on one stack.

    For a component of m functions, every tree with at most K frames of this
    component per branch is included. Every permitted tree has at most K*m
    such frames per branch. Start from zero choices for forbidden calls.
    Alternatives add and sequences multiply nonnegative counts, so bottom-up
    substitution preserves both inequalities. Reaching CAP gives no exact total.
    """
    if type(recursion) is not int or recursion < 0:
        raise ValueError("invalid recursion bound")
    edges = {k: {v for node in g["nodes"] if node[0] == "call" for v in node[2:]}
             for k, g in graphs.items()}
    label, parts = components(edges)
    deps = {k: {label[v] for u in group for v in edges[u] if label[v] != k}
            for k, group in parts.items()}
    lower, upper = {}, {}
    for k in TopologicalSorter(deps).static_order():
        group = parts[k]
        for other, limit in ((lower, recursion + 1), (upper, (recursion + 1)*len(group))):
            previous = dict.fromkeys(group, 0)
            for _ in range(limit):
                current = {m: evaluate(graphs[m], previous, other) for m in group}
                if current == previous:
                    break
                previous = current
            other.update(current)
    return lower, upper, {k: len(parts[v]) for k, v in label.items()}



def productive(graphs, upper):
    """Remove only grammar terms that provably contribute zero at every visit count.

    A parent may further restrict its children. It cannot turn an upper bound of zero
    into a nonzero count. Retain all live alternatives, including duplicates.
    """
    reduced = {}
    for key, graph in graphs.items():
        reachable = []
        for op, *args in graph["nodes"]:
            if op == "seq":
                positive = all(reachable[i] for i in args)
            elif op == "alt":
                positive = any(reachable[i] for i in args)
            elif op == "call" and len(args) > 1:
                positive = any(upper[dst] for dst in args[1:])
            else:
                positive = True
            reachable.append(positive)
        active = set()
        stack = [i for _, _, i in graph["roots"]]
        while stack:
            i = stack.pop()
            if i in active or not reachable[i]:
                continue
            active.add(i)
            node = graph["nodes"][i]
            if node[0] in ("seq", "alt"):
                stack.extend(node[1:])
        nodes = []
        for i, item in enumerate(graph["nodes"]):
            if i not in active:
                nodes.append(["alt"])
            elif item[0] == "call" and len(item) > 2:
                nodes.append([*item[:2], *(k for k in item[2:] if upper[k])])
            else:
                nodes.append(item)
        reduced[key] = dict(nodes=nodes, roots=graph["roots"])
    return reduced




def exchangeable(graphs, group):
    """Permit sorting visit counts only after proving permutation symmetry.

    Every internal sum must include every member with the same multiplicity.
    All node operations, reference indices, outside targets and root indices
    must be identical. Branch names do not change cardinality.
    """
    members = set(group)
    shape = None
    for key in group:
        g = graphs[key]
        nodes = []
        for node in g["nodes"]:
            if node[0] == "call":
                multiplicity = Counter(node[2:])
                if len({multiplicity[item] for item in members}) != 1:
                    return False
                nodes.append(("call", *sorted(node[2:])))
            elif node[0] == "edge":
                nodes.append(("edge",))
            else:
                nodes.append(tuple(node))
        current = (nodes, [i for _, _, i in g["roots"]])
        if shape is not None and current != shape:
            return False
        shape = current
    return True


def tighten(graphs, recursion, lo, hi, budget=120000):
    """Count only contexts that can contribute. Reuse no mutable scheduler state.

    A context beyond budget retains a safe interval. All stored numbers are
    capped. A saturated lower bound must still be reported as a lower bound.
    """
    edges = {k: {v for node in g["nodes"] if node[0] == "call" for v in node[2:]}
             for k, g in graphs.items()}
    label, parts = components(edges)
    deps = {k: {label[v] for u in group for v in edges[u] if label[v] != k}
            for k, group in parts.items()}
    for k in TopologicalSorter(deps).static_order():
        group = sorted(parts[k])
        if all(lo[v] == hi[v] for v in group) or len(group) * (recursion + 1) > 190:
            continue
        positions = {v: i for i, v in enumerate(group)}
        targets = {v: sorted(edges[v] & parts[k]) for v in group}
        interchangeable = exchangeable(graphs, group)
        cache = {}

        def expand(v, used):
            if used[positions[v]] > recursion:
                return 0, 0
            token = (used[positions[v]], tuple(sorted(used))) if interchangeable else (v, used)
            if token in cache:
                return cache[token]
            if len(cache) >= budget:
                return 0, hi[v]
            later = list(used)
            later[positions[v]] += 1
            later = tuple(later)
            children = {w: expand(w, later) for w in targets[v]}
            low = evaluate(graphs[v], {w: a for w, (a, _) in children.items()}, lo)
            high = evaluate(graphs[v], {w: b for w, (_, b) in children.items()}, hi)
            result = low, min(high, hi[v])
            cache[token] = result
            return result

        for v in group:
            if lo[v] < hi[v]:
                low, high = expand(v, (0,) * len(group))
                lo[v], hi[v] = max(low, lo[v]), min(high, hi[v])


def refine(graphs, recursion):
    lo, hi, sizes = bounds(graphs, recursion)
    smaller = productive(graphs, hi)
    lower, upper, new_sizes = bounds(smaller, recursion)
    for key in graphs:
        lo[key] = max(lo[key], lower[key])
        hi[key] = min(hi[key], upper[key])
    tighten(smaller, recursion, lo, hi)
    return lo, hi, sizes, new_sizes


def check(report, out):
    coverage = json.loads((report / "coverage.json").read_bytes())
    db = sqlite3.connect((report / "paths.sqlite3").resolve().as_uri() + "?mode=ro", uri=True)
    try:
        graphs = {k: json.loads(g) for k, g in db.execute("SELECT fn, graph FROM language")}
        run = json.loads(db.execute("SELECT doc FROM meta WHERE key='identity'").fetchone()[0])["id"]
    finally:
        db.close()
    if run != coverage["run"] or not coverage["complete"]:
        raise ValueError("unpublished or inconsistent graph")
    rows = coverage["functions"]
    if len(rows) != len(graphs) or {r["id"] for r in rows} != set(graphs):
        raise ValueError("target drift")
    lo, hi, sizes, active_sizes = refine(graphs, coverage["options"]["recursion_bound"])
    counts = Counter()
    output = []
    for row in rows:
        k = row["id"]
        if not 0 <= lo[k] <= hi[k] <= CAP:
            raise ValueError("invalid bounds " + k)
        if "flow" not in row["candidates"]:
            continue
        n = row["candidates"]["flow"]
        if n is not None:
            if not lo[k] <= n <= hi[k]:
                raise ValueError("known count contradicts bounds " + k)
            counts["known_crosschecked"] += 1
            continue
        if not any("flow-state-limit" in gap for gap in row["gaps"]):
            if hi[k] != CAP:
                raise ValueError("unexpected non-budget null " + k)
            counts["prior_saturation"] += 1
            continue
        status = "AT_LEAST_CAP" if lo[k] == CAP else "EXACT" if lo[k] == hi[k] else "INTERVAL"
        counts[status] += 1
        output.append((k, sizes[k], active_sizes[k], status, str(lo[k]), str(hi[k]) if hi[k] < CAP else "unknown"))
    out.mkdir(exist_ok=True, parents=True)
    with (out/"flow-bounds.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["id", "component_size", "productive_component_size", "status", "lower", "upper"])
        writer.writerows(sorted(output))
    result = dict(run=run, cap="10^600", **counts)
    (out/"flow-bounds.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8", newline="\n")
    print(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    check(args.report, args.out)
