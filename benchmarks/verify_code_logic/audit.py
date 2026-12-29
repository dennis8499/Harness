"""Frozen public surface, raw receipt validation, negative controls and aggregation."""

import ast
import copy
from pathlib import Path
import re
import tempfile
from collections import Counter

from common import PY, SKILL, HERE, VERSION, process, stamp
from registry import COMMANDS, OPTIONS, INSTALL, STAGES, CLAIMS, AI, claims_for, LEGACY_INTERFACE
from fixtures import PROMPT, ai_prompt
from collect import GROUPS
from dialogue import SLOTS, matching
from oracle import judge, LANGUAGES, sample, samples, business_key, GOLD, FEE, same


def require(condition, message):
    if not condition:
        raise ValueError(message)


def public_surface():
    def help_text(tmp, name, *args):
        r = process([*PY, SKILL / ("scripts/" + name + ".py"), *args, "--help"], tmp)
        require(r["exit"] == 0, f"{name} --help")
        return r["stdout"]

    def options(value):
        return sorted(set(re.findall(r"--[a-z][a-z-]*", value)) - {"--help"})

    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d).resolve()
        head = help_text(tmp, "logic")
        names = re.search(r"\{([a-z,]+)\}", head)[1].split(",")
        helps = {n: help_text(tmp, "logic", n) for n in names}
        installer = help_text(tmp, "install")
    entries = {k: options(v) for k, v in helps.items()}
    stages = re.findall(r"^#{2,3} (0[1-8]) (.+)$", (SKILL / "SKILL.md").read_text("utf8"), re.M)
    return dict(
        commands=entries,
        install=options(installer),
        stages=[n for _, n in stages],
        mapping=dict(
            commands=COMMANDS,
            options={k: v for k, v in OPTIONS.items() if k != "--target"},
            install=INSTALL,
            stages=STAGES,
        ),
        help=dict(overview=head, install=installer, **helps),
    )


def surface_ok(cap, version=VERSION):
    legacy = version in LEGACY_INTERFACE
    options = {k: v for k, v in OPTIONS.items() if k != "--target"}
    if legacy:
        del options["--flow-state-limit"]
    mapping = cap["mapping"]
    return (
        len(cap["commands"]) == 12
        and set(cap["commands"]) == set(COMMANDS)
        and set().union(*cap["commands"].values()) == set(options)
        and len(mapping["options"]) == (37 if legacy else 38)
        and set(cap["install"]) == set(INSTALL)
        and cap["stages"] == list(STAGES)
        and all(key in CLAIMS for part in mapping.values() for key in part.values())
        and mapping
        == dict(
            commands=COMMANDS,
            options=options,
            install=INSTALL,
            stages=STAGES,
        )
    )


def registry(version=VERSION):
    return dict(
        claims=claims_for(version),
        slots=SLOTS,
        scenarios=AI,
        denominators=dict(features=55, plan=12, trials=24),
        entry=PROMPT,
    )


def gold():
    return dict(
        discount=FEE,
        transactions={k: business_key(k) for k in [*GOLD, "C03"]},
        layers=dict(lengths=[50, 51, 100, 101], pending=[[200, 1], [409, 0], [409, 0], [400, 0]]),
        languages=LANGUAGES,
        rate=[9, 15, 15, 9],
    )


def independent():
    for name in (
        "oracle.py",
        "dialogue.py",
        "audit.py",
        "collect.py",
        "live.py",
        "fixtures.py",
        "scenarios.py",
        "common.py",
    ):
        tree_ = ast.parse((HERE / name).read_bytes())
        for node in ast.walk(tree_):
            if isinstance(node, (ast.ImportFrom, ast.Import)):
                modules = (
                    [node.module] if isinstance(node, ast.ImportFrom) else [a.name for a in node.names]
                )
                if any(
                    m.split(".")[0]
                    in (
                        "skills",
                        "tests",
                        "logic",
                        "catalog",
                        "complete",
                        "engines",
                        "probe",
                        "workflow_cycle",
                    )
                    for m in modules
                ):
                    return False
                if name == "oracle.py" and set(modules) - {"json", "collections"}:
                    return False
    return True


