"""Distinguish a pending decision about a change from a product status or defect."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from role_matrix import LEAD, check

results = [
    check("pending change", "", False,
          (LEAD, "請依照規格逐項實作", "請修正登入錯誤", "請開始實作"),
          ("，但主管尚未核准", "。專案負責人還沒批准", "，我不同意", "，主管未正式同意", "但目前未取得授權"),
          ("對此", "針對這個", "這項", "該"), ("功能", "頁面", "按鈕", "提示", "檔案", "流程", "問題", "查詢"),
          ("的修改", "的修改，請等候", "的更動", "的調整")),
    check("approval object", "請依照規格逐項實作", False,
          ("，", "但", "。", "，但", "\n", " "), ("主管尚未核准", "我還沒同意", "管理員仍未批准"),
          ("這個功能", "此功能的變更", "新的頁面", "此按鈕的修改", "調整此流程", "加入此功能")),
    check("product response", "請實作退款流程，", True,
          ("", "主管", "管理員", "使用者"), ("未核准時", "尚未核准時，", "未批准時，", "還沒核准時"),
          ("系統會退回申請", "應顯示警告", "應該拒絕退款", "不得更動訂單內容", "不得退款", "不能修改付款金額")),
    check("defect qualifier", "請修正", True,
          ("目前系統", "會員登入後", "系統升級後", "訪客登入時，", "目前", "切換頁面後，", "登入後"),
          ("只允許", "僅允許", "只准", "僅准許", "只可以", "只能", "只容許", "只可"),
          ("檢視報告", "檢視清單", "列出一個項目"), ("的問題", "的錯誤", "的異常")),
    check("directed response", LEAD + "，", False,
          ("", "主管", "管理員", "專案管理員"), ("只允許", "只要求", "只准", "只需", "只要"),
          ("你", "你們", "先請你"), ("列出發現的問題", "說明有問題的功能", "回報這個問題")),
]
if not all(results):
    raise SystemExit(1)
