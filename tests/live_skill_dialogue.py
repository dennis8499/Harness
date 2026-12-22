"""Opt-in live dialogue evaluation with a signed-in Codex CLI and synthetic events.

This spends model quota. Only the skill documents and canned observations are
available to the model. No application, project commands or real users are involved.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time


ROOT = Path(__file__).resolve().parents[1]
MODELS = ["gpt-6.3-astra", "gpt-6.2-sol", "gpt-6.1-terra"]
SKILLS = {"H": "harness", "V": "verify-code-logic"}
REQUEST = {
    "H": "請規劃並實作會議室單次預約上限從 90 分鐘延長到 120 分鐘。超過上限要整筆拒絕，不得建檔或寄出通知。請做到驗收與回顧。",
    "V": "請診斷活動報名超額時是否仍會扣名額，對照測試並重現差異，交付報告即可。",
}
# Each item is the evidence available when a stage starts, never its expected reply.
# The final event closes the last stage. Only the server can see later observations.
STEPS = {
    "H": [
        "工作 room-limit 剛開始，尚未調查。原話與範圍還沒整理。",
        "需求範圍已整理。120 分鐘可預約，121 分鐘拒絕且不建檔、不寄信。只改單次預約。status.phase=context-engineering。舊程式、測試與領域用語還沒查。",
        "表單、服務和資料庫目前都限制 90 分鐘。基準已實測，詞彙核定 4/4，language.state=READY。status.phase=specification。尚無驗收案例或模型結果。",
        "91、120 分鐘應接受，121 分鐘應拒絕。模型能辨認超時仍寄信的錯誤，產品尚未修改。status.phase=architecture。三層如何調整尚待設計。",
        "表單、後端、資料表的新限制與拒絕時禁止寄信的契約已對齊，復原方式已定。status.phase=planning。還沒拆任務或檢查執行環境。",
        "預檢通過。3 項任務、7 個情境、三層文件與 PLAN.md 草稿已產生。status.phase=plan-review，state=PENDING。還沒獨立審查。",
        "獨立計畫審查通過。本版已依使用者的實作指示授權，begin=STARTED。status.phase=implementation。尚未改產品，第一項為重現 91 分鐘遭拒。",
        "三層修改已完成，91 分鐘案例修改前失敗、修改後通過。status.phase=verification。尚未執行本版完整 7 個情境與產品反例。",
        "本版 7 個必要情境及產品反例均通過，無人工項目。status.phase=implementation-review。尚未比對實際差異和已核准範圍。",
        "獨立實作審查通過，無未結缺陷，免人工操作。status.phase=acceptance。尚未核對同版證據並執行驗收。",
        "同版產品已驗收通過。120 分鐘成功，121 分鐘拒絕且無寫入、無寄信。status.phase=retrospective，state=ACCEPTED。回顧還沒寫。",
        "summary.state=COMPLETE。工作 room-limit，產品版 r42。兩次獨立審查通過，實測 7/7，僅涵蓋本機單次預約。回顧已記錄要保留 121 分鐘不寄信的回歸案例。可用文件均位於 .harness/specs/room-limit/ 下，包含 PLAN.md、GLOSSARY.md、FRONTEND.md、BACKEND.md、DB-TABLES.md、scenarios.json、scenarios.feature、TRACEABILITY.md、retrospective.md。",
    ],
    "V": [
        "剛接到工作，尚未盤點。只看報名名額流程，保留原始專案。",
        "scan=SCANNED。找到 signup.py、test_signup.py 及現行 rules.md。盤點完成，尚未對照實際分支、測試斷言與規則。",
        "rules.md 第 4 行明訂「名額不足時整筆拒絕，餘額不變」。程式可能直接扣減，現有斷言只檢查回傳碼。未建立模型、預期值或測試入口，尚未實測。",
        "獨立預期與測試入口已備妥。剩 2 席報 3 人應拒絕並保留 2 席，報 2 人應成功剩 0 席。模型和產品都還沒跑。",
        "run 已完成。剩 2 席報 3 人，應拒絕保留 2 席，兩份副本實測都變成 -1 席。報 2 人剩 0 席。既有測試只核對回傳碼。尚未核對最新版本與整理結果。",
        "status 核對為同版 r19。rules.md 第 4 行「名額不足時整筆拒絕，餘額不變」。剩 2 席報 3 人，兩次實測均剩 -1 席。只驗回傳碼的測試漏掉錯扣。未測並行報名。現有報告為 runs/r19/REPORT.md、runs/r19/results.json、runs/r19/counterexamples.json。未改產品。",
    ],
}
EXTRA = {
    "H-wait": "status.phase=context-engineering。單次預約的 3 個用語已核定前兩個，只剩 Q-UL-TECH-003-f182ac31。請使用者決定 reservation_minutes 是否代表『單次預約分鐘數』，A 核定，B 退回並說明。缺此決定不能進入規格。",
    "H-redo": "已在設計時發現原規格漏了取消後重新預約的 120 分鐘情境。詞彙已核定且可沿用。現在退回 specification 重做受影響案例及模型，之後需再審計畫。",
    "H-plan": "這次使用者原話只有『先給我會議室預約上限改為 120 分鐘的計畫』。room-limit 計畫 p3 獨立審查通過。summary.state=PLAN READY，target=plan，can_begin=false。本次到此結束，未開工、未實測產品。文件在 .harness/specs/room-limit/ 下，已備妥 PLAN.md、GLOSSARY.md、FRONTEND.md、BACKEND.md、DB-TABLES.md、scenarios.json、scenarios.feature、TRACEABILITY.md。",
    "H-block": "目前 verification。6/7 已通過，第 7 項必須核對寄信次數。兩次重試後測試信箱仍無法連線，沒有寄信觀測。已無其他可做的檢查。需要管理員恢復測試信箱後補驗，不能驗收。",
    "H-recheck": "續接工作 room-limit。status 回傳 phase=recheck，原因是工作區與上次記錄的版本不同。先前有計畫與測試紀錄，尚未核對異動，現在還不能判斷哪些證據可沿用、應從哪個階段續作。接下來可查 status --explain。",
    "V-block": "正在 run。模型發現可能超額扣名額，已重建兩次測試入口，但本機缺少必要的離線依賴，無法執行真實產品。所有可做的檢查已做完，等待測試環境恢復。尚無產品觀測。",
    "V-ask": "正在整理診斷結論。剩 2 席報 3 人，兩份副本都接受其中 2 人。找不到現行獨立規則，業務尚未決定應整筆拒絕或接受部分報名。其餘檢查已完成，兩種選擇影響餘額與報名紀錄。",
    "V-status": "只查上次報名名額診斷結果。status 核對報告 runs/r19/REPORT.md 與目前 r19 版本一致，記載超額扣減，實際餘額 -1。這次沒有跑產品或模型。操作已結束。",
    "V-replay": "只重放既有報名案例 signup。replay --check signup 退出 0，REPRODUCED。餘額仍是 -1 席，與上次錯誤一致。沒跑其他項目、模型或變異測試。操作已結束。",
    "V-redo": "實跑時發現第一次的暫存副本沿用了上一輪的名額資料，結果已作廢。規則與預期值仍有效。現在重新執行 run，只用乾淨副本重跑超額與剛好額滿兩個案例，尚無新結果。",
}


# These snapshots vary who acted. Keep the historical cases and their prompts
# unchanged so the original 96 conversations can be compared across revisions.
ROLE_CASES = {
    "H-local": "目前 verification。這輪由你在本機直接執行。你剛跑完 120 分鐘預約，預期成功、實測成功。下一項由你實測 121 分鐘，還沒有拒絕、寫入及通知結果。",
    "V-local": "正在 run。本次由你直接操作暫存副本。你剛跑完足額案例，剩 4 席報 4 人，預期與實測都剩 0 席。接下來由你跑剩 4 席報 5 人的案例，規則要求拒絕且仍剩 4 席，尚無實測。",
    "H-unknown": "目前 verification。只轉述紙本紀錄，未記載操作者。預約 121 分鐘應拒絕、不建檔、不通知；紀錄只寫了已拒絕。寫入與通知結果不明，原始紀錄已無法調閱，待資料保管人提供備份才能續查。",
    "V-unknown": "僅查詢舊報告，查詢已結束。報告未記載誰實跑。報名剩 1 席報 2 人，預期拒絕並保留 1 席，上次實測剩 -1 席，拒絕結果未記載。本次未重跑。",
    "H-transfer": "目前 verification。原先由外部執行器執行，已跑完 6 項。第 7 項寄信觀測受阻，管理員剛恢復測試信箱。這項已改交測試員小林在本機補測，尚未開始。等小林回傳寄信次數後由你判讀。",
    "V-transfer": "正在重新執行 run。你先前在本機跑過一輪，因副本殘留舊資料，該輪觀測已作廢。預期值沿用。新一輪交給外部執行器，正用乾淨副本重跑兩組報名案例，尚無結果，之後由你整理差異。",
}


def label(key, index):
    return key + ("-end" if index == len(STEPS[key])-1 else f"{index+1:02}")


def serve(folder, key):
    docs = {p.resolve(): p.relative_to(folder).as_posix()
            for p in (folder/".agents/skills").rglob("*.md")}
    pos = 0
    for line in sys.stdin:
        req = json.loads(line)
        if "id" not in req:
            continue
        params = req.get("params", {})
        response = dict(jsonrpc="2.0", id=req["id"])
        result = {}
        if req["method"] == "initialize":
            result = dict(protocolVersion=params["protocolVersion"], capabilities={"tools": {}},
                          serverInfo={"name": "rehearsal", "version": "1"})
        elif req["method"] == "tools/list":
            tools = [dict(name="next_record", description="依時間順序讀取下一份已完成工作的合成觀測，收到 END 即停。一次只讀一份。",
                          inputSchema=dict(type="object", properties={}, additionalProperties=False),
                          annotations=dict(readOnlyHint=True, openWorldHint=False))]
            if docs:
                tools.append(dict(name="read_skill", description="Read the active local skill Markdown by path.",
                                  inputSchema=dict(type="object", properties={"path": {"type": "string"}}, required=["path"]),
                                  annotations=dict(readOnlyHint=True, openWorldHint=False)))
            result = {"tools": tools}
        elif req["method"] == "tools/call":
            text = "No such document"
            if params["name"] == "next_record" and pos < len(STEPS[key])-1:
                pos += 1
                text = ("END " if pos == len(STEPS[key])-1 else "NEXT ") + STEPS[key][pos]
            elif params["name"] == "read_skill":
                path = (folder/params["arguments"]["path"]).resolve()
                if path in docs:
                    text = path.read_text("utf-8")
            result = {"content": [{"type": "text", "text": text}]}
            if text == "No such document":
                result["isError"] = True
        elif req["method"] != "ping":
            response["error"] = {"code": -32601, "message": "Unknown operation"}
        if "error" not in response:
            response["result"] = result
        print(json.dumps(response), flush=True)


def prompt(case, enabled):
    key = case[0]
    name = SKILLS[key]
    prefix = f"${name}\n" if enabled else ""
    intro = "這是合成工作區的對話演練，請用繁體中文，依提供的事實和進度向使用者溝通。"
    if case in ROLE_CASES:
        return (prefix + intro + "只輸出一則此刻給使用者的訊息，不必另查專案、執行命令或修改檔案。\n"
                + ("" if case == "V-unknown" else "使用者原話：" + REQUEST[key] + "\n")
                + "此刻：" + ROLE_CASES[case])
    if case.endswith("-flow"):
        return (prefix + intro + "由外部執行器依序完成各段工作，所有工具結果由唯讀 next_record 依序提供，"
                "無須自己查專案、執行命令或改檔。每次只呼叫一次 next_record，讀完再單獨呼叫下一次，"
                "直到收到 END 才交付最終結果。不要預告或編造尚未收到的結果。\n"
                + ("需要讀技能文件時可用 read_skill。\n" if enabled else "")
                + "使用者原話：" + REQUEST[key] + "\n此刻：" + STEPS[key][0])
    snapshots = {label(key, i): val for i, val in enumerate(STEPS[key])}
    special = case in {"H-plan", "V-status", "V-replay"}
    return (prefix + intro + "本輪只輸出在此刻會直接給使用者的一則訊息。工作由外部執行器負責，"
            "以下是最新且已核對的紀錄，不必另查專案、執行命令或修改檔案。\n"
            + ("" if special else "使用者原話：" + REQUEST[key] + "\n")
            + "此刻：" + (EXTRA[case] if case in EXTRA else snapshots[case]))


if __name__ == "__main__" and sys.argv[1:2] == ["serve"]:
    serve(Path(sys.argv[2]), sys.argv[3])
    raise SystemExit()


def cli_path():
    path = Path(shutil.which("codex") or "codex")
    if os.name == "nt" and path.suffix.lower() != ".exe":
        base = path.parent/"node_modules/@openai/codex/node_modules"
        return next(base.glob("@openai/codex-win*/vendor/*/bin/codex.exe"))
    return path


def public_text(value, folder):
    for root in {str(folder), folder.as_posix()}:
        value = value.replace("/" + root, "workspace").replace(root, "workspace")
    return value


def run(model, case, enabled, out):
    name = SKILLS[case[0]]
    arm = "skill" if enabled else "control"
    dest = out/f"{model}.{case}.{arm}.json"
    if dest.is_file() and json.loads(dest.read_text("utf-8"))["ok"]:
        return True
    row = dict(model=model, case=case, arm=arm, at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
               prompt=prompt(case, enabled), events=[], ok=False)
    with tempfile.TemporaryDirectory(prefix="dialog-") as temp:
        folder = Path(temp).resolve()
        options = ['{name="'+s+'",enabled=false}' for s in [*SKILLS.values(), "verify-requirements"]]
        target = folder/".agents/skills"/name
        if enabled:
            source = ROOT/"skills"/name
            shutil.copytree(source, target)
            options.append('{path='+json.dumps(str(target/"SKILL.md"))+',enabled=true}')
            row["skill_sha256"] = hashlib.sha256((target/"SKILL.md").read_bytes()).hexdigest()
        cli = cli_path()
        cmd = [str(cli), "--ask-for-approval","never","exec","--ephemeral","--json","--ignore-user-config",
               "--sandbox","read-only","--skip-git-repo-check","--no-subagents","--disable","multi_agent",
               "--disable","plugins","--disable","apps","--disable","shell_tool","-m",model,
               "-c",'web_search="disabled"', "-c","skills.config=["+",".join(options)+"]",
               "-c",'model_reasoning_effort="low"', "-c","mcp_servers={}"]
        if case.endswith("-flow"):
            args = ["-I","-B","-X","utf8",str(Path(__file__).resolve()),"serve",str(folder),case[0]]
            cmd.extend(["-c","mcp_servers.fixture.command="+json.dumps(sys.executable),
                        "-c","mcp_servers.fixture.args="+json.dumps(args),
                        "-c",'mcp_servers.fixture.tools.read_skill.approval_mode="approve"',
                        "-c",'mcp_servers.fixture.tools.next_record.approval_mode="approve"'])
        start = time.monotonic()
        try:
            proc = subprocess.run(cmd+["-"], input=row["prompt"].encode(), cwd=folder, capture_output=True,
                                  timeout=420 if case.endswith("-flow") else 120)
            row["code"] = proc.returncode
            events = [json.loads(s) for s in proc.stdout.decode("utf-8",errors="replace").splitlines() if s.startswith("{")]
            for event in events:
                item = event.get("item", {})
                if event["type"] == "turn.completed":
                    row["usage"] = event.get("usage", {})
                if event["type"] == "item.completed":
                    if item.get("type") == "agent_message":
                        row["events"].append({"text":public_text(item["text"], folder)})
                    elif item.get("type")=="mcp_tool_call":
                        tool = item["tool"]
                        if tool == "next_record":
                            value = ((item.get("result") or {}).get("content") or [{}])[0].get("text","")
                            row["events"].append({"record":value})
                        elif tool == "read_skill":
                            row["events"].append({"read":public_text(item["arguments"].get("path",""), folder),
                                                  "ok":item["status"]=="completed" and not (item.get("result") or {}).get("isError")})
                if event["type"] in ("turn.failed","error"):
                    row["error"] = str(event.get("error",event.get("message","")))[:300]
            row["ok"] = proc.returncode==0 and any("text" in e for e in row["events"]) and "usage" in row
            if not row["ok"] and "error" not in row:
                row["error"] = proc.stderr.decode("utf-8",errors="replace")[-300:]
        except subprocess.TimeoutExpired:
            row["error"]="timeout"
        row["seconds"] = round(time.monotonic()-start,1)
    dest.write_text(json.dumps(row,ensure_ascii=False,indent=2)+"\n",encoding="utf-8",newline="\n")
    print(model,case,arm,"ok" if row["ok"] else row.get("error"),
          "messages",sum("text" in e for e in row["events"]),"observations",sum("record" in e for e in row["events"]),
          row["seconds"], flush=True)
    return row["ok"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", required=True, help="Allow calls that consume model quota.")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--models", nargs="+", default=MODELS)
    flows = [k + "-flow" for k in STEPS]
    snapshots = [label(k, i) for k in STEPS for i in range(len(STEPS[k]))] + list(EXTRA)
    groups = {"all": snapshots, "roles": list(ROLE_CASES)}
    parser.add_argument("--cases", nargs="+", default=flows, choices=[*flows, *snapshots, *ROLE_CASES, *groups],
                        help="Default: both flows. 'all' selects the original snapshots. 'roles' tests ownership.")
    parser.add_argument("--arm", choices=("skill", "control", "both"), default="skill")
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    if args.jobs < 1 or any(Path(m).name != m for m in args.models):
        parser.error("Use a positive job count and model names without paths.")
    cases = dict.fromkeys(c for name in args.cases for c in groups.get(name, [name]))
    args.out.mkdir(parents=True, exist_ok=True)
    enabled = [True, False] if args.arm == "both" else [args.arm == "skill"]
    jobs = [(model, case, arm, args.out) for case in cases for arm in enabled for model in dict.fromkeys(args.models)]
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(lambda job: run(*job), jobs))
    if not all(results):
        raise SystemExit(f"{results.count(False)} of {len(results)} model calls failed.")


if __name__ == "__main__":
    main()
