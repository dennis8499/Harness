"""Persistent path frontier. Keys include the complete ordered trace, not just edge sets."""

from __future__ import annotations

import json
from collections import defaultdict
from itertools import islice
import time

from catalog import require, signature, strict
from flow import LOOPS, local_trace
from languages import CountDeferred, Languages, SAT, YieldCounts
from invariants import probe_cases
from symbolic import Solver, synthesize

SCHEMA = """
CREATE TABLE IF NOT EXISTS task(id TEXT PRIMARY KEY, fingerprint TEXT, doc TEXT, done INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS path(fn TEXT,grouping TEXT,trace TEXT,state TEXT,detail TEXT,PRIMARY KEY(fn,grouping,trace));
CREATE TABLE IF NOT EXISTS sample(key TEXT PRIMARY KEY,fn TEXT,args TEXT,record TEXT,lang TEXT);
CREATE INDEX IF NOT EXISTS pending ON sample(fn,record IS NULL);
CREATE TABLE IF NOT EXISTS checkpoint(fn TEXT, visits TEXT, sizes TEXT, limited INTEGER, PRIMARY KEY(fn,visits));
CREATE TABLE IF NOT EXISTS language(fn TEXT PRIMARY KEY, graph TEXT);
CREATE INDEX IF NOT EXISTS ready ON sample(lang,fn) WHERE record IS NULL;
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,doc TEXT);
"""


def pack(x):
    return json.dumps(x, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))


def seed(db, fn, args, variant=None):
    key = fn["id"] + "/" + signature(args)[:20]
    if variant is not None:
        key += "~" + signature(variant)[:20]
    configured = (
        variant is not None and (variant.get("constructor_kwargs") or "constructor" in variant)
        and any(g.startswith("建構子需參數") for g in fn["gaps"])
    )
    record = None if fn["direct"] or configured else pack(dict(indirect=True, args=args))
    db.execute(
        "insert or ignore into sample values(?,?,?,?,?)", (key, fn["id"], pack(args), record, fn["lang"])
    )


def meta(db, k, x):
    db.execute("insert or replace into meta values (?,?)", (k, pack(x)))


def get(db, k):
    return strict(db.execute("select doc from meta where key=?", (k,)).fetchone()[0])


def save_task(db, f, done=None):
    db.execute("update task set doc=?,done=coalesce(?,done) where id=?", (pack(f), done, f["id"]))


def tasks(db):
    return {key: strict(doc) for key, doc in db.execute("select id,doc from task order by rowid")}


def traces(events, funcs):
    """Require balanced entry/exit markers with branches owned by the active frame."""
    stack = []
    hits = []
    suspended = defaultdict(list)
    for i, e in enumerate(events):
        if e.startswith("~"):
            require(stack and stack[-1][0] == e[1:], "unbalanced yield")
            suspended[e[1:]].append(stack.pop())
        elif e.startswith("^"):
            require(suspended[e[1:]], "unbalanced resume")
            stack.append(suspended[e[1:]].pop())
        elif e.startswith(">"):
            key = e[1:]
            require(key in funcs, "unknown function")
            stack.append((key, i, []))
        elif e.startswith("<"):
            require(stack and stack[-1][0] == e[1:], "unbalanced trace")
            key, start, path = stack.pop()
            hits.append((key, path, events[start : i + 1]))
        else:
            require(stack, "branch without frame")
            key = stack[-1][0]
            require(e in funcs[key]["edges"], "unknown edge")
            stack[-1][-1].append(e)
    require(not stack and not any(suspended.values()), "unterminated trace")
    return hits


def put(db, fn, group, trace, detail):
    db.execute(
        "insert or ignore into path values(?,?,?,?,?)",
        (fn["id"], group, pack(trace), detail.get("state", "OPEN"), pack(detail)),
    )


# Small sets keep their traditional SQL rows. The graph is authoritative for
# all sets, even when only proofs and observations have been materialized.
INLINE = 256


def languages(db, opts, monitor=None):
    graphs = {k: json.loads(g) for k, g in db.execute("select fn, graph from language")}
    lang = Languages(graphs, opts["recursion_bound"], monitor=monitor, state_limit=opts.get("flow_state_limit", 0))
    for k, v, counts, limited in db.execute("select * from checkpoint"):
        state = k, tuple(json.loads(v))
        lang.remember(*state, json.loads(counts))
        lang.saved.add(state)
        if limited:
            lang.limited.add(k)
    return lang


def checkpoint_counts(db, lang):
    for state in lang.cache.keys() - lang.saved:
        k, visits = state
        db.execute(
            "insert into checkpoint values(?,?,?,?)",
            (k, pack(visits), pack(lang.cache[state]), k in lang.limited),
        )
        lang.saved.add(state)


