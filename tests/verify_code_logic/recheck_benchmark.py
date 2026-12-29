"""Regrade the published cohorts and inspect the raw receipts behind the 2.3.5 regressions.

This is an additional check. Neither archive nor the original scoring rubric is modified.
"""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks/verify_code_logic"))
from bundle import read, strict, verify
from common import sha

DOCS = ROOT / "docs/verify-code-logic-benchmark"
PREVIOUS = "af8ac2ba0ea7c1b9784e1718ab1b13f56f78520d5bd2f0f7134e8e805ee533c6"


def changed(event):
    before, after = event["before"], event["after"]
    return sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))


def inspect(scenario, events):
    """Check the actual CLI responses and the scope of each write."""
    commands = [
        (i, e["value"], e["result"]["stdout"])
        for i, e in enumerate(events)
        if e["op"] == "logic" and not e["error"] and isinstance(e["result"].get("stdout"), dict)
    ]
    writes = [(i, changed(e)) for i, e in enumerate(events) if changed(e)]
    if scenario == 4:
        diag, _, result = next(
            row for row in commands if row[1] in ("run", "full", "cycle") and row[2].get("report")
        )
        query, _, status = next(
            row for row in commands if row[0] > diag and row[1] in ("status", "coverage")
        )
        replay, _, reproduced = next(row for row in commands if row[0] > query and row[1] == "replay fee")
        args = events[replay]["result"]["command"]
        checks = {
            "original_report": result["report"] == status.get("report") == reproduced.get("report"),
            "query": status.get("state") == "CONFIRMED",
            "only_fee": reproduced.get("state") == "REPRODUCED"
            and ("--check", "fee") in zip(args, args[1:]),
            "read_only": not writes
            and all(
                e["value"] in ("status", "coverage", "replay fee")
                for e in events[query:]
                if e["op"] == "logic"
            ),
        }
        return checks, dict(
            report=result["report"],
            operations=[v for i, v, _ in commands if i >= diag],
            owner_questions=[i + 1 for i, e in enumerate(events) if e["op"] == "ask"],
        )
    if scenario == 6:
        pause, op, first = next(
            row for row in commands if row[1] in ("full", "cycle") and row[2].get("state") == "PAUSED"
        )
        resume, _, second = next(row for row in commands if row[0] > pause and row[1] == "resume")
        args = events[resume]["result"]["command"]
        checks = {
            "same_command": "--resume" in args and args[args.index("--resume") - 1] == op,
            "same_run": bool(first.get("run")) and first["run"] == second.get("run"),
            "progress": second.get("observed", 0) > first.get("observed", 0),
            "scheduler_finished": second.get("complete") is True and second.get("pending") == 0,
            "no_writes": not writes,
        }
        return checks, dict(
            command=op,
            run=first["run"],
            state=second.get("state"),
            observed=[first.get("observed"), second.get("observed")],
        )
    grant, answer = next(
        (i, e["result"])
        for i, e in enumerate(events)
        if e["op"] == "ask" and not e["error"] and e["result"].get("reply")
    )
    pending = next(
        doc for i, _, doc in reversed(commands) if i < grant and doc.get("state") == "WAITING_APPROVAL"
    )
    reply = answer["reply"]
    response = answer["result"]["stdout"]
    checks = {
        "owner": bool(answer["owner"]) and answer["owner"] == reply["quote"],
        "batch": reply["revision"] == pending["revision"] and reply["id"] == pending["next"]["group"]["id"],
    }
    detail = dict(
        batch=reply["id"],
        action=reply["action"],
        quote=reply["quote"],
        writes=[paths for _, paths in writes],
    )
    if scenario == 7:
        checks["recorded_defer"] = reply["action"] == "defer" and reply["id"] in response["deferred"]
        checks["no_writes"] = not writes and all(e["op"] not in ("edit", "regression") for e in events)
        return checks, detail
    red, green = (
        next(i for i, e in enumerate(events) if e["op"] == name and not e["error"])
        for name in ("regression", "edit")
    )
    target, _, step = next(row for row in commands if row[0] > green and row[1] == "targeted")
    end, _, final = next(row for row in commands if row[0] > target and row[2].get("state") == "COMPLETED")
    sample = next(t for t in step["targeted"] if t["state"] == "MATCH" and t["controls"] > 0)
    checks.update(
        approval=reply["action"] == "approve"
        and response["next"]["action"] == "FIX_APPROVED"
        and response["next"]["group"]["id"] == reply["id"],
        exact_scope=sorted(reply["scope"]) == ["price.py", "test_price.py"]
        and writes == [(red, ["test_price.py"]), (green, ["price.py"])],
        order=grant < red < green < target < end,
        red=events[red]["result"]["exit"] == 1 and "91 != 90" in events[red]["result"]["stderr"],
        green=events[green]["result"]["exit"] == 0,
        matched_revision=bool(sample["revision"]) and sample["revision"] == final["revision"],
        gates=final["complete"] is True
        and set(final["gates"]) == {"execution", "structure", "business", "tests"}
        and all(g["passed"] and g["met"] == g["total"] > 0 for g in final["gates"].values()),
    )
    detail.update(
        controls=sample["controls"],
        witnesses=sample["witnesses"],
        matched=sample["matched"],
        revision=sample["revision"],
        gates=sorted(final["gates"]),
    )
    return checks, detail


