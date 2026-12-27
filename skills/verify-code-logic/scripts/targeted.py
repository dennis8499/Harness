"""Run approved counterexamples and unchanged controls independently of path sampling."""

from collections import defaultdict
from datetime import datetime, timezone

from catalog import inspect_tree, local, read, require, save, signature
from changes import identify
from contracts import discover
from environment import plan, runtime
from executor import ENVIRONMENT, RUNTIME, python_config, run_cases
from flow import parse_files
from ledger import reconcile, same
from measure import compare, outcome, product_outcome
from product import ISOLATION, observe, ERRORS
from supplements import folder_for, unique


def expectations(checks):
    return [{k: c[k] for k in ("expected", "observe") if k in c} for c in checks]


def effective_binding(saved):
    """An omitted optional argument collection is equivalent to an empty one."""
    if not saved:
        return saved
    config = saved["config"].copy()
    for key, empty in (("kwargs", {}), ("constructor_kwargs", {}), ("constructor", [])):
        if config.get(key) == empty:
            del config[key]
    return dict(saved, config=config)


def binding(f, variant):
    config = python_config(f, variant) if f["lang"] == "py" else {}
    return effective_binding(dict(inputs=f["inputs"], config=config))


def replay_variant(f, witness):
    """Resolve the current dispatch key without relaxing the approved invocation."""
    variant = witness.get("variant")
    approved = effective_binding(witness.get("binding"))
    if variant and f["lang"] == "py":
        # The raw row hash changes even for an omitted empty override. Resolve
        # defaults before comparing, and never substitute a different input.
        for row in f.get("fixture", {}).get("inputs", []):
            if isinstance(row, dict) and same(row["args"], witness["args"]):
                current = signature(row)[:20]
                if same(approved, binding(f, current)):
                    return current
        raise ValueError("原替身已改變")
    require(same(approved, binding(f, variant)), "缺少原始參數對應或替身已改變")
    return variant


def restore_sample(funcs, rows, w, control):
    key = unique(funcs, w["target"])
    f = funcs[key]
    require(same(f["rules"], w["rules"]), "原核准規則不符")
    samples = [
        s for s in rows[key]["samples"]
        if "source" not in s and product_outcome(s) and s.get("checks")
        and same(s["args"], w["args"]) and s.get("variant") == w.get("variant")
        and same(s.get("actual", s.get("error")), w["actual"])
        and (all(c["match"] for c in s["checks"]) if control else s.get("confirmed"))
    ]
    require(len(samples) == 1, "原核准樣本缺失或不唯一")
    checks = expectations(c for c in samples[0]["checks"] if control or not c["match"])
    require(checks and same(w.get("checks", checks), checks), "原核准預期不符")
    w.update(target_key=f["target_key"], binding=binding(f, w.get("variant")), checks=checks)


def restore_bindings(folder, group):
    """Reconstruct 2.3.0 direct calls from the approved run, never the current project."""
    funcs = read(folder / "functions.json")
    rows = read(folder / "results.json")
    identify(funcs)
    complete = True
    for control, items in ((False, group["witnesses"]), (True, group.get("controls", []))):
        for w in items:
            if w["linked"]:
                continue
            try:
                restore_sample(funcs, rows, w, control)
            except ERRORS:
                # An unbound sample remains UNVERIFIED and can be recovered on a later run.
                complete = False
    return complete


def group_id(group):
    return "FIX-" + signature([group["cause"], group["files"], group["witnesses"]])[:18]


def retain(folder, funcs, groups):
    """Pin the check IDs, concrete rules and one passing control per entry."""
    links = {x["key"]: x for x in read(folder / "supplements.json").get("links", [])}
    rows = read(folder / "results.json")
    for g in groups:
        controls = {}
        for w in g["witnesses"]:
            if w["linked"]:
                link = links[w.pop("origin")]
                w["target_key"] = funcs[link["target"]]["target_key"]
                w["adapter"] = [link["suite"], link["check"]["id"]]
                key = tuple(w["adapter"])
                for s in link["samples"]:
                    if "actual" in s and same(s["actual"], s["expected"]):
                        controls[key] = dict(
                            target=w["target"],
                            target_key=w["target_key"],
                            linked=True,
                            adapter=w["adapter"],
                            args=s["args"],
                            expected=s["expected"],
                            actual=s["actual"],
                        )
                        break
            else:
                fid = w.pop("fid")
                f = funcs[fid]
                w.update(rules=f["rules"], target_key=f["target_key"], binding=binding(f, w.get("variant")))
                for s in rows[fid]["samples"]:
                    if (
                        product_outcome(s)
                        and s.get("checks")
                        and all(t["match"] for t in s["checks"])
                        and "source" not in s
                    ):
                        controls[fid] = dict(
                            target=w["target"],
                            target_key=f["target_key"],
                            linked=False,
                            args=s["args"],
                            variant=s.get("variant"),
                            binding=binding(f, s.get("variant")),
                            checks=expectations(s["checks"]),
                            rules=w["rules"],
                            actual=s.get("actual", s.get("error")),
                        )
                        break
        g["controls"] = list(controls.values())
        g["id"] = group_id(g)
    return groups


