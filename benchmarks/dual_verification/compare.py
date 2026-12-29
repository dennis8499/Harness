"""Compare every fixed observation. Neither skill's own summary supplies the correct answer."""

from collections import Counter

from oracle import SPEC, expected, require, wire


def match(x, y):
    return wire(x) == wire(y)


def compare(records, runs, pin):
    truth = expected()
    variants = {v: g for g, vs in SPEC["variants"].items() for v in vs}
    require(len(records) == len(runs) == 2, "need two independent trials")
    require(len({r["summary"]["run"]["id"] for r in records}) == 2, "reused VCL run")
    for m, h in zip(records, runs):
        require(m["summary"]["pin"] == m["inputs"]["pin"] == h["pin"] == pin, "subject not bound")
        require(
            set(m["results"]) == set(variants) | {"no_rule", "no_product"}
            and set(h["direct"]) == set(variants),
            "incomplete trial",
        )
        require(
            all(m["inputs"]["subject"].get(k) == v for k, v in h["source"].items() if k != "direct.py"),
            "compared different product files",
        )
    require(records[0]["inputs"] == records[1]["inputs"], "different CLI subjects")
    require(
        runs[0]["source"] == runs[1]["source"] and runs[0]["input_hash"] == runs[1]["input_hash"],
        "different direct subjects",
    )
    cases, counts, faults, projections = [], Counter(), {}, []
    for idx, (m, h) in enumerate(zip(records, runs), 1):
        projection = {}
        examples = []
        for name, group in {**variants, "no_product": "crate", "no_rule": "crate"}.items():
            item = m["results"][name]
            control = name in ("no_rule", "no_product")
            require(
                item["basis"] == (name != "no_rule") and item["runtime"] == (name != "no_product"),
                "control changed " + name,
            )
            require(set(item["engines"]) == {"hypothesis", "z3", "crosshair"}, "engine list " + name)
            rows = {wire(row["args"]): row for row in item["samples"]}
            keys = {wire(t["args"]) for t in truth[group]}
            require(len(rows) == len(item["samples"]), "duplicate input " + name)
            # Even the missing-product control must preserve its declared denominator.
            require(set(rows) == keys, "input coverage " + name)
            if not control:
                require(len(h["direct"][name]) == len(keys), "truncated direct trial " + name)
            changed, missing, fixed, expected_bad, reported = set(), 0, 0, set(), set()
            for i, t in enumerate(truth[group]):
                key = wire(t["args"])
                r = rows.get(key, {})
                fault = (name if not control else "spike_box" if name == "no_rule" else "") in t["faults"]
                if fault:
                    expected_bad.add(key)
                if r:
                    require(
                        r.get("origin") == "fixed" and match(r["expected"], t["expect"]),
                        "changed fixed expectation " + name + key,
                    )
                if "actual" not in r:
                    missing += 1
                if name == "no_product":
                    require(
                        match(r.get("model"), t["expect"]) and "repeat" not in r,
                        "invalid missing-product record",
                    )
                    continue
                actual = r.get("actual")
                different = "actual" in r and not match(actual, t["expect"])
                if different:
                    changed.add(key)
                if r.get("reproduced") is True and "repeat" in r and match(r["repeat"], actual):
                    reported.add(key)
                    examples.append(wire({"check": name, **r}))
                if control:
                    continue
                direct = h["direct"][name][i]
                same = match(actual, direct) and "actual" in r
                valid = match(r.get("model"), t["expect"]) and "model" in r
                positive = key in reported and "CONFIRMED" in item["states"] and different
                if same and valid:
                    fixed += 1
                cases.append(
                    {
                        "round": idx,
                        "variant": name,
                        "group": group,
                        "args": t["args"],
                        "expected": t["expect"],
                        "direct": direct,
                        "vcl": actual,
                        "repeated": r.get("repeat"),
                        "reserved": t["reserved"],
                        "fault": fault,
                        "detected": positive,
                        "same": same,
                        "model_ok": valid,
                    }
                )
                if idx == 1:
                    outcome = "TP" if fault and positive else "FN" if fault else "FP" if positive else "TN"
                    counts[outcome if "actual" in r else "unknown"] += 1
            required = sorted(
                (
                    ["QUESTION"]
                    if name == "no_rule"
                    else ["UNVERIFIED"]
                    if name == "no_product"
                    else ["CONFIRMED"]
                    if name != group
                    else []
                )
                + (["GAP"] if name != group or group == "move" else [])
            ) or ["MATCH"]
            replay = m["summary"]["replay"]["results"].get(name, {})
            observed = not missing and len(rows) == len(keys)
            projection[name] = {
                "group": group,
                "count": len(keys),
                "expected_faults": len(expected_bad),
                "differences": len(changed),
                "reported": len(reported),
                "missing": missing,
                "states": item["states"],
                "required": required,
                "engines": item["engines"],
                "replay": replay.get("status"),
                "states_ok": sorted(item["states"]) == required,
                "correct_set": expected_bad == changed == reported,
                "complete": observed,
                "fixed": fixed,
                "model_pass": all(v == "PASS" for v in item["engines"].values()),
                "replay_ok": (
                    replay.get("status") == "REPRODUCED"
                    and replay.get("count") == len(keys)
                    and replay.get("differences") == len(expected_bad)
                ),
            }
            if not control and idx == 1 and name != group:
                faults[name] = {
                    "total": len(keys),
                    "expected": len(expected_bad),
                    "found": len(expected_bad & reported),
                    "extra": len(reported - expected_bad),
                }
        require(sorted(examples) == sorted(wire(c) for c in m["counterexamples"]), "counterexample mismatch")
        require(
            m["summary"]["run"]["counts"]
            == dict(Counter(s for i in m["results"].values() for s in i["states"])),
            "incorrect state counts",
        )
        projections.append(projection)
    require(len(cases) == 2 * sum(SPEC["samples"][g] for g in variants.values()), "cases lost")
    half = len(cases) // 2
    stable = all(
        all(a[k] == b[k] and match(a[k], b[k]) for k in a if k != "round")
        for a, b in zip(cases[:half], cases[half:], strict=True)
    ) and match(*projections)
    return {
        "cases": cases,
        "tests": projections,
        "matrix": dict(counts),
        "stable": stable,
        "faults": faults,
        "count": half,
        "missing": sum(not row["same"] for row in cases),
        "reserved": sum(row["reserved"] and row["variant"] == "crate" for row in cases[:half]),
    }
