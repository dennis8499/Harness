"""V8 phase evidence. Rebuild observations from source. Never execute product code on audit."""
from __future__ import annotations
import argparse
import os
from pathlib import Path
import platform
import re
import uuid

import architecture
import baseline
import guards
import independent
import inquiry
import insights
import runtime_evidence
import tdd
import verify
from delivery import append, archive, archived, final_proofs, journal, last, start_authorization
from reconcile import read_json, require, text, equal
from report import encode, file_hash, write
from workspace import child, hash_object, load, rows, snapshot, validate_sources

NAMES = ("需求探索","上下文工程","規格定義","架構設計","執行規劃","計畫審查",
         "程式實作","自動化驗證","實作審查","驗收","回顧改善")
FAULTS = ("漏列原話","移除上下文","變更模型預期","移除元件","移除任務","調換審查版本",
          "移除初始測試","改寫產品觀測","漏審變更","替換驗收版本","更換回顧內容")
COMMANDS = ("audit", "challenge", "checkpoint", "replay")
LIMITS = dict(plan=6, verify=8, accept=10, complete=11)
POLICY = "evidence-policy.json"
ERRORS = insights.ERRORS + (IndexError, StopIteration)


def mode(work):
    plan = read_json(child(work,"plan.json"))
    policy = child(work,POLICY)
    if policy.exists() or "evidence_version" in plan:
        policy = read_json(policy)
        require(plan.get("evidence_version") == policy["version"] == 8 and policy["work"] == work.name
                and re.fullmatch("[a-f0-9]{32}",policy["instance"]), "工作證據版本或識別已變動")
        return "strict"
    if plan.get("version")==7 and guards.base(work,plan)["sample"]:
        return "practice"
    return "legacy"


def presentation(plan, ledger):
    if (len(plan["repos"])>1 or len(plan["tasks"])>5
            or any(c["risk"]!="standard" for c in ledger["claims"])
            or re.search(r"退款|金額|權限|交易|金流|遷移|刪除|不可逆|付款|授權|支付|扣款|匯款|轉[帳賬]|"
                         r"收款|撥款|扣費|permission|payment|migration|refund|bank transfer|remittance",
                         plan["request"],re.I)):
        return "詳細"
    return "精簡" if ledger["kind"] in ("bugfix","refactor") and len(plan["tasks"])<=1 else "標準"


def control(number, expected, observed, wrong, inputs):
    """Keep the falsifying input, not just a count. An unrelated exception cannot count as detection."""
    key = "P%02d" % number
    require(expected and equal(expected, observed), f"{key} 正確控制或必要觀測不符")
    diff = [name for name in expected if name not in wrong or not equal(expected[name],wrong[name])]
    require(diff == [next(iter(expected))] and not wrong.keys()-expected.keys(), f"{key} 反例未命中指定條件")
    return dict(phase=key[1:], name=NAMES[number-1], inputs=inputs, expected=expected, observed=observed,
                counterexample=dict(fault=FAULTS[number-1], assertion=diff[0], mutated=wrong,
                                    result="REJECTED"), control="PASS")


def rules(number, expected, observed, inputs, fault=None):
    wrong = dict(observed)
    key = next(iter(expected))
    if fault is None:
        wrong.pop(key)
    else:
        wrong[key] = fault
    return control(number,expected,observed,wrong,inputs)


def runtime_plan(plan, ledger):
    required = {c["id"] for c in ledger["claims"] if c["risk"]!="standard"}
    for check in plan["checks"]:
        if check["kind"]!="auto":
            continue
        measured = {t for t,_ in runtime_evidence.specification(check)}
        for case in check["cases"]:
            require(measured.intersection(check["case_tests"][case]),f"{case} 缺少具名測試的必要執行期觀測")
        required.difference_update(f["claim"] for f in check.get("faults",[]))
    require(not required, f"高風險承諾缺獨立產品反例 {sorted(required)}")


