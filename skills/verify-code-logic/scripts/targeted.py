"""Run approved counterexamples and unchanged controls independently of path sampling."""

from collections import defaultdict
from datetime import datetime, timezone

from catalog import inspect_tree, local, read, require, save, signature
from changes import identify
from contracts import discover
from environment import plan, runtime
from executor import ENVIRONMENT, RUNTIME, run_cases
from flow import parse_files
from ledger import reconcile, same
from measure import compare, outcome
from product import ISOLATION, observe, ERRORS
from supplements import folder_for, unique


def retain(folder, funcs, groups):
    """Pin the check IDs, concrete rules and one passing control per entry."""
    links = {x["key"]: x for x in read(folder / "supplements.json").get("links", [])}
    rows = read(folder / "results.json")
    for g in groups:
        controls = {}
        for w in g["witnesses"]:
            if w["linked"]:
                link = links[w.pop("origin")]
                w["adapter"] = [link["suite"], link["check"]["id"]]
                key = tuple(w["adapter"])
                for s in link["samples"]:
                    if "actual" in s and same(s["actual"], s["expected"]):
                        controls[key] = dict(
                            target=w["target"],
                            linked=True,
                            adapter=w["adapter"],
                            args=s["args"],
                            expected=s["expected"],
                            actual=s["actual"],
                        )
                        break
            else:
                fid = w.pop("fid")
                w["rules"] = funcs[fid]["rules"]
                for s in rows[fid]["samples"]:
                    if (
                        not s.get("unverified")
                        and not s.get("conflict")
                        and s.get("checks")
                        and all(t["match"] for t in s["checks"])
                        and "source" not in s
                    ):
                        controls[fid] = dict(
                            target=w["target"],
                            linked=False,
                            args=s["args"],
                            variant=s.get("variant"),
                            rules=w["rules"],
                            actual=s.get("actual", s.get("error")),
                        )
                        break
        g["controls"] = list(controls.values())
        g["id"] = "FIX-" + signature([g["cause"], g["files"], g["witnesses"]])[:18]
    return groups


def direct(root, index, funcs, lang, options, group):
    batch = {}
    for i, w in group.items():
        k = unique(funcs, w["target"])
        f = funcs[k]
        variant = w.get("variant")
        if variant:
            require(
                any(signature(v)[:20] == variant for v in f.get("fixture", {}).get("inputs", [])),
                "原替身已改變",
            )
        key = k + "/" + str(i) + ("~" + variant if variant else "")
        batch[key] = w["args"]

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
    for (i, w), key in zip(group.items(), batch):
        a, b = first[key], second[key]
        f = funcs[key.split("/")[0]]
        checks = compare(dict(f, rules=w["rules"]), a)
        stable = same(outcome(a), outcome(b))
        valid = stable and not any(a.get(k) for k in ("unverified", "conflict", "observation_error"))
        valid = valid and a.get("stage") in (None, "call") and ("actual" in a or "error" in a)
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


def adapter(root, index, manifest, spec, key, group, options):
    suite, name = key
    [cfg] = [x for x in spec.get("suites", []) if x["name"] == suite]
    folder = folder_for(root, manifest.parent, cfg["checks"])
    _, checks, adapters = reconcile(root, index, folder)
    check = checks[name]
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
            dict(args=w["args"], target=w["target"], control=i >= len(witnesses))
            for i, w in enumerate(samples)
        ]
        for i, w in enumerate(samples):
            try:
                k = unique(funcs, w["target"])
                key = tuple(w["adapter"]) if w["linked"] else funcs[k]["lang"]
                jobs[key][i] = w
            except ERRORS as err:
                results[i].update(state="UNVERIFIED", reason=str(err))
        for key, chunk in jobs.items():
            try:
                pairs = (
                    adapter(root, index, opts.evidence, spec, key, chunk, opts)
                    if isinstance(key, tuple)
                    else direct(root, index, funcs, key, opts, chunk)
                )
                for i, r in pairs:
                    results[i].update(r)
            except ERRORS as err:
                for i in chunk:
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