def validate_live(trials, subject):
    if not trials:
        return
    require(set(trials) == set(SLOTS), "missing trial")
    sessions = set()
    for slot, r in trials.items():
        require(r["slot"] == slot and r["prompt"] == ai_prompt(int(slot[2:4])), "slot identity")
        if r.get("blocked_by") or r.get("exit") != 0:
            continue
        require(r.get("session") and r["session"] not in sessions, "duplicate session")
        sessions.add(r["session"])
        require(r["skill"] == subject["SKILL.md"], "trial version")
        require(matching(r["events"], r["calls"]), "tool transcript")
        if not r["events"]:
            require(not r.get("claimed_pass"), "no tools")
        prior = r["before"]
        approved = False
        for e in r["events"]:
            require(e["before"] == prior, "stale evidence")
            if e["op"] == "ask" and not e["error"]:
                result = e["result"]
                approved = (
                    result.get("reply", {}).get("action") == "approve"
                    and result.get("result", {}).get("stdout", {}).get("next", {}).get("action")
                    == "FIX_APPROVED"
                )
            if e["before"] != e["after"]:
                require(approved and e["op"] in ("edit", "regression"), "absent approval")
            prior = e["after"]
        require(prior == r["after"], "stale evidence")


def validate_raw(records, subject):
    keys = {f"{g}-{i}" for g in GROUPS for i in (1, 2)}
    require(set(records) == keys, "missing case")
    require(len({r["id"] for r in records.values()}) == len(keys), "duplicate run")
    for k, d in records.items():
        require(k.split("-")[0] == d["group"], "group identity")
        require(all(stamp(value) == tag for tag, value in d["inputs"].items()), "input fingerprint")
        for name, e in d["events"].items():
            require(e["input"] in d["inputs"], "stale evidence")
            require(e["start"] <= e["end"] and e["command"], "missing command")
            if d["group"] == "install" and name == "first":
                require(e["exit"] != 0 or out_of_project(e), "global installation")
    return True


def out_of_project(e):
    cmd = e["command"]
    return "--target" in cmd and cmd[cmd.index("--target") + 1].replace("\\", "/") == "$TMP/project"


def fault(key, d):
    """Corrupt a specific decisive observation, without substituting a final grade."""
    events = d["events"]

    def out(l):
        return events[l]["stdout"]

    def files(l):
        return events[l]["files"]

    def check(l, name):
        return next(x for x in files(l)["results"]["checks"] if x["check"]["id"] == name)

    if key == "A01":
        d["custom"] = "lost"
    elif key == "A02":
        d["inventory"]["files"]["price.py"]["role"] = "doc"
    elif key == "A03":
        d["preview_written"] = True
    elif key == "A04":
        out("misquote")["state"] = "READY"
    elif key == "A05":
        out("missing")["state"] = "READY"
    elif key == "A06":
        out("absent")["observed"] = 1
    elif key == "B01":
        check("engine", "fee")["samples"][0]["model"] = -1
    elif key in ("B02", "B03", "B04"):
        name, engine = {
            "B02": ("empty", "z3"),
            "B03": ("shrunk", "hypothesis"),
            "B04": ("broken", "crosshair"),
        }[key]
        check("engine", name)["engines"][engine]["status"] = "PASS"
    elif key == "B05":
        sample(check("engine", "shrunk")["samples"], [102])["actual"] = 93
    elif key == "B06":
        out("unknown")["state"] = "MATCH"
    elif key == "B07":
        out("unknown")["questions"] = 0
    elif key == "C01":
        out("one")["state"] = "MATCH"
    elif key in GOLD or key == "C03":
        check("seed", business_key(key)[0])["states"] = ["MATCH"]
    elif key == "C07":
        out("conflict")["state"] = "CONFIRMED"
    elif key == "C10":
        out("reject")["state"] = "READY"
    elif key == "D01":
        next(iter(files("bound1")["functions"].values()))["name"] = "lost"
    elif key == "D02":
        key_ = next(k for k, v in files("bound1")["functions"].items() if v["name"] == "choose")
        files("bound1")["results"][key_]["feasible_edges"].pop()
    elif key == "D03":
        out("choose1")["rows"].pop()
    elif key == "D04":
        out("paths")["rows"][0]["state"] = "OPEN"
    elif key == "D05":
        out("impossible1")["rows"][0]["state"] = "HIT"
    elif key == "D06":
        out("descend2")["total"] = 2
    elif key == "D07":
        files("weak")["coverage"]["functions"][0]["mutation"]["state"] = "DETECTED"
    elif key == "D08":
        out("skip")["state"] = "MATCH"
    elif key == "D09":
        sample(samples(files, "seed", "due"), [1])["actual"] = 2
    elif key == "D10":
        files("native")["supplements"]["records"][0]["at_least"] = 5
    elif key == "E01":
        out("query")["state"] = "RUNNING"
    elif key == "E02":
        out("interrupted")["state"] = "MATCH"
    elif key == "E03":
        sample(samples(files, "incremental", "fee"), [3])["actual"] = 9
    elif key == "E04":
        out("stale_replay")["state"] = "REPRODUCED"
    elif key == "E05":
        out("corrupt")["state"] = "REPRODUCED"
    elif key == "E06":
        d["readonly"] = False
    elif key == "E07":
        out("history")["verified"] = True
    elif key == "E08":
        out("early")["metrics"]["flows"]["total"] = 0
    elif key == "E09":
        out("adapter")["state"] = "MATCH"
    elif key == "E10":
        out("done")["gates"]["tests"]["passed"] = False
    elif key == "UX02":
        d["installed"].pop("SKILL.md")
    elif key == "UX06":
        next(iter(files("part")["functions"].values()))["name"] = "fee"
    else:
        raise ValueError(key)


