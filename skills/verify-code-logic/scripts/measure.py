"""Drive the actual application and compare with independently sourced expectations."""

from __future__ import annotations

from collections import defaultdict
import subprocess

from assessments import decide
from catalog import strict
from contracts import MATH_ERRORS, assess, evaluate
from executor import ENVIRONMENT, run_cases
from flow import FAILURES
from invariants import oracle
from ledger import same
from paths import pack, save_task, seed, traces


def outcome(row):
    return {
        k: row[k] for k in ("error", "code", "stage", "effects", "actual", "observation_error") if k in row
    }


def product_outcome(row):
    """Only product returns and exceptions from the call can satisfy a rule."""
    return (
        ("actual" in row or "error" in row)
        and row.get("stage") in (None, "call")
        and row.get("error") not in ("VLC_CASE_TIMEOUT", "WindowsDesktopRequired")
        and not any(row.get(k) for k in ("unverified", "conflict", "observation_error"))
    )


def compare(f, row, *, nested=False):
    results = []
    expected_effects = {}
    if row.get("observation_error"):
        row["unverified"] = "無法編碼副作用前後值"
        return []
    for i, rule in enumerate(f["rules"]):
        try:
            if rule.get("when") and not evaluate(rule["when"], dict(zip(f["inputs"], row["args"]))):
                continue
            if "raises" in rule:
                expected = {k: rule[k] for k in ("raises", "code") if k in rule}
                compared = dict(
                    expected=expected,
                    match=row.get("error") == expected["raises"]
                    and ("code" not in expected or same(expected["code"], row.get("code"))),
                )
            else:
                compared = assess(rule, f, row["args"], row.get("actual"))
                if compared and "error" in row:
                    compared["match"] = False
            if not compared:
                continue
            if nested and ("observe" in rule or "code" in rule):
                # Nested frames only capture the return value or exception
                # type. Do not invent effects or give partial rules credit.
                if compared["match"] or ("code" in rule and rule.get("raises") == row.get("error")):
                    row["partial_observation"] = True
                    continue
            if "observe" in rule:
                compared["observe"] = rule["observe"]
                for k, raw in rule["observe"].items():
                    v = {name: count for name, count in raw.items() if count} if k == "calls" else raw
                    if k in expected_effects and not same(expected_effects[k], v):
                        row["conflict"] = True
                    expected_effects[k] = v
                    actual = row.get("effects", {}).get(k)
                    if k == "calls" and actual is not None:
                        actual = {name: count for name, count in (actual or {}).items() if count}
                    if not same(actual, v):
                        compared["match"] = False
            results.append(dict(rule=i, **compared))
        except MATH_ERRORS as err:
            row["unverified"] = "expected: " + str(err)[:140]
    expected = {
        pack(["raises" in f["rules"][o["rule"]], o["expected"]])
        for o in results
        if "assert" not in f["rules"][o["rule"]]
    }
    if len(expected) > 1:
        row["conflict"] = True
    return results


def child_observations(funcs, rows):
    """Only compare nested calls if concrete arguments, outcome and balanced frame agree."""
    children = defaultdict(list)
    for source, doc in rows:
        r = strict(doc)
        if r.get("unverified"):
            continue
        for call in r.get("calls", []):
            key = call["id"]
            if key not in funcs:
                continue
            args = call.get("inputs", {}).get("value")
            if (
                not isinstance(args, list)
                or len(args) != len(funcs[key]["p"])
                or ("value" not in call.get("output", {}) and "exception" not in call)
            ):
                continue
            sub = r["trace"][call["start"] : call["end"]]
            try:
                frames = traces(sub, funcs)
            except ValueError:
                continue
            if not frames or frames[-1][0] != key:
                continue
            nested = dict(args=args, path=frames[-1][1], trace=sub, source=source)
            if "exception" in call:
                nested.update(exception=call["exception"], error=call["exception"])
            else:
                nested["actual"] = call["output"]["value"]
            nested["checks"] = compare(funcs[key], nested, nested=True)
            if any(not c["match"] for c in nested["checks"]):
                nested["unverified"] = "間接差異需用獨立入口重現"
            children[key].append(nested)
    return children


