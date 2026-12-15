"""Run from the target project or local group directory. Status never executes case code."""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

from delivery import (append, archive, archived, check_task_changes, human, journal, last,
                      receipts, review, run_product)
from planning import initialize, readiness, render
from reconcile import read_json, require, text
from report import encode, file_hash, write
from verify import existing, fingerprint, generated_hash, current_hash, evidence_files
from workspace import child, delta, hash_object, identifier, load, matches, snapshot


def signature(work, ledger):
    # Product sources may change during implementation, the model and plan may not.
    require(not child(work, "verification/.publish-pending.json").exists(),
            "規格發布中斷，請先恢復驗證結果")
    inputs = {k: v for k, v in fingerprint(work, ledger).items() if not k.startswith("source/")}
    for name in ("context.md", "plan.json", "verification/results.json", "development-spec.md",
                 "verification/counterexamples.json"):
        inputs[name] = file_hash(child(work, name))
    inputs["proofs"] = evidence_files(work, ledger)[1]
    for f in sorted(HERE.glob("*.py")):
        inputs["tool/" + f.name] = file_hash(f)
    return hash_object(inputs)


def finish_publication(work, events):
    pending = child(work, ".plan-pending.json")
    item = read_json(pending)
    require(item["event"] in ("plan", "plan-review"), "無效的暫存事件")
    file = child(work, "PLAN.md")
    data = item["text"].encode("utf-8")
    target = generated_hash(data)
    require(current_hash(file) in (item["before"], target), "中斷後 PLAN.md 有額外變更")
    previous = events[-1] if events else {}
    if previous.get("digest") == item["previous"]:
        write(file, data)
        append(work, events, item["event"], document=target, **item["details"])
    else:
        require(previous.get("document") == target and previous["previous"] == item["previous"]
                and current_hash(file) == target, "中斷後歷程有額外變更")
    pending.unlink()
    return events[-1]


def publish_plan(work, events, plan, ledger, report, revision, verdict, link=None, **details):
    file = child(work, "PLAN.md")
    previous = next((e for e in reversed(events) if "document" in e), None)
    require(not file.exists() or previous and previous["document"] == current_hash(file),
            "PLAN.md 有人工修改，請先保存並合併至輸入再重跑")
    document = render(work, plan, ledger, report, revision, verdict, link)
    details.update(revision=revision)
    if link:
        details.update(proof=link, verdict=verdict)
    marker = child(work, ".plan-pending.json")
    require(not marker.exists(), "請先恢復中斷的計畫發布")
    write(marker, encode(dict(before=current_hash(file), previous=events[-1]["digest"] if events else None,
                              text=document.decode("utf-8"), event="plan-review" if link else "plan",
                              details=details)))
    return finish_publication(work, events)


def initial_product(work, events, plan, base):
    """Retain original task paths when replanning work already in progress."""
    start = last(events, "begin")
    if not start:
        return base
    old = archived(work, last(events, "plan", revision=start["revision"])["frozen"])
    origin = old.get("origin", old["base"])
    original_paths = {r["id"]: r["path"] for r in old["plan"]["repos"]}
    result = {k: dict(files) for k, files in base.items()}
    for repo in plan["repos"]:
        key = repo["id"]
        if repo["mode"] != "change" or original_paths.get(key) != repo["path"]:
            continue
        def scopes(p):
            return [s for t in p["tasks"] if t["repo"] == key for s in t["paths"]]
        previous, current = scopes(old["plan"]), scopes(plan)
        for path in origin[key].keys() | base[key].keys():
            if matches(path, previous) and matches(path, current):
                if path in origin[key]:
                    result[key][path] = origin[key][path]
                else:
                    result[key].pop(path, None)
    return result


def make_plan(work, events, plan, ledger, roots):
    report = existing(work)
    pending, blockers = readiness(ledger, report)
    base = snapshot(roots)
    stamp = signature(work, ledger)
    record = dict(inputs=stamp, base=base, origin=initial_product(work, events, plan, base),
                  plan=plan, ledger=ledger, report=report,
                  context=(work/"context.md").read_text("utf-8-sig"))
    rev = hash_object(record)
    previous = last(events, "plan")
    if previous and previous["revision"] == rev:
        require(not last(events, "begin", revision=rev), "本版已開工，請由 status 續接")
        require(existing(work) == report, "驗證結果變動")
        return
    frozen = archive(work, "evidence", record)
    require(existing(work) == report and signature(work, ledger) == stamp, "規劃中輸入已變動")
    publish_plan(work, events, plan, ledger, report, rev, "BLOCKED" if blockers else "PENDING",
                 frozen=frozen, pending=pending, blockers=blockers)


