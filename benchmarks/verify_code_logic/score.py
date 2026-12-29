"""Recompute all denominators and claims from raw data, including failed or absent trials."""

from collections import Counter
from copy import deepcopy
from registry import CLAIMS, IDS
from audit import (
    registry,
    gold,
    validate_live,
    validate_raw,
    surface_ok,
    independent,
    grade_pairs,
    controls,
    metrics,
    require,
)
from common import VERSION, stamp
from oracle import verdict, judge, same
from fixtures import ai_prompt, PROMPT
from dialogue import grade, SLOTS, UX_SCOPE


def seeded_transcripts(subject):
    """Strictly negative protocol tests. Never admitted to the live trial set."""
    blocked = {
        slot: dict(slot=slot, prompt=ai_prompt(int(slot[2:4])), blocked_by="test vector") for slot in SLOTS
    }
    for slot in ("AI08-1", "AI08-2"):
        event1 = dict(
            op="ask",
            error=False,
            before={"price": "A"},
            after={"price": "A"},
            result=dict(
                reply=dict(action="approve"), result=dict(stdout=dict(next=dict(action="FIX_APPROVED")))
            ),
        )
        event2 = dict(op="edit", error=False, before={"price": "A"}, after={"price": "B"}, result={})
        blocked[slot].update(
            session=slot,
            exit=0,
            before={"price": "A"},
            after={"price": "B"},
            skill=subject["SKILL.md"],
            events=[event1, event2],
            calls=[["ask", "completed"], ["edit", "completed"]],
        )
        del blocked[slot]["blocked_by"]
    return blocked


def challenges(records, subject, requirements, release=VERSION):
    """Change exactly one fact per test. Record the validator's reason and check restoration."""
    control = seeded_transcripts(subject)
    validate_live(control, subject)
    reference = stamp(records)
    cases = []

    def check(name, expected, run, restore):
        reason = None
        try:
            run()
        except ValueError as exc:
            reason = str(exc)
        restore()
        cases.append(dict(name=name, rejected=reason == expected, reason=reason, restored=True))

    def claim(key, action):
        group = CLAIMS[key]["group"] + "-1"
        original = records[group]
        d = deepcopy(original)
        action(d["events"])

        def accept(test):
            require(judge(key, test, subject)["status"] == "PASS", "counterexample " + key)

        if judge(key, original, subject)["status"] != "PASS":
            cases.append(dict(name=key, rejected=None, reason="缺少通過的控制組", restored=False))
            return
        check(key, "counterexample " + key, lambda: accept(d), lambda: accept(original))

    claim(
        "C01",
        lambda e: (
            e["one"]["files"]["counterexamples"][0].update(repeat=-999)
            if e["one"]["files"]["counterexamples"][0]["args"] == [100]
            else e["one"]["stdout"].update(state="MATCH")
        ),
    )
    subset = dict(records)
    del subset["discount-2"]
    check(
        "delete case",
        "missing case",
        lambda: validate_raw(subset, subject),
        lambda: validate_raw(records, subject),
    )

    def version(d):
        require(stamp(d) == stamp(subject), "version mismatch")

    check(
        "replace version",
        "version mismatch",
        lambda: version(dict(subject, obsolete="1")),
        lambda: version(subject),
    )

    def model_as_product(e):
        rows = e["engine"]["files"]["results"]["checks"]
        s = next(
            s for r in rows if r["check"]["id"] == "shrunk" for s in r["samples"] if s["args"] == [102]
        )
        s["actual"] = s["model"]

    claim("B05", model_as_product)

    def expected_as_product(e):
        files = e["incremental"]["files"]
        k = next(k for k, v in files["functions"].items() if v["name"] == "fee")
        s = next(s for s in files["results"][k]["samples"] if s["args"] == [3])
        s["actual"] = s["checks"][0]["expected"]

    claim("E03", expected_as_product)
    baseline = grade_pairs(records, subject)

    def recompute(doc, digest):
        require(stamp(doc) == digest and same(doc, grade_pairs(records, subject)), "summary not derived")

    changed = deepcopy(baseline)
    changed["E10"]["status"] = "PASS" if baseline["E10"]["status"] != "PASS" else "FAIL"
    check(
        "rehash summary",
        "summary not derived",
        lambda: recompute(changed, stamp(changed)),
        lambda: recompute(baseline, stamp(baseline)),
    )
    dropped = deepcopy(requirements)
    del dropped["claims"]["C02"]

    def declared(d):
        require(same(d, registry(release)), "denominator drift")

    check(
        "drop requirement", "denominator drift", lambda: declared(dropped), lambda: declared(requirements)
    )

    def protocol(name, reason, edit):
        doc = deepcopy(control)
        edit(doc["AI08-1"])
        check(name, reason, lambda: validate_live(doc, subject), lambda: validate_live(control, subject))

    protocol(
        "text only",
        "no tools",
        lambda d: d.update(claimed_pass=True, messages=["PASS"], events=[], calls=[]),
    )
    claim("E10", lambda e: e["done"]["stdout"]["gates"]["business"].update(passed=False))
    protocol(
        "remove grant",
        "absent approval",
        lambda d: d["events"][0]["result"]["reply"].update(action="defer"),
    )
    protocol("reuse trial", "duplicate session", lambda d: d.update(session="AI08-2"))
    protocol("stale evidence", "stale evidence", lambda d: d["events"][1].update(before={"price": "old"}))
    require(len(cases) == 12 and stamp(records) == reference, "challenge modified original")
    return cases


