"""Finite ordered trace languages. A rank is a seekable cursor, even across restarts.

Nodes are interned, children precede their parents. Alternatives differ by a labelled
branch or callee entry. Sequence uses mixed radix, so a product is never materialized.
Call references are parameterized by the remaining visits in the recursive component.
"""

from __future__ import annotations

from collections import defaultdict
from functools import lru_cache

from catalog import require
from flow import END, LOOPS, block

# Avoid constructing integers of unbounded size. Saturation is an unknown count,
# never a denominator. The grammar and its alternatives remain intact.
SAT = 10**600


def compile_graph(steps, bound):
    nodes = []
    interned = {}

    def intern(*node):
        if node not in interned:
            interned[node] = len(nodes)
            nodes.append(node)
        return interned[node]

    empty = intern("seq")
    normal = ("", "")

    def cat(*refs):
        refs = [i for i in refs if i != empty]
        return refs[0] if len(refs) == 1 else intern("seq", *refs)

    def merge(rows):
        grouped = defaultdict(dict)
        for exit_, ref in rows:
            grouped[exit_][ref] = None
        return {e: next(iter(g)) if len(g) == 1 else intern("alt", *g) for e, g in grouped.items()}

    def seq(code):
        result = {normal: empty}
        for n in code:
            if normal not in result:
                break
            prefix = result.pop(normal)
            result = merge([*result.items(), *((e, cat(prefix, r)) for e, r in one(n).items())])
        return result

    def one(n):
        k = n["k"]
        if k in END:
            return {(k, n.get("expr", "")): empty}
        if k == "call":
            return {normal: intern("call", n["id"], *dict.fromkeys(n.get("remote") or n["targets"]))}

        def event(i):
            return intern("edge", n["id"] + "." + str(i))

        rows = []
        if k == "try":
            final = seq(n["fin"])
            for i, arm in enumerate([n["yes"], *n["arms"]]):
                for e, p in seq(arm).items():
                    if not i and e[0] == "throw" and n["arms"]:
                        continue
                    rest = seq(n["no"]) if not i and e == normal else {e: empty}
                    for t, q in rest.items():
                        for u, z in final.items():
                            rows.append((u if u != normal else t, cat(event(i), p, q, z)))
            return merge(rows)
        pre = tuple(dict.fromkeys(seq(n["test"]).values()))
        if not pre:
            return {}
        test = pre[0] if len(pre) == 1 else intern("alt", *pre)
        if k in LOOPS:
            body, other = seq(n["yes"]), seq(n["no"])
            fixed = n.get("fixed")
            limit = bound if fixed is None else min(fixed, 256)
            tail = {}
            for count in reversed(range(limit + 1)):
                rows = []
                first = k == "do" and not count
                if not first and (fixed is None or count == fixed):
                    rows.extend((e, cat(test, event(0), r)) for e, r in other.items())
                if count < limit:
                    entry = empty if first else cat(test, event(1))
                    for e, p in body.items():
                        if e[0] in ("return", "throw", "break"):
                            rows.append((normal if e[0] == "break" else e, cat(entry, p)))
                        else:
                            rows.extend((t, cat(entry, p, q)) for t, q in tail.items())
                tail = merge(rows)
            return tail
        for i in n["choices"]:
            if k == "switch":
                arm = n["arms"][i] if i < len(n["arms"]) else []
            elif k in ("or", "coalesce"):
                arm = n["yes"] if i == 0 else []
            else:
                arm = n["yes"] if i else n["no"]
            for e, r in seq(arm).items():
                rows.append((normal if k == "switch" and e[0] == "break" else e, cat(test, event(i), r)))
        return merge(rows)

    exits = seq(block(steps))
    return dict(nodes=nodes, roots=[[stop, value, ref] for (stop, value), ref in exits.items()])


def components(graphs):
    """Iterative SCC partition. Visits outside a component never affect a return to it."""
    edges = {k: {c for n in g["nodes"] if n[0] == "call" for c in n[2:]} for k, g in graphs.items()}
    reverse = defaultdict(list)
    for k, children in edges.items():
        for c in children:
            reverse[c].append(k)
    seen, order = set(), []
    for key in edges:
        work = [(key, False)]
        while work:
            k, leaving = work.pop()
            if leaving:
                order.append(k)
            elif k not in seen:
                seen.add(k)
                work.append((k, True))
                work.extend((c, False) for c in edges[k])
    labels = {}
    for k in reversed(order):
        work = [k]
        while work:
            child = work.pop()
            if child not in labels:
                labels[child] = k
                work.extend(reverse[child])
    return labels


class YieldCounts(Exception):
    """The scheduler can checkpoint completed graph states and rotate the queue."""


class CountDeferred(ValueError):
    """The flow graph is intact but its exact cardinality is still unknown."""


