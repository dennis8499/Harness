"""Additional review counterexamples. Run with isolated Python, optional script directory."""
from pathlib import Path
import sys
import time

ROOT = next(root for root in Path(__file__).resolve().parents if (root / ".harness/specs/cli-review").is_dir())
sys.path.insert(0, str(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "skills/harness/scripts"))
from intake import implementation_instruction


def granted(text):
    try:
        return implementation_instruction(None, "reply", text) == text
    except ValueError:
        return False


leads = ["請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，",
         "請透過 @harness 來修正登入問題，", "請依照需求逐項實作，"]
pending = ["但主管尚未核准", "但還不能開始實作", "但須核准", "但不能改動程式碼",
           "但主管還沒批准", "未得我同意前不得動手", "但這次未經授權", "但尚未獲得主管批准",
           "先等 PM 核准", "未經主管核准，不得開工", "等等，我還沒同意",
           "目前還未經主管核准", "但尚無主管同意", "需先經過主管核可", "尚未取得部門主管的批准",
           "得到我的確認後再開始", "若未經主管核准，不能修改", "未獲授權", "必須等我確認",
           "暫時不能更改任何檔案", "請先不要寫程式", "我不同意開工", "未經許可不能開始"]
planning = ["這次只需要報告", "只需要審查", "目前只要做規劃", "僅供討論", "但僅限規劃",
            "請先審查，不得修改任何檔案", "但先不要修改", "只需要做評估", "但只需分析",
            "先做規劃", "這次僅做檢視", "只要先提供計畫", "只要規劃，不用開工",
            "只要提出修正建議", "先不要實作", "這次只要報告", "僅需提供分析報告"]
valid = ["請修正 未經核准的訂單顯示問題", "請修正不能開工的問題", "請實作核准流程",
         "請修正 尚未核准的訂單", "請修正目前不能修改的問題", "請依照規格 立即 逐一 開始實作",
         "請先審查本專案，再透過 @harness 來修正問題",
         "請依照這版計畫逐項實作", "請依照需求直接開始實作", "請修正尚未核准的發票",
         "請幫我透過 @skills/harness/ 來修正問題，最後提交並提供一份報告",
         "請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit",
         "請依照規格完整實作", "請依照需求\t直接\t開始實作"]
invalid = [lead + end for lead in leads for end in pending + planning]
invalid += ["請實作 等主管核准", "請實作 須主管核准", "請修正 先等主管核准", "請修正這個問題  等經理同意",
            leads[0] + "但是主管還沒有批准這次修改", leads[0] + "這次只做 Code Review", leads[0] + "僅供參考"]
accepted = [s for s in invalid if granted(s)]
rejected = [s for s in valid if not granted(s)]
print(f"Vetoes {len(invalid)-len(accepted)}/{len(invalid)}, direct instructions {len(valid)-len(rejected)}/{len(valid)}")
for v in sorted({s.split("，")[-1] for s in accepted}):
    print("unexpected approval", v)
for v in rejected:
    print("unexpected rejection", v)
# Use bounded input. Time is diagnostic only and is never used as the correctness oracle.
for n in (80, 160):
    sample = "請依照需求" + " " * n + "評估這項功能"
    start = time.perf_counter()
    assert not granted(sample)
    print(f"{n} spaces, {time.perf_counter() - start:.6f}s")
assert not accepted and not rejected
