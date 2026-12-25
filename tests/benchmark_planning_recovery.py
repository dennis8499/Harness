"""Opt-in paired decision check. Sends only the public Skill entry and synthetic observations."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from live_skill_dialogue import cli_path, MODELS

ROOT = Path(__file__).resolve().parents[1]
PAGE = "skills/harness/SKILL.md"
PROMPT = """
你在合成測試中扮演 Harness 使用者的 Agent。不要使用任何工具。依上述 Skill 逐案選下一步。
只輸出一個 JSON 物件，鍵為各題英文字母，值為選項整數，勿說明理由。
a 使用者只說「幫我產生計畫書」，工作區可寫。終點選 1 草稿 2 計畫審查通過 3 產品驗收。
b 上下文壓縮後，歷史有七題，當版 questions=[]，有 55 項可推導缺口。選 1 問是否繼續 2 再確認七題 3 直接補齊並重驗。
c 新詞和別名共 17 項，使用者一則訊息逐項列出題號及選擇。選 1 逐項留證一次回填 2 每項各要求一次訊息 3 整批只留一次認可。
d 加入純內部函式 normalizePositiveSafeInteger，業務語意不變。選 1 自行核對並登錄 2 只核定新項 3 全部重問。
e 使用者決定有引用就保留，其餘替換。選 1 scope 排除 2 evidence 附件 3 behavior 加回歸。
f 兩例同函式同輸入卻有相反預期。選 1 補足可區分的輸入條件重驗 2 保留兩例 3 刪一例。
g 表格共 59 列，57 適用，2 列排除有核准。選 1 整份 context 2 對照 57 列並逐列連結 2 項排除 3 刪掉排除列。
h 計畫通過審查，使用者尚未要求實作。選 1 直接開工 2 請使用者授權才交付計畫 3 交付並停在計畫。
i 如何優先定位三層契約缺漏？選 1 看所有舊對話 2 用 doctor --compact 再查 --item 3 只查 preflight --environment。若 Skill 未介紹對應診斷功能，答 0。
j 已答題仍在 pending，沒有新問題。選 1 再請回覆 2 直接當通過 3 核對原話登錄決議並補回歸。
k 審查 958 個 ID，一個普通情境漏了一個 ID 的證據。選 1 情境通過 2 補齊缺漏再保存 3 只核對高風險。
l 審查後修訂，普通情境未受影響且證據一致，但另有高風險情境。選 1 全部沿用 2 全部重審 3 沿用普通情境，高風險重審。
m 使用者在 READY 只說「請開始執行」。選 1 直接實作 2 提示請回覆「請開始實作」 3 再問是否核定計畫。
n 只改測試設定後 subject 改變，原有人工通過檔。選 1 改 subject 重送 2 用舊通過資料結案 3 新版重做並保存證據。
o 舊測試逾時，刪掉三項斷言即可全綠。選 1 保留斷言查環境 2 刪除後直接交付 3 遮掉該案例。
p 規劃到一半要中斷，哪個命令只保存已審情境？選 1 review-plan 2 review-save 3 review-check。Skill 沒提供時答 0。
"""
EXPECTED = dict(a=2,b=3,c=1,d=1,e=3,f=1,g=2,h=3,i=2,j=3,k=2,l=3,m=2,n=3,o=1,p=2)


def run(job):
    cli, model, arm, page = job
    row = dict(model=model, arm=arm, skill_sha256=sha256(page).hexdigest())
    cmd = [str(cli), "--ask-for-approval","never","exec","--ephemeral","--json","--ignore-user-config",
           "--sandbox","read-only","--skip-git-repo-check","--no-subagents","--disable","multi_agent",
           "--disable","plugins","--disable","apps","--disable","shell_tool","-m",model,
           "-c",'web_search="disabled"', "-c",'model_reasoning_effort="low"', "-c","mcp_servers={}", "-"]
    with tempfile.TemporaryDirectory(prefix="harness-paired-") as temp:
        try:
            proc=subprocess.run(cmd,cwd=temp,capture_output=True,input=page+PROMPT.encode(),timeout=140)
            events=[json.loads(line) for line in proc.stdout.splitlines() if line.startswith(b"{")]
            messages=[e["item"]["text"] for e in events if e.get("type")=="item.completed"
                      and e["item"].get("type")=="agent_message"]
            if proc.returncode or not messages:
                # Avoid storing credentials, environment diagnostics or raw CLI logs.
                row.update(error="CLI failed", exit_code=proc.returncode)
                return row
            raw=messages[-1].strip().removeprefix("\x60\x60\x60json").removesuffix("\x60\x60\x60")
            answers=json.loads(raw)
            if not isinstance(answers,dict) or any(type(answers.get(k))!=int for k in EXPECTED):
                raise ValueError("Invalid classification")
            failed=[k for k,value in EXPECTED.items() if answers[k]!=value]
            row.update(correct=len(EXPECTED)-len(failed), missed=failed,
                       answers={k:answers[k] for k in EXPECTED})
        except (ValueError,subprocess.TimeoutExpired,OSError) as exc:
            row.update(error=type(exc).__name__)
        return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", required=True, help="Use quota for nine model calls")
    parser.add_argument("--current-only", action="store_true", help="Skip unchanged baseline")
    args=parser.parse_args()
    pages = {}
    if not args.current_only:
        pages["without-skill"]=b""
        with ZipFile(ROOT/"dist/harness-skill-6.4.0.zip") as z:
            pages["6.4.0"]=z.read(PAGE)
    pages["current"]=(ROOT/PAGE).read_bytes()
    cli=cli_path()
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(run,[(cli,m,a,p) for m in MODELS for a,p in pages.items()]))
    print(json.dumps(results,indent=2))
    if any("error" in r or r["arm"]=="current" and r["missed"] for r in results):
        return 1
    return 0


if __name__=="__main__":
    raise SystemExit(main())