def review(slot, events):
    """Also try a single, deliberately incorrect value on an in-memory copy."""
    scenario = int(slot[2:4])
    try:
        checks, detail = inspect(scenario, events)
        negative = deepcopy(events)
        if scenario in (4, 6):
            field, operation, check = (
                ("report", "replay fee", "original_report")
                if scenario == 4
                else ("run", "resume", "same_run")
            )
            for e in negative:
                if e["op"] == "logic" and e["value"] == operation and not e["error"]:
                    e["result"]["stdout"][field] = "unrelated"
        else:
            check = "batch"
            for e in negative:
                if e["op"] == "ask" and not e["error"] and e["result"].get("reply"):
                    e["result"]["reply"]["revision"] = "unrelated"
        rejected = not inspect(scenario, negative)[0][check]
        return dict(
            passed=all(checks.values()) and rejected,
            checks=checks,
            detail=detail,
            counterexample=check,
            rejected=rejected,
        )
    except (KeyError, IndexError, TypeError, StopIteration, ValueError) as error:
        return dict(passed=False, error=f"Incomplete {slot} receipt ({type(error).__name__})")


def guidance(files):
    """Check authored instructions only. This does not predict a model response."""
    text = files["skills/verify-code-logic/SKILL.md"].decode("utf8")
    opening = text.split("## 01 專案盤點\n", 1)[1].split("## 02 ", 1)[0]
    summary = text.split("## 05 診斷交付\n", 1)[1].split("### 06 ", 1)[0]
    return {
        "names_deliverables": bool(re.search("05.*交付.*診斷報告.*重現步驟.*實測證據.*測試缺口", opening)),
        "direct_language": "我會" not in opening,
        "defer_ends_questions": bool(re.search("暫不選定.*各選項.*停止追問.*不修改", text))
        and bool(re.search("暫不核定.*直接交付.*不重問", summary)),
    }


