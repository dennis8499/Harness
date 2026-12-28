"""Independent CI consumer of the raw files. Never treats exit code zero alone as release approval."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))


def check(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def checksum(obj):
    return sha((json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode())


def read(work, path):
    target=work/path
    check(target.resolve()==target and target.is_relative_to(work),"證據路徑錯誤")
    body=target.read_bytes()
    if str(path).startswith(("evidence/","reviews/")):
        check(sha(body)==target.stem,"收據內容指紋")
    return json.loads(body)


def collect(work, gate, audit):
    from phase_evidence import render
    for name,body in render(work,audit).items():
        path=work/name
        check(path.resolve()==path and path.is_file() and path.read_bytes()==body,"V14 報告不一致 "+name)
    events=[]
    for line in (work/"progress.jsonl").read_text("utf8").splitlines():
        item=json.loads(line)
        ident=item.pop("digest")
        check(item["previous"]==(events[-1]["digest"] if events else None)
              and checksum(item)==ident,"事件鏈")
        events.append(dict(item,digest=ident))
    def latest(name):
        return next(e for e in reversed(events) if e["event"]==name)
    first=latest("plan")
    events=events[events.index(first):]
    plan=read(work,"plan.json")
    links=[row["proof"] for row in audit["phases"]]
    proofs=[read(work,p) for p in links]
    report=read(work,"acceptance.json")
    return dict(work=work.name,gate=gate,audit=audit,summary=report,plan=plan,
                ledger=read(work,"verification/ledger.json"),frozen=read(work,first["frozen"]),
                events=events,phases=proofs,links=links,begin=latest("begin"),accepted=latest("accept"),
                reviews=[read(work,latest(n)["proof"]) for n in ("plan-review","implementation-review")],
                replays=[read(work,audit["replays"][str(n)]) for n in (6,11)],
                products={k:read(work,p) for k,p in proofs[7]["evidence"]["fact"]["inputs"]["tests"].items()})


def validate(data):
    gate,audit=data["gate"],data["audit"]
    check(gate["target"]=="complete" and gate["state"]=="COMPLETE" and not gate.get("practice")
          and gate["verdict"]=="PASS" and gate["exit_code"]==0 and gate["work"]==audit["work"]==data["work"]
          and audit["state"]==audit["verdict"]=="PASS" and audit["schema"]==8,"V01 放行狀態")
    check(len(data["phases"])==len(data["links"])==len(audit["phases"])==11
          and len(set(data["links"]))==11,"V02 階段缺漏")
    for i,(proof,row) in enumerate(zip(data["phases"],audit["phases"])):
        check(proof.get("operation")=="phase-proof" and proof.get("work")==data["work"] and
              proof.get("evidence") and proof.get("run")==row["run"] and
              proof["evidence"]["previous_phase"]==(data["links"][i-1] if i else None),"V03 證據內容")
        fact=proof["evidence"]["fact"]
        check(fact["phase"]==row["phase"]==f"{i+1:02d}" and row["state"]=="PASS"
              and fact["expected"] and fact["control"]=="PASS" and
              checksum(fact["expected"])==checksum(fact["observed"]),"V03 控制組")
        wrong=fact["counterexample"]
        diff=[k for k,v in fact["expected"].items() if wrong["mutated"].get(k)!=v]
        check(wrong["result"]=="REJECTED" and diff==[wrong["assertion"]],"V09 指定反例")
    plan=data["plan"]
    check(plan.get("evidence_version")==8 and plan["checks"],"V12 缺少驗證範圍")
    for c in plan["checks"]:
        proof=data["products"][c["id"]]
        if c["kind"]!="auto":
            check(proof.get("observations") and proof["result"]=="PASS","人工觀測缺漏")
            continue
        readings=proof.get("runtime",[])
        required=c.get("runtime",[])
        check(c["cases"] and set(c["cases"])==set(c["case_tests"])==set(proof["case_results"])
              and all(any(r["test"] in c["case_tests"][key] for r in required) for key in c["cases"]),
              "V12 觀測分母縮小")
        check(len(readings)==len(required)>0 and all(set(r)=={"test","channel","observed"} for r in readings)
              and checksum(readings)==checksum([dict(test=r["test"],channel=r["channel"],observed=r["expected"])
                                                for r in required]),"V04 原始讀值")
        check(proof["result"]=="PASS" and proof["subject"]==gate["subject"] and
              all(set(names.values())=={"Passed"} for names in proof["case_results"].values()),"V13 產品版本")
        check(len(c["assertions"])==len(proof["assertions"])>0 and all(
              a["path"]==b["path"] and a["tests"]==b["tests"] and b["sha256"] and sha(a["quote"].encode())==b["quote_hash"]
              for a,b in zip(c["assertions"],proof["assertions"])),"V08 斷言保護")
        for f in c.get("faults",[]):
            actual=proof["fault_results"][f["id"]]
            check(actual["result"]=="PASS" and actual["fault"]==checksum(f) and actual["test"]==f["test"]
                  and actual["report_sha256"] and actual["exit"]!=0,"V09 指定反例")
    check(len(data["replays"])==2,"V05 完整重跑")
    for n,rec in zip((6,11),data["replays"]):
        check(rec["through"]==n and rec["full"] is True and rec["clean"] is True and rec["outcome"]=="PASS"
              and rec["links"]==data["links"][:n] and not rec["gaps"] and
              all(rec["observed"]["phase-"+f"{i+1:02d}"]==checksum(d["evidence"]["fact"])
                  for i,d in enumerate(data["phases"][:n])),"V05 完整重跑")
    check(len(data["reviews"])==2,"V06 審查缺漏")
    for order,r in zip((5,8),data["reviews"]):
        d=r["delegation"]
        check(d["dispatch_id"] and not d["dispatch_id"].startswith("fixture-")
              and d["agent_id"]==r["by"] and r["by"] not in plan["authors"] and r["verdict"]=="PASS"
              and d["subject"]==r["subject"]==data["phases"][order]["evidence"]["fact"]["inputs"]["subject"],
              "V06 審查來源")
    check(data["ledger"]["requirements"] and data["ledger"]==data["frozen"]["ledger"]
          and plan==data["frozen"]["plan"],"V07 凍結需求")
    check(not gate.get("exclusions") and not audit["exclusions"] and
          not data["phases"][9]["evidence"]["fact"]["inputs"]["exclusions"],"V10 部分通過")
    grant=data["begin"]["authorization"]
    check(any(e["event"]=="authorize" and e["digest"]==grant and e["revision"]==gate["revision"]
              and e["quote"]==data["begin"]["request"] for e in data["events"]),"V11 授權")
    check(gate["subject"]==audit["subject"]==data["accepted"]["subject"] and
          gate["revision"]==audit["revision"]==checksum(data["frozen"]),"V13 產品版本")
    check(data["summary"]==audit,"V14 摘要不一致")
    return dict(work=data["work"],revision=gate["revision"],subject=gate["subject"],
                verdict="PASS",phases=11,replays=2)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("work")
    args=parser.parse_args()
    try:
        check(re.fullmatch(r"[\w][\w.-]{0,79}",args.work),"工作代號")
        base=Path.cwd()/".harness/specs"/args.work
        check(base.resolve()==base,"工作路徑")
        def invoke(*args):
            result=subprocess.run([sys.executable,"-I","-B","-X","utf8",Path(__file__).with_name("workflow.py"),
                                   *args],capture_output=True,timeout=300)
            obj=json.loads(result.stdout)
            check(result.returncode==0 and obj.get("verdict")=="PASS",
                  str(obj.get("verdict","UNVERIFIED"))+" "+str(obj.get("reasons",obj.get("reason",""))))
            return obj
        gate=invoke("gate",args.work,"--target","complete")
        report=invoke("audit",args.work)
        output=validate(collect(base,gate,report))
        check(invoke("gate",args.work,"--target","complete")==gate,"查驗期間變動")
    except (ValueError,TypeError,KeyError,AttributeError,StopIteration,IndexError,OSError,subprocess.SubprocessError) as e:
        print(json.dumps(dict(verdict="BLOCKED",reason=str(e)),ensure_ascii=False))
        return 2
    print(json.dumps(output,ensure_ascii=False))
    return 0


if __name__=="__main__":
    sys.exit(main())