def paused(work):
    event=next((e for e in reversed(journal(work)) if e["event"] in ("revoke","resume-grant")),None)
    return event if event and event["event"]=="revoke" else None


def withdraw(work, quote):
    events=journal(work)
    require(text(quote), "缺少撤銷原話")
    if not paused(work):
        append(work,events,"revoke",quote=quote)
    return dict(work=work.name,state="WAITING_DECISION",can_edit=False,can_begin=False)


def evaluate(work, number, events, status=None):
    plan = read_json(child(work,"plan.json"))
    ledger = read_json(child(work,"verification/ledger.json"))
    policy = read_json(child(work,POLICY))
    request = read_json(child(work,"request.json"))
    first = last(events,"plan")
    current = events[events.index(first):] if first else []
    begin = last(current,"begin")
    if number == 1:
        original=request
        if any(s.get("supplement") for s in request["sources"]):
            start=next(s["spans"][0]["start"] for s in request["sources"] if s.get("supplement"))
            original=dict(request,request=request["request"][:start-1],
                          sources=[s for s in request["sources"] if not s.get("supplement")])
        require(hash_object(original)==policy["request_sha256"],"原始需求與建立工作時的輸入不符")
        validate_sources(plan,ledger)
        require(ledger["requirements"] and plan["request"] == request["request"], "需求來源或承諾缺漏")
        quotes = [x["quote"] for x in plan["source_map"]]
        return rules(1,{"原始需求":hash_object(request["request"])},
                     {"原始需求":hash_object("".join(quotes))},
                     dict(policy=hash_object(policy),request=hash_object(request),mapping=hash_object(plan["source_map"]),
                          requirements=hash_object(ledger["requirements"])),hash_object("".join(quotes[1:])))
    if number==2:
        context = child(work,"context.md")
        require(text(context.read_text("utf-8-sig")),"上下文尚未完成")
        inquiry.require_language(work, ledger)
        if begin:
            frozen = archived(work,first["frozen"])
            base = frozen["origin"]
            baseline.confirm_baselines(work, frozen)
            seen = frozen["baselines"]
        else:
            roots = {k:child(work.parents[2],r["path"],dot=True) for k,r in rows(plan,"repos").items()}
            base = snapshot(roots,plan)
            seen = baseline.check_baselines(work,plan,ledger,base)
        return rules(2,{"上下文":True,"基準":sorted(base)},
                     {"上下文":bool(context.stat().st_size),"基準":sorted(seen)},
                     dict(context=file_hash(context),base=hash_object(base),observations=hash_object(seen),
                          language=hash_object(ledger["language"]),repos=hash_object(plan["repos"])),False)
    if number==3:
        report = archived(work,first["frozen"])["report"] if begin else verify.existing(work)
        require(not report["questions"] and report.get("verified_cases"),"尚未完成規格模型或仍有待決問題")
        checks = [r for r in report["checks"] if r["engine"] not in ("architecture","contract","manual")]
        require(checks and all(r["status"]=="PASS" for r in checks) and verify.valid_mutations(report["checks"],ledger),
                "模型、固定算例或變異檢查未通過")
        expected = {c["id"]:c["expect"] for ac in ledger["acceptance"] for c in ac.get("examples",[])}
        actual = {c["id"]:c["model"]["actual"] for c in report["verified_cases"]["scenarios"] if c["id"] in expected}
        require(expected or all("manual" in ac for ac in ledger["acceptance"]), "規格案例缺失")
        return rules(3,{"案例預期":expected},{"案例預期":actual},
                     dict(rules=hash_object(ledger["rules"]),report=file_hash(child(work,"verification/results.json")),
                          model=hash_object(report["verified_cases"])),{"unknown":None})
    if number==4:
        checks = architecture.checks(plan,ledger,task_links=False)
        require(checks and all(c["status"]=="PASS" for c in checks),"架構、契約或情境未完成")
        designs = sorted(architecture.active(ledger))
        components = plan["architecture"]["components"]
        return rules(4,{"元件設計":designs},{"元件設計":sorted(x for c in components for x in c["designs"])},
                     dict(architecture=hash_object(plan["architecture"]),designs=hash_object(ledger["development"])),
                     sorted(x for c in components[1:] for x in c["designs"]))
    if number==5:
        load(work,started=bool(begin))
        tdd.validate_plan(plan,ledger)
        runtime_plan(plan,ledger)
        tasks = rows(plan,"tasks")
        order = []
        while len(order)<len(tasks):
            ready = [k for k,v in tasks.items() if k not in order and set(v["depends"])<=set(order)]
            require(ready, "任務相依循環或缺件")
            order.extend(ready)
        require(all(c["status"]=="PASS" for c in architecture.checks(plan,ledger)), "任務、測試與元件不一致")
        return rules(5,{"任務":sorted(tasks)},{"任務":sorted(order)},
                     dict(plan=hash_object(plan),ledger=hash_object(ledger),order=order),sorted(order[1:]))
    require(first and status, "尚無正式計畫")
    if number in (6,9):
        stage = "plan-review" if number==6 else "implementation-review"
        entry = last(current,stage)
        require(entry and entry["verdict"]=="PASS", "缺少同版獨立審查")
        record = archived(work,entry["proof"])
        subject = first["revision"] if number==6 else status["review_subject"]
        independent.confirm(work,record,stage,subject,plan)
        inputs = dict(review=entry["proof"],event=entry["digest"],by=record["by"],stage=stage,
                      source=record["delegation"]["selection"],subject=subject,judgment="覆核原始判斷")
        if number==6:
            return rules(6,{"審查版本":subject},{"審查版本":record["subject"]},inputs,"expired")
        require(status.get("c4")=="PASS" and status["change_inventory"],"C4 或差異覆核不完整")
        changes = sorted(record["changes"])
        return rules(9,{"逐段變更":sorted(status["change_inventory"])},{"逐段變更":changes},inputs,changes[1:])
    require(begin and start_authorization(current,begin), "未取得有效開工授權")
    subject = status["subject"]
    if number==7:
        expected, actual = {}, {}
        links = {}
        for c in plan["checks"]:
            if c["kind"] != "auto":
                continue
            k = c["id"]
            need = tdd.targets(ledger,c)
            stages = ["red","green"] if need else ["baseline"]
            expected[k] = stages
            ordered = []
            for stage in stages:
                e = last(current,"check",check=k,stage=stage)
                if e is None and stage!="green":
                    e = last(events,"check",check=k,stage=stage)
                require(e, f"{k} 缺少 {stage}")
                proof = archived(work,e["proof"])
                require(proof["stage"] == stage and proof["id"]==k,"初始測試對象不符")
                if stage=="green":
                    require(proof["result"]=="PASS" and proof["subject"]==subject, "綠燈並非同版")
                else:
                    tdd.validate_before(c,proof,stage,need)
                links[k+"/"+stage]=e["proof"]
                ordered.append((events.index(e),stage))
            actual[k]=[s for _,s in sorted(ordered)]
        require(status["changes"] and any(status["changes"].values()), "尚無實作差異")
        expected["授權"]=begin["authorization"]
        actual["授權"]=start_authorization(current,begin)["digest"]
        return rules(7,expected,actual,dict(subject=subject,begin=begin["digest"],tests=links))
    if number==8:
        runtime_plan(plan,ledger)
        require(status.get("review_subject") and not status.get("failed") and not status.get("missing")
                and not status["tdd"]["gaps"], "缺少同版測試、反例或初始證據")
        links = final_proofs(current,subject,[c["id"] for c in plan["checks"]])
        expected, actual = {}, {}
        for c in plan["checks"]:
            if c["id"] not in links:
                require(c["kind"]=="human" and any(x["check"]==c["id"] for x in status.get("exclusions",[])),
                        "缺少必要實測")
                continue
            proof = archived(work,links[c["id"]])
            if c["kind"]=="auto":
                runtime_evidence.confirm(c,proof)
                for (test,name),value in runtime_evidence.specification(c).items():
                    expected[c["id"]+"/"+test+"/"+name] = value
                for r in proof["runtime"]:
                    actual[c["id"]+"/"+r["test"]+"/"+r["channel"]] = r["observed"]
            expected[c["id"]]="PASS"
            actual[c["id"]]=proof["result"]
        require(expected,"沒有實測，不得宣稱完整通過")
        return rules(8,expected,actual,dict(subject=subject,tests=links,tdd=status["tdd"]),{"missing":True})
    acceptance = last(current,"accept")
    require(acceptance and status["state"] in ("ACCEPTED","COMPLETE"), "缺少同版驗收")
    if number==10:
        return rules(10,{"驗收版本":subject},{"驗收版本":acceptance["subject"]},
                     dict(event=acceptance["digest"],review=acceptance["review"],
                          exclusions=status.get("exclusions",[])), "expired")
    retro = last(current,"retrospective",accepted=acceptance["digest"])
    require(retro and status["state"]=="COMPLETE","回顧或改善行動未完成")
    return rules(11,{"回顧":retro["report"]},{"回顧":file_hash(child(work,"retrospective.md"))},
                 dict(event=retro["digest"],actions=retro["prevention"]),"changed")