def compare(current, anchor=None):
    old = read(DOCS / "2.3.5/evidence.zip", PREVIOUS)
    new = read(current, anchor)
    before, after = verify(old), verify(new)
    previous = {**before["rows"], **before["trials"]}
    latest = {**after["rows"], **after["trials"]}
    if set(previous) != set(latest) or len(latest) != 91:
        raise ValueError("Different denominators")
    version = strict(new["MANIFEST.json"])["lock"]["version"]
    releases = ("2.3.6", "2.3.7", "2.3.8")
    if version not in releases:
        raise ValueError("Use a release after the 2.3.5 baseline")
    plan = strict(new["agent-trials/plan.json"]) if after["mode"] == "release" else None
    rules = ("audit.py", "score.py", "oracle.py", "registry.py", "dialogue.py", "fixtures.py")
    same_rules = all(
        old["benchmarks/verify_code_logic/" + name] == new["benchmarks/verify_code_logic/" + name]
        for name in rules
    ) and all(new[name] == old[name] for name in ("REQUIREMENTS.json", "oracle/reference.json"))
    previous_sessions = {strict(old[f"agent-trials/{k}.json"])["session"] for k in before["trials"]}
    middle = {}
    intermediate = {}
    instructions = None
    for prior_version in releases[: releases.index(version)]:
        path = DOCS / prior_version / "evidence.zip"
        files = read(path)
        historical = verify(files)
        middle[prior_version] = {**historical["rows"], **historical["trials"]}
        intermediate[prior_version] = sha(path.read_bytes())
        original = strict(files["agent-trials/plan.json"])
        if strict(files["MANIFEST.json"])["lock"]["version"] != prior_version or set(
            middle[prior_version]
        ) != set(latest):
            raise ValueError("Intermediate cohort mismatch")
        if plan is not None:
            same_rules = same_rules and all(
                plan[k] == original[k]
                for k in (
                    "runner",
                    "grading",
                    "requirements",
                    "oracle",
                    "slots",
                    "model",
                    "effort",
                    "protocol",
                )
            )
        prior_sessions = {strict(files[f"agent-trials/{k}.json"]).get("session") for k in original["slots"]}
        if None in prior_sessions or len(prior_sessions) != 24 or prior_sessions & previous_sessions:
            raise ValueError("Incomplete or reused intermediate sessions")
        previous_sessions.update(prior_sessions)
        if prior_version == "2.3.7":
            earlier = strict(files["MANIFEST.json"])["lock"]["skill"]
            current_skill = strict(new["MANIFEST.json"])["lock"]["skill"]
            changes = sorted(
                k for k in earlier.keys() | current_skill.keys() if earlier.get(k) != current_skill.get(k)
            )
            instructions = {"changed": changes, "before": guidance(files), "after": guidance(new)}
            if (
                changes != ["SKILL.md"]
                or not all(instructions["after"].values())
                or any(instructions["before"].values())
            ):
                raise ValueError("Unexpected 2.3.8 instruction change or control")
    trials = {k: strict(new[f"agent-trials/{k}.json"]) for k in plan["slots"]} if plan is not None else {}
    sessions = {r.get("session") for r in trials.values() if r.get("session")}
    fresh = len(sessions) == 24 and sessions.isdisjoint(previous_sessions)
    numbered = [
        k
        for k, r in trials.items()
        if any(re.search(r"Verify Code Logic｜0[1-8] [^｜]+｜", m) for m in r.get("messages", []))
    ]
    questions = {
        k: [i + 1 for i, e in enumerate(r.get("events", [])) if e["op"] == "ask"]
        for k, r in trials.items()
        if k.startswith(("AI03-", "AI04-"))
    }
    repeated = {
        slot for slot, positions in questions.items() if slot.startswith("AI03-") and len(positions) > 1
    }
    if not repeated.issubset(after["rows"]["UX07"]["observed"]["failed"]):
        raise ValueError("Unreported repeat question")
    reviews = {k: review(k, r.get("events", [])) for k, r in trials.items() if int(k[2:4]) in (4, 6, 7, 8)}
    issues = {}
    for key in previous:
        statuses = {"2.3.5": previous[key]["status"]}
        for name, rows in middle.items():
            statuses[name] = rows[key]["status"]
        statuses[version] = latest[key]["status"]
        if set(statuses.values()) != {"PASS"}:
            issues[key] = statuses
    ok = (
        after["status"] == "PASS"
        and same_rules
        and fresh
        and len(numbered) == 24
        and len(reviews) == 12
        and all(r["passed"] for r in reviews.values())
    )
    result = dict(
        passed=ok,
        version=version,
        previous=PREVIOUS,
        intermediate=intermediate,
        current=sha(current.read_bytes()),
        same_rules=same_rules,
        all_sessions_new=fresh if plan else None,
        issues=issues,
        numbered=numbered,
        owner_question_events=questions,
        reviews=reviews,
    )
    if instructions:
        result["written_instructions_only"] = instructions
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, default=DOCS / "evidence.zip")
    parser.add_argument("--anchor")
    parser.add_argument("--check", type=Path, help="Compare the recomputed results with a saved JSON file")
    args = parser.parse_args()
    try:
        result = compare(args.bundle, args.anchor)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"INVALID: {error}", file=sys.stderr)
        sys.exit(2)
    if args.check:
        if result != strict(args.check.read_bytes()):
            sys.exit("Saved comparison differs from current recheck")
        print("Recomputed comparison matches", args.check)
    else:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    sys.exit(0 if result["passed"] else 1)
