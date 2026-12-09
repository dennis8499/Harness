"""Replay the archived POC in fresh local Git repositories."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from poc.lab import HERE, apply_changes, create, draft, inject_wire_drift, save_json
from workflow import authentic, history, load_plan, read_json, record, run_check, save_plan, status
from worktree import inventory, snapshot


EVIDENCE = HERE / "evidence"


def expect(condition, message):
    if not condition:
        raise ValueError(message)


def restore_work(root, archive, work_id):
    work = root / "work" / work_id
    shutil.copytree(EVIDENCE / "runs" / archive, work)
    plan, sha = load_plan(work)
    events = history(work)
    for ev in events:
        expect(authentic(work, ev), f"{archive}: source for {ev['id']} is missing or changed")
        expect(ev["plan"] == sha or (ev["kind"] == "discovery" and ev["plan"] is None),
               f"{archive}: event points to a different plan")
    return work, plan


def check(work, name, expected="PASS", phase="verification"):
    ev = run_check(work, name, phase, "offline-replay")
    receipt = read_json(work / ev["source"]["path"])
    expect(ev["result"] == expected, f"{name}: expected {expected}; {ev['result']} {receipt}")
    return {"check": name, "result": ev["result"], "exit": receipt["exit"],
            "stdout": receipt["stdout"].strip(), "tests": receipt["count"]}


def replay_round(where, label):
    root = create(where / label)
    second = label == "round-2"
    if second:
        apply_changes(root, "round-1", commit=True)
    work, plan = restore_work(root, label, label)
    failing = "warehouses" if second else "single"
    red = check(work, failing, "FAIL", "red")
    expect(("different-warehouse-same-id" if second else "same-id") in red["stdout"],
           f"{label}: did not reproduce the expected behavioral assertion")
    apply_changes(root, label)
    saved = status(work)
    expect(saved["delivery"] == "PASS", f"archived delivery {label}: {saved}")
    greens = [check(work, c["id"]) for c in plan["checks"]]
    final = status(work)
    expect(final["delivery"] == "PASS" and final["snapshot"] == saved["snapshot"], str(final))
    return {"delivery": final["delivery"], "snapshot": final["snapshot"], "red": red,
            "checks": greens, "retro": final.get("retro"), "next_work": final.get("next_work"),
            "adoption": final.get("adoption")}


def replay_control(where):
    root = create(where / "contract-control")
    apply_changes(root, "round-1")
    work, plan = restore_work(root, "contract-control", "round-1")
    entrypoint = root / "stock-events" / "events.py"
    corrected = entrypoint.read_bytes()
    inject_wire_drift(root)
    checks = [check(work, c["id"], "FAIL" if c["id"] == "single" else "PASS") for c in plan["checks"]]
    broken = status(work)
    expect(broken["delivery"] == "FAIL" and broken["findings"], f"control missed: {broken}")
    entrypoint.write_bytes(corrected)
    for c in plan["checks"]:
        check(work, c["id"])
    fixed = status(work)
    expect(fixed["delivery"] == "PASS" and not fixed["findings"], f"repair incomplete: {fixed}")
    with entrypoint.open("ab") as stream:
        stream.write(b"\n# later local edit\n")
    stale = status(work)
    expect(stale["delivery"] == "BLOCKED", f"stale acceptance reused: {stale}")
    return {"broken": broken["delivery"], "checks": checks, "finding": broken["findings"],
            "repaired": fixed["delivery"], "after_later_edit": stale["delivery"]}


def other_workspaces(where):
    standalone = where / "standalone" / "stock-report"
    shutil.copytree(where / "round-1" / "stock-report", standalone)
    work = standalone / "work" / "empty"
    spec = draft("empty", single=True)
    spec["repos"][0]["path"] = "../.."
    first = save_plan(work, spec)
    (work / "receipts").mkdir()
    shutil.copyfile(EVIDENCE / "authorization.md", work / "receipts" / "authorization.md")
    record(work, {"kind": "approval", "actor": "workspace-user", "decision": "approved",
                  "plan": first["plan"], "source": "receipts/authorization.md"})
    empty = check(work, "empty")
    plan, _ = load_plan(work)
    expect(snapshot(plan, work)["id"] == first["snapshot"], "evidence invalidated the product snapshot")
    (standalone / "new-config.json").write_bytes(b"{}")
    stale = status(work)
    expect(stale["delivery"] == "BLOCKED" and stale["snapshot"] != first["snapshot"],
           "new untracked product file did not invalidate the snapshot")
    missing = where / "missing-consumer"
    shutil.copytree(where / "round-2" / "stock-events", missing / "stock-events")
    gap_work, _ = restore_work(missing, "round-2", "round-2")
    producer = check(gap_work, "stock-events-unit")
    gap = status(gap_work)
    expect(gap["delivery"] == "BLOCKED" and any("single [business]" in i and "stock-report" in i
           for i in gap["issues"]), f"missing consumer not explained: {gap}")
    expect(not any(i.startswith("stock-events-unit [") for i in gap["issues"]),
           "an independently verifiable producer check was incorrectly blocked")
    return {"single_repo_count": len(inventory(standalone)), "empty": empty, "evidence_only": "stable",
            "available_producer": producer,
            "untracked_input": stale["delivery"], "missing_consumer": gap["delivery"], "issues": gap["issues"]}


def score_trials():
    directory = EVIDENCE / "evaluation"
    mapping = read_json(directory / "conditions.json")
    grading = read_json(directory / "grading.json")
    grades = grading["results"]
    pairs = {}
    def sum_hash(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    assignments = read_json(directory / "assignment.json")
    expect(len(assignments) == len(mapping) and all(
        {key: item[key] for key in original} == original
        for original, item in zip(assignments, mapping)), "trial assignments changed")
    seal = directory / "sealed" / "SHA256SUMS"
    expect(sum_hash(seal) == "72d3d5a67c255b2fa711a1c52c1bdae347c48cb8101df28560b3f13c98dd2689",
           "held-out case seal mismatch")
    expect(grading["oracle_sha256"] == sum_hash(seal.parent / "oracle.json"), "grading oracle changed")
    for line in seal.read_text(encoding="utf-8-sig").splitlines():
        expected, name = line.split(maxsplit=1)
        expect(sum_hash(seal.parent / name.lstrip("*")) == expected, "sealed case content changed")
    labels = [entry["trial"] for entry in mapping]
    expect(len(labels) == len(set(labels)) == 6 and set(labels) == set(grades), "six distinct grades required")
    for item in mapping:
        label, variant = item["trial"], item["variant"]
        grade = grades[label]
        expect(variant in {"baseline", "candidate"}, "unknown trial condition")
        expect(grade["plan_sha256"] == item["plan_sha256"] == sum_hash(directory / "plans" / (label + ".md")),
               f"{label} plan changed")
        expect(item["skill_sha256"] == sum_hash(directory / (variant + ".md")), f"{label} skill changed")
        expect(type(grade["detect"]) is bool and type(grade["control"]) is bool and grade["reason"].strip(),
               f"{label} missing independent grade")
        pair = pairs.setdefault(item["pair"], {})
        expect(variant not in pair, "repeated condition")
        pair[variant] = grade
    expect(set(pairs) == {1, 2, 3} and all(set(p) == {"baseline", "candidate"} for p in pairs.values()),
           "three complete pairs required")
    gains = sum(not p["baseline"]["detect"] and p["candidate"]["detect"] for p in pairs.values())
    losses = sum(p["baseline"]["detect"] and not p["candidate"]["detect"] for p in pairs.values())
    controls = all(g["control"] for g in grades.values())
    if losses or not all(p["candidate"]["control"] for p in pairs.values()):
        outcome = "regression"
    elif gains >= 2 and controls:
        outcome = "improvement-on-this-POC"
    elif all((p["baseline"]["detect"], p["baseline"]["control"]) ==
             (p["candidate"]["detect"], p["candidate"]["control"]) for p in pairs.values()):
        outcome = "unchanged"
    else:
        outcome = "improvement-not-demonstrated"
    return {"gain_pairs": gains, "loss_pairs": losses, "controls_pass": controls, "outcome": outcome}


def replay(where):
    r1 = replay_round(where, "round-1")
    r2 = replay_round(where, "round-2")
    expect(r1["next_work"] == "round-2" and r2["retro"] in {"keep", "declined", "project", "candidate"},
           "missing retrospective follow-through")
    second_plan, _ = load_plan(where / "round-2" / "work" / "round-2")
    expect(second_plan.get("previous_work") == "round-1" and "warehouse" in second_plan["acs"],
           "round 2 did not carry the planned acceptance change")
    report = {"round-1": r1, "round-2": r2, "independent_control": replay_control(where),
              "other_workspaces": other_workspaces(where), "evaluation": score_trials(),
              "workflow": "PASS"}
    save_json(where / "report.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="new directory to retain the reconstructed repositories and report")
    args = parser.parse_args()
    try:
        if args.output:
            where = args.output.resolve()
            where.mkdir(parents=True, exist_ok=False)
            report = replay(where)
        else:
            with tempfile.TemporaryDirectory(prefix="skills-replay-") as temp:
                report = replay(Path(temp))
        print(json.dumps(report, ensure_ascii=True, indent=2))
        return 0
    except (OSError, ValueError, KeyError) as exc:
        print(json.dumps({"workflow": "BLOCKED", "error": str(exc)}, ensure_ascii=True), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
