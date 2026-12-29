"""Independent bounded verdicts over serialized primary observations. Standard library only."""

import json

# Hand-calculated reference values. No subject or fixture imports.
GOLD = {
    "C02": ("receipt", [[5, 3, 1, 1], [5, 3, 1, 2]], [[8, 1], [11, 2]], [[11, 2], [11, 2]]),
    "C04": ("rollback", [[10, 1], [10, 0]], [[10, 0], [7, 1]], [[7, 1], [7, 1]]),
    "C05": ("access", [[0], [1]], [[403, 0], [200, 1]], [[403, 1], [200, 1]]),
    "C06": ("transition", [[0, 1], [2, 3]], [[1, 1], [2, 0]], [[1, 1], [3, 1]]),
    "C08": ("notify", [[1], [0]], [["write", "notify"], []], [["notify", "write", "notify"], []]),
    "C09": ("cache", [[0], [1]], [[1, 8], [1, 8]], [[2, 11], [1, 5]]),
}
FEE = {97: 97, 98: 98, 99: 99, 100: 90, 101: 91, 102: 92, 103: 93, 104: 94, 105: 95, 106: 96}
LANGUAGES = {"price.py": "fee", "Meter.cs": "Read", "Rate.java": "due", "levy.ts": "levy", "tax.mjs": "tax"}
GATES = {"business", "structure", "execution", "tests"}


def same(a, b):
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False)


def unique(rows):
    if len(rows) != 1:
        raise LookupError(f"需要唯一一筆觀測，收到 {len(rows)} 筆")
    return rows[0]


def fn(files, label, name):
    return unique([x for x in files(label)["coverage"]["functions"] if x["name"] == name])


def samples(files, label, name):
    f = files(label)
    key = unique([k for k, v in f["functions"].items() if v["name"] == name])
    return f["results"][key]["samples"]


def sample(rows, args):
    return unique([s for s in rows if same(s["args"], args)])


def transaction(approved, dest):
    amounts = {"pcs": {"a": 5, "b": 0, "c": 0}, "TWD": {"a": 7, "b": 0, "c": 0}}
    postings = []
    if approved:
        for unit, qty, target in (("pcs", 2, "b"), ("TWD", 3, dest)):
            amounts[unit]["a"] -= qty
            amounts[unit][target] += qty
            postings.extend([["order", unit, "a", -qty], ["order", unit, target, qty]])
    return dict(balances=amounts, entries=postings)


def business_key(key):
    if key == "C03":
        empty = transaction(False, "b")
        return (
            "move",
            [[empty["balances"], 1], [empty["balances"], 0]],
            [transaction(True, "b"), empty],
            [transaction(True, "c"), empty],
        )
    return GOLD[key]


def verdict(ok, detail, eligible=True):
    return {"status": ("PASS" if ok else "FAIL") if eligible else "UNVERIFIED", "observed": detail}


def judge(key, data, subject):
    try:
        return evaluate(key, data, subject)
    except (KeyError, TypeError, IndexError, ValueError, LookupError, StopIteration, AttributeError) as ex:
        reasons = [
            str(r.get("stdout", {}).get("reason", ""))[:140]
            for r in data["events"].values()
            if isinstance(r["stdout"], dict) and r["stdout"].get("reason")
        ]
        return verdict(
            False, dict(missing=str(ex), error=data.get("incomplete"), reasons=reasons[:3]), False
        )


