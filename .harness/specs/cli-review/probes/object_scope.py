"""Qualifying a defect and requesting a second action keep the original directive."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from role_matrix import LEAD, check

results = [
    check("coordinated repairs", "請修正", True,
          ("", "目前系統", "使用者登入後", "換頁後，", "會員"),
          ("只允許", "只准許", "只能", "僅能", "只可以"),
          ("檢視報告", "查詢清單", "列出第一筆", "檢視上次的報告"),
          ("的問題", "的權限問題", "的顯示錯誤", "的設定異常", "之問題"),
          ("", "並補測", "並提交", "後再補測", "，然後提交", "且提交", "再提交", "接著補測")),
    check("further directive", "請修正目前系統只允許檢視報告", False,
          ("的問題", "的權限問題", "的設定異常"), ("", "並提交", "且補測"),
          ("。", "，", "\n", "但", "，但"),
          ("你不能修改程式碼", "主管尚未核准對這個功能的修改", "這次只允許列出發現的問題",
           "尚未取得授權", "只准你提出問題", "專案管理員禁止開工")),
    check("second limit", "", False,
          ("請修正登入問題", "請修正計算錯誤", LEAD), ("並", "並且", "然後", "接著", "且", "之後再", "，", "但"),
          ("只允許", "只准許", "只需要", "只要", "只能"), ("列出發現的問題", "回報有錯誤的功能")),
    check("related defects", "請修正", True,
          ("不能修改檔案", "無權更動程式碼", "未核准訂單無法修改", "未經主管核准訂單無法編輯"),
          ("的問題", "的權限問題", "的顯示錯誤", "的操作異常"),
          ("", "並提交", "後再補測", "，並提交", "且補上測試")),
    check("status object", "請實作", True,
          ("未核准", "尚未核准", "未經主管核准"), ("申請", "訂單", "資料"),
          ("的修改功能", "編輯頁面", "的查詢功能"), ("", "並提交", "再檢查", "並補測")),
]
if not all(results):
    raise SystemExit(1)