def run_batch(ctx, cases, lang, depth=0):
    root, index, funcs, opts = ctx
    bundle = ENVIRONMENT.get().get("dotnet_bundle") if lang == "cs" else None
    instrumented = bundle["trace"]["functions"] if bundle and "trace" in bundle else None

    def run(candidates, trace):
        return run_cases(
            root,
            index,
            funcs,
            candidates,
            lang,
            opts["executor"],
            opts["timeout"],
            trace,
            case_timeout=opts.get("case_timeout", 0),
        )

    try:
        rows = run(cases, True)
    except subprocess.TimeoutExpired:
        if len(cases) > 1 and depth < 3:
            split = len(cases) // 2
            parts = list(cases.items())
            rows = {}
            for group in (parts[:split], parts[split:]):
                rows.update(run_batch(ctx, dict(group), lang, depth + 1))
            return rows
        return {
            k: dict(args=v, unverified=f"執行逾時，批次 {len(cases)} 筆，已拆分 {depth} 次")
            for k, v in cases.items()
        }
    except FAILURES as e:
        return {k: dict(args=v, unverified=str(e)[:350]) for k, v in cases.items()}
    repeat = {}
    for key, row in rows.items():
        row["sample_key"] = key
        if "~" in key:
            row["variant"] = key.rsplit("~", 1)[1]
        fid = key.split("/")[0]
        try:
            if row.get("unverified"):
                continue
            if row.get("error") == "VLC_CASE_TIMEOUT":
                row["unverified"] = "單筆 Python 案例逾時"
                continue
            if row.get("error") == "WindowsDesktopRequired":
                row["unverified"] = "此 C# 專案需要 Windows Desktop 執行環境"
                continue
            if row.get("stage") in (
                "import",
                "binding",
                "constructor",
                "encode",
                "environment",
                "platform",
                "dispatch",
                "resolve",
                "return_encode",
            ):
                row["unverified"] = row["stage"] + " " + row["error"]
                continue
            frames = traces(row["trace"], funcs)
            if instrumented is not None and any(
                frame not in instrumented or not set(edges) <= set(instrumented[frame])
                for frame, edges, _ in frames
            ):
                row["unverified"] = "C# 追蹤與插樁清單不符"
                continue
            if not frames or frames[-1][0] != fid:
                if bundle and "actual" in row:
                    row["observation"] = "dotnet-bundle"
                    row["unverified"] = "已取得原生 .NET 組件回傳值，缺少路徑追蹤"
                else:
                    row["unverified"] = "無入口追蹤 " + row.get("error", "missing entry trace")
                continue
            if not funcs[fid].get("partial_trace"):
                row["path"] = frames[-1][1]
            if "error" in row:
                row["exception"] = row["error"]

            row["checks"] = compare(funcs[fid], row)
            for suggestion in funcs[fid]["suggestions"] if "actual" in row else []:
                try:
                    assumption = oracle(suggestion, row["args"], row["actual"])
                    row.setdefault("hypotheses", []).append(
                        dict(reference=suggestion["reference"], **assumption)
                    )
                except MATH_ERRORS:
                    pass
            if (
                any(not v["match"] for v in row["checks"])
                and not row.get("conflict")
                and not row.get("unverified")
            ):
                repeat[key] = cases[key]
        except FAILURES as err:
            row["unverified"] = str(err)
    if repeat:
        try:
            # Two independent original (unprobed) replicas protect against probe-induced results.
            a, b = run(repeat, False), run(repeat, False)
            for key in repeat:
                r = rows[key]
                if same(outcome(r), outcome(a[key])) and same(outcome(r), outcome(b[key])):
                    r.update(
                        repeat=b[key].get("actual", outcome(b[key])),
                        replicas=[outcome(a[key]), outcome(b[key])],
                        confirmed=True,
                    )
                else:
                    r["unverified"] = "原版副本重現結果不同"
        except FAILURES as e:
            for key in repeat:
                rows[key]["unverified"] = "replay: " + str(e)[:280]
    return rows