def environment():
    return dict(system=platform.system(),machine=platform.machine(),tools=verify.versions(),
                seed=0,lock=file_hash(Path(__file__).with_name("verify.py.lock")))


def record(work, events, kind, payload, **meta):
    nonce = uuid.uuid4().hex
    data = dict(schema=8,work=work.name,run=nonce,operation=kind,environment=environment(),
                operator=os.environ.get("HARNESS_OPERATOR","local"), **payload)
    proof = archive(work,"evidence",data)
    return append(work,events,kind,proof=proof,run=nonce,**meta)


def receipt(work, event, kind):
    require(event,"缺少 "+kind+" 查驗收據")
    data = archived(work,event["proof"])
    require(data["work"]==work.name and data["operation"]==kind and data["run"]==event["run"]
            and data["schema"]==8 and data["environment"]["lock"]==file_hash(Path(__file__).with_name("verify.py.lock")),
            "收據來源、執行代號或鎖定版本不符")
    return data


def prove(work, events, number, status, previous, save=False):
    fact = evaluate(work,number,events,status)
    payload = dict(fact=fact,previous_phase=previous)
    old = last(events,"phase-proof",number=number)
    if old and receipt(work,old,"phase-proof").get("evidence")==payload:
        return old
    require(save, f"{number:02d} 階段尚未查驗或證據已過期")
    return record(work,events,"phase-proof",dict(evidence=payload),number=number)


