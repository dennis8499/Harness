"""Hand-authored notes about this single QA fixture, used only by release_examples.py."""
import json


OBSERVATIONS = {
    1: ("完整字串必須逐字相等，相同長度仍可能寫錯。",
        "比較成功回應與輸入全文，再重讀資料表，51 和 100 字都涵蓋舊上限以外的情況。",
        "member.py 的長度上界放寬到 100，UPDATE 和成功回應使用相同名稱。"),
    2: ("缺鍵、空值、非字串和超長都應先拒絕，不能為了驗長度先強制轉字串。",
        "422 與 INVALID_NAME 分別核對。以 total_changes 的增量捕捉寫入原值的情況，另比對兩筆原名。",
        "member.py 在進入交易前拒絕不合法名稱，長度上限改變後 101 字仍在拒絕區。"),
    3: ("身分檢查在長度檢查前，無權限且資料不合規時仍要回覆 403。",
        "未授權搭配 51、0、101 字，核對 FORBIDDEN、零異動及兩筆會員原值。",
        "member.py 的身分判斷仍在讀取表單之前。既有呼叫端依舊提供已驗證的會員代碼。"),
    4: ("合法名稱只可作用在傳入的會員，不能將主鍵固定為第一筆。",
        "核對寫入數和兩位會員的完整資料，特別以會員 2 提交 100 字。",
        "member.py 仍以 member_id 綁定 WHERE id，沒有更換身分來源。"),
    5: ("成功路徑必須提交，不能在同一連線看見值就當作成功。",
        "檢查資料回讀相符，另以 in_transaction 為假確認交易結束。",
        "member.py 的 with db 在傳回 200 之前結束，交易界線保持不變。"),
    6: ("寫入後的例外和輸入拒絕是兩條路徑，前者需觸發真正的回滾。",
        "AFTER UPDATE 觸發 RAISE(FAIL)，捕捉指定錯誤後比對兩筆原值及交易狀態。",
        "member.py 保留連線的交易區塊，例外傳給呼叫端，SQLite 會還原更新。"),
    7: ("靜態表單必須能輸入 100 字並送到原處理器。",
        "解析欄名、必填、可編輯狀態、上限、按鈕與 POST 目的地。未涵蓋瀏覽器互動。",
        "profile.html 只調整 maxlength，displayName、必填和提交介面均保留。"),
    8: ("SQLite 的欄位宣告還須配合 CHECK 和 NOT NULL 才能限制寫入。",
        "對照 PRAGMA 中的宣告與非空旗標，直接寫入邊界值，拒絕後再讀原值。",
        "schema.sql 的 VARCHAR 與 CHECK 同時放寬至 100，既有主鍵與兩筆範例資料不變。"),
}

HUNKS = {
    ("member.py",6): ("處理器接受一至一百字，拒絕純半形及全形空格。",
                      "舊有的 51 字拒絕改為成功。101 字仍須拒絕，身分優先順序、本人更新和交易處理不變。"),
    ("profile.html",6): ("表單 maxlength 與 100 字需求對齊。","保留欄名、必填和 POST 目標，避免表單先擋下合法名稱。"),
    ("schema.sql",3): ("同步調整 VARCHAR、CHECK 及純空格約束。","直接 SQL 與處理器接受相同長度，空字串與 NULL 仍不得寫入。"),
    ("test_current.py",16): ("更新原有表單斷言的上限。","保留欄名與必填檢查，另由表單解析測試核對操作性。"),
    ("test_current.py",19): ("將成功、拒絕與回讀值改到 100、101 字的新邊界。","原有 50、51 字由逐案測試保留，回讀仍要比對完整內容。"),
    ("test_current.py",25): ("將資料庫拒絕用例從 51 字移到 101 字。","避免把新規格已允許的長度繼續當作錯誤，仍需觀察 IntegrityError。"),
}