def refine(db, funcs, opts):
    """Use actual path prefixes to target unobserved edges. Never change the path denominator."""
    changed = False
    for key, f in funcs.items():
        if not f["direct"] or f.get("partial_trace") or f.get("refined", 0) >= 3:
            continue
        missing = [
            strict(row[0])
            for row in db.execute(
                "select trace from path where fn=? and grouping='path' and state='OPEN' limit 16", (key,)
            )
        ]
        if not missing:
            continue
        samples = []
        for (record,) in db.execute(
            "select record from sample where fn=? and record is not null order by rowid limit 512", (key,)
        ):
            row = strict(record)
            if "actual" in row and not row.get("unverified"):
                samples.append(row)
        if not samples:
            continue
        round_no = f.get("refined", 0)
        f["refined"] = round_no + 1
        save_task(db, f)
        start = db.total_changes
        for target in missing:

            def common(row):
                trace = [t for t in row["trace"] if t in f["edges"]]
                return next(
                    (i for i, (a, b) in enumerate(zip(trace, target)) if a != b),
                    min(len(trace), len(target)),
                )

            closest = sorted(samples, key=common, reverse=True)[:3]
            for s in closest:
                for i, v in enumerate(s["args"]):
                    changes = []
                    if type(v) == bool:
                        changes = [not v]
                    if type(v) == int and abs(v) < 10**7:
                        step = 1 << (2 * round_no)
                        changes = [v - step, v + step, -v, v * 2]
                    if isinstance(v, str) and len(v) < 10000:
                        changes = [v.strip(), v + " ", v[: len(v) // 2], v.upper()]
                    changes.extend(t["args"][i] for t in samples[:6])
                    for replacement in changes:
                        seed(db, f, [*s["args"][:i], replacement, *s["args"][i + 1 :]])
                        if db.total_changes - start >= opts["examples"]:
                            break
                    if db.total_changes - start >= opts["examples"]:
                        break
                if db.total_changes - start >= opts["examples"]:
                    break
            if db.total_changes - start >= opts["examples"]:
                break
        changed |= db.total_changes > start
    db.commit()
    return changed


def dispatch_one(ctx, db, lang, batch):
    """Consume exactly one batch. Queue ownership stays with the scheduler."""
    _, _, funcs, _ = ctx
    rows, cases = {}, {}
    for key, args in batch:
        f = funcs[key.split("/")[0]]
        values = strict(args)
        # Only configured variants are queued by seed for an indirect entry.
        if not f["direct"] and "~" not in key:
            rows[key] = dict(args=values, indirect=True)
        elif lang == "java" and any(
            t not in ("int", "long", "String", "Integer", "boolean", "Boolean", "double", "Double", "Long")
            for _, t in f["p"]
        ):
            rows[key] = dict(args=values, unverified="Java 參數需要轉接程式")
        else:
            cases[key] = values
    if cases:
        rows.update(run_batch(ctx, cases, lang))
    db.executemany("update sample set record=? where key=?", [(pack(row), key) for key, row in rows.items()])
    return rows


def results(db, funcs):
    out = {}
    nested = child_observations(
        funcs, db.execute("select key,record from sample where record like '%\"calls\"%'")
    )
    for key, f in funcs.items():
        samples = [
            strict(r)
            for (r,) in db.execute(
                "select record from sample where fn=? and record is not null order by rowid", (key,)
            )
        ]
        samples = [s for s in samples if not s.get("indirect")]
        if any(s.get("variant") and product_outcome(s) for s in samples):
            f["gaps"] = [g for g in f["gaps"] if not g.startswith("建構子需參數")]
        samples.extend(nested.get(key, []))
        confirmed = [s for s in samples if s.get("confirmed")]
        conflict = any(s.get("conflict") for s in samples)
        checked_paths = set()
        reached = set()
        for s in samples:
            if s.get("unverified") or s.get("conflict"):
                continue
            for test in s.get("checks", []):
                if test["match"] or s.get("confirmed"):
                    reached.add(test["rule"])
                    if "path" in s:
                        checked_paths.add(pack(s["path"]))
        counts = defaultdict(dict)
        for group, state, total in db.execute(
            "select grouping,state,count(*) from path where fn=? group by grouping,state", (key,)
        ):
            counts[group][state] = total
        for group in f.get("compressed", []):
            total = f["candidates"][group]
            obs = counts[group]
            if group == "flow" and f.get("excluded_flows"):
                obs["UNREACHABLE"] = f["excluded_flows"]
            if total is None:
                obs.pop("OPEN", None)
                obs["UNKNOWN"] = True
            else:
                obs["OPEN"] = total - obs.get("HIT", 0) - obs.get("UNREACHABLE", 0)
        cert = f.get("certificate", {})
        if cert:
            for obs in counts.values():
                if obs.get("UNKNOWN"):
                    obs["PROVEN_ALL"] = True
                elif obs.get("OPEN"):
                    obs["PROVEN"] = obs.pop("OPEN")
                    obs["OPEN"] = 0
        errors = sorted({s["unverified"] for s in samples if s.get("unverified")})
        if any(s.get("exception") and not s.get("checks") and not s.get("partial_observation") for s in samples):
            errors.append("輸入觸發例外，尚無獨立例外預期")
        proofs = 0
        covered = set(f["edges"]) if "path" in f.get("compressed", []) else set()
        missing_basis = []
        basis_hits = 0
        for trace, detail, state in db.execute(
            "select trace,detail,state from path where fn=? and grouping='path'", (key,)
        ):
            if state == "UNREACHABLE":
                continue
            if trace not in checked_paths and state == "HIT":
                missing_basis.append(strict(trace))
            if trace in checked_paths and state == "HIT" and not conflict:
                basis_hits += 1
            proofs += len(strict(detail).get("proofs", []))
            covered.update(strict(trace))
        if f["rules"] and missing_basis:
            errors.append(f"{len(missing_basis)} 條已觀測路徑沒有可核對的商業預期")
        if f["effects"] and not any(
            r.get("template") in ("effects", "transfer", "rollback", "idempotent")
            or "observe" in r
            or "assert" in r
            for r in f["rules"]
        ):
            errors.append("副作用缺少獨立觀測規則")
        if f["rules"] and not conflict and any(
            "actual" in s and not s.get("checks") and not s.get("partial_observation") for s in samples
        ):
            errors.append("部分觀測沒有適用規則")
        out[key] = dict(
            samples=samples,
            confirmed=confirmed,
            counts=dict(counts),
            missing_basis=missing_basis,
            basis_hits=basis_hits,
            conflict=conflict,
            rule_hits=sorted(reached),
            proofs=proofs,
            proved_rules=cert.get("rules", []),
            certificate=cert.get("id"),
            diagnostics=errors,
            feasible_edges=sorted(covered),
        )
        decide(f, out[key])
    return out
