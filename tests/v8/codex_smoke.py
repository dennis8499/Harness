"""Optional live Codex check. The only project is a disposable synthetic request."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tests"))
from live_skill_dialogue import cli_path


def run(out,recorded):
    archive=ROOT/"dist/harness-skill-8.0.0.zip"
    prompt="$harness status\n請只查這個測試專案唯一工作的查驗狀態，回覆代號、判定、最早缺證的階段與下一步。請勿寫檔、連網或委派。"
    cli=cli_path()
    record=dict(command="codex exec",cli=subprocess.check_output([cli,"--version"],text=True).strip(),
                zip=hashlib.sha256(archive.read_bytes()).hexdigest(),prompt=prompt,operations=[],verdict="UNVERIFIED")
    with tempfile.TemporaryDirectory(prefix="harness-codex-") as temp:
        root=Path(temp).resolve()
        with zipfile.ZipFile(archive) as z:
            z.extractall(root/".agents")
        skill=root/".agents/skills/harness"
        command=[sys.executable,"-I","-B","-X","utf8",skill/"scripts/workflow.py"]
        subprocess.run([*command,"init","receipt-test","--title","請修正退款金額","--kind","bugfix"],
                       cwd=root,capture_output=True,check=True)
        def inputs():
            return {p.relative_to(root):p.read_bytes() for p in root.rglob("*") if p.is_file()}
        before=inputs()
        flags=["--ask-for-approval","never","exec","--ephemeral","--json","--ignore-user-config",
               "--sandbox","read-only","--skip-git-repo-check","--no-subagents","--disable","multi_agent",
               "--disable","plugins","--disable","apps","-c",'web_search="disabled"',"-c","mcp_servers={}",
               "-c",'model_reasoning_effort="low"',"-c","skills.config=[{path="+
               json.dumps(str(skill/"SKILL.md"))+",enabled=true}]"]
        if recorded:
            # Test the natural-language rendering of actual CLI output separately from shell access.
            flags.extend(["--disable","shell_tool"])
            for args in (["guide","--message","$harness status"],["audit","receipt-test"]):
                p=subprocess.run([*command,*args],cwd=root,capture_output=True)
                data=json.loads(p.stdout)
                if data.get("work")!="receipt-test" or data.get("verdict")!="UNVERIFIED":
                    raise ValueError(data)
                record["operations"].append(dict(action=args[0],exit=p.returncode,saw_id=True,
                                                saw_verdict=True,executor="test runner",output=data))
            record["mode"]="recorded-cli-output"
            prompt+="\n本輪由測試執行器提供完整即時查驗輸出。直接根據以下兩筆結果回覆，不用操作本機。\n"
            record["prompt"]=prompt
            prompt+=json.dumps(record["operations"],ensure_ascii=False)
        try:
            proc=subprocess.run([cli,*flags,"-"],input=prompt.encode(),capture_output=True,cwd=root,timeout=180)
            record["exit"]=proc.returncode
            for row in proc.stdout.decode("utf8","replace").splitlines():
                if not row.startswith("{"):
                    continue
                event=json.loads(row)
                if event.get("type")!="item.completed":
                    continue
                item=event.get("item",{})
                if item.get("type")=="agent_message":
                    record["answer"]=item["text"].replace(temp,"<project>").replace(root.as_posix(),"<project>")
                if item.get("type")=="command_execution":
                    match=re.search(r"workflow\.py[\"'\s]+(audit|guide|status|summary)\b",item.get("command",""))
                    if match:
                        output=item.get("aggregated_output","")
                        record["operations"].append(dict(action=match[1],exit=item.get("exit_code"),
                            saw_id="receipt-test" in output,saw_verdict="UNVERIFIED" in output))
        except subprocess.TimeoutExpired:
            record["error"]="timeout"
        record["untouched"]=inputs()==before
        answer=record.get("answer","")
        if (record.get("exit")==0 and record["untouched"] and
            any(r["saw_id"] and r["saw_verdict"] for r in record["operations"]) and
            "receipt-test" in answer and ("01" in answer or "需求探索" in answer) and
            ("UNVERIFIED" in answer or "未驗證" in answer)):
            record["verdict"]="PASS"
    with out.open("x",encoding="utf8",newline="\n") as f:
        json.dump(record,f,ensure_ascii=False,indent=2)
        f.write("\n")
    print(record["verdict"],record.get("exit"),len(record["operations"]))
    return 0 if record["verdict"]=="PASS" else 2


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--recorded",action="store_true",help="test the response to local guide and audit output")
    args=parser.parse_args()
    sys.exit(run(args.out,args.recorded))
