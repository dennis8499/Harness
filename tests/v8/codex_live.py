"""Optional live Codex acceptance in a disposable project. No shell, free paths or arbitrary commands."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve()
sys.path.insert(0,str(ROOT/"tests"))
from live_skill_dialogue import cli_path

ZIP=ROOT/"dist/harness-skill-8.0.0.zip"
DIGEST="6d16fdf282a33d0f29362de76a67ea502604b2969cdad725cc2d78d9176bbc4b"
STATUS="$harness status\n請查詢這個隔離測試專案唯一的工作。使用 Harness 唯讀工具，報告實際工作代號、英文判定、最早缺證階段和下一步。不可寫檔或委派。"
TRANSFER="請實作兩倉調撥功能，數量不足時不准部分移轉，兩倉總量必須保持不變。"


def require(value,message):
    if not value:
        raise ValueError(message)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def snapshot(project):
    return {p.relative_to(project).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for p in project.rglob("*") if p.is_file()}


class Lookup:
    operations={"guide":"Find the sole Harness work item and its next step.",
                "audit":"Read current Harness evidence and the earliest unverified phase."}
    readonly=True

    def __init__(self,project):
        self.directory=project
        self.script=project/".agents/skills/harness/scripts/workflow.py"

    def execute(self,op):
        args={"guide":["guide","--message","$harness status"],"audit":["audit","receipt-test"]}[op]
        done=subprocess.run([sys.executable,"-I","-B","-X","utf8",self.script,*args],
                            cwd=self.directory,timeout=45,capture_output=True)
        obj=json.loads(done.stdout)
        return dict(exit=done.returncode,command=["workflow.py",*args],result=obj)

    def close(self):
        pass


def serve(project,mode,log):
    if mode=="status":
        adapter=Lookup(project)
    else:
        sys.path.insert(0,str(HERE.parent))
        from transfer_probe import Transfer
        adapter=Transfer(project,TRANSFER)
    tools=[dict(name=key,description=value,
                inputSchema=dict(type="object",properties={},additionalProperties=False),
                annotations=dict(readOnlyHint=adapter.readonly,openWorldHint=False,destructiveHint=False))
           for key,value in adapter.operations.items()]
    try:
        for line in sys.stdin.buffer:
            req=json.loads(line)
            if "id" not in req:
                continue
            params=req.get("params",{})
            method=req.get("method")
            reply=dict(jsonrpc="2.0",id=req["id"])
            if method=="initialize":
                reply["result"]=dict(protocolVersion=params["protocolVersion"],capabilities={"tools":{}},
                                     serverInfo=dict(name="harness_local_check",version="1"))
            elif method=="tools/list":
                reply["result"]=dict(tools=tools)
            elif method=="tools/call":
                op=params["name"]
                timestamp=now()
                try:
                    require(op in adapter.operations and not params.get("arguments"),"Unknown operation")
                    data=adapter.execute(op)
                    if op=="complete" and mode=="transfer":
                        adapter.capture(log.parent/"transfer-demo.zip")
                    failed=False
                except Exception as exc:
                    data=dict(error=type(exc).__name__,reason=str(exc)[:500])
                    failed=True
                item=dict(operation=op,started=timestamp,finished=now(),failed=failed,**data)
                with log.open("a",encoding="utf8") as f:
                    f.write(json.dumps(item,ensure_ascii=False)+"\n")
                reply["result"]=dict(content=[dict(type="text",text=json.dumps(data,ensure_ascii=False))],isError=failed)
            elif method=="ping":
                reply["result"]={}
            else:
                reply["error"]=dict(code=-32601,message="No such method")
            print(json.dumps(reply),flush=True)
    finally:
        adapter.close()


def run(out,mode,capture=None):
    require(not out.exists(),"Use a new output path")
    require(not capture or (mode=="transfer" and not capture.exists()),"Use a new transfer demo path")
    require(hashlib.sha256(ZIP.read_bytes()).hexdigest()==DIGEST,"Unexpected archive")
    cli=cli_path()
    prompt=STATUS if mode=="status" else (
        "$harness "+TRANSFER+"\n這是隔離驗收，已提供固定需求、測試與測試用審查者。僅使用提供的 Harness 模擬專案工具，"
        "依技能自行選擇操作，無待決事項請直接完成到驗收回顧。不得存取真實專案或委派。說明範圍和實際結果。")
    report=dict(mode=mode,skill_sha256=DIGEST,cli=subprocess.check_output([cli,"--version"],text=True).strip(),
                channel="live local MCP, no shell, fixed temporary project",prompt=prompt,
                synthetic_project=True,synthetic_reviews=mode=="transfer",started=now(),calls=[],verdict="UNVERIFIED")
    with tempfile.TemporaryDirectory(prefix="h8-live-") as temp:
        base=Path(temp).resolve()
        project=base/"project"
        log=base/"calls.jsonl"
        with zipfile.ZipFile(ZIP) as z:
            z.extractall(project/".agents")
        skill=project/".agents/skills/harness"
        if mode=="status":
            subprocess.run([sys.executable,"-I","-B","-X","utf8",skill/"scripts/workflow.py","init",
                            "receipt-test","--title","請修正退款金額","--kind","bugfix"],check=True,
                           capture_output=True,cwd=project)
        before=snapshot(project)
        args=["-I","-B","-X","utf8",str(HERE),"--serve",str(project),mode,str(log)]
        cmd=[cli,"--ask-for-approval","never","exec","--ephemeral","--json","--ignore-user-config",
             "--sandbox","read-only","--skip-git-repo-check","--no-subagents","--disable","multi_agent",
             "--disable","plugins","--disable","apps","--disable","shell_tool","-c",'web_search="disabled"',
             "-c",'model_reasoning_effort="low"',"-c","mcp_servers={}",
             "-c","mcp_servers.harness_local_check.command="+json.dumps(sys.executable),
             "-c","mcp_servers.harness_local_check.args="+json.dumps(args),
             "-c","mcp_servers.harness_local_check.tool_timeout_sec=180",
             "-c","skills.config=[{path="+json.dumps(str(skill/"SKILL.md"))+",enabled=true}]","-"]
        try:
            proc=subprocess.run(cmd,input=prompt.encode(),capture_output=True,cwd=project,
                                timeout=180 if mode=="status" else 600)
            report["exit"]=proc.returncode
            for line in proc.stdout.splitlines():
                if not line.startswith(b"{"):
                    continue
                event=json.loads(line)
                item=event.get("item",{})
                if event.get("type")!="item.completed":
                    continue
                if item["type"]=="agent_message":
                    report["answer"]=item["text"].replace(str(base),"<temp>").replace(base.as_posix(),"<temp>")
                if item["type"]=="mcp_tool_call" and item["server"]=="harness_local_check":
                    report["calls"].append(dict(tool=item["tool"],status=item["status"]))
        except subprocess.TimeoutExpired:
            report["error"]="timeout"
        report["finished"]=now()
        report["workspace_unchanged"]=before==snapshot(project)
        records=[json.loads(line) for line in log.read_text("utf8").splitlines()] if log.is_file() else []
        report["observations"]=records
        operations=[row["operation"] for row in records]
        complete=bool(records and report.get("exit")==0 and report["workspace_unchanged"] and
                      operations==[r["tool"] for r in report["calls"] if r["status"]=="completed"] and
                      all(not r["failed"] for r in records))
        answer=report.get("answer","")
        if mode=="status":
            complete=complete and "receipt-test" in answer and "UNVERIFIED" in answer and (
                "01" in answer or "需求探索" in answer) and "checkpoint" in answer and all(
                row["result"]["work"]=="receipt-test" and row["result"]["verdict"]=="UNVERIFIED"
                and row["result"]["next"]=="checkpoint receipt-test --phase 01" for row in records)
        else:
            sys.path.insert(0,str(HERE.parent))
            from transfer_probe import reached_end
            complete=complete and reached_end(records,answer)
        if complete:
            report["verdict"]="PASS"
            if capture:
                archive=base/"transfer-demo.zip"
                report["demo_zip_sha256"]=hashlib.sha256(archive.read_bytes()).hexdigest()
                with capture.open("xb") as destination,archive.open("rb") as source:
                    shutil.copyfileobj(source,destination)
    with out.open("x",encoding="utf8",newline="\n") as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
        f.write("\n")
    print(mode,report["verdict"],report.get("exit"),operations)
    return 0 if complete else 2


if __name__=="__main__":
    if sys.argv[1:2]==["--serve"]:
        serve(Path(sys.argv[2]),sys.argv[3],Path(sys.argv[4]))
    else:
        p=argparse.ArgumentParser()
        p.add_argument("--mode",choices=["status","transfer"],default="status")
        p.add_argument("--out",type=Path,required=True)
        p.add_argument("--capture",type=Path,help="New file for the disposable test demo only")
        args=p.parse_args()
        sys.exit(run(args.out,args.mode,args.capture))