def result(phase, state, **details):
    return dict(phase=phase, state=state, **details)


def workflow(root, args):
    work = child(root, "docs/specs/" + identifier(args.work))
    op = args.command
    if op in ("init", "example"):
        initialize(work, args.title or args.work, args.kind, op == "example")
        return result("specification" if op == "example" else "discovery", "DRAFT", work=str(work))
    require(work.is_dir(), "找不到工作目錄")
    events = journal(work)
    if child(work, ".plan-pending.json").exists():
        require(op in ("plan", "review-plan"), "計畫發布中斷，請用 plan 恢復")
        finish_publication(work, events)
        op = "status"
    first = last(events, "plan")
    active = bool(first and last(events[events.index(first):], "begin"))
    if op == "preflight":
        require(not active, "已開工，請改用產品測試或由 Agent 重新規劃")
        require(read_json(child(work, "plan.json")).get("version") == 1
                and child(work, "context.md").is_file()
                and child(work, "verification/ledger.json").is_file(), "僅能驗證 Harness v1 工作")
        return result("specification", "READY")
    if op == "status" and not first:
        draft = read_json(child(work, "verification/ledger.json"))
        if draft.get("questions") or not draft.get("requirements"):
            return result("discovery", "DRAFT", questions=draft.get("questions", []))
        if not text(child(work, "context.md").read_text("utf-8-sig")):
            return result("context-engineering", "DRAFT")
        if not (work / "verification/results.json").is_file():
            return result("specification", "UNVERIFIED")
        report = existing(work)
        if report["status"] == "FAILED":
            return result("specification", "FAILED", verification=report["status"])
        _, blockers = readiness(draft, report)
        if blockers:
            return result("specification", "BLOCKED", verification=report["status"], blockers=blockers)
        draft_plan = read_json(child(work, "plan.json"))
        if not text(draft.get("design")) or not text(draft_plan.get("interfaces")):
            return result("architecture", "DRAFT")
        return result("planning", "DRAFT", verification=report["status"])
    plan, ledger, roots = load(work, started=active and op != "plan")
    if op == "plan":
        make_plan(work, events, plan, ledger, roots)
        first = last(events, "plan")
        op = "status"
    require(first, "請先執行規格驗證和 plan")
    rev = first["revision"]
    frozen = archived(work, first["frozen"])
    require(hash_object(frozen) == rev and signature(work, ledger) == frozen["inputs"],
            "規格、工具、上下文或計畫輸入有變動，請複驗並重新規劃")
    current = events[events.index(first):]
    reviewed = last(current, "plan-review")
    doc = child(work, "PLAN.md")
    require(current_hash(doc) == (reviewed or first)["document"], "PLAN.md 已修改或缺失")
    if reviewed:
        archived(work, reviewed["proof"])
    before = frozen["base"]
    after = snapshot(roots)
    start = last(current, "begin")
    reqs = {r["id"] for r in ledger["requirements"]}
    acs = {a["id"] for a in ledger["acceptance"]}
    tasks = {t["id"] for t in plan["tasks"]}
    checks = {c["id"]: c for c in plan["checks"]}
    require(len(reqs | acs | tasks | checks.keys()) == len(reqs)+len(acs)+len(tasks)+len(checks),
            "需求、驗收、任務、檢查編號須互異")
    if not start:
        require(before == after, "產品基準已改變，回到 context-engineering 重新規劃")
        report = existing(work)
        pending, blockers = readiness(ledger, report)
        if blockers:
            require(op == "status", "規格有阻擋問題")
            return result("discovery" if ledger["questions"] else "specification",
                          "BLOCKED", blockers=blockers, revision=rev)
        if op == "review-plan":
            verdict, link = review(work, current, args.file, "plan-review", rev, reqs | acs | tasks)
            reviewed = publish_plan(work, events, plan, ledger, report, rev, verdict, link)
            op = "status"
        ready = reviewed and reviewed["verdict"] == "PASS"
        if op == "status":
            return result("plan-review", "READY" if ready else (reviewed or {}).get("verdict", "PENDING"),
                          revision=rev, pending=pending, specification=report["status"])
        require(op == "begin" and ready and text(args.request), "必須先取得本版審查通過與明確實作指示")
        require(args.revision == rev, "實作版本不符")
        append(work, events, "begin", revision=rev, request=args.request)
        return result("implementation", "STARTED", revision=rev)
    require(op not in ("review-plan", "begin"), "本版已開工")
    changes = delta(plan, frozen["origin"], after)
    for name, saved in frozen["report"]["inputs"].items():
        if not name.startswith("source/"):
            continue
        source = (work / name[7:]).resolve()
        if not any(source.is_relative_to(roots[k]) and source.relative_to(roots[k]).as_posix()
                   in changes[k] for k in roots):
            require(file_hash(source) == saved, "庫外來源已變動，請重查上下文")
    subject = hash_object([rev, after])
    details = dict(subject=subject, revision=rev, changes=changes)
    if op == "test":
        selected = [c for c in checks.values() if c["kind"] == "auto" and
                    (not args.only or args.only == c["id"])]
        require(selected, "沒有符合的自動檢查")
        for c in selected:
            info = run_product(c, roots[c["repo"]])
            if snapshot(roots) != after or signature(work, ledger) != frozen["inputs"]:
                info.update(result="UNVERIFIED", reason="測試中輸入變動")
            proof = archive(work, "evidence", dict(subject=subject, id=c["id"], **info))
            append(work, events, "check", check=c["id"], subject=subject, proof=proof)
            if info["result"] == "UNVERIFIED":
                break
        op = "status"
    if op == "observe":
        data = human(work, args.file, checks, subject)
        proof = archive(work, "evidence", data)
        append(work, events, "check", check=data["id"], subject=subject, proof=proof)
        op = "status"
    current = events[events.index(first):]
    missing, failed, evidence = receipts(work, current, subject, checks)
    undone = check_task_changes(plan, changes)
    details.update(missing=missing, failed=failed, no_changes=undone)
    if missing or failed or undone:
        require(op == "status", "任務或驗收證據未完成")
        return result("implementation" if undone else "verification",
                      "FAILED" if failed else "UNVERIFIED", **details)
    # Each execution produces a new evidence set, even on the same worktree.
    review_id = hash_object([subject, evidence])
    details.update(review_subject=review_id)
    if op == "review-implementation":
        verdict, link = review(work, current, args.file, "implementation-review", review_id,
                               reqs | acs | tasks | checks.keys())
        append(work, events, "implementation-review", subject=review_id, proof=link, verdict=verdict)
        op = "status"
    reviewed = last(events[events.index(first):], "implementation-review", subject=review_id)
    if reviewed:
        archived(work, reviewed["proof"])
    if not reviewed or reviewed["verdict"] != "PASS":
        require(op == "status", "需要實作審查通過")
        return result("implementation-review", (reviewed or {}).get("verdict", "PENDING"), **details)
    accepted = last(events, "accept", review=reviewed["digest"])
    if op == "accept" and not accepted:
        require(snapshot(roots) == after, "產品已變更")
        accepted = append(work, events, "accept", subject=subject, review=reviewed["digest"])
    if not accepted:
        require(op == "status", "請先完成驗收")
        return result("acceptance", "READY", **details)
    if op == "retro":
        path = child(work, "retrospective.md")
        require(text(path.read_text("utf-8-sig")), "請完成回顧紀錄")
        append(work, events, "retrospective", accepted=accepted["digest"], report=file_hash(path))
    retro = last(events, "retrospective", accepted=accepted["digest"])
    if retro and file_hash(child(work, "retrospective.md")) == retro["report"]:
        return result("retrospective", "COMPLETE", **details)
    return result("retrospective", "ACCEPTED", **details)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    verbs = parser.add_subparsers(dest="command", required=True)
    for name in ("init", "example", "status", "preflight", "plan", "review-plan", "begin", "test",
                 "observe", "review-implementation", "accept", "retro"):
        p = verbs.add_parser(name)
        p.add_argument("work", help="工作代號，工作區根目錄下的 docs/specs/<id>")
        if name in ("init", "example"):
            p.add_argument("--kind", choices=("feature", "refactor", "bugfix"), default="feature")
            p.add_argument("--title")
        elif name in ("review-plan", "review-implementation", "observe"):
            p.add_argument("--file", required=True, help="相對於本工作目錄的紀錄")
        elif name == "begin":
            p.add_argument("--request", required=True)
            p.add_argument("--revision", required=True)
        elif name == "test":
            p.add_argument("--only")
    args = parser.parse_args()
    try:
        data = workflow(Path.cwd().resolve(), args)
    except (ValueError, OSError, AttributeError, TypeError, KeyError, RuntimeError, re.error,
            subprocess.SubprocessError) as ex:
        data = result("recheck", "BLOCKED", reason=str(ex))
    sys.stdout.buffer.write(encode(data))
    if data["state"] in ("FAILED", "FAIL"):
        return 1
    if data["state"] == "BLOCKED" or (args.command == "test" and data["state"] == "UNVERIFIED"):
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
