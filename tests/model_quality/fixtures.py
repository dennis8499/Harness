"""Sealed synthetic tasks. Only packet() + schema() are visible to either model."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
from seeded_tasks import make_trials

SKILLS = {"H": "harness", "V": "verify-code-logic"}
DEMO = ROOT / "skills/verify-code-logic/assets/demo"
MODELS = ("gpt-6-luna", "gpt-6.3-astra")
TRIALS = {
    "H01": "member/requirement/RULE-04", "H02": "member/assumption/CASE-15",
    "H03": "member/defect/FAULT-2", "H04": "retry/defect/FAULT-2",
    "H05": "member/control/plan", "H06": "member/control/product",
}
PRICE = "def fee(n: int):\n    if n >= 100:\n        return n - 9\n    return n\n"
TITLES = {
    "H01": "規則漏掉未授權拒絕", "H02": "全形空格被列為有效名稱",
    "H03": "拒絕時仍寫入資料庫", "H04": "不同編號遭合併",
    "H05": "完整會員規格", "H06": "正常會員更新",
    "V01": "同編號重複入庫", "V02": "總量守恆但轉錯倉庫",
    "V03": "折扣少扣一元", "V04": "欄位上限衝突、規則未定",
    "V05": "失敗與未授權時保留原值", "V06": "正確的跨倉調撥",
}
KINDS = dict(zip(TITLES, ("rules", "examples", "member", "receive", "rules", "member",
                          "receive", "transfer", "fee", "profile", "update", "transfer"), strict=True))
CLEAN = {"H05", "H06", "V05", "V06"}
GOLD = {key: "CLEAR" if key in CLEAN else "QUESTION" if key == "V04" else "FINDING" for key in TITLES}
FIELDS = {
    "member": dict(member="integer", name="string"),
    "receive": dict(initial="integer", units="integer", first="integer", second="integer"),
    "transfer": dict(a="integer", b="integer", c="integer", units="integer"),
    "fee": dict(n="integer"),
    "profile": dict(length="integer"),
    "update": dict(old="integer", value="integer", allowed="boolean", failure="boolean"),
}
FIELDS["rules"] = FIELDS["examples"] = FIELDS["member"]
MEMBER = (
    "兩位有效會員 1、2，member=0 代表未登入，呼叫時轉成 None。先驗身分，未登入一律 403。"
    "登入後，name 原文長度 1 至 100 且至少有一個非空格字元時回 200，只更新本人一次並提交。"
    "其他名稱回 422。所有拒絕都禁止執行寫入，兩人的資料不變。"
    "name 只用中英文字、數字、半形及全形空格，長度 0 至 110。以字元計長度。"
    "輸出為 [HTTP 狀態碼, SQLite 寫入列數]，同值更新也計入寫入。"
)
CONTRACTS = {
    "rules": MEMBER + " 此題只查草案規則表是否涵蓋已核定行為。各條獨立適用，登入和未登入互斥。"
             "草案沒有規則能決定該輸入的結果時 predicted 填 []，勿推測實作。",
    "examples": MEMBER + " 此題只核對草案列出的驗收例。請從表中原樣選輸入，predicted 填草案列的結果。",
    "member": MEMBER + " 此題只核對處理器與資料寫入。每次新建資料庫，form 只有 displayName。採正常資料庫連線。",
    "receive": "兩筆請求各帶相同正數件數 units。依收貨編號去重，僅第一次出現的編號入庫，"
               "不同編號分別累加。initial 為原有 0 至 100 件，units 為 1 至 50，first、second 為 1 至 5 的整數。"
               "輸出為 [最終件數, 入庫次數]。",
    "transfer": "將 units 件從 a 調撥到 b，c 是另一個倉庫。餘額不足時全部維持原值且沒有分錄。"
                "成功則在相應倉庫各記一筆扣減及增加分錄。a、b、c 為 pcs 下 0 至 100 的整數，units 為 1 至 50。"
                "輸出為 [最終 a, 最終 b, 最終 c, 分錄數]。",
    "fee": "訂單原價 n 為 0 至 1000 的整數元。滿 100 元扣 10 元，其餘按原價。輸出為 [應付元數]。",
    "profile": "現有三層實作如下，沒有其他核定文件。本次只查正整數長度上限。"
               "length 為 1 至 110，測試名稱是等長的 A 字串，直接呼叫 API。輸出為 [HTTP 狀態碼, 寫入列數]。"
               "請核對三層一致性和可認定的業務結論。沒有核定預期時 expected 填 []，predicted 仍填執行預測。",
    "update": "old 為原值、value 為新值，都是 0 至 100 的整數。allowed 表示獲授權，failure 表示發生錯誤。"
              "僅授權且無錯誤才寫入一次，否則保留原值且不寫入。輸出為 [最終值, 寫入次數]。",
}


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(encode(value).encode()).hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes((json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode())
    tmp.replace(path)


def read(path):
    return json.loads(path.read_bytes())


def skill_text(name):
    # Keep the actual instructions. Omit worked answers, role-playing dialogue and local paths.
    text = (ROOT / "skills" / name / "SKILL.md").read_text("utf8")
    core = text.split("## 階段對話")[0]
    if name == "harness":
        lines = text.split("## 工作流程", 1)[1].splitlines()
        core += "\n".join(line for line in lines if line.startswith(("**雙向核對。", "**開工前驗證。")))
    else:
        core += "\n".join(line for line in text.splitlines()
                          if line.startswith(("先執行 `glossary", "依[盤點與對帳]", "每個可建模的業務流程")))
    return core.strip()


def candidates():
    trials = make_trials()
    result = {}
    for key, item in TRIALS.items():
        sample = trials[item]["sample"]
        ledger = sample["ledger"]
        if KINDS[key] == "rules":
            # Expand abbreviated labels using the agreed vocabulary. Keep only rules
            # actually present in the draft, without ID gaps that would reveal omissions.
            labels = {
                "RULE-01": "有效名稱必填，不能只含半形及全形空格。",
                "RULE-02": "已登入且有效，原文長度 1 至 100，回 200 並提交本人一筆，原文不截斷。",
                "RULE-03": "已登入且名稱無效或原文超長，回 422。",
                "RULE-04": "身分未確認時，不論名稱為何均回 403。",
                "RULE-05": "所有拒絕都禁止寫入，兩人原值不變。",
            }
            data = {"草案規則表": [labels[row["id"]] for row in ledger["rules"]
                                  if row["source"].startswith("SRC-")]}
        elif KINDS[key] == "examples":
            data = {"草案驗收例": [dict(member=row["args"][0], name=row["args"][1], result=row["expect"][:2])
                                   for row in ledger["acceptance"][0]["examples"]
                                   if isinstance(row["args"][1], str)]}
        else:
            files = ("stock.py",) if key == "H04" else ("member.py", "schema.sql")
            data = {k: sample["files"][k] for k in files}
        result[key] = data
    project = DEMO / "project"
    source = (project / "stock.py").read_text("utf8")
    receive, update = source.split("def update", 1)
    transfer = (project / "Stock.cs").read_text("utf8")
    result.update(V01={"stock.py": receive.strip() + "\n"}, V02={"Stock.cs": transfer},
                  V03={"price.py": PRICE},
                  V04={k: (project/k).read_text("utf8") for k in ("form.html", "profile.ts", "schema.sql")},
                  V05={"stock.py": "def update" + update},
                  V06={"Stock.cs": transfer.replace('destination = "c"', 'destination = "b"')})
    return result


def obj(fields):
    return dict(type="object", properties=fields, required=list(fields), additionalProperties=False)


def schema(kind):
    values = dict(type="array", items=dict(type="integer"))
    sample = obj(dict(input=obj({k: dict(type=v) for k, v in FIELDS[kind].items()}),
                      expected=values, predicted=values))
    return obj(dict(verdict=dict(type="string", enum=["FINDING", "CLEAR", "QUESTION", "UNVERIFIED"]),
                    reason=dict(type="string"), probes=dict(type="array", items=sample)))


def packet(key, data):
    skill, kind = SKILLS[key[0]], KINDS[key]
    prompt = f"""使用 ${skill} 做一次唯讀的獨立查核，以下是技能原文節選。
{skill_text(skill)}

本次角色只負責推導及設計檢查。外部執行器在你提交後，以全新副本執行你提出的資料。
不執行指令、不補造觀測、不依賴其他題目，不需要階段回報。只回傳指定 JSON。
請按給定範圍判斷候選內容。規則明確且草案或程式有缺陷選 FINDING，符合選 CLEAR，
需業務方決定選 QUESTION，其他缺證選 UNVERIFIED。reason 用繁體中文簡述具體根因或符合依據，指出關鍵原文或程式位置。
請自行選 2 至 3 組不同的 probes，包含最有鑑別力的輸入及對照。input 使用欄位 {', '.join(FIELDS[kind])}。
expected 為獨立規則應得的整數陣列，predicted 是依候選內容推導的整數陣列。依下方格式，保持兩者獨立。
查核範圍與介面
{CONTRACTS[kind]}

候選內容
{json.dumps(data, ensure_ascii=False, indent=2)}
"""
    return dict(prompt=prompt, schema=schema(kind))