class ReplayFailure(ValueError):
    pass


def check_attempts(work, events, links, after=-1, minimum=1):
    for event in events[after+1:]:
        if event["event"] not in ("phase-run","clean-run") or not minimum<=event["through"]<=len(links):
            continue
        data=receipt(work,event,event["event"])
        if data["links"]!=links[:event["through"]]:
            continue
        if data["outcome"]=="FAIL":
            raise ReplayFailure(f'{event["through"]:02d} 同版重跑失敗，請查閱 {event["proof"]}')
        require(data["outcome"]=="PASS",f'{event["through"]:02d} 同版重跑未完成，請查閱 {event["proof"]}')


def replay_proof(work, events, through, links):
    import isolated_replay
    entry = last(events,"clean-run",through=through)
    check_attempts(work,events,links,events.index(entry)-1 if entry else -1,7 if through==11 else 1)
    raw = receipt(work,entry,"clean-run")
    require(raw["links"]==links and raw["outcome"]=="PASS" and
            events.index(entry)>max(i for i,e in enumerate(events) if e.get("proof") in links),
            f"缺少同版 01～{through:02d} 乾淨重跑")
    isolated_replay.confirm(work,raw,through)
    return entry["proof"]


def raw_status(work):
    from workflow import _workflow
    return _workflow(work,argparse.Namespace(command="status",work=work.name))