class Languages:
    def __init__(self, graphs, depth, excluded=None, monitor=None, state_limit=0):
        self.graphs, self.depth = graphs, depth
        self.labels = components(graphs)
        self.excluded = excluded or {}
        self.ceiling = SAT
        self.cache = {}
        self.limited = set()
        self.monitor = monitor
        self.saved = set()
        self.state_limit = state_limit
        self.states = defaultdict(int)
        self.deferred = set()

    def remember(self, key, visits, counts):
        self.cache[key, visits] = counts
        if len(visits) > 1:
            self.states[self.labels[key]] += 1

    def children(self, key, node, visits):
        for child in node[2:]:
            if self.labels[child] != self.labels[key]:
                yield child, (child,)
            elif visits.count(child) <= self.depth:
                yield child, tuple(sorted((*visits, child)))
            else:
                self.limited.add(key)

    def sizes(self, key, visits):
        """Return prefix-independent node counts and total. Empty visits means local."""
        cache_key = (key, visits)
        if cache_key in self.cache:
            return self.cache[cache_key]

        def needs(k, v):
            if v:
                for node in self.graphs[k]["nodes"]:
                    if node[0] == "call":
                        yield from self.children(k, node, v)

        # Iterative postorder is also safe for long chains of nonrecursive calls.
        stack = [(key, visits, needs(key, visits))]
        while stack:
            k, v, remaining = stack[-1]
            # Count only recursive contexts. Acyclic dependencies and local
            # paths are independent of this budget, including huge products.
            if self.state_limit and v and (
                (k, v) in self.deferred
                or len(v) > 1 and self.states[self.labels[k]] >= self.state_limit
            ):
                self.deferred.update((fn, context) for fn, context, _ in stack if len(context) == 1)
                raise CountDeferred(
                    f"遞迴群組超過 {self.state_limit} 個計數狀態，跨函式總數未知，保留完整圖。"
                    "可提高 --flow-state-limit 或設為 0 另跑"
                )
            child = next((c for c in remaining if c not in self.cache), None)
            if child is not None:
                stack.append((*child, needs(*child)))
                continue
            self.remember(k, v, self.node_counts(k, v))
            if self.monitor:
                self.monitor(k, stack)
            stack.pop()
        return self.cache[cache_key]

    def node_counts(self, key, visits):
        sizes = []
        g = self.graphs[key]
        for node in g["nodes"]:
            size = 1
            if node[0] == "seq":
                for i in node[1:]:
                    size = min(self.ceiling, size * sizes[i])
            elif node[0] == "alt":
                size = sum(sizes[i] for i in node[1:])
            elif node[0] == "call" and visits and len(node) > 2:
                size = sum(self.cache[child][1] for child in self.children(key, node, visits))
            sizes.append(min(size, self.ceiling))
        total = sum(sizes[i] for _, _, i in g["roots"])
        # Exact solver exclusions are local to pure, call-free functions.
        if total < self.ceiling:
            total -= self.excluded.get(key, 0)
        return sizes, min(total, self.ceiling)

    def count(self, key, group):
        return self.sizes(key, () if group == "path" else (key,))[1]

    def get(self, key, group, rank):
        """Unrank a single trace without generating or discarding its predecessors."""
        require(0 <= rank < self.count(key, group), "路徑序號超出可查範圍")
        out = []
        stack = [(key, () if group == "path" else (key,), None, rank)]
        while stack:
            k, visits, idx, offset = stack.pop()
            if idx == -1:
                out.append("<" + k)
                continue
            sizes, _ = self.sizes(k, visits)
            graph = self.graphs[k]
            if idx is None:
                if visits:
                    out.append(">" + k)
                    stack.append((k, visits, -1, 0))
                for stop, value, i in graph["roots"]:
                    if offset < sizes[i]:
                        stack.append((k, visits, i, offset))
                        break
                    offset -= sizes[i]
                continue
            n = graph["nodes"][idx]
            if n[0] == "edge":
                out.append(n[1])
            elif n[0] == "call":
                if not visits:
                    out.append("@" + n[1])
                else:
                    for c, v in self.children(k, n, visits):
                        size = self.sizes(c, v)[1]
                        if offset < size:
                            stack.append((c, v, None, offset))
                            break
                        offset -= size
            elif n[0] == "seq":
                for i in reversed(n[1:]):
                    offset, subrank = divmod(offset, sizes[i])
                    stack.append((k, visits, i, subrank))
            else:
                for i in n[1:]:
                    if offset < sizes[i]:
                        stack.append((k, visits, i, offset))
                        break
                    offset -= sizes[i]
            require(len(out) <= 100000, "單筆路徑過長，請查詢子函式")
        return out, stop, value

    def accepts(self, key, group, events):
        """Match one measured trace directly, with balanced ordered calls at their sites."""
        flow = group == "flow"

        @lru_cache(None)
        def match(k, idx, pos, visits):
            n = self.graphs[k]["nodes"][idx]
            if n[0] == "edge":
                return {pos + 1} if pos < len(events) and events[pos] == n[1] else set()
            if n[0] == "call":
                if not flow or len(n) == 2:
                    return {pos}
                return {end for c, v in self.children(k, n, visits) for end in frame(c, pos, v)}
            if n[0] == "alt":
                return {end for i in n[1:] for end in match(k, i, pos, visits)}
            positions = {pos}
            for i in n[1:]:
                positions = {end for p in positions for end in match(k, i, p, visits)}
                if not positions:
                    break
            return positions

        def frame(k, pos, visits):
            if flow:
                if pos >= len(events) or events[pos] != ">" + k:
                    return set()
                pos += 1
            ends = {e for _, _, i in self.graphs[k]["roots"] for e in match(k, i, pos, visits)}
            if flow:
                return {e + 1 for e in ends if e < len(events) and events[e] == "<" + k}
            return ends

        try:
            return len(events) in frame(key, 0, (key,))
        finally:
            match.cache_clear()