def direct(root, index, funcs, lang, options, group):
    batch = {}
    funcs = funcs.copy()
    ready = {}
    for i, w in group.items():
        try:
            k = unique(funcs, w.get("target_key", w["target"]))
            f = funcs[k]
            variant = replay_variant(f, w)
        except ERRORS as err:
            yield i, dict(state="UNVERIFIED", reason=str(err))
            continue
        # The driver must enable observations selected by the approved rules.
        funcs[k] = dict(f, rules=w["rules"])
        key = k + "/" + str(i) + ("~" + variant if variant else "")
        batch[key] = w["args"]
        ready[key] = (i, w)

    if not batch:
        return

    def run():
        return run_cases(
            root,
            index,
            funcs,
            batch,
            lang,
            options.executor,
            options.timeout,
            False,
            case_timeout=options.case_timeout,
        )

    first, second = run(), run()
    for key, (i, w) in ready.items():
        a, b = first[key], second[key]
        f = funcs[key.split("/")[0]]
        checks = compare(f, a)
        valid = product_outcome(a) and product_outcome(b) and same(outcome(a), outcome(b))
        current = expectations(checks)
        valid = valid and bool(w.get("checks")) and all(
            any(same(original, item) for item in current) for original in w["checks"]
        )
        yield (
            i,
            dict(
                before=w["actual"],
                after=outcome(a),
                repeat=outcome(b),
                expected=checks,
                state="UNVERIFIED"
                if not valid or not checks
                else "MATCH"
                if all(c["match"] for c in checks)
                else "CONFIRMED",
            ),
        )


def adapter(root, index, manifest, spec, key, group, options, funcs):
    suite, name = key
    [cfg] = [x for x in spec.get("suites", []) if x["name"] == suite]
    folder = folder_for(root, manifest.parent, cfg["checks"])
    _, checks, adapters = reconcile(root, index, folder)
    check = checks[name]
    mapped = unique(funcs, cfg["targets"][name]["target"])
    for witness in group.values():
        k = unique(funcs, witness.get("target_key", witness["target"]))
        require(mapped == k, "檢查已重新對應，無法重驗原目標")
    f = funcs[mapped]
    require(any(loc["path"] == f["path"] and f["line"] <= loc["line"] <= f["last_line"]
                for loc in check["sources"]), "原目標不在檢查來源內")
    bridge = adapters[check["adapter"]]

    def run():
        return observe(root, index, folder, bridge, check, list(group.values()), options.timeout)

    first, second = run(), run()
    for (i, w), a, b in zip(group.items(), first, second, strict=True):
        yield (
            i,
            dict(
                before=w["actual"],
                after=a,
                repeat=b,
                expected=w["expected"],
                state="UNVERIFIED" if not same(a, b) else "MATCH" if same(a, w["expected"]) else "CONFIRMED",
            ),
        )


def verify(root, index, work, spec, opts, group, version):
    funcs, _ = parse_files(index, root, include_modules=True)
    identify(funcs)
    discover(root, index, funcs, {})
    env = plan(root, index, dotnet_bundle=opts.dotnet_bundle)
    t = ENVIRONMENT.set(env)
    u = RUNTIME.set(runtime(env, opts.executor))
    v = ISOLATION.set(opts.executor)
    try:
        jobs = defaultdict(dict)
        witnesses = group["witnesses"]
        samples = witnesses + group.get("controls", [])
        results = [
            dict(args=w["args"], target=w["target"], target_key=w.get("target_key"), control=i >= len(witnesses))
            for i, w in enumerate(samples)
        ]
        for i, w in enumerate(samples):
            try:
                k = unique(funcs, w.get("target_key", w["target"]))
                key = tuple(w["adapter"]) if w["linked"] else funcs[k]["lang"]
                jobs[key][i] = w
            except ERRORS as err:
                results[i].update(state="UNVERIFIED", reason=str(err))
        for key, chunk in jobs.items():
            try:
                pairs = (
                    adapter(root, index, opts.evidence, spec, key, chunk, opts, funcs)
                    if isinstance(key, tuple)
                    else direct(root, index, funcs, key, opts, chunk)
                )
                for i, r in pairs:
                    results[i].update(r)
            except ERRORS as err:
                for i in chunk:
                    if "state" not in results[i]:
                        results[i].update(state="UNVERIFIED", reason=str(err))
        require(index == inspect_tree(root), "定向重驗期間原始碼變更")
        state = next(s for s in ("CONFIRMED", "UNVERIFIED", "MATCH") if any(x["state"] == s for x in results))
        path = local(work, "targeted/" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + ".json")
        save(
            path,
            dict(
                revision=version, project=index["revision"], group=group["id"], state=state, samples=results
            ),
        )
        return dict(
            revision=version,
            state=state,
            witnesses=len(witnesses),
            controls=len(samples) - len(witnesses),
            matched=sum(r["state"] == "MATCH" for r in results),
            report=str(path),
            digest=signature(read(path)),
        )
    finally:
        ISOLATION.reset(v)
        RUNTIME.reset(u)
        ENVIRONMENT.reset(t)