def quantum(db, fn, lang, z, opts, stopping):
    start = time.monotonic()
    key = fn["id"]
    if "frontier" not in fn:
        for n in fn["steps"]:
            if n["k"] in LOOPS and ("fixed" not in n or n["fixed"] > 256):
                message = f"L{n['line']} loop boundary {opts['loop_bound']}"
                fn.setdefault("bounds", []).append(message)
                if n.get("fixed", 0) > 256 or "fixed" not in n:
                    fn["gaps"].append(message + "，尚無完整迴圈退出證明")
        if fn.get("defaults"):
            values = {"int": 1, "str": "a", "float": 1.0, "bool": False}
            seed(db, fn, [fn["defaults"].get(n, values.get(t, {})) for n, t in fn["p"]])
        for item in fn.get("fixture", {}).get("inputs", []):
            if isinstance(item, dict):
                seed(db, fn, item["args"], item)
            else:
                seed(db, fn, item)
        for probe in probe_cases(fn):
            seed(db, fn, probe)
        for rule in fn["rules"]:
            for case in rule.get("cases", []):
                seed(db, fn, case["args"])
        for args in islice(synthesize(fn, opts["examples"]), opts["examples"]):
            seed(db, fn, args)
        fn["frontier"] = fn["flow_frontier"] = 0
    deferred = False
    try:
        totals = {"path": lang.count(key, "path")}
        if any(n.get("remote") or n.get("targets") for n in fn["steps"]):
            totals["flow"] = lang.count(key, "flow")
    except CountDeferred as e:
        # An uncounted flow never becomes zero, unreachable or a proof.
        deferred = True
        if len(lang.saved) < len(lang.cache):
            checkpoint_counts(db, lang)
        fn["gaps"].append(str(e))
    except YieldCounts:
        checkpoint_counts(db, lang)
        return False
    if "candidates" not in fn:
        fn["candidates"] = {g: v if v < SAT else None for g, v in totals.items()}
        fn["compressed"] = [g for g, v in totals.items() if v > INLINE]
        if deferred:
            fn["candidates"]["flow"] = None
            fn["compressed"].append("flow")
        if key in lang.limited:
            fn.setdefault("bounds", []).append("recursion boundary " + str(opts["recursion_bound"]))
        if SAT in totals.values():
            fn.setdefault("bounds", []).append("路徑計數超過精確顯示上限，保留完整圖")
    local = totals["path"]
    # Structural coverage always uses the entire graph. On large local sets
    # choose deterministic solver probes across the ranks, leaving others OPEN.
    probes = local if local <= INLINE else min(opts["examples"], local)
    flows = fn["candidates"].get("flow") or 0
    inline = flows if flows <= INLINE else 0
    model = None
    for i in range(opts["batch_size"]):
        if i and (time.monotonic() - start >= opts["slice_seconds"] or stopping()):
            break
        j = fn["frontier"]
        if j < probes:
            if model is None:
                model = Solver(z, fn)
            rank = j if local <= INLINE or local == SAT else j * (local - 1) // max(1, probes - 1)
            path, stop, value = lang.get(key, "path", rank)
            detail = model.check(path, stop, value)
            for args in detail.pop("seeds"):
                seed(db, fn, args)
            if "unknown" in detail:
                fn["gaps"].append("求解器未能判定部分路徑")
            put(db, fn, "path", detail.pop("trace"), detail)
            fn["frontier"] += 1
        elif fn["flow_frontier"] < inline:
            trace, _, _ = lang.get(key, "flow", fn["flow_frontier"])
            put(db, fn, "flow", trace, {})
            fn["flow_frontier"] += 1
        else:
            break
    fn["solver_probes"] = probes
    return fn["frontier"] == probes and fn["flow_frontier"] == inline


def pass_seeds(db, funcs, opts):
    for k, f in funcs.items():
        for n in f["steps"]:
            for target in n.get("targets", []):
                if funcs[target]["inputs"] == f["inputs"]:
                    for (args,) in db.execute(
                        "select args from sample where fn=? order by rowid limit ?",
                        (target, opts["examples"]),
                    ).fetchall():
                        seed(db, f, strict(args))


def child_proof(db, funcs, trace):
    for child, steps, _ in traces(trace, funcs):
        proof = db.execute(
            "select detail from path where fn=? and grouping='path' and trace=? and state='UNREACHABLE'",
            (child, pack(steps)),
        ).fetchone()
        if proof:
            return dict(child=child, proof=strict(proof[0]))


