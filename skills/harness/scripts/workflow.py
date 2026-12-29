"""Run from the target project or local group directory. Status never executes case code."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import baseline
import architecture
import changes as code_changes
import code_map
import test_protection
import tdd
import challenges
import tracing
import handoff
import verified_cases
import scope as observations
import development
import design_docs
import intake
import independent
import inquiry
import diagnostics
import scaffold
import glossary
import gate
import guards
import static_checks
import layout
import phase_evidence as phases
import insights
import preflight
import plan_checks
import replan
import review_groups
import traceability
from delivery import (final_proofs, append, archive, archived, check_task_changes, review_proofs, human, journal, last,
                      receipts, review, run_product, start_authorization, test_runs)
from planning import initialize, readiness, render
from reconcile import read_json, require, text
from report import encode, file_hash, write
from verify import existing, fingerprint, generated_hash, current_hash, evidence_files
from workspace import require_v7, SNAPSHOT_VERSION, child, coverage_ids, delta, hash_object, identifier, load, rows, snapshot


def input_hashes(work, ledger):
    # Product sources may change during implementation, the model and plan may not.
    require(not child(work, "verification/.publish-pending.json").exists(),
            "規格發布中斷，請先恢復驗證結果")
    inputs = {k: v for k, v in fingerprint(work, ledger).items() if not k.startswith("source/")}
    for name in ("context.md", "plan.json", "verification/results.json", "development-spec.md",
                 "verification/counterexamples.json"):
        inputs[name] = file_hash(child(work, name))
    for name in ("scenarios.feature", "scenarios.json"):
        inputs["verification/" + name] = current_hash(child(work,"verification/"+name))
    inputs["proofs"] = evidence_files(work, ledger)[1]
    if child(work,phases.POLICY).is_file():
        inputs[phases.POLICY] = file_hash(child(work,phases.POLICY))
    for f in sorted(HERE.glob("*.py")):
        inputs["tool/" + f.name] = file_hash(f)
    return inputs


def signature(work, ledger):
    return hash_object(input_hashes(work, ledger))


def finish_publication(work, events):
    pending = child(work, ".plan-pending.json")
    item = read_json(pending)
    require(item["event"] in ("plan", "plan-review"), "無效的暫存事件")
    outputs = item.get("outputs") or {"PLAN.md": item}
    bdd = {"PLAN.md", "scenarios.json", "scenarios.feature"}
    require(set(outputs) == bdd | development.FILES | {"GLOSSARY.md"},
            "無效的計畫發布清單")
    targets = {name: generated_hash(info["text"].encode()) for name, info in outputs.items()}
    for name, info in outputs.items():
        require(current_hash(child(work, name)) in (info["before"], targets[name]), f"中斷後 {name} 有額外變更")
    previous = events[-1] if events else {}
    if previous.get("digest") == item["previous"]:
        for name, info in outputs.items():
            file = child(work, name)
            require(current_hash(file) in (info["before"], targets[name]), f"發布期間 {name} 已改變")
            write(file, info["text"].encode())
        require(all(current_hash(child(work, n)) == h for n, h in targets.items()), "交接產物發布不完整")
        append(work, events, item["event"], document=targets["PLAN.md"], documents=targets, **item["details"])
    else:
        require(previous.get("documents", {"PLAN.md": previous.get("document")}) == targets
                and previous["previous"] == item["previous"]
                and all(current_hash(child(work, n)) == h for n, h in targets.items()),
                "中斷後歷程有額外變更")
    pending.unlink()
    return events[-1]


def documents_for(work, plan, ledger, report, revision, verdict, link, baselines, *, publish=False, scope=None):
    data, documents = None, {}
    if plan["version"] >= 2:
        data = handoff.manifest(plan, ledger, report, revision, readiness(ledger, report)[0])
        if report.get("verified_cases"):
            documents = handoff.artifacts(ledger, data)
            verified_cases.confirm_plan(ledger, report, data, documents)
            if publish:
                handoff.check_feature(work, documents["scenarios.feature"], data)
        else:
            require(verdict == "BLOCKED", "缺少已驗證的需求案例")
            data["status"] = "BLOCKED"
            documents = {"scenarios.json": encode(data),
                         "scenarios.feature": "# BLOCKED 需求驗證尚未通過，沒有可執行的情境。\n".encode()}
        if plan["version"] == 7:
            view = next(r["language"] for r in report["checks"] if r["engine"] == "semantics")
            documents["GLOSSARY.md"] = glossary.markdown(ledger, view).encode()
            documents.update(design_docs.artifacts(plan, ledger, report, data, verdict, link))
    documents["PLAN.md"] = render(work, plan, ledger, report, revision, verdict, link,
                                  data=data, baselines=baselines, scope=scope)
    return documents


def publish_plan(work, events, plan, ledger, report, revision, verdict, link=None, *, baselines=None, scope=None, **details):
    previous = next((e for e in reversed(events) if "document" in e), None)
    documents = documents_for(work, plan, ledger, report, revision, verdict, link, baselines,
                              publish=True, scope=scope)
    recorded = previous.get("documents", {"PLAN.md": previous["document"]}) if previous else {}
    outputs = {}
    for name, content in documents.items():
        before = current_hash(child(work, name))
        require(before is None or recorded.get(name) == before, f"{name} 有人工修改，請先保存並合併至輸入再重跑")
        outputs[name] = dict(before=before, text=content.decode())
    details.update(revision=revision)
    if link:
        details.update(proof=link, verdict=verdict)
    marker = child(work, ".plan-pending.json")
    require(not marker.exists(), "請先恢復中斷的計畫發布")
    write(marker, encode(dict(outputs=outputs, previous=events[-1]["digest"] if events else None,
                              event="plan-review" if link else "plan",
                              details=details)))
    return finish_publication(work, events)


def make_plan(work, events, plan, ledger, roots, *, proposal=None):
    problems=[r for r in plan_checks.review(work.parents[2],plan,ledger) if r["level"]=="BLOCKED"]
    require(not problems,"、".join(f"{r['check']} {r['detail']}" for r in problems))
    previous_plan = last(events,"plan")
    if previous_plan:
        require(archived(work,previous_plan["frozen"])["plan"]["guard_base"]==plan["guard_base"],
                "原工作回歸快照不可更換，請以新代號重新核定")
    guard_info = guards.bindings(work, plan)
    require(not guard_info["gaps"], "、".join(guard_info["gaps"]))
    base = snapshot(roots, plan)
    origin, scope, original = base, None, None
    if last(events, "begin"):
        original, scope = replan.compare(work, events, plan, roots, base)
        origin = original["base"]
        problems = replan.blockers(scope)
        require(not problems, "\n".join(problems))
        if proposal is not None:
            require(scope["proposal"] == proposal, "重新規劃輸入有變動，請重新執行 replan")
        else:
            require(not any(i["added_paths"] or i["artifacts"] for i in scope["impact"].values()),
                    "範圍或快照有變動，請先用 replan 檢視差異，再以 replan --apply 發布草稿")
    else:
        require(proposal is None, "尚未開工，請使用 plan")
    report = existing(work)
    pending, blockers = readiness(ledger, report)
    observations.eligible(plan,ledger,pending)
    tdd.validate_plan(plan, ledger)
    inputs = input_hashes(work, ledger)
    stamp = hash_object(inputs)
    record = dict(inputs=stamp, input_hashes=inputs, base=base, snapshot_version=SNAPSHOT_VERSION,
                  origin=origin, guards=guard_info,
                  plan=plan, ledger=ledger, report=report,
                  context=(work/"context.md").read_text("utf-8-sig"))
    if scope:
        record["replan"] = scope
    if original and plan["version"] >= 2:
        # Replanning does not turn newly created source files into pre-existing behaviour.
        baseline.confirm_baselines(work, original)
        record["baselines"] = original["baselines"]
    elif plan["version"] >= 2:
        record["baselines"] = baseline.check_baselines(work, plan, ledger, record["origin"])
    rev = hash_object(record)
    previous = last(events, "plan")
    if previous and previous["revision"] == rev:
        require(not last(events, "begin", revision=rev), "本版已開工，請由 status 續接")
        require(existing(work) == report, "驗證結果變動")
        return
    changeset = traceability.difference(archived(work, previous["frozen"]), plan, ledger) if previous else None
    frozen = archive(work, "evidence", record)
    require(existing(work) == report and signature(work, ledger) == stamp
            and snapshot(roots, plan) == base, "規劃中輸入已變動")
    publish_plan(work, events, plan, ledger, report, rev, "BLOCKED" if blockers else "PENDING",
                  baselines=record.get("baselines"), scope=scope, frozen=frozen, pending=pending,
                  blockers=blockers, changeset=changeset)


def result(phase, state, *, can_begin=False, **details):
    executing = phase in ("implementation", "verification", "implementation-review",
                          "acceptance", "retrospective")
    if phase == "retrospective" and state in ("ACCEPTED","COMPLETE"):
        details.update(observations.describe(details.get("exclusions", [])))
    details.setdefault("can_edit", False)
    return dict(phase=phase, state=state, target="implementation" if executing or can_begin else "plan",
                can_begin=can_begin, **details)


def workflow(root, args):
    op=args.command
    if op=="guide":
        return phases.guide(root,args)
    work=child(root,f"{layout.SPECS}/{identifier(args.work)}") if hasattr(args,"work") else None
    if op in phases.COMMANDS:
        require(work.is_dir(),"找不到工作目錄")
        require(op=="audit" or not phases.paused(work) or
                int(getattr(args,"through",None) or getattr(args,"phase",None) or 11)<=6,"授權已撤銷")
        return phases.execute(work,args)
    mode = None
    if work and op not in ("init","preview","example","member-example","retry-example") and work.is_dir():
        mode=phases.mode(work)
        if mode=="legacy" and (op not in ("status","summary","doctor","trace","gate","preflight","explore")
                               or getattr(args,"write",False)):
            raise ValueError("舊工作只可分析，v7 以前請使用原版，或另建新版工作")
        if mode=="legacy" and op=="gate":
            require_v7(work)
            return gate.response(work.name,args.target,2,reason="LEGACY_READ_ONLY")
        if mode=="legacy" and op in ("status","summary"):
            historical=read_json(child(work,"plan.json"))
            if historical.get("version")==7:
                return result("legacy","READ_ONLY",work=work.name,version=7,verdict="UNVERIFIED",
                              title=historical.get("request","")[:160],next=f"audit {work.name} --explain")
        if mode=="strict":
            if op=="review-statement":
                import review_trust
                return review_trust.statement(work,read_json(child(work,args.file)),args.stage)
            if op=="revoke":
                return phases.withdraw(work,args.quote)
            pause=phases.paused(work)
            if pause and op not in ("baseline","plan","review-plan","explore","follow-up","resolve","doctor","trace"):
                if op=="gate":
                    return gate.response(work.name,args.target,3,reason="AUTHORIZATION_REVOKED")
                events=journal(work)
                first=last(events,"plan")
                if op in ("status","summary"):
                    started=first and last(events[events.index(first):],"begin")
                    phase="implementation" if started else "plan-review" if first else "discovery"
                    return result(phase,"WAITING_DECISION",work=work.name,revision=first and first["revision"],
                                  reason="已撤銷授權",next="須取得本版新的明確實作指示")
                require(op=="authorize" and args.source=="reply","已撤銷授權，請先提供本版明確指示")
                require(first and first["revision"]==args.revision,"授權範圍已變動")
                quote=intake.implementation_instruction(work,"reply",args.quote)
                phases.ensure(work,6)
                append(work,events,"resume-grant",revision=args.revision,quote=quote,revoked=pause["digest"])
                if last(events,"begin",revision=args.revision):
                    return phases.raw_status(work)
            phases.protect(work,args)
    data = _dispatch(root, args)
    if mode=="strict" and op!="gate":
        data=phases.capture(work,args,data)
    if mode=="practice" and op=="gate":
        data["practice"]=True
    # Markdown summarizes the full report itself. A single requested change
    # is already scoped and must retain the original and candidate text.
    if args.command == "trace" and (getattr(args, "format", None) == "markdown" or getattr(args, "change", None)):
        return data
    return diagnostics.compact(data) if getattr(args, "compact", False) else data


def _dispatch(root, args):
    op = args.command
    work = child(root, f"{layout.SPECS}/{identifier(args.work)}")
    if not work.exists():
        layout.check_legacy(root, work.name)
    if op not in ("init", "preview", "example", "member-example", "retry-example"):
        require(work.is_dir(),"找不到工作目錄")
        if op in ("status", "summary"):
            legacy = read_json(child(work, "plan.json"))
            if legacy.get("version") == 6:
                require(read_json(child(work, "verification/ledger.json")).get("version") == 6, "工作版本不一致")
                return result("legacy", "READ_ONLY", can_edit=False, work=work.name, version=6,
                              title=legacy.get("request", "")[:160], next="請用原版續作或另開 v7 工作重新驗證")
        require_v7(work)
        if op == "supplement":
            require(not child(work,".plan-pending.json").exists()
                    and not child(work,"verification/.publish-pending.json").exists(), "請先恢復發布")
            message = sys.stdin.buffer.read().decode("utf-8-sig") if args.request_stdin else ""
            extra = intake.collect(root, message, args.request_file)
            return result("discovery", "DRAFT", work=work.name, **intake.supplement(work,extra),
                          next="重新 explore、核對詞彙及補齊原話對照，再驗證情境與重審")
        if op == "doctor":
            return diagnostics.diagnose(work, getattr(args, "item", None))
        if op == "scaffold":
            return scaffold.proposal(work, getattr(args, "write", False))
        if op == "gate":
            return gate.check(work,args,_workflow)
        if op == "guard":
            return guards.project(work,args,lambda: _workflow(work,argparse.Namespace(command="status",work=work.name)))
        if op == "glossary":
            return glossary.project(work, getattr(args, "apply", None), getattr(args, "quote", None))
        if op in ("plan", "begin", "authorize") or op == "replan" and getattr(args, "apply", None):
            inquiry.require_language(work)
        if op=="resolve":
            return inquiry.resolve(work,args.file)
        if op in ("explore","follow-up"):
            view=inquiry.current(work)
            if op=="follow-up" and getattr(args,"write",False):
                return inquiry.follow_up(work,view)
            return view
    if op == "status" and any(getattr(args, k, False) for k in ("brief", "explain", "compact")):
        mode = "explain" if getattr(args, "explain", False) else "brief"
    elif op in ("review-save","review-check","summary", "review-template", "revision-template", "trace"):
        mode = op
    else:
        return _workflow(work, args)
    before = None
    try:
        before = journal(work)
        status = _workflow(work, argparse.Namespace(command="status", work=args.work))
    except insights.ERRORS as error:
        status = result("recheck", "BLOCKED", reason=str(error))
    if mode in ("review-save","review-check") or (mode=="review-template" and (
            getattr(args,"groups",False) or getattr(args,"group",None))):
        require(before==journal(work),"讀取時工作歷程已變更")
        return review_groups.action(work,status,args)
    if mode == "review-template":
        return insights.review_template(work, status)
    try:
        if mode == "trace":
            change = getattr(args, "change", None)
            if change:
                require(not getattr(args, "write", False) and getattr(args, "format", "json") == "json",
                        "單段檢視只提供本機 JSON，不寫入報告")
                require(change in status.get("change_inventory", {}), "找不到本版差異，請重新執行 trace")
                _, _, roots = load(work, started=True)
                entry = status["change_inventory"][change]
                detail = code_changes.inspect(work, roots, entry, last(before, "begin")["records"])
                require(before == journal(work), "差異讀取期間歷程有變動")
                return dict(state=status["state"], subject=status["subject"], change=change,
                            location=entry, **detail)
            report = tracing.matrix(work,status)
            require(before == journal(work),"讀取期間歷程有變動")
            if getattr(args,"write",False):
                tracing.publish(work,report)
            return report
        data = insights.describe(work, status, "explain" if mode == "revision-template" else mode, input_hashes)
        if mode in ("explain","summary"):
            live = tracing.matrix(work,status)
            data["trace"] = dict(metrics=live["metrics"],gaps=live["gaps"])
            if "guards" in live:
                data["guards"] = live["guards"]
            if mode=="explain":
                data["trace"]["changes"] = live["changes"]
        require(before == journal(work), "讀取中工作歷程已變更，請重新查詢")
    except insights.ERRORS as error:
        reason = status.get("reason", str(error))
        return result("recheck", "BLOCKED", work=work.name, reason=reason, blockers=[reason],
                      message="流程受阻，無法核對本版證據", diagnostic_error=str(error),
                      next="核對工作目錄、輸入及歷程完整性")
    if mode == "revision-template":
        require("revision_changes" in data, "請先發布首版計畫")
        return dict(work=work.name, phase="planning", state="DRAFT", base=data["revision"],
                    changes=data["revision_changes"], changed_inputs=data["changed_inputs"],
                    open_findings=data.get("open_findings", {}), blockers=data.get("blockers", []),
                    reason="", decisions=[], verification=[], limitations=[])
    return data


def _workflow(work, args):
    root = work.parents[2]
    op = args.command
    if op in ("init", "preview", "example", "member-example", "retry-example"):
        require(not work.exists(), "工作已存在，請使用 status 續接")
        if op == "retry-example":
            from planning import retry_example
            retry_example(work)
            return result("discovery","DRAFT",work=str(work))
        if op == "member-example":
            from planning import member_example
            member_example(work)
            return result("context-engineering", "DRAFT", work=str(work))
        request = None
        if op != "example":
            paths = getattr(args, "request_file", [])
            use_stdin = getattr(args, "request_stdin", False)
            message = sys.stdin.buffer.read().decode("utf-8-sig") if use_stdin else ""
            if not paths and not use_stdin:
                message = args.title or args.work
            request = intake.collect(root, message, paths, getattr(args, "context_file", ()))
            if not paths and not use_stdin:
                request["sources"][0]["kind"] = "title"
            checksum = hash_object(request)
            if op == "preview":
                return result("discovery", "DRAFT", request=request["request"], sha256=checksum,
                              sources=[s["name"] for s in request["sources"]],
                              references=request.get("references", []))
            require(getattr(args, "preview_hash", None) in (None, checksum), "需求已變動，請重新預覽")
        initialize(work, intake.clean(args.title or args.work), args.kind, op == "example", request)
        return result("specification" if op == "example" else "discovery", "DRAFT", work=str(work))
    require(work.is_dir(), "找不到工作目錄")
    events = journal(work)
    if child(work, ".plan-pending.json").exists():
        require(op in ("plan", "review-plan"), "計畫發布中斷，請用 plan 恢復")
        finish_publication(work, events)
        op = "status"
    first = last(events, "plan")
    active = bool(first and last(events[events.index(first):], "begin"))
    if op == "preflight" and getattr(args,"evidence",False):
        require(active, "須先完成開工才能核對實作斷言與反例")
        status = _workflow(work, argparse.Namespace(command="status",work=work.name))
        plan, _, roots = load(work, started=True)
        issues = challenges.precheck(plan["checks"], roots)
        return result("verification", "BLOCKED" if issues else "READY", blockers=issues,
                      subject=status["subject"], can_edit=status["can_edit"])
    if op in ("preflight", "baseline"):
        task = getattr(args, "task", None)
        paths = getattr(args, "path", [])
        require(not paths or task, "--path 須搭配 --task")
        diagnostic = op == "preflight" and (task or getattr(args, "environment", False))
        require(diagnostic or (not active and not (op == "baseline" and last(events, "begin"))),
                "已開工，保留原基準，請改用產品測試或 replan")
        plan = read_json(child(work, "plan.json"))
        version = plan.get("version")
        require(type(version) is int and version == 7
                and child(work, "context.md").is_file()
                and child(work, "verification/ledger.json").is_file(), "僅支援 Harness v7 工作")
        ledger = read_json(child(work, "verification/ledger.json"))
        require(ledger.get("version", 1) == version, "計畫與需求帳版本不同")
        if op == "baseline":
            state, receipts_by_repo = baseline.measure(work)
            return result("context-engineering", state, observations=receipts_by_repo)
        if task:
            if not active:
                inquiry.require_language(work, ledger)
            scope = preflight.task_scope(root, plan, task, paths)
            if active:
                checked = _workflow(work, argparse.Namespace(command="status", work=args.work))
                scope["can_edit"] = checked.get("can_edit",False) and not scope["outside"]
            return result("implementation" if active else "planning",
                          "BLOCKED" if scope["outside"] else "READY", **scope)
        env = preflight.inspect(root, plan, ledger)
        env["guards"] = guards.bindings(work,plan)
        env["architecture"] = architecture.checks(plan, ledger)
        if not diagnostic and any(r["status"] != "PASS" for r in env["architecture"]):
            env["blocked"]["planning"].append("architecture")
        if not diagnostic and not plan.get("checks"):
            env["blocked"]["planning"].append("checks")
            env["probes"].append(dict(phase="planning", check="checks", tool="doctor",
                                      level="BLOCKED", detail="缺少驗收測試，請核對 doctor 的 CHECKS_MISSING"))
        if env["guards"]["gaps"] and not diagnostic:
            env["blocked"]["planning"].append("guards")
        view=inquiry.current(work)
        language = view["language"]
        env.update(work=work.name, language=glossary.summary(language))
        if language["state"] != "READY" and not diagnostic:
            env["blocked"]["planning"].append("language")
            env["probes"].append(dict(phase="planning", check="language", tool="glossary",
                                      level="BLOCKED", detail="、".join(glossary.blockers(language))))
        env["exploration"]=dict(gaps=view["gaps"],pending=view["pending"],candidates=len(view["candidates"]))
        if not diagnostic and (view["gaps"] or view["pending"]) and language["state"]=="READY":
            env["blocked"]["planning"].append("exploration")
        return result("specification", "BLOCKED" if env["blocked"]["planning"] else "READY", **env)
    if op == "status" and not first:
        draft = read_json(child(work, "verification/ledger.json"))
        language = inquiry.language_status(work, draft)
        if language["state"] != "READY":
            view = inquiry.current(work)
            return result("context-engineering" if draft.get("requirements") else "discovery",
                          language["state"], language=glossary.summary(language),
                          questions=view["questions"], blockers=glossary.blockers(language),
                          owner="user" if language["questions"] else "agent", gap_count=len(view["gaps"]))
        if not (work / "verification/results.json").is_file() or not draft.get("requirements"):
            view = inquiry.current(work)
            questions = view["questions"]
            owner = "user" if any(q["id"].startswith("Q-") for q in questions) else "external" if questions else "agent"
            details = dict(questions=questions, pending_decisions=view["pending"],
                           owner=owner, gap_count=len(view["gaps"]))
            if questions:
                return result("discovery", "WAITING_DECISION", **details)
            if not draft.get("requirements"):
                return result("discovery", "DRAFT", **details)
            if not text(child(work, "context.md").read_text("utf-8-sig")):
                return result("context-engineering", "DRAFT", **details)
            return result("specification", "BLOCKED" if view["gaps"] else "UNVERIFIED", **details)
        report = existing(work)
        if report["status"] == "FAILED":
            return result("specification", "FAILED", verification=report["status"])
        _, blockers = readiness(draft, report)
        if "UNVERIFIED" in architecture.overview(report).values():
            return result("architecture", "BLOCKED", blockers=blockers, verified_cases=bool(report.get("verified_cases")), architecture=architecture.overview(report))
        if blockers:
            return result("specification", "BLOCKED", verification=report["status"], verified_cases=bool(report.get("verified_cases")), blockers=blockers)
        draft_plan = read_json(child(work, "plan.json"))
        if not text(draft.get("design")) or not text(draft_plan.get("interfaces")):
            return result("architecture", "DRAFT", verified_cases=bool(report.get("verified_cases")))
        return result("planning", "DRAFT", verified_cases=bool(report.get("verified_cases")), verification=report["status"])
    if op == "replan" and getattr(args, "apply", None) is None:
        # Diagnostics must work even when the verification or plan is out of date.
        plan = read_json(child(work, "plan.json"))
        roots = {k: child(root, r["path"], dot=True) for k, r in rows(plan, "repos").items()}
        _, scope = replan.compare(work, events, plan, roots, snapshot(roots, plan))
        problems = replan.blockers(scope)
        rules = guards.bindings(work,plan)
        problems.extend(rules["gaps"])
        return result("replan", "BLOCKED" if problems else "PREVIEW", blockers=problems, guards=rules, **scope)
    plan, ledger, roots = load(work, started=active and op not in ("plan", "replan"))
    if op in ("plan", "replan"):
        make_plan(work, events, plan, ledger, roots, proposal=getattr(args, "apply", None))
        first = last(events, "plan")
        op = "status"
    require(first, "請先執行規格驗證和 plan")
    rev = first["revision"]
    frozen = archived(work, first["frozen"])
    require(hash_object(frozen) == rev and signature(work, ledger) == frozen["inputs"],
            "規格、工具、上下文或計畫輸入有變動，請複驗並重新規劃")
    baseline.confirm_baselines(work, frozen)
    current = events[events.index(first):]
    reviewed = last(current, "plan-review")
    latest = reviewed or first
    documents = latest.get("documents", {"PLAN.md": latest["document"]})
    if plan["version"] >= 2:
        expected = documents_for(work, plan, ledger, frozen["report"], rev,
                                 latest.get("verdict", "BLOCKED" if first["blockers"] else "PENDING"),
                                 latest.get("proof"), frozen["baselines"], scope=frozen.get("replan"))
        require(documents == {name: generated_hash(b) for name, b in expected.items()}, "交接內容與本版輸入不符")
    for name, checksum in documents.items():
        require(current_hash(child(work, name)) == checksum, f"{name} 已修改或缺失")
    if reviewed:
        saved = archived(work, reviewed["proof"])
        if reviewed["verdict"] == "PASS":
            independent.confirm(work, saved, "plan-review", rev, plan)
    eligible = observations.eligible(plan, ledger, first.get("pending", []))
    before = frozen["base"]
    after = snapshot(roots, plan)
    start = last(current, "begin")
    checks = {c["id"]: c for c in plan["checks"]}
    all_ids = coverage_ids(plan, ledger, True)
    if not start:
        require(before == after, "產品基準已改變，回到 context-engineering 重新規劃")
        report = existing(work)
        pending, blockers = readiness(ledger, report)
        summary = {"replan": frozen["replan"]} if "replan" in frozen else {}
        if eligible:
            summary["exclusions"] = list(eligible.values())
        summary["architecture"] = architecture.overview(report)
        summary["language"] = glossary.summary(next(r["language"] for r in report["checks"] if r["engine"] == "semantics"))
        if first.get("changeset"):
            summary["changeset"] = first["changeset"]
        if plan["version"] == 7:
            summary["contracts"] = {r["id"]: r["status"] for r in report["checks"] if r["engine"] == "contract"}
        if blockers:
            require(op == "status", "規格有阻擋問題")
            return result("discovery" if report.get("questions") else
                          "architecture" if "UNVERIFIED" in summary["architecture"].values() else "specification",
                          "BLOCKED", blockers=blockers, questions=report.get("questions",[]), revision=rev, **summary)
        if op == "review-plan":
            verdict, link = review(work, events, args.file, "plan-review", rev, coverage_ids(plan, ledger))
            reviewed = publish_plan(work, events, plan, ledger, report, rev, verdict, link,
                                    baselines=frozen.get("baselines"), scope=frozen.get("replan"))
            if verdict == "PASS":
                prior_grant = replan.renewable_grant(work,events,frozen)
                if prior_grant and not phases.paused(work):
                    append(work,events,"authorize",revision=rev,review=reviewed["digest"],
                           source=prior_grant["source"],quote=prior_grant["quote"],
                           renewed_from=prior_grant["digest"])
            current = events[events.index(first):]
            op = "status"
        ready = reviewed and reviewed["verdict"] == "PASS"
        grant = last(current, "authorize", revision=rev, review=reviewed["digest"]) if ready else None
        strict = plan.get("evidence_version") == 8
        if strict and grant and grant["source"] == "request":
            # A pre-upgrade request is not a reply. Only an actual prior start
            # can carry its grant into a technical replan of unchanged scope.
            prior = replan.renewable_grant(work, events, frozen)
            if not prior or grant.get("renewed_from") != prior["digest"]:
                grant = None
        if op == "authorize":
            require(ready and args.revision == rev, "須有本版審查通過與正確版本才能登錄指示")
            require(not strict or args.source == "reply",
                    "請先交付本版計畫，收到新的明確實作回覆後再用 --source reply 登錄")
            require(args.source != "request" or plan["version"] == 7, "此版本須引用實際對話指示")
            quote = intake.implementation_instruction(work, args.source, getattr(args, "quote", None))
            if not grant or (grant["source"],grant["quote"]) != (args.source,quote):
                grant = append(work, events, "authorize", revision=rev, review=reviewed["digest"],
                               source=args.source, quote=quote)
            op = "status"
        if grant:
            summary["authorization"] = dict(source=grant["source"], digest=grant["digest"])
        if op == "status":
            if not ready:
                summary["review_progress"]=review_groups.progress(
                    *review_groups.load(work,events,"plan-review",rev,{}))
            if ready and not grant:
                summary["start_instruction"] = "請開始實作"
            return result("plan-review", "READY" if ready else (reviewed or {}).get("verdict", "PENDING"),
                          revision=rev, pending=pending, specification=report["status"],
                          can_begin=bool(grant), **summary)
        require(op == "begin" and grant, "必須先取得本版審查通過，並以 authorize 登錄明確實作指示")
        require(args.revision == rev, "實作版本不符")
        require(getattr(args, "request", None) in (None, grant["quote"]), "指示與登錄原話不一致")
        prior = last(events, "begin") or {}
        records = code_changes.record(work, plan, roots, replan.product_origin(frozen), prior.get("records", {}))
        require(snapshot(roots,plan) == after, "開工基準變動")
        append(work, events, "begin", revision=rev, request=grant["quote"], authorization=grant["digest"],
               records=records)
        return result("implementation", "STARTED", revision=rev, can_edit=True)
    require(op not in ("review-plan", "authorize", "begin"), "本版已開工")
    grant = start_authorization(current, start)
    require(grant and grant["review"] == latest["digest"], "開工紀錄與本版實作指示不符")
    changes = delta(plan, replan.product_origin(frozen), after)
    for name, saved in frozen["report"]["inputs"].items():
        if not name.startswith("source/"):
            continue
        source = (work / name[7:]).resolve()
        if not any(source.is_relative_to(roots[k]) and source.relative_to(roots[k]).as_posix()
                   in changes[k] for k in roots):
            require(file_hash(source) == saved, "庫外來源已變動，請重查上下文")
    subject = hash_object([rev, after])
    hunks = code_changes.inventory(work, plan, roots, replan.product_origin(frozen), after, changes, start["records"])
    initial = replan._started_plan(work, events, next(e for e in events if e["event"]=="begin"))
    losses = test_protection.compare(work,plan,roots,changes,start["records"],initial["plan"],replan.product_origin(frozen))
    details = dict(can_edit=True, subject=subject, revision=rev, changes=changes, change_inventory=hunks,test_protection=losses,
                   architecture=architecture.overview(frozen["report"]),
                   authorization=dict(source=grant["source"], digest=grant["digest"]))
    rule_set = frozen["guards"]
    details["guards"] = rule_set
    current = events[events.index(first):]
    if op in ("lint","test","observe"):
        scope = getattr(args,"task",None) if op=="lint" else None
        lint = static_checks.scan(work,plan,ledger,roots,hunks,start["records"],subject,rule_set["rules"],scope)
        lint["revision"] = rev
        require(snapshot(roots,plan)==after and signature(work,ledger)==frozen["inputs"],
                "掃描期間輸入變動")
        if op=="lint":
            return lint
        if op=="test":
            require(any(c["kind"]=="auto" and (not args.only or c["id"]==args.only)
                        for c in checks.values()),"沒有符合的自動檢查")
        if lint["state"]=="UNVERIFIED" or (lint["state"]=="FAIL" and getattr(args,"stage","final")!="red"):
            link = archive(work,"evidence",lint)
            append(work,events,"static-check",subject=subject,proof=link,result=lint["state"])
            return result("verification","FAILED" if lint["state"]=="FAIL" else "UNVERIFIED",lint=lint,**details)
        details["lint"] = lint
    if op == "test":
        stage = getattr(args, "stage", "final")
        require(stage in ("red", "baseline", "green", "final"), "未知的產品測試階段")
        selected = [c for c in checks.values() if c["kind"] == "auto" and
                    (not args.only or args.only == c["id"])]
        require(selected, "沒有符合的自動檢查")
        if stage in ("red", "baseline"):
            scaffolds = {(s["repo"],s["path"]):s["sha256"] for s in plan.get("red_scaffolds",[])}
            modified = set()
            for layer in ledger["development"].values():
                for item in layer:
                    if item["mode"] == "na":
                        continue
                    repo, path = item["repo"], item["path"]
                    changed = changes.get(repo, [])
                    modified.update(set(item.get("removed_paths", ())).intersection(changed))
                    if path in changed and not (
                        item["mode"] == "new" and path not in frozen["origin"][repo]
                        and (repo, path) in scaffolds and after[repo].get(path) == scaffolds[repo, path]
                    ):
                        modified.add(path)
            modified = sorted(modified)
            require(not modified,"產品設計檔已偏離首次開工基準，不能補記初始紅燈。請以隔離副本核對反例 "+str(modified))
        observed = []
        issues = challenges.precheck(selected, roots) if stage=="final" else []
        if issues:
            details["blockers"] = issues
        for c in selected:
            info = (run_product(c, roots[c["repo"]], red=True) if stage == "red"
                    else run_product(c, roots[c["repo"]]))
            if stage in ("red","baseline","green"):
                try:
                    if stage!="green" and plan.get("evidence_version")==8:
                        from isolated_replay import preserve_before
                        info["before_snapshot"]=preserve_before(work,roots,frozen["origin"],after)
                    info["assertions"] = challenges.anchors(c, roots[c["repo"]])
                    if stage != "green":
                        info["context"] = tdd.context(work, frozen, c)
                        info["origin"] = hash_object(frozen["origin"])
                        tdd.validate_before(c, info, stage, tdd.targets(ledger, c))
                except (ValueError, OSError) as exc:
                    info.update(result="UNVERIFIED", reason=str(exc))
            if stage == "final":
                if issues and info["result"] == "PASS":
                    info.update(result="UNVERIFIED", reason="、".join(issues))
                else:
                    challenges.measure(work, plan, roots, after, c, info)
            changed = snapshot(roots, plan) != after or signature(work, ledger) != frozen["inputs"]
            if changed:
                info.update(result="UNVERIFIED", reason="測試中輸入變動")
            if stage == "red":
                outcomes = [v for row in info.get("case_results", {}).values() for v in row.values()]
                if not (info["result"] == "FAILED" and "Failed" in outcomes and info.get("exit")):
                    info.update(result="UNVERIFIED", reason=info.get("reason", "未觀測到對應 CASE 測試失敗"))
            proof = archive(work, "evidence", dict(subject=subject, id=c["id"], stage=stage, lint=lint, **info))
            append(work, events, "check", check=c["id"], subject=subject, proof=proof,
                   stage=stage, result=info["result"], reason=info.get("reason"))
            observed.append(info["result"])
            if changed:
                break
        if stage != "final":
            expected = "FAILED" if stage == "red" else "PASS"
            state = "RECORDED" if observed == [expected] * len(selected) else (
                "UNVERIFIED" if "UNVERIFIED" in observed else "FAILED")
            return result("implementation", state, runs=test_runs(events[events.index(first):]), **details)
        op = "status"
    if op == "observe":
        data = human(work, args.file, checks, subject)
        for old in events:
            if old["event"]=="check" and old["subject"]!=subject and "stage" not in old:
                previous=archived(work,old["proof"])
                require(previous.get("sha256")!=data["sha256"],
                        "人工觀測沿用舊版檔案，請在目前 subject 重新觀測並保存獨立證據")
        require(snapshot(roots,plan)==after and signature(work,ledger)==frozen["inputs"],"人工觀測期間輸入變動")
        data["lint"] = lint
        proof = archive(work, "evidence", data)
        append(work, events, "check", check=data["id"], subject=subject, proof=proof)
        op = "status"
    current = events[events.index(first):]
    excluded = observations.remaining(work, eligible, events)
    required = {k:c for k,c in checks.items() if k not in {v["check"] for v in excluded}}
    if excluded:
        details["exclusions"] = excluded
    missing, failed, evidence = receipts(work, current, subject, required, roots)
    latest_scan = next((e for e in reversed(current) if e["event"] in ("check","static-check")
                        and e.get("subject")==subject),None)
    if latest_scan and latest_scan["event"]=="static-check":
        blocked = archived(work,latest_scan["proof"])
        require(op=="status","請先重跑靜態檢查和產品驗證")
        return result("verification","FAILED" if blocked["state"]=="FAIL" else "UNVERIFIED",
                      lint=blocked,failed=["lint"] if blocked["state"]=="FAIL" else [],
                      missing=list(checks),**details)
    history = tdd.history(work, current, required, ledger, subject, frozen, events[:events.index(first)])
    details["tdd"] = history
    undone = check_task_changes(plan, changes)
    details.update(missing=missing, failed=failed, no_changes=undone, runs=test_runs(current))
    if missing or failed or undone or history["gaps"]:
        require(op == "status", "任務或驗收證據未完成")
        return result("implementation" if undone else "verification",
                      "FAILED" if failed else "UNVERIFIED", **details)
    proofs = final_proofs(current,subject,checks)
    scans = [archived(work,proofs[key])["lint"] for key in required]
    lint = scans[0]
    require(all(s==lint for s in scans) and lint["state"] in ("PASS","NEEDS_REVIEW")
            and lint["subject"]==subject and lint["revision"]==rev and lint["task"] is None
            and lint["guard_base"]==plan["guard_base"] and lint["rules"]==hash_object(rule_set["rules"]),
            "靜態檢查收據缺少或版本不符，請完整重跑")
    details["lint"] = lint
    details["c4"] = "PENDING"
    def audit(record):
        independent.compare(record, independent.comparisons(work, plan, ledger, proofs, excluded))
        test_protection.validate(work,plan,ledger,losses,record,proofs)
        code_changes.validate_review(plan,ledger,hunks,record)
        static_checks.validate_review(work,lint,record,proofs,plan,ledger)
        details["code_map"] = code_map.validate(work,plan,ledger,roots,after,lint,proofs,record)
        details["c4"] = "PASS"
    review_id = hash_object([subject,evidence,hunks,lint,history,excluded])
    details.update(review_subject=review_id)
    if op == "review-implementation":
        verdict, link = review(work, events, args.file, "implementation-review", review_id, all_ids,
                               proofs=review_proofs(current, subject, checks),
                               audit=audit)
        append(work, events, "implementation-review", subject=review_id, proof=link, verdict=verdict)
        op = "status"
    reviewed = last(events[events.index(first):], "implementation-review", subject=review_id)
    if reviewed:
        accepted_review = archived(work, reviewed["proof"])
        if reviewed["verdict"] == "PASS":
            independent.confirm(work, accepted_review, "implementation-review", review_id, plan)
            audit(accepted_review)
            details["static_reviewed"] = True
            details["reviewed_changes"] = accepted_review["changes"]
    if not reviewed or reviewed["verdict"] != "PASS":
        require(op == "status", "需要實作審查通過")
        details["review_progress"]=review_groups.progress(*review_groups.load(
            work,events,"implementation-review",review_id,review_proofs(current,subject,checks)))
        return result("implementation-review", (reviewed or {}).get("verdict", "PENDING"), **details)
    details["can_edit"] = False
    accepted = last(events, "accept", review=reviewed["digest"])
    if op == "accept" and not accepted:
        require(signature(work, ledger) == frozen["inputs"], "驗收輸入已變更")
        require(snapshot(roots, plan) == after, "產品已變更")
        tracing.publish(work,tracing.matrix(work,result("retrospective","ACCEPTED",**details)))
        accepted = append(work, events, "accept", subject=subject, review=reviewed["digest"])
    if not accepted:
        require(op == "status", "請先完成驗收")
        return result("acceptance", "READY", **details)
    if op == "retro":
        path = child(work, "retrospective.md")
        require(text(path.read_text("utf-8-sig")), "請完成回顧紀錄")
        acts = guards.prevention(work,events,details,plan,ledger,evaluate=True)
        require(not acts["missing"],f"回顧缺少處置 {acts['missing']}")
        details["prevention"] = acts
        tracing.publish(work,tracing.matrix(work,result("retrospective","COMPLETE",**details)))
        append(work, events, "retrospective", accepted=accepted["digest"], report=file_hash(path),
               prevention=archive(work,"evidence",acts))
    retro = last(events, "retrospective", accepted=accepted["digest"])
    if retro:
        try:
            acts = guards.prevention(work,events,details,plan,ledger)
            if (file_hash(child(work,"retrospective.md"))==retro["report"]
                    and archived(work,retro["prevention"])==acts and not acts["missing"]):
                details["prevention"] = acts
                return result("retrospective","COMPLETE",**details)
        except insights.ERRORS:
            pass
    return result("retrospective", "ACCEPTED", **details)


class WorkflowParser(argparse.ArgumentParser):
    def error(self,message):
        if sys.argv[1:2]==["gate"]:
            argv = sys.argv[2:]
            target = argv.index("--target")+1 if "--target" in argv else len(argv)
            sys.stdout.buffer.write(encode(gate.response(argv[0] if argv else None,
                    argv[target] if target<len(argv) else None,2,reason="ARGUMENT_ERROR")))
            self.exit(2)
        super().error(message)


def main():
    parser = WorkflowParser(description=__doc__)
    verbs = parser.add_subparsers(dest="command", required=True)
    guide=verbs.add_parser("guide", help="定位工作、查進度與下一步，不代替授權")
    guide.add_argument("work",nargs="?")
    guide.add_argument("--message",default="$harness")
    guide.add_argument("--view",choices=("精簡","標準","詳細"))
    for name in ("supplement","review-save","review-check","guard","lint","gate","glossary", "doctor", "scaffold", "explore", "follow-up", "resolve", "init", "preview", "example", "member-example", "retry-example", "status", "summary", "trace", "review-template",
                 "revision-template", "preflight", "baseline", "plan", "review-plan", "authorize", "begin", "test",
                 "replan", "observe", "review-implementation", "accept", "retro","review-statement","revoke", *phases.COMMANDS):
        p = verbs.add_parser(name)
        p.add_argument("work", help=f"工作代號，工作區根目錄下的 {layout.SPECS}/<id>")
        if name=="review-statement":
            p.add_argument("--file",required=True)
            p.add_argument("--stage",choices=("plan-review","implementation-review"),required=True)
            continue
        if name=="revoke":
            p.add_argument("--quote",required=True)
            continue
        if name in phases.COMMANDS:
            group=p.add_mutually_exclusive_group(required=name!="audit")
            group.add_argument("--phase",choices=[f"{i:02d}" for i in range(1,12)])
            if name=="replay":
                group.add_argument("--through",choices=("06","11"))
            if name=="audit":
                p.add_argument("--explain",action="store_true")
                p.add_argument("--write",action="store_true")
            continue
        if name in ("status","explore","follow-up","resolve","preflight","doctor","scaffold","test","summary","trace","replan"):
            p.add_argument("--compact", action="store_true", help="僅顯示續作需要的資訊")
        if name == "supplement":
            p.add_argument("--request-stdin", action="store_true")
            p.add_argument("--request-file", action="append", default=[])
        elif name in ("init", "preview", "example"):
            p.add_argument("--kind", choices=("feature", "refactor", "bugfix"), default="feature")
            p.add_argument("--title")
            if name != "example":
                p.add_argument("--request-stdin", action="store_true", help="自 stdin 讀取 UTF-8 需求")
                p.add_argument("--request-file", action="append", default=[], help="本機需求，可重複指定")
                p.add_argument("--context-file", action="append", default=[], help="工作區 SQL 或 XLSX 參考檔，只核對版本")
                p.add_argument("--preview-hash", help="檢查 preview 的內容指紋")
        elif name == "review-template":
            group=p.add_mutually_exclusive_group()
            group.add_argument("--groups",action="store_true",help="列出情境與分批進度")
            group.add_argument("--group",help="只讀取指定群組的證據")
        elif name in ("review-save","review-check"):
            p.add_argument("--file",required=name=="review-save",help="本工作內的群組覆核 JSON")
        elif name == "gate":
            p.add_argument("--target",choices=gate.TARGETS,required=True)
            p.add_argument("--staged", action="store_true", help="另查 Git 暫存區與本版產品的差異")
        elif name == "lint":
            p.add_argument("--task")
        elif name == "guard":
            action = p.add_mutually_exclusive_group()
            action.add_argument("--publish")
            action.add_argument("--retire")
            for key in ("reason","quote","apply"):
                p.add_argument("--"+key)
        elif name == "glossary":
            p.add_argument("--apply", metavar="PROPOSAL", help="核對預覽後更新專案詞彙表")
            p.add_argument("--quote", help="另行核准共用更新的原話")
        elif name == "doctor":
            p.add_argument("--item", help="按錯誤代碼、路徑或項目編號篩選明細")
        elif name in ("follow-up", "scaffold"):
            p.add_argument("--write", action="store_true")
        elif name == "trace":
            p.add_argument("--format",choices=("json","markdown"),default="json")
            p.add_argument("--change", help="僅檢視一段 CHANGE 的修改前後原文")
            p.add_argument("--write",action="store_true",help="寫入 TRACEABILITY.md 快照")
        elif name == "status":
            view = p.add_mutually_exclusive_group()
            view.add_argument("--brief", action="store_true", help="顯示續接所需的決議、阻擋及下一步")
            view.add_argument("--explain", action="store_true", help="列出變動、受影響項目與缺少的證據")
        elif name == "preflight":
            mode = p.add_mutually_exclusive_group()
            mode.add_argument("--evidence",action="store_true",help="列出所有斷言和反例位置問題")
            mode.add_argument("--environment", action="store_true", help="僅診斷環境，允許開工後查詢")
            mode.add_argument("--task", help="預先比對任務的修改範圍")
            p.add_argument("--path", action="append", default=[], help="相對於任務 Repo 的檔案，可重複指定")
        elif name in ("review-plan", "review-implementation", "observe", "resolve"):
            p.add_argument("--file", required=True, help="相對於本工作目錄的紀錄")
        elif name == "replan":
            p.add_argument("--apply", metavar="PROPOSAL", help="核對預覽指紋並發布待審計畫")
        elif name == "authorize":
            p.add_argument("--revision", required=True)
            p.add_argument("--source", required=True, choices=("request", "reply"),
                           help="正式工作只接受計畫交付後的明確回覆 reply，request 僅供練習")
            p.add_argument("--quote", help="後續使用者明確實作指示的原文")
        elif name == "begin":
            p.add_argument("--request", help="如有提供，須與已登錄的指示相同")
            p.add_argument("--revision", required=True)
        elif name == "test":
            p.add_argument("--only")
            p.add_argument("--stage", choices=("red", "baseline", "green", "final"), default="final")
    args = parser.parse_args()
    try:
        data = workflow(Path.cwd().resolve(), args)
    except phases.ERRORS as ex:
        if args.command=="gate":
            data = gate.invalid(args.work,args.target,ex)
        else:
            data = result("recheck","BLOCKED",work=args.work,reason=str(ex))
    if args.command=="review-statement":
        sys.stdout.buffer.write(encode(data))
        return 0 if data.get("sha256") else 2
    if args.command in phases.COMMANDS:
        sys.stdout.buffer.write(encode(data))
        return {"PASS":0,"PASS_WITH_EXCLUSIONS":0,"FAIL":1,"WAITING_DECISION":3}.get(data["state"],2)
    if args.command=="gate":
        sys.stdout.buffer.write(encode(data))
        return data["exit_code"]
    if args.command=="lint" and data["state"] in static_checks.LEVELS:
        sys.stdout.buffer.write(encode(data))
        return static_checks.LEVELS[data["state"]]
    if args.command == "trace" and args.format == "markdown" and "metrics" in data:
        sys.stdout.buffer.write(tracing.markdown(data, compact=args.compact).encode())
    else:
        sys.stdout.buffer.write(encode(data))
    if data["state"] in ("FAILED", "FAIL"):
        return 1
    if data["state"] == "BLOCKED" or (args.command in ("test", "observe", "baseline") and data["state"] == "UNVERIFIED"):
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
