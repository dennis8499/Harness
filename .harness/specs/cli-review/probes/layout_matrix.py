"""A virtual line wrap must not detach a prohibition or a limited task from its verb."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from response_matrix import LEAD, check

breaks = ("", " ", "\n", "\r\n", "：", "：\n", "，", ":\n", "　")
results = [
    check("restricted verb layout", LEAD + "，", False,
          ("只要", "只需要", "只需", "這次只能", "目前僅需", "僅限", "只請你"),
          breaks, ("列出問題", "審查", "做規劃", "分析原因", "提出建議", "先列出錯誤")),
    check("restricted object layout", LEAD + "，", False, ("只需要", "這次只要", "僅需"),
          ("先", "再", "一份", "做"), breaks, ("審查報告", "評估", "修正清單")),
    check("prohibited verb layout", LEAD + "，", False,
          ("未經核准不得", "本人不能", "未核准時不可以", "目前不允許", "禁止"),
          breaks, ("修改 intake.py", "更動檔案", "寫入任何程式碼", "動手", "開始實作")),
    check("role and layout", "請實作權限，", True,
          ("訪客不能", "會員不可", "唯讀用戶不得"), tuple(sep for sep in breaks if sep != "\r\n"),
          ("修改程式碼", "更動檔案", "寫入帳號", "修改 intake.py")),
    check("pending layout", LEAD + "，", False,
          ("主管尚未", "我沒有", "必須先取得", "請先等我的", "需要主管"),
          ("", " ", "\n", "\r\n", "　"), ("批准", "同意", "核准", "授權")),
    check("work ban", "請開始實作，但", False,
          ("專案管理員", "主管", "專案負責人", "管理員", "系統"), ("禁止", "不准", "拒絕", "不允許"),
          ("開工", "立即開工", "實作", "直接開始實作", "動手"), ("", "，請保持現狀")),
    check("repair object", "請修正", True,
          ("不能", "無法", "不可以"), ("修改 ", "更動 ", "編輯 "),
          ("intake.py", "README.md", "src/app.js", "`intake.py`", "Makefile", "「程式.cs」"),
          (" 的問題", " 的錯誤")),
    check("continued subject", "請實作權限，", True,
          ("訪客", "會員", "使用者", "唯讀帳號"), ("不能修改程式碼", "不准下載", "禁止登入", "不得查看"),
          ("，也", "，且", "，同時", "並且", "或", "，亦"),
          ("不能修改檔案", "不得修改內容", "禁止更動檔案", "不能刪除檔案")),
]
if not all(results):
    raise SystemExit(1)