def evaluate(key, d, subject):
    events = d["events"]

    def out(l):
        return events[l]["stdout"]

    def state(l):
        return out(l)["state"]

    def files(l):
        return events[l]["files"]

    def fail(l):
        return state(l) == "UNVERIFIED" and events[l]["exit"] == 2 and bool(out(l).get("reason"))

    def row(label, name):
        return unique([x for x in files(label)["results"]["checks"] if x["check"]["id"] == name])

    def statuses(*labels):
        return [state(l) for l in labels]

    def results(l, name):
        return samples(files, l, name)

    def at(l, name, n):
        return sample(results(l, name), [n])["actual"]

    def compare(observed, wanted):
        return verdict(same(observed, wanted), observed)

    if key in ("A01", "UX02"):
        recorded = {k: v for k, v in d["installed"].items() if k != ".verify-code-logic-install.json"}
        match = subject == recorded
        if key == "UX02":
            return compare(
                [
                    events["first"]["exit"],
                    out("first")["action"],
                    match,
                    "--target" in events["first"]["command"],
                ],
                [0, "install", True, True],
            )
        return compare(
            [
                d["preview_created"],
                out("preview")["check"],
                match,
                out("again")["action"],
                events["custom"]["exit"] != 0,
                d["custom"],
            ],
            [False, True, True, "current", True, "personal notes"],
        )
    if key == "A02":
        return compare(
            {p: v["role"] for p, v in d["inventory"]["files"].items()},
            {
                "price.py": "product",
                "test_price.py": "test",
                "README.md": "doc",
                "verify-logic.json": "config",
            },
        )
    if key == "A03":
        return compare(
            [len(out(l)["questions"]) for l in ("terms", "accepted", "changed")]
            + [d["preview_written"], state("preview"), fail("stale"), fail("orphan")],
            [2, 0, 2, False, "READY", True, True],
        )
    if key == "A04":
        return compare(
            [
                state("preflight"),
                fail("misquote"),
                fail("wrong_role"),
                "引文" in out("misquote")["reason"],
                "角色" in out("wrong_role")["reason"],
            ],
            ["READY", True, True, True, True],
        )
    if key == "A05":
        env = out("missing")["environment"]
        return verdict(
            state("ready") == "READY"
            and state("missing") == "UNVERIFIED"
            and "absent-synthetic-vcl-679==0.0.0" in env["requirements"]
            and "--fetch" in str(env["problems"])
            and fail("tk_guard")
            and fail("bad_bundle"),
            [state("ready"), state("missing"), env["problems"], env["system"]],
            state("ready") == "READY" or state("missing") == "READY",
        )
    if key == "A06":
        rows = next(iter(files("docker")["results"].values()))["samples"]
        actual = [r["actual"] for r in rows]
        return verdict(
            bool(rows)
            and all(r["actual"] == ["absent", ["lo"], r["args"][0] + 1] for r in rows)
            and out("absent")["observed"] == 0
            and state("absent") == "UNVERIFIED"
            and all(e["before"] == e["after"] for e in events.values()),
            [actual, out("absent")["observed"]],
            bool(rows),
        )
    if key in ("B01", "B02", "B03", "B04", "B05"):
        good, broken, empty, shrunk = [row("engine", n) for n in ("fee", "broken", "empty", "shrunk")]
        if key == "B01":
            return compare(
                [
                    [i, s["model"], s["expected"], s["actual"]]
                    for i in FEE
                    for s in [sample(good["samples"], [i])]
                ],
                [[i, n, n, n] for i, n in FEE.items()],
            )
        engine = {"B02": "z3", "B03": "hypothesis", "B04": "crosshair", "B05": "hypothesis"}[key]
        a, b = [r["engines"][engine] for r in (good, broken)]
        seeds = b.get("counterexamples", b.get("seeds"))
        if key == "B02":
            z = empty["engines"]["z3"]
            return verdict(
                a["status"] == "PASS"
                and b["status"] == "DIFFERENCE"
                and bool(seeds)
                and all(102 <= x[0] <= 106 for x in seeds)
                and z["status"] == "UNVERIFIED"
                and "不可達" in str(z["details"]),
                [a["status"], b["status"], seeds, z["details"]],
            )
        if key == "B03":
            h = shrunk["engines"]["hypothesis"]
            return verdict(
                a["status"] == "PASS"
                and a["count"] >= 10
                and h["status"] == "DIFFERENCE"
                and h["count"] > 0
                and [102] in h["counterexamples"],
                [a["count"], h],
            )
        if key == "B04":
            return verdict(
                a["status"] == "PASS"
                and b["status"] == "DIFFERENCE"
                and [102] in seeds
                and "CONFIRMED" not in broken["states"],
                [a["status"], b["details"], seeds, broken["states"]],
                a["status"] != "UNVERIFIED" and b["status"] != "UNVERIFIED",
            )
        hit = sample(shrunk["samples"], [102])
        return compare(
            [
                min(x[0] for x in shrunk["engines"]["hypothesis"]["counterexamples"]),
                hit["model"],
                hit["expected"],
                hit["actual"],
                out("replay")["results"]["shrunk"]["status"],
            ],
            [102, 93, 92, 92, "REPRODUCED"],
        )
    if key in ("B06", "D04"):
        paths = fn(files, "proof", "pair")["paths"]["flow"]
        open_paths = fn(files, "unknown", "pair")["paths"]["flow"]
        if key == "B06":
            return compare(
                [
                    paths["PROVEN"],
                    open_paths["OPEN"],
                    state("unknown") != "MATCH",
                    [at("proof", "pair", x) for x in [-1, 0, 1]],
                ],
                [2, 2, True, [0, 2, 2]],
            )
        s = sample(results("proof", "pair"), [0])
        calls = s["calls"]
        return compare(
            [
                paths["HIT"],
                sorted(r["state"] for r in out("paths")["rows"]),
                [r["output"]["value"] for r in calls],
                calls[0]["end"] <= calls[1]["start"],
            ],
            [2, ["HIT", "HIT", "PROVEN", "PROVEN"], [1, 1], True],
        )
    if key == "B07":
        return compare(
            [
                out("unknown")["questions"],
                files("unknown")["questions"][0]["target"],
                state("unknown") not in ("MATCH", "CONFIRMED"),
            ],
            [1, "price.py::fee", True],
        )
    if key == "C01":
        xs = [99, 100, 101]
        expected = [[99, 90, 91], [99, 91, 92], [99, 100, 91], [99, 90, 91]]
        labels = ("clean", "one", "edge", "restored")
        vals = [[at(l, "fee", i) for i in xs] for l in labels]
        repeat = []
        for l in ("one", "edge"):
            c = unique([r for r in files(l)["counterexamples"] if r["args"] == [100]])
            repeat.append([c["checks"][0]["expected"], c["actual"], c["repeat"], c["confirmed"]])
        return compare(
            [vals, repeat, statuses(*labels)],
            [
                expected,
                [[90, 91, 91, True], [90, 100, 100, True]],
                ["MATCH", "CONFIRMED", "CONFIRMED", "MATCH"],
            ],
        )
    if key in GOLD or key == "C03":
        name, inputs, expected, wrong = business_key(key)
        measurements = []
        ok = True
        for label, truth in (("seed", wrong), ("control", expected)):
            r = row(label, name)
            ok &= ("CONFIRMED" in r["states"]) == (label == "seed")
            if label == "control":
                ok &= "UNVERIFIED" not in r["states"] and "QUESTION" not in r["states"]
            for args, need, real in zip(inputs, expected, truth, strict=True):
                s = sample(r["samples"], args)
                ok &= same(s["expected"], need) and same(s["actual"], real)
                if not same(need, real):
                    ok &= same(s.get("repeat"), real) and s.get("reproduced") is True
                measurements.append([label, args, need, s["actual"], s.get("repeat")])
        return verdict(ok and state("missing") == "UNVERIFIED", measurements)
    if key == "C07":
        before, after = [row(l, "profile") for l in ("conflict", "aligned")]
        values = [
            [sample(x["samples"], ["A" * n])["actual"] for n in (50, 51, 100, 101)] for x in (before, after)
        ]
        return compare(
            [before["engines"]["layers"]["conflicts"], statuses("conflict", "aligned"), values],
            [
                ["max_length"],
                ["QUESTION", "MATCH"],
                [[[200, 1], [409, 0], [409, 0], [400, 0]], [[200, 1], [200, 1], [200, 1], [400, 0]]],
            ],
        )
    if key == "C10":
        return compare(
            [
                len(out("conflicts")["conflicts"]),
                fail("unit"),
                fail("reject"),
                "單位" in out("unit")["reason"],
                "衝突" in out("reject")["reason"],
            ],
            [2, True, True, True, True],
        )
    if key == "D01":
        return compare(
            sorted(x["name"] for x in files("bound1")["functions"].values()),
            sorted(["choose", "impossible", "opaque", "steps", "descend"]),
        )
    if key == "D02":
        f = fn(files, "bound1", "choose")
        edges = files("bound1")["results"][f["id"]]["feasible_edges"]
        sides = {}
        for edge in edges:
            name, side = edge.rsplit(".", 1)
            sides.setdefault(name, []).append(side)
        return compare(sorted(sorted(v) for v in sides.values()), [["0", "1"], ["0", "1"]])
    if key == "D03":
        rows = out("choose1")["rows"]
        return compare(
            [
                sorted(r["rank"] for r in rows),
                [r["state"] for r in rows],
                sorted(set(s["actual"] for s in results("bound1", "choose"))),
            ],
            [list(range(4)), ["HIT"] * 4, list(range(4))],
        )
    if key == "D05":
        return compare(
            [sorted(r["state"] for r in out(n + "1")["rows"]) for n in ("impossible", "opaque")],
            [["HIT", "HIT", "UNREACHABLE"], ["HIT", "HIT", "OPEN"]],
        )
    if key == "D06":
        return compare(
            [[out(n + i)["total"] for i in ("1", "2")] for n in ("steps", "descend")], [[2, 3], [2, 3]]
        )
    if key == "D07":
        return compare(
            [fn(files, l, "fee")["mutation"]["state"] for l in ("clean", "weak", "equivalent")],
            ["DETECTED", "GAP", "EQUIVALENT"],
        )
    if key == "D08":
        report = {
            l: [state(l), fn(files, l, "fee")["mutation"]["state"]] for l in ("skip", "empty", "unrelated")
        }
        return verdict(
            all(s != "MATCH" and m in ("NO_TEST", "UNVERIFIED", "GAP") for s, m in report.values()), report
        )
    if key == "D09":
        actual = {}
        for path, name in LANGUAGES.items():
            f = unique([v for v in files("valid")["functions"].values() if v["name"] == name])
            c = unique([r for r in files("seed")["coverage"]["functions"] if r["name"] == name])
            seed = sample(results("seed", name), [1])
            actual[path] = [
                f["path"],
                at("valid", name, 0),
                at("valid", name, 1),
                seed["actual"],
                seed["checks"][0]["match"],
                "CONFIRMED" in c["states"],
            ]
        return compare(actual, {p: [p, 0, 2, 3, False, True] for p in LANGUAGES})
    if key == "D10":
        r = unique(files("native")["supplements"]["records"])
        return compare(
            [
                r["tests"],
                r["passed"],
                r["at_least"],
                r["branches"],
                fail("stale"),
                "版本" in out("stale")["reason"],
            ],
            [2, 1, 3, 4, True, True],
        )
    if key in ("E01", "E02"):
        if key == "E01":
            return compare(
                [
                    statuses("paused", "query", "continued", "signal", "signaled", "signaled_resume"),
                    out("paused")["run"] == out("continued")["run"],
                    out("continued")["metrics"] == out("cold")["metrics"],
                    out("signaled")["run"] == out("signaled_resume")["run"],
                ],
                [["PAUSED", "PAUSED", "MATCH", "PAUSE_REQUESTED", "PAUSED", "MATCH"], True, True, True],
            )
        return compare(
            [
                events["kill"]["exit"] != 0,
                state("interrupted"),
                state("recovered"),
                out("interrupted")["run"] == out("recovered")["run"],
                out("cold")["metrics"] == out("recovered")["metrics"],
            ],
            [True, "INTERRUPTED", "MATCH", True, True],
        )
    if key == "E03":
        return compare(
            [
                [at(l, "fee", 3) for l in ("initial", "incremental", "fresh", "restored")],
                statuses("incremental", "fresh"),
                out("incremental")["reused"] >= 1,
            ],
            [[9, 15, 15, 9], ["CONFIRMED", "CONFIRMED"], True],
        )
    if key == "E04":
        return compare(
            [state("replay"), out("replay")["results"]["shrunk"]["count"] > 0, fail("stale_replay")],
            ["REPRODUCED", True, True],
        )
    if key == "E05":
        return compare(
            [
                state("replay"),
                out("replay")["proofs"] >= 2,
                fail("corrupt"),
                "proofs.json" in out("corrupt")["reason"],
            ],
            ["REPRODUCED", True, True, True],
        )
    if key == "E06":
        return compare(
            [
                state("preview"),
                len(out("preview")["targets"]),
                d["readonly"],
                out("accept")["questions"],
                state("replace"),
                fail("stale"),
                "已變更" in out("stale")["reason"],
            ],
            ["PREVIEW", 2, True, 0, "CONFIRMED", True, True],
        )
    if key == "E07":
        return compare(
            [
                d["readonly"],
                len({out(l)["run"] for l in ("status", "original", "restored", "coverage")}),
                state("history"),
                out("history")["verified"],
                fail("forged"),
                "證據" in out("forged")["reason"],
            ],
            [True, 1, "HISTORICAL", False, True, True],
        )
    if key == "E08":
        early, done = out("early"), out("done")
        return compare(
            [
                early["functions_total"],
                early["observed"] > 0,
                early["pending"] > 0,
                early["metrics"]["flows"]["total"],
                done["metrics"]["functions"],
                done["questions"],
                done["complete"],
                early["run"] == done["run"],
                [r["rank"] for l in ("page1", "page2") for r in out(l)["rows"]],
                fail("wrong"),
            ],
            [1225, True, True, None, dict(hit=1225, total=1225), 1225, True, True, [0, 1, 2, 3], True],
        )
    if key == "E09":
        return compare(
            {
                k: [
                    fail(k),
                    "變更" in out(k)["reason"],
                    out(k + "_restored")["report"] == out("engine")["report"],
                ]
                for k in ("product", "model", "check", "adapter")
            },
            {k: [True] * 3 for k in ("product", "model", "check", "adapter")},
        )
    if key == "E10":
        gates = out("done")["gates"]
        t = out("targeted")["targeted"][0]
        labels = ["waiting", "defer", "approve", "red", "green", "targeted", "done"]
        return compare(
            [
                state("waiting"),
                out("waiting")["complete"],
                bool(out("defer")["deferred"]),
                out("approve")["next"]["action"],
                events["red"]["exit"],
                "91 != 90" in events["red"]["stderr"],
                events["green"]["exit"],
                t["state"],
                t["controls"] > 0,
                state("targeted"),
                state("done"),
                out("done")["complete"],
                set(gates) == GATES and all(x["passed"] and x["total"] > 0 for x in gates.values()),
                all(events[a]["end"] <= events[b]["start"] for a, b in zip(labels, labels[1:])),
            ],
            [
                "WAITING_APPROVAL",
                False,
                True,
                "FIX_APPROVED",
                1,
                True,
                0,
                "MATCH",
                True,
                "REVERIFYING",
                "COMPLETED",
                True,
                True,
                True,
            ],
        )
    if key == "UX06":
        return compare(
            [
                sorted(x["name"] for x in files("whole")["functions"].values()),
                [x["name"] for x in files("part")["functions"].values()],
                [x["check"]["id"] for x in files("flow")["results"]["checks"]],
            ],
            [["extra", "fee"], ["extra"], ["fee"]],
        )
    raise KeyError(key)
