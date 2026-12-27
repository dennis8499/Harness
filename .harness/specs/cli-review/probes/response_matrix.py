"""Check work limits apart from their objects, and product permissions apart from the wording of the verb."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from decision_matrix import LEAD, check

results = [
    check("file edit", LEAD + "，", False,
          ("", "未經核准", "未取得主管同意，", "待核准的期間，"),
          ("禁止", "不能", "不得", "請勿"), ("修改", "更改", "編輯", "改動"),
          (" intake.py", " README.md", " src/app.js", " Makefile", "「程式.cs」", " `tests/file.py`")),
    check("pending reply", "請開始實作，", False,
          ("待", "請先等", "等待", "需等待"), ("核准", "主管同意", "批准"),
          ("的郵件送達後，請再開工", "的期間，禁止修改 intake.py", "的電子郵件送到後，請開始", "的書面通知")),
    check("restricted reporting", LEAD + "，", False,
          ("只要", "只需要", "這次僅需", "目前只能"), ("列出", "提供", "回報", "整理", "指出"),
          ("", "：", ":", "\n", "，"), ("有問題的功能", "需要修正的檔案", "應改善的地方", "行號與原因")),
    check("operational condition", "請實作退款流程，", True,
          ("未核准時", "尚未核准時，", "未經審核時", "使用者未取得授權時"),
          ("", "一律", "應", "系統應", "則", "均", "應該一律"), ("不予", "拒絕", "禁止", "不允許", "不能"), ("退款", "扣款")),
    check("actor and code", "請實作權限，", True,
          ("訪客", "唯讀帳號", "一般會員", "使用者"), ("", "目前", "一律", "未核准時，", "未核准時一律"),
          ("不得", "不准", "禁止", "不能", "不可", "不允許"), ("修改程式碼", "修改任何程式碼", "更動檔案", "修改 intake.py")),
]
if not all(results):
    raise SystemExit(1)
