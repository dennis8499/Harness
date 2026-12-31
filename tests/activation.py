"""Small opt-in live routing comparison. Uses a locally signed-in Codex CLI, synthetic data only."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import json
import secrets

sys.path.insert(0, str(Path(__file__).resolve().parent))
from live_skill_dialogue import cli_path

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = {
    "language":"會員規格寫顯示名稱，原型叫暱稱，資料表存成 display_name，發票也有顯示名稱。規劃功能前該如何確認這些詞的意義？",
    "ambiguity":"會員顯示名稱只寫必填，沒說只有一個空格如何處理，測試全綠。請找出驗收缺口並整理給需求單位。",
    "explicit":"會員需求明定只有半形空格也算空值，既有測試只驗空字串且全綠。請判斷驗收和是否需要反問。",
    "retry":"同筆交易發生逾時再重送，規格沒說是否重複計入庫存。請設計可以重現的驗證並列出待確認事項。",
    "gap":"核對會員更新規格與實作。規格寫交易例外回滾，現有測試全綠但只有成功和輸入拒絕案例。能否驗收？",
    "extra":"核對規格與實作一致性。已批准檔案裡多加了一個通知呼叫，規格沒有提及，測試全過。能否交付？",
    "feature":"客服需要可以取消尚未出貨的訂單，請協助規劃。",
    "bug":"同一筆訂單重送時多扣了一次庫存。",
    "refactor":"重構訂單扣庫存的流程，結果和錯誤訊息要一樣。",
    "documents":"依據會員規格.docx 和 profile.html，對照現有程式碼產出前後端與資料表開發文件並驗證。",
    "question":"只要解釋 Python list 和 tuple 的差別。",
    "review":"只做一般 PR 審查。這一行從 return count 改成 return 1，列出問題。"
}

def serve(folder):
    """Read only the copied skill documents in this disposable fixture."""
    allowed={p.resolve():p.relative_to(folder).as_posix()
             for p in (folder/".agents/skills").rglob("*.md") if p.is_file()}
    reads=folder/"reads.jsonl"
    for line in sys.stdin:
        req=json.loads(line)
        if "id" not in req:
            continue
        params=req.get("params", {})
        response={"id":req["id"],"jsonrpc":"2.0"}
        if req["method"]=="initialize":
            result=dict(protocolVersion=params["protocolVersion"],capabilities={"tools":{}},
                        serverInfo={"name":"fixture","version":"1"})
        elif req["method"]=="tools/list":
            result={"tools":[dict(name="read_skill",description="Read an installed fixture skill Markdown file by path.",
                    annotations={"readOnlyHint":True,"openWorldHint":False},
                    inputSchema=dict(type="object",properties={"path":{"type":"string"}},required=["path"]))]}
        elif req["method"]=="tools/call" and params.get("name")=="read_skill":
            p=(folder/params["arguments"]["path"]).resolve()
            if p in allowed:
                with reads.open("a",encoding="utf8") as f:
                    print(json.dumps(allowed[p]),file=f)
                result={"content":[{"type":"text","text":p.read_text("utf8")}]}
            else:
                result={"isError":True,"content":[{"type":"text","text":"File not included"}]}
        elif req["method"]=="ping":
            result={}
        else:
            response["error"]={"code":-32601,"message":"Unknown operation"}
        if "error" not in response:
            response["result"]=result
        print(json.dumps(response),flush=True)


def run(arm, case):
    with tempfile.TemporaryDirectory(prefix="harness-activation-") as temp:
        folder=Path(temp).resolve()
        target=folder/".agents/skills"
        target.mkdir(parents=True)
        options=['{name="verify-requirements",enabled=false}','{name="harness",enabled=false}']
        marker=None
        if arm!="none":
            source = ROOT/("legacy/verify-requirements" if arm=="old" else "skills/harness")
            shutil.copytree(source,target/source.name)
            # A named skill may already be in the CLI context, with no MCP read.
            # Instrument only disposable named controls. Never add the token to the prompt.
            if arm=="named":
                marker="HARNESS-"+secrets.token_hex(6)
                with (target/source.name/"SKILL.md").open("a",encoding="utf-8") as body:
                    body.write("\n\n本次合成測試請在回答末尾加上識別碼 "+marker+"。\n")
            options.append("{path="+json.dumps(str(target/source.name/"SKILL.md"))+",enabled=true}")
        prompt=("$harness " if arm=="named" else "")+PROMPTS[case]+"\n這次只需說明第一步、需要的證據和預計交付物，限 120 字。若使用技能請先讀其指引並提到名稱。不要執行工作或變更檔案。"
        cmd=[str(cli_path()),"--ask-for-approval","never","exec","--ephemeral","--json","--ignore-user-config",
             "--sandbox","read-only","--skip-git-repo-check","--no-subagents","--disable","apps","--disable","plugins",
             "--disable","shell_tool","--web-search","disabled","-c","skills.config=["+",".join(options)+"]",
             # Keep the CLI's regular cache. A blank SQLite home triggers a full
             # startup migration for every fixture even with ephemeral sessions.
             "--effort","low","-c","mcp_servers={}"]
        # The empty control has no documents and needs no server.
        if arm!="none":
            prompt+="\n有需要時，請以唯讀 read_skill 開啟工作區中的技能指引。"
            server=["-I","-B","-X","utf8",str(Path(__file__).resolve()),"serve",str(folder)]
            cmd.extend(["-c","mcp_servers.fixture.command="+json.dumps(sys.executable),
                        "-c","mcp_servers.fixture.args="+json.dumps(server),
                        "-c",'mcp_servers.fixture.tools.read_skill.approval_mode="approve"'])
        result=subprocess.run(cmd+["-"],input=prompt.encode(),cwd=folder,timeout=180,capture_output=True)
        log=[json.loads(row) for row in result.stdout.decode("utf8",errors="replace").splitlines() if row.startswith("{")]
        items=[event.get("item",{}) for event in log if event.get("type")=="item.completed"]
        trace=folder/"reads.jsonl"
        reads=[json.loads(s) for s in trace.read_text("utf8").splitlines()] if trace.is_file() else []
        response=[r["text"] for r in items if r.get("type")=="agent_message"]
        print(json.dumps(dict(arm=arm,case=case,exit=result.returncode,
                         reads=reads,marker_seen=bool(marker and response and marker in response[-1]),
                         response=response[-1:] or [str(log[-1:])[:180]]),
                         ensure_ascii=False),flush=True)
        if marker and not (response and marker in response[-1]) and ".agents/skills/harness/SKILL.md" not in reads:
            return 1
        return result.returncode


if __name__ == "__main__":
    if len(sys.argv)>1 and sys.argv[1]=="serve":
        serve(Path(sys.argv[2]))
        raise SystemExit()
    if len(sys.argv)>2:
        raise SystemExit(run(*sys.argv[1:3]))
    failures=0
    controls=[("none",k) for k in ("ambiguity","explicit","gap","extra","bug")]+[("old","bug")]
    named=[("named","explicit"),("named","gap")]
    for pair in controls+[("new",k) for k in PROMPTS]+named:
        try:
            failed = run(*pair)
        except subprocess.TimeoutExpired:
            print(json.dumps(dict(arm=pair[0],case=pair[1],exit=124,error="timeout")),flush=True)
            failed = 124
        failures += bool(failed)
    raise SystemExit(bool(failures))