def inspect(work, *, limit=11, save=False, final=True, status=None):
    events = journal(work)
    plan = read_json(child(work,"plan.json"))
    ledger = read_json(child(work,"verification/ledger.json"))
    phases,links,runs = [],[],{}
    error = None
    replay_failed = False
    start_instruction = None
    try:
        strict = mode(work)=="strict"
        if not strict:
            error = "舊版或練習工作只做缺口分析，請另建新工作"
    except ERRORS as exc:
        strict = False
        error = str(exc)
    for n,name in enumerate(NAMES,1):
        row = dict(phase=f"{n:02d}",name=name,state="PENDING")
        phases.append(row)
        if n>limit or error:
            continue
        # Phase 07 has no product evidence to evaluate until begin. Keep its
        # row pending and distinguish the plan handoff from a failed check.
        if n==7 and status.get("phase")=="plan-review" and status["state"]=="READY":
            start_instruction = status.get("start_instruction")
            error = insights.next_step(status) if start_instruction else "本版已登錄實作指示，尚未開工"
            continue
        try:
            if n==6 and status is None:
                status = raw_status(work)
            link=prove(work,events,n,status,links[-1] if links else None,save)
            links.append(link["proof"])
            row.update(state="PASS",proof=link["proof"],run=link["run"])
            if n in (6,11) and (n<limit or final):
                runs[str(n)] = replay_proof(work,events,n,links)
            if final and n==limit and limit in (8,10):
                # Before the second full run, a failed targeted run also blocks its Gate.
                for event in reversed(events):
                    if event["event"]=="clean-run" and event["through"]==11:
                        done=receipt(work,event,"clean-run")
                        if done["links"][:limit]==links and done["outcome"]=="PASS":
                            check_attempts(work,events,links,events.index(event),7)
                            break
                else:
                    for i in range(7,limit+1):
                        retry=last(events,"phase-run",through=i)
                        if retry:
                            check_attempts(work,[retry],links,minimum=i)
        except ERRORS as exc:
            replay_failed = isinstance(exc,ReplayFailure)
            replay = row["state"]=="PASS"
            error = str(exc) or "缺少必要證據"
            row.update(state="REPLAY_REQUIRED" if replay else "UNVERIFIED",reason=error)
    if status is None:
        try:
            status = raw_status(work) if strict and limit>=6 else {}
        except ERRORS:
            status = {}
    failed = (status.get("state") in ("FAILED","FAIL") and
              (limit>=9 or (limit>=8 and status.get("phase")!="implementation-review")))
    waiting = status.get("state")=="WAITING_DECISION" or bool(start_instruction)
    exclusions=status.get("exclusions",[])
    verdict = ("FAIL" if failed or replay_failed else "WAITING_DECISION" if waiting else "UNVERIFIED" if error else
               "PASS_WITH_EXCLUSIONS" if exclusions else "PASS")
    nxt = next((row for row in phases if row["state"]!="PASS"),None)
    if nxt and nxt["phase"]=="07" and status.get("phase")=="plan-review":
        if "6" not in runs:
            action=f"replay {work.name} --through 06"
        elif limit>6 and status.get("can_begin"):
            action=f'begin {work.name} --revision {status["revision"]}'
        else:
            action=f"gate {work.name} --target plan"
    elif nxt and nxt["state"]=="REPLAY_REQUIRED":
        action = "replay "+work.name+(" --through " if nxt["phase"] in ("06","11") else " --phase ")+nxt["phase"]
    elif nxt:
        action = "checkpoint "+work.name+" --phase "+nxt["phase"]
    else:
        action = "gate "+work.name+" --target complete"
    if strict and limit>6 and paused(work):
        verdict="WAITING_DECISION"
        start_instruction=None
        # A revocation can precede the first plan. No revision or new quote
        # is available yet, so only offer a read-only command.
        action=f"status {work.name} --compact"
        error="使用者已撤銷授權，需本版明確實作指示"
    progress = {}
    if nxt:
        available = "6" in runs and verdict!="WAITING_DECISION"
        target = status.get("target","plan")
        if status.get("phase")=="plan-review" and not available:
            target = "plan"
        progress.update(target=target,
                        can_begin=available and status.get("can_begin",False),
                        can_edit=available and status.get("can_edit",False))
    if start_instruction:
        progress["start_instruction"]=start_instruction
    return dict(schema=8,work=work.name,state=verdict,verdict=verdict,**progress,
                revision=status.get("revision"),subject=status.get("subject"),through=limit,
                presentation=presentation(plan,ledger),phases=phases,replays=runs,exclusions=exclusions,
                next_phase=nxt["phase"] if nxt else None,next=action,
                reason=error or status.get("reason"),scope="工作" if strict else "歷史或練習",
                message=(f"可驗證範圍通過，另有 {len(exclusions)} 項未驗證"
                         if verdict=="PASS_WITH_EXCLUSIONS" else verdict))