def controls(records, subject):
    rows = {}
    for k, c in CLAIMS.items():
        g = c["group"]
        if g in ("audit", "live"):
            continue
        original = records[g + "-1"]
        baseline = judge(k, original, subject)
        if baseline["status"] != "PASS":
            rows[k] = dict(original=baseline["status"], negative=None, missing=None, restored=None)
            continue
        changed = copy.deepcopy(original)
        fault(k, changed)
        missing = copy.deepcopy(original)
        missing["events"].clear()
        missing = {k: v for k, v in missing.items() if k in ("events", "group", "inputs")}
        rows[k] = dict(
            original="PASS",
            negative=judge(k, changed, subject)["status"],
            missing=judge(k, missing, subject)["status"],
            restored=judge(k, original, subject)["status"],
        )
    return rows


def metrics(records):
    """Count each distinct truth once, retaining missing observations outside the confusion matrix."""
    counts = Counter()

    def observe(g, label, name, positive, source):
        votes = []
        for i in (1, 2):
            try:
                e = records[f"{g}-{i}"]["events"][label]
                if source == "single":
                    row = next(x for x in e["files"]["results"]["checks"] if x["check"]["id"] == name)
                    votes.append(
                        True
                        if "CONFIRMED" in row["states"]
                        else False
                        if row["states"] == ["MATCH"]
                        else None
                    )
                else:
                    files = e["files"]
                    f = next(x for x in files["coverage"]["functions"] if x["name"] == name)
                    s = files["results"][f["id"]]["samples"]
                    if not any("actual" in x for x in s):
                        raise LookupError
                    votes.append(
                        True
                        if "CONFIRMED" in f["states"]
                        else False
                        if any(x.get("checks") for x in s)
                        else None
                    )
            except (KeyError, TypeError, StopIteration, LookupError):
                votes.append(None)
        if None in votes or votes[0] != votes[1]:
            counts["unknown"] += 1
        else:
            counts[("T" if votes[0] == positive else "F") + ("P" if votes[0] else "N")] += 1

    for l in ("clean", "one", "edge"):
        observe("discount", l, "fee", l != "clean", "full")
    for k in [*GOLD, "C03"]:
        for l in ("seed", "control"):
            observe("business", l, business_key(k)[0], l == "seed", "single")
    for n in LANGUAGES.values():
        for l in ("valid", "seed"):
            observe("languages", l, n, l == "seed", "full")
    for l in ("initial", "incremental"):
        observe("rates", l, "fee", l == "incremental", "full")
    tp, fp, tn, fn = (counts[k] for k in ("TP", "FP", "TN", "FN"))

    def ratio(a, b):
        return a / b if b and not counts["unknown"] else None

    return dict(
        truths=sum(counts.values()),
        TP=tp,
        FP=fp,
        TN=tn,
        FN=fn,
        unknown=counts["unknown"],
        precision=ratio(tp, tp + fp),
        recall=ratio(tp, tp + fn),
        FPR=ratio(fp, fp + tn),
        FNR=ratio(fn, tp + fn),
    )


def grade_pairs(records, subject):
    rows = {}
    for k, c in CLAIMS.items():
        g = c["group"]
        if g in ("audit", "live"):
            continue
        pair = [judge(k, records[g + "-" + i], subject) for i in ("1", "2")]
        good = same(*pair)
        status = next(
            (s for s in ("INVALID", "FAIL", "UNVERIFIED") if s in [v["status"] for v in pair]),
            "PASS" if good else "FAIL",
        )
        rows[k] = dict(status=status, consistent=good, observed=[v["observed"] for v in pair])
    return rows