def hits(db, funcs, lang):
    """Reconcile measured frames, without changing enumeration or mutation cursors."""
    db.execute("update path set state='OPEN' where state='HIT'")
    seen = defaultdict(set)
    checked = set()
    for (doc,) in db.execute("select record from sample where record is not null"):
        row = json.loads(doc)
        if "unverified" in row or not row.get("trace"):
            continue
        try:
            observed = traces(row["trace"], funcs)
        except ValueError:
            continue
        for key, path, frame in observed:
            fn = funcs[key]
            seen[key].update(["entry", *path])
            if fn.get("partial_trace"):
                continue
            for group, trace in (("path", path), ("flow", frame)):
                if group not in fn.get("candidates", {}):
                    continue
                if group == "flow" and any(e.startswith(">") and funcs[e[1:]].get("partial_trace") for e in frame):
                    continue
                params = key, group, pack(trace)
                if params in checked:
                    continue
                checked.add(params)
                prior = db.execute(
                    "select state from path where fn=? and grouping=? and trace=?", params
                ).fetchone()
                if prior and prior[0] == "UNREACHABLE":
                    fn["gaps"].append("實測推翻不可達判定")
                if not prior:
                    try:
                        valid = lang.accepts(key, group, trace)
                    except RecursionError:
                        valid = False
                    if not valid:
                        fn["gaps"].append(f"實測 {group} 超出已列舉範圍，保留原始觀測")
                        continue
                    if group not in fn["compressed"]:
                        # Later quanta will materialize the row, including any solver proof.
                        continue
                    put(db, fn, group, trace, {})
                db.execute("update path set state='HIT' where fn=? and grouping=? and trace=?", params)
    excluded = dict(
        db.execute(
            "select fn,count(*) from path where grouping='path' and state='UNREACHABLE' group by fn"
        )
    )
    feasible = Languages(lang.graphs, lang.depth, excluded) if excluded else lang
    if excluded:
        for key, trace in db.execute("select fn,trace from path where grouping='flow' and state='OPEN'"):
            proof = child_proof(db, funcs, strict(trace))
            if proof:
                db.execute(
                    "update path set state='UNREACHABLE',detail=? where fn=? and grouping='flow' and trace=?",
                    (pack(proof), key, trace),
                )
    for k, f in funcs.items():
        f["observed"] = sorted(seen[k])
        f["gaps"] = sorted(set(f["gaps"]))
        if "flow" in f.get("compressed", []) and f["candidates"]["flow"] is not None:
            f["excluded_flows"] = f["candidates"]["flow"] - feasible.count(k, "flow") if excluded else 0
        save_task(db, f)
    db.commit()


def page(db, args, token):
    funcs = tasks(db)
    matches = [k for k, f in funcs.items() if args.check in (k, f["name"])]
    require(len(matches) == 1, "請指定唯一函式或識別碼")
    key = matches[0]
    f = funcs[key]
    group = args.group
    require(1 <= args.limit <= 1000, "limit 必須介於 1 至 1000")
    require(group in f.get("candidates", {}), "尚未建立此路徑組或此函式沒有跨函式流程")
    lang = languages(db, get(db, "options"))
    prefix = signature([token, key, group])[:16] + "."
    start = 0
    if args.cursor:
        require(args.cursor.startswith(prefix), "游標不屬於本次驗證與函式")
        start = int(args.cursor[len(prefix) :])
    total = lang.count(key, group)
    if total == SAT and start + args.limit >= SAT:
        lang.ceiling = start + args.limit + 1
        lang.cache.clear()
        lang.states.clear()
        lang.deferred.clear()
        total = lang.count(key, group)
    require(0 <= start <= total, "游標超出範圍")
    end = min(total, start + args.limit)
    rows = []
    for rank in range(start, end):
        trace = lang.get(key, group, rank)[0]
        if group == "path":
            trace = local_trace(trace)
        row = db.execute(
            "select state,detail from path where fn=? and grouping=? and trace=?",
            (key, group, pack(trace)),
        ).fetchone()
        state, detail = (row[0], strict(row[1])) if row else ("OPEN", {})
        if state == "OPEN" and group == "flow":
            proof = child_proof(db, funcs, trace)
            if proof:
                state, detail = "UNREACHABLE", proof
        if state == "OPEN" and f.get("certificate"):
            state, detail = "PROVEN", dict(certificate=f["certificate"]["id"])
        rows.append(dict(rank=rank, state=state, trace=trace, detail=detail))
    return dict(
        run=token,
        check=key,
        group=group,
        total=f["candidates"][group],
        rows=rows,
        next_cursor=prefix + str(end) if end < total else None,
    ), 0