def annotate(note, work, template, implemented):
    assert work.name == "member-demo" and work.parents[3].name.startswith("harness6-examples-")
    plan = json.loads((work/"plan.json").read_bytes())
    ledger = json.loads((work/"verification/ledger.json").read_bytes())
    notes = {}
    note.update(derivation="必填和最多 100 字構成閉區間。另從舊版處理器追出身分優先與交易回滾義務。",
                challenges="分開核對 50、51、100、101 字及無權限伴隨錯誤輸入。另測寫入後例外。",
                limits="合成練習只涵蓋靜態 HTML、記憶體 SQLite 與常用 BMP 字元，未操作正式系統。")

    def add(key, judgment, quote, source="verification/ledger.json", **more):
        notes[key] = dict(judgment=judgment,evidence=dict(file=source,quote=quote),**more)

    add("ARCH-CASES","51、100 字應完整儲存，101 字、無權限、空白與寫入例外均應保留原值。","小明送出 51 字","scenarios.json")
    add("ARCH-C1","本人修改顯示名稱，未另建身分服務，亦不開放代改。","修改本人顯示名稱","plan.json")
    add("ARCH-C2","表單與處理器屬會員應用程式，持久化責任落在 SQLite。","會員資料庫","plan.json")
    add("ARCH-C3","核對表單提交、身分判斷及依會員編號更新，拒絕路徑不得進入寫入交易。","名稱更新處理器","plan.json")
    for row,reason in zip(ledger["language"]["items"], [
            "會員頁公開用名，登入帳號仍是另一概念。","會員身分決定可修改的資料列。",
            "更新動作涵蓋權限、有效輸入及交易。","暱稱在會員管理中只指向顯示名稱。",
            "表單使用小駝峰鍵名送出欄位。","請求沿用同一個小駝峰鍵接收名稱。",
            "持久層以底線欄位保存原值。","資料表存放會員資料，主鍵區分會員。",
            "會員服務採 POST 送至個人資料端點。","處理器驗證登入者後更新個人資料。"], strict=True):
        add(row["id"],reason,'"name": "'+row["name"]+'"')
    for row,reason in zip(plan["source_map"],["必填和上界需同時反映在三層。","拒絕結果和沒有寫入都要觀測。"]):
        add(row["id"],reason,row["quote"],"plan.json")
    for row,reason in zip(ledger["requirements"],["上下界都包含在內，長度 51 是越過舊上限的首例。",
            "拒絕仍要辨認權限和輸入錯誤的不同回應。","既有交易提供保留依據，須在已完成 UPDATE 後製造例外。"]):
        add(row["id"],reason,row["text"])
    for ac in ledger["acceptance"]:
        add(ac["id"],"核對會員代碼、長度、回應和異動筆數的組合。" if ac["id"]=="AC-1"
            else "交易回滾有獨立情境，前置拒絕不能代替此例。",ac["basis"])
        for case in ac["examples"]:
            add(case["id"],f"輸入 {case['args']} 應得 {case['expect']}，用以排除「{case['risk']}」。",case["risk"])
        for m in ac["mutations"]:
            add(m["id"],"錯誤模型應由固定案例辨認，特別核對「"+m["risk"]+"」。",m["risk"])
    for r in ledger["rules"]:
        add(r["id"],f"從「{r['quote']}」核對{r['when']}的結果，排除{r['forbidden']}。",r["quote"])
    for p in ledger["probes"]:
        add(p["id"],f"固定{p['kind']}情境使用 {p['case']}，核對輸入和控制組。",'"kind": "'+p["kind"]+'"')
    add("DEC-01","純空格拒絕需要對應同長度可見名稱，核對寫入次數和原值。",ledger["decisions"][0]["text"])
    for layer in ledger["development"].values():
        row, = layer
        add(row["id"], row["reason"],row["reason"])
    for task in plan["tasks"]:
        add(task["id"], task["deliverable"]+"，核對路徑 "+"、".join(task["paths"]),task["action"],"plan.json")
    for n,(judgment,assertions,implementation) in OBSERVATIONS.items():
        key = f"CLAIM-{n}"
        add(key,judgment,template["claims"][key]["method"],assertions=assertions,
            implementation=implementation if implemented else "預定核對 "+"、".join(template["claims"][key]["development"]))
    check, = plan["checks"]
    receipt = template["checklist"]["TEST-1"].get("receipt")
    add("TEST-1","逐名比對表單、處理器、SQL、回滾及既有回歸共 36 項。",
        '"passed": 36' if implemented else check["method"],receipt or "plan.json")
    cause = {
        "FAULT-1":"合法的 100 字在提交前被截為 50 字，回應會先失去後半段。",
        "FAULT-2":"超長拒絕路徑仍執行同值更新，僅比較最終姓名會漏掉寫入。",
        "FAULT-3":"匿名請求被指定為第一位會員，原本應拒絕的合法長度會進入更新路徑。",
        "FAULT-4":"把會員 2 導向第一筆資料，即使回應正確也必須抓到錯誤歸屬。",
        "FAULT-5":"略過交易管理會留下未提交的成功更新，需比對交易狀態。",
        "FAULT-6":"拿掉回滾機制後，觸發例外仍能讀到新值或尚未結束的交易。",
        "FAULT-7":"讓處理器將純空格回報成功，應被狀態和寫入斷言攔下。",
        "FAULT-8":"欄寬宣告退回 50 時 CHECK 仍可接受 100 字，因此必須獨立檢查欄位定義。",
    }
    for f in check["faults"]:
        key = f["id"]
        quote = '"test": "'+f["test"]+'"'
        if implemented:
            proof = json.loads((work/receipt).read_bytes())["fault_results"][key]
            assert proof["result"]=="PASS" and proof["test"]==f["test"]
            quote = '"fault": "'+proof["fault"]+'"'
        add(key, cause[key]+f"須讓 {f['test']} 命中「{f['message']}」。",quote,receipt or "plan.json")
    assert notes.keys() == template["checklist"].keys()
    note["coverage"] = notes
    if implemented:
        for key,hunk in template["changes"].items():
            reason,impact = HUNKS[hunk["path"],hunk["new"][0]]
            note["changes"][key].update(reason=reason,impact=impact)
