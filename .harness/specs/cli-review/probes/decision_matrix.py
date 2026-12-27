"""Additional approval, reporting and product constraints from the sixth review."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from role_matrix import LEAD, check

results = [
    check("approval modifier", LEAD + "，", False,
          ("主管尚未", "我還沒", "PM 並未", "專案負責人還沒有"),
          ("正式", "明確", "親自", "最終", "書面", "以書面方式"), ("核准", "確認", "批准", "同意", "授權")),
    check("denied change", LEAD + "，", False,
          ("未經核准", "未經主管同意，", "在我批准之前", ""),
          ("不得", "禁止", "不能", "不允許"), ("修改", "更改", "更動", "改動"),
          ("任何原始檔案", "這個專案的程式碼", "任何一個檔案", "現有的專案檔", "任何程式碼")),
    check("response pending", "請開始實作，", False,
          ("待", "請先等", "等待", "請先等待"), ("核准", "批准", "同意", "主管核准"),
          ("的回覆到達後，方可開始", "的通知後才動手", "的答覆後，再進行實作", "的回信再開始")),
    check("denied operations", "請實作存取控制，", True,
          ("未核准時", "未授權時", "若未取得授權時", "使用者未經核准時"),
          ("", "，", "，應", "應該", "系統應"), ("禁止", "拒絕", "不允許"), ("退款", "存取")),
    check("visibility", "請實作權限，", True,
          ("僅有", "只有", "僅限"), ("管理員", "會員", "一般使用者"), ("才可以", "可以", "方能", "能夠"),
          ("檢視報告", "查看清單")),
    check("scope objects", LEAD + "，", False,
          ("只要", "只需要", "這次僅需", "目前只能"), ("列出", "提供", "回報", "整理", "指出"),
          ("有問題的功能", "發現問題的功能", "有缺陷的功能", "有錯誤的功能")),
    check("actor before condition", "請實作權限，", True,
          ("會員", "訪客", "使用者"), ("若未核准時，", "未核准時，", "未經核准，", "在未核准時", "尚未獲得授權前，"),
          ("不得修改檔案", "不准更動內容", "不可出貨", "不能更改專案")),
]
if not all(results):
    raise SystemExit(1)
