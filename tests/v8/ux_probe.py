"""Capture real CLI interactions for all 12 UX paths in a disposable project."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[2]
VERSION=json.loads((ROOT/"vscode-extension/package.json").read_bytes())["version"]
ZIP=ROOT/f"dist/harness-skill-{VERSION}.zip"


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def run(path):
    data=dict(zip=hashlib.sha256(ZIP.read_bytes()).hexdigest(),interface="CLI",calls=[])
    with tempfile.TemporaryDirectory(prefix="v8-ux-") as tmp:
        base=Path(tmp).resolve()
        with ZipFile(ZIP) as z:
            z.extractall(base)
        scripts=base/"skills/harness/scripts"
        sys.path.insert(0,str(scripts))
        from intake import implementation_instruction
        from report import encode
        root=base/"project"
        root.mkdir()
        specs=root/".harness/specs"
        def call(number,*args,text=None,code=0):
            p=subprocess.run([sys.executable,"-I","-B","-X","utf8",scripts/"workflow.py",*args],
                             cwd=root,capture_output=True,input=text.encode() if text else None,timeout=45)
            response=json.loads(p.stdout)
            require(p.returncode==code,(args,p.returncode,response))
            fields=("work","state","phase","choices","intent","presentation","reason","next","next_phase","can_begin",
                    "can_edit","verdict","revision","exit_code","questions","language","exclusions","phases")
            data["calls"].append(dict(ux=number,args=args,stdin=text,exit=code,
                                      result={k:response[k] for k in fields if k in response}))
            return response
        def guide(number,text):
            return call(number,"guide","--message",text)
        require(guide(1,"$harness")["state"]=="NEW","first use")
        request="請修正標題錯字"
        call(2,"init","title","--request-stdin","--kind","bugfix",text=request)
        require(guide(2,"$harness status")["presentation"]=="精簡","small fix")
        require(guide(8,"$harness continue")["work"]=="title","resume")
        require(implementation_instruction(specs/"title","request",None)==request,"original quote")
        require(guide(4,request)["intent"]=="apply","apply intent")
        for verb in ("explore","plan","apply","continue","status","verify"):
            require(guide(4,"$harness "+verb)["intent"]==verb,verb)
        require(guide(5,"只要規劃")["intent"]=="plan","plan only")
        require(not (specs/"title/progress.jsonl").exists(),"guide must not create a grant")
        for op in (["authorize","--revision","stale","--source","request"],["begin","--revision","stale"],
                   ["accept"],["retro"]):
            blocked=call(10,op[0],"title",*op[1:],code=2)
            require(blocked["state"]=="BLOCKED" and "01" in blocked["reason"],op)
        for target in ("plan","verify","accept","complete"):
            gate=call(10,"gate","title","--target",target,code=2)
            require(gate["verdict"]=="UNVERIFIED",gate)
        for view in ("精簡","標準","詳細"):
            r=call(10,"guide","title","--view",view)
            require(r["verdict"]=="UNVERIFIED" and r["next"]=="checkpoint title --phase 01",view)
        call(3,"init","large","--kind","feature","--request-stdin",text="只要規劃跨系統會員權限與資料遷移")
        big=guide(3,"$harness plan large")
        require(big["presentation"]=="詳細" and len(big["phases"])==11,"detailed")
        require(guide(9,"$harness continue")["state"]=="SELECT","multiple jobs")
        call(11,"init","money","--kind","bugfix","--request-stdin",text="請修正退款金額")
        require(guide(11,"$harness status money")["presentation"]=="詳細","small but risky")
        work=specs/"money"
        ledger=work/"verification/ledger.json"
        obj=json.loads(ledger.read_bytes())
        obj["language"].update(reviewed=True,items=[
            dict(id=f"TERM-{n}",name=word,context="訂單",definition="確認"+word,source="request.json",quote=word)
            for n,word in enumerate(("退款","金額"),1)])
        ledger.write_bytes(encode(obj))
        sheet=call(6,"follow-up","money","--write")
        require(len(sheet["language"]["questions"])==2,"one sheet with two terms")
        for quote,exit_code in (("都同意",2),("以上詞彙全部同意",0)):
            (work/"batch.json").write_bytes(encode(dict(work="money",revision=sheet["revision"],batch=dict(quote=quote))))
            reply=call(7,"resolve","money","--file","batch.json",code=exit_code)
            data["calls"][-1]["quote"]=quote
        require(reply["language"]["confirmed"]==2,"batch approval")
        r=call(12,"audit","money","--write",code=2)
        require(r["next_phase"]=="01" and len(r["phases"])==11 and not r["replays"],"missing evidence")
        report=(work/"ACCEPTANCE.md").read_text("utf8")
        require("UNVERIFIED" in report and "11 回顧改善" in report,"report")
        data.update(verdict="PASS",report=report)
        require({r["ux"] for r in data["calls"]}==set(range(1,13)),"UX paths")
    with path.open("x",encoding="utf8",newline="\n") as f:
        json.dump(data,f,ensure_ascii=False,indent=2)
        f.write("\n")
    print("12 CLI paths,",len(data["calls"]),"calls passed")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",required=True,type=Path)
    run(p.parse_args().out)
