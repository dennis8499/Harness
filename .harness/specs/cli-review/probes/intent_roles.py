"""Distinguish restrictions on repairs from rules governing the product itself."""
from itertools import product
import json
from pathlib import Path
import sys
import tempfile

ROOT = next(root for root in Path(__file__).resolve().parents if (root / ".harness/specs/cli-review").is_dir())
sys.path.insert(0, str(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "skills/harness/scripts"))
from intake import collect, implementation_instruction


def check(source, text):
    if source == "request":
        (work / "request.json").write_text(json.dumps(collect(work, text, [])), encoding="utf8")
    try:
        return implementation_instruction(work, source, text if source == "reply" else None) == text
    except ValueError:
        return False


positive = ["請實作核准流程，並修正未經核准的訂單顯示問題", "請開始實作，失敗時不得扣款",
            "請修正登入問題，不能登入的使用者應收到通知", "請修正 未經核准的訂單顯示問題",
            "請實作性別修改功能", "請實作個別變更的回報功能", "請修正特別容易改錯的問題",
            "請修正未經核准訂單的顯示問題", "請實作只讀報告", "請實作按鈕只顯示計畫名稱的功能",
            "請依照規格完整實作，只修正這次的問題並提交報告", "請實作庫存檢查，數量不足時不得出貨",
            "請修正功能，不能開工的問題也請一併處理", "請實作確認畫面並補測",
            "請先審查本專案，再透過 @harness 來修正問題", "請實作需核准的流程", "請實作，已取得主管同意",
            "請修正未登入的使用者無法確認訂單", "請修正，密碼未填寫時顯示確認按鈕", "請修正未顯示確認按鈕的問題"]
positive.extend("請依照需求" + modifier + sep + "實作"
                for modifier, sep in product(("直接", "立即", "幫我", "接著", "逐項", "完整", "逐一", "現在"),
                                             ("", " ", "\n", "\t", "  \n  ")))
prefix = "請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正"
negative = [prefix + sep + tail for sep, tail in product(
    ("，", " ", "\n", "，但", "，但請", "  ", "，但這次", "；"),
    ("主管尚未核准此變更", "主管尚未核准修改", "不能改程式碼", "別改動程式碼", "這次只要一份報告",
     "只提供修正方案", "只要列出修正清單", "先徵得主管同意", "先徵得我的同意",
     "只需要一份修正規劃", "只需要修正問題的報告", "只能做規劃", "未經主管核准不得開工",
     "請先給我看修正計畫", "只想要審查結果", "要先得到我的批准", "請先等一下再開始",
     "尚未取得主管的同意", "只需要提供一份修改建議", "還沒獲得批准", "先不要實作", "僅需分析",
     "先審查就好", "提出計畫即可", "先讓主管核可", "只要提出修正建議", "僅供參考"))]
with tempfile.TemporaryDirectory() as directory:
    work = Path(directory)
    for source in ("reply", "request"):
        rejected = [text for text in positive if not check(source, text)]
        approved = [text for text in negative if check(source, text)]
        print(source, "positive", len(positive)-len(rejected), "/",len(positive),
              "negative", len(negative)-len(approved), "/",len(negative))
        print("Unexpected rejections", rejected[:3], "unexpected approvals", approved[:3])
        assert not rejected and not approved