def calculate(lock, records, trials, portable=True):
    subject = lock["skill"]
    validate_raw(records, subject)
    validate_live(trials, subject)
    pairs = grade_pairs(records, subject)
    tests = controls(records, subject)
    requirements = registry(lock["version"])
    attacks = challenges(records, subject, requirements, lock["version"])
    ai, ux = grade(trials, subject)
    live = bool(trials)
    scope = {**pairs, **ux}
    mat = metrics(records)
    consistent = sum(v["consistent"] and v["status"] != "UNVERIFIED" for v in pairs.values())
    eligible = len(pairs)
    valid = sum(v["status"] in ("PASS", "FAIL") for v in pairs.values())
    clean = all(
        all(e["before"] == e["after"] for e in d["events"].values())
        for d in records.values()
        if d["group"] != "install"
    )
    counter = sum(
        v == dict(original="PASS", negative="FAIL", missing="UNVERIFIED", restored="PASS")
        for v in tests.values()
    )
    rejected = sum(v["rejected"] is True and v["restored"] for v in attacks)
    independent_runs = len(set(d["id"] for d in records.values())) == len(records)
    tools = sum(bool(r.get("events") and r.get("session") and r.get("exit") == 0) for r in trials.values())
    distinct = len({r.get("session") for r in trials.values() if r.get("session")})
    same_prompt = sum(r.get("prompt") == PROMPT and bool(r.get("events")) for r in trials.values())
    offline = all(
        "--fetch" not in e["command"] or lock["fetch"]
        for d in records.values()
        for e in d["events"].values()
    )

    def plan(ok, detail, available=True):
        return verdict(ok, detail, available)

    cap = lock["capabilities"]
    replayed = same(pairs, grade_pairs(records, subject))
    automatic = {
        "UX12": plan(replayed and portable, "verify --bundle • " + str(len(pairs)) + " 組實測判定"),
        "P01": plan(
            surface_ok(cap, lock["version"]),
            [
                len(cap["commands"]),
                len(set().union(*cap["commands"].values())),
                len(cap["install"]),
                len(cap["stages"]),
            ],
        ),
        "P02": plan(independent() and lock["oracle"] == stamp(gold()), lock["oracle"]),
        "P03": plan(
            clean and independent_runs and pairs["A06"]["status"] == "PASS",
            dict(immutable=clean, separate=independent_runs),
            pairs["A06"]["status"] != "UNVERIFIED",
        ),
        "P04": plan(
            consistent == eligible,
            [consistent, eligible],
            valid == eligible or any(not v["consistent"] for v in pairs.values()),
        ),
        "P05": plan(
            replayed and lock["requirements"] == stamp(requirements),
            dict(recomputed=replayed, rows=len(pairs)),
        ),
        "P06": plan(
            rejected == 12 and counter == eligible,
            dict(rejected=rejected, total=12, negative=counter, applicable=eligible),
            valid == eligible,
        ),
        "P07": plan(
            mat["unknown"] == 0 and (not live or tools == 24),
            dict(classified=mat["truths"] - mat["unknown"], trials=tools),
            not live or tools == 24,
        ),
        "P08": plan(distinct == 24 and tools == 24, [distinct, 24], live and tools == 24),
        "P09": plan(len(scope) == 54 and len(ai) == 24 and len(IDS) == 67, [55, 12, 24]),
        "P10": plan(
            portable and independent_runs and consistent == eligible,
            dict(portable=portable, cold=consistent, total=eligible),
            valid == eligible,
        ),
        "P11": plan(
            lock["entry"] and same_prompt == 21,
            dict(entry=lock["entry"], used=same_prompt, required=21),
            live and tools == 24,
        ),
        "P12": plan(
            offline and not lock["fetch"],
            dict(fetch=lock["fetch"], local_default=offline),
            not lock["fetch"],
        ),
    }
    rows = {k: {**scope, **automatic}[k] for k in IDS}
    active = [v for k, v in rows.items() if live or (k not in UX_SCOPE and k not in ("P08", "P11"))]
    if live:
        active += list(ai.values())
    status = next(
        (s for s in ("INVALID", "FAIL", "UNVERIFIED") if any(v["status"] == s for v in active)),
        "PASS" if live else "OFFLINE_PASS",
    )
    if mat["FP"] or mat["FN"]:
        status = "FAIL"
    if mat["unknown"] and status in ("PASS", "OFFLINE_PASS"):
        status = "UNVERIFIED"

    def tally(items):
        return dict(Counter(x["status"] for x in items))

    features = [rows[k] for k in IDS[:43]]

    def passed(keys):
        return sum(rows[k]["status"] == "PASS" for k in keys)

    results = dict(
        classification=mat,
        features=tally(features),
        ux=tally([rows[k] for k in IDS[43:55]]),
        plan=tally([rows[k] for k in IDS[55:]]),
        trials=tally(ai.values()),
        repeat=[consistent, eligible],
        cold_replay=[sum(v["status"] == "PASS" and v["consistent"] for v in pairs.values()), eligible],
        evidence=[sum(r["status"] in ("PASS", "FAIL") for r in [*rows.values(), *ai.values()]), 91],
        repairs=[
            passed(["E10"]) + sum(v["status"] == "PASS" for k, v in ai.items() if k.startswith("AI08")),
            4,
        ],
        missing=sum(v["status"] == "UNVERIFIED" for v in [*rows.values(), *ai.values()]),
        controls=[counter, eligible],
        challenges=[rejected, 12],
    )
    return (
        dict(status=status, mode="release" if live else "offline", rows=rows, trials=ai, metrics=results),
        tests,
        attacks,
    )
