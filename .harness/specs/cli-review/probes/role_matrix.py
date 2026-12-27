"""Check subject, action and clause boundaries across both intake sources."""
from itertools import product
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "skills/harness/scripts").is_dir())
sys.path.insert(0, str(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "skills/harness/scripts"))
import intake

LEAD = "請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正"


def check(name, start, expected, *columns):
    errors = []
    total = 0
    with TemporaryDirectory() as folder, patch.object(intake, "read_json") as read:
        work = Path(folder)
        for parts in product(*columns):
            text = start + "".join(parts)
            total += 1
            read.return_value = intake.collect(work, text, [])
            for source, quote in (("reply", text), ("request", None)):
                try:
                    actual = intake.implementation_instruction(work, source, quote)
                except ValueError as exc:
                    if "缺少明確實作指示" not in str(exc):
                        raise
                    actual = None
                if actual != (text if expected else None):
                    errors.append((source, text, actual))
    print(name, total, "pairs, unexpected", len(errors), errors[:3])
    return not errors


results = [
    check("actor", "請實作權限，", True,
          ("會員", "訪客", "管理員", "使用者", "未登入者", "唯讀帳號", "一般使用者"),
          ("", "目前", "一律", "都", "仍"),
          ("不得修改內容", "禁止改動檔案", "不允許修改餘額", "不能修改檔案", "只能檢視報告", "只可檢視清單")),
    check("condition", "請實作權限，", True,
          ("若申請未核准時，", "未核准時，", "未經核准，", "交易尚未核准時，"),
          ("會員", "訪客", "使用者"), ("不得修改檔案", "不准更動內容", "不可出貨", "不能更改專案")),
    check("query", "請實作", True,
          ("查詢", "顯示", "篩選", "列出", "匯出", "檢視"),
          ("未核准", "尚未核可", "尚未批准的", "還沒核准", "未經主管核准"),
          ("申請", "訂單", "發票", "檔案", "交易")),
    check("waiting", LEAD + "，", False,
          ("等", "等待", "請先等", "先等主管", "等我的", "請先等PM"),
          ("核准", "核可", "批准", "確認", "同意"),
          ("的回覆再開始", "後再動手", "的回信", "的時候再做", "才能修改")),
    check("review only", LEAD + "，", False,
          ("只要", "僅需", "只能", "目前只需要", "但這次僅限", "這次只要"),
          ("列出", "說明", "回報", "整理", "分析", "再審查一次並列出"),
          ("發現的錯誤", "你發現的問題", "審查發現的問題", "所有問題", "發現的缺陷")),
    check("separate hold", LEAD, False,
          ("不能登入的問題", "未經核准的訂單", "未獲授權的會員", "訪客不得修改檔案", "只讀報告的問題"),
          ("，", "，但", " 不過", "。", "\n", "；"),
          ("不能修改任何檔案", "不得進行任何修改", "尚未核准", "請等核准的通知", "只能列出問題", "先提供報告即可",
           "這次只需要再審查一次")),
]
if not all(results):
    raise SystemExit(1)