def ensure(work, limit, *, save=False, final=True):
    data = inspect(work,limit=limit,save=save,final=final)
    require(not data["reason"] and data["verdict"] in ("PASS","PASS_WITH_EXCLUSIONS"),
            f'{data["verdict"]} {data["reason"] or ""}　下一步 {data["next"]}')
    return data


def display_phase(view):
    # next_phase identifies the first missing proof, not permission to start it.
    return 6 if view.get("start_instruction") else int(view["next_phase"] or 11)


def render(work, data):
    def esc(value):
        return str(value).replace("|","\\|").replace("\n"," ").replace("\r"," ")
    title = f'{work.name} ・ {data["message"]}'
    phase = display_phase(data)
    activity = ("釐清需求","規劃方案","開發與驗證","驗收與交付")[(phase-1)//3]
    summary = [title,"",f'活動　{activity}　／　{data["presentation"]}呈現',
               f'計畫版本　{data["revision"] or "未建立"}',
               f'產品版本　{data["subject"] or "未建立"}',
               f'下一步　`workflow.py {data["next"]}`',esc(data["reason"] or ""),"",
               "[逐階段查驗](PHASE-EVIDENCE.md) · [驗收](ACCEPTANCE.md)"]
    for path in ("PLAN.md","TRACEABILITY.md"):
        if child(work,path).exists():
            summary.append(f"[{path}]({path})")
    matrix = ["|階段|判定|證據與缺口|重現|","|---|---|---|---|"]
    for row in data["phases"]:
        nn = row["phase"]
        proof = f'[收據]({row["proof"]})' if row.get("proof") else ""
        matrix.append(f'|{nn} {row["name"]}|{row["state"]}|{proof} {esc(row.get("reason",""))}|'
                      f'`replay {work.name} --phase {nn}`|')
    detail=["## 乾淨重跑"]
    for n in (6,11):
        proof=data["replays"].get(str(n))
        detail.append(f'- 01～{n:02d}　'+(f"[收據]({proof})" if proof else "待驗證"))
    detail += ["","## 例外與未涵蓋項目"]+[f'- {esc(x["case"])} {esc(x["reason"])}' for x in data["exclusions"]]
    detail += ["","收據分別記錄模型、產品觀測及原始審查覆核。重跑不重新生成主觀判斷。"]
    return {file+".md":("# "+"\n".join(lines)+"\n").encode() for file,lines in
            [("OVERVIEW",summary),("PHASE-EVIDENCE",[title,"",*matrix,"",*detail]),
             ("ACCEPTANCE",[*summary,"",*matrix,"",*detail])]}


def publish(work,data):
    for file,body in render(work,data).items():
        write(child(work,file),body)
    write(child(work,"acceptance.json"),encode(data))


def execute(work,args):
    cmd = args.command
    phase = int(getattr(args,"phase",None) or 0)
    if cmd=="audit":
        view = inspect(work)
        if getattr(args,"write",False):
            require(mode(work)=="strict","歷史工作只可讀取")
            publish(work,view)
        if phase:
            view["selected"] = view["phases"][phase-1]
        if getattr(args,"explain",False):
            view["evidence"]=[archived(work,r["proof"]) for r in view["phases"] if r.get("proof")]
        return view
    require(mode(work)=="strict","僅能查驗新版工作，舊工作請用 audit")
    if cmd=="checkpoint":
        if phase>1:
            ensure(work,phase-1)
        return ensure(work,phase,save=True,final=False)
    if cmd=="challenge":
        events=journal(work)
        if phase>1:
            ensure(work,phase-1)
        status=raw_status(work) if phase>=6 else {}
        fact = evaluate(work,phase,events,status)
        saved = record(work,events,"phase-challenge",dict(fact=fact),number=phase)
        exclusions=status.get("exclusions",[])
        verdict="PASS_WITH_EXCLUSIONS" if exclusions else "PASS"
        return dict(state=verdict,verdict=verdict,exclusions=exclusions,phase=phase,proof=saved["proof"],fact=fact)
    import isolated_replay
    through=int(getattr(args,"through",None) or 0)
    n=through or phase
    view=ensure(work,n,final=False)
    return isolated_replay.perform(work,view,n,bool(through))


def protect(work, args):
    op=args.command
    if op=="guard" and getattr(args,"publish",None):
        ensure(work,11)
    if op in ("plan","replan") and (op=="plan" or getattr(args,"apply",None)):
        ensure(work,5,save=True)
    elif op in ("authorize","begin","test","observe","accept","retro","review-plan","review-implementation"):
        target={"review-plan":5,"review-implementation":8,"accept":9,"retro":10}.get(op,6)
        if op=="test" and getattr(args,"stage","final")=="final":
            target=7
        ensure(work,target,save=target in (7,8,9,10))


def capture(work,args,data):
    op=args.command
    n={"review-plan":6,"review-implementation":9,"accept":10,"retro":11}.get(op)
    if op in ("test","observe") and data.get("phase")=="implementation-review" and not data.get("failed"):
        n=8
    if n and data.get("state") not in ("FAIL","FAILED","BLOCKED"):
        ensure(work,n,save=True,final=False)
    if op in ("summary","status","review-plan","review-implementation","accept","retro","trace","plan","audit","preflight"):
        view = inspect(work)
        data["audit"]={k:view[k] for k in ("verdict","presentation","next","next_phase","reason","replays")}
        if view.get("start_instruction") and data.get("phase")=="plan-review":
            data["next"]=view["reason"]
        if view["next_phase"]:
            limit=int(view["next_phase"])
            if limit<=6:
                data.update(can_begin=False,can_edit=False)
                data.pop("start_instruction",None)
                if data.get("phase")=="plan-review":
                    data["target"]="plan"
                if data.get("workflow_state")=="READY":
                    data["workflow_state"]="UNVERIFIED"
            if (limit<=6 and data.get("state") in ("READY","PLAN READY")) or data.get("state")=="COMPLETE":
                data.update(state="UNVERIFIED",next=view["next"],message=view["reason"])
            if data.get("verdict") in ("PASS","PASS_WITH_EXCLUSIONS") and (limit<=10 or op=="retro" or data.get("state")=="UNVERIFIED"):
                data.update(verdict=view["verdict"],message=view["reason"])
    return data


def _message_intent(work, message):
    """Classify the requested action before falling back to words in its object."""
    import intake
    status = re.search("進度|目前|狀態|尚未驗證", message)
    request = re.sub(r"^(?:請(?:你|幫我|協助|先)?|麻煩(?:你)?|我想|幫我)?\s*(?:只(?:想|要|是)?)?", "", message)
    if status and (re.match(r"查詢|查看|查進度|看|確認|知道|告訴我|問", request)
                   or re.search(r"(?:進度|狀態)(?:如何|怎麼樣)|[嗎呢？?]\s*$", message)):
        return "status"
    if intake.plan_only(message) or re.search("只.*規劃|擬定計畫|產生計畫",message):
        return "plan"
    if re.search("重跑|重新驗證|重新查驗",message):
        return "verify"
    if re.search("探索|釐清",message):
        return "explore"
    try:
        intake.implementation_instruction(work,"reply",message)
    except ValueError:
        if re.search("計[畫劃]書",message):
            return "plan"
        if status and not re.search("接續|續接|繼續", message):
            return "status"
        return "continue"
    return "apply"


def guide(root,args):
    """Read-only routing. Quote and authorize later using the unmodified user message."""
    from layout import SPECS
    from workspace import identifier
    message=args.message.strip()
    match=re.fullmatch(r"\$harness\s+(explore|plan|status|continue|apply|verify)(?:\s+([\w.-]+))?",message)
    action=match[1] if match else None
    requested=match[2] if match else None
    require(not (requested and args.work and requested!=args.work),"工作代號不一致")
    target=args.work or requested
    base=child(root,SPECS)
    choices=[]
    if not target:
        for entry in sorted(base.iterdir()) if base.is_dir() else ():
            if not entry.is_dir() or entry.is_symlink():
                continue
            try:
                work=child(base,identifier(entry.name))
                if mode(work)!="strict":
                    continue
                plan=read_json(child(work,"plan.json"))
                state=inspect(work)
                if state["next_phase"]:
                    choices.append(dict(work=entry.name,title=plan["request"][:80],phase=f"{display_phase(state):02d}"))
            except ERRORS:
                choices.append(dict(work=entry.name,title="需核對工作資料",phase="受阻"))
        if len(choices)!=1:
            return dict(state="SELECT" if choices else "NEW",choices=choices,target="plan",
                        next="選擇工作" if choices else "說明想完成的工作",can_begin=False,can_edit=False)
        target=choices[0]["work"]
    work=child(base,identifier(target))
    require(work.is_dir(),"找不到指定工作")
    if action is None:
        action=_message_intent(work,message)
    view=inspect(work)
    # Limit this turn without changing an existing grant in the journal.
    planning = action=="plan" and view.get("can_begin")
    n=6 if planning else display_phase(view)
    size=args.view or view["presentation"]
    group=(n-1)//3
    result=dict(work=target,state="GUIDE",intent=action,presentation=size,
                target=view.get("target","implementation"),can_begin=view.get("can_begin",False),
                can_edit=view.get("can_edit",False),
                activity=("釐清需求","規劃方案","開發與驗證","驗收與交付")[group],
                phase=f"{n:02d}",next=view["next"],reason=view["reason"],verdict=view["verdict"],
                evidence=f"audit {target} --explain",exclusions=view["exclusions"])
    if view.get("start_instruction"):
        result["start_instruction"]=view["start_instruction"]
    if planning:
        result.update(target="plan",can_begin=False,can_edit=False,
                      next=f"gate {target} --target plan",reason="本次只交付計畫，確認本版計畫後停止")
    if action=="verify":
        high=max((int(r["phase"]) for r in view["phases"] if r.get("proof")),default=0)
        flag="--through" if high in (6,11) else "--phase"
        result["next"]=f"replay {target} {flag} {high:02d}" if high else result["evidence"]
        eligible=[k for k,v in LIMITS.items() if v<=high]
        if eligible:
            result["then"]=f"gate {target} --target {eligible[-1]}"
    if size!="精簡":
        result["phases"]=[r for r in view["phases"] if size=="詳細" or (int(r["phase"])-1)//3==group]
    return result
