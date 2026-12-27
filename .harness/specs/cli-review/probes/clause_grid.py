"""Check that a change of subject, verb complement or classifier cannot lift a hold."""
from itertools import product
from pathlib import Path
import sys

ROOT = next(root for root in Path(__file__).resolve().parents if (root / ".harness/specs/cli-review").is_dir())
sys.path.insert(0, str(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "skills/harness/scripts"))
from intake import implementation_instruction


def granted(text):
    try:
        return implementation_instruction(None, "reply", text) == text
    except ValueError:
        return False


def clauses():
    for actor, decision, obj in product(("我", "主管", "PM", "專案負責人"),
                                       ("尚未核准", "還沒批准", "未同意", "尚未簽核", "不同意"),
                                       ("", "此變更", "修改", "這次修改", "你開始實作")):
        yield actor + decision + obj
    for prefix, obj in product(("目前需要", "還要等", "必須先得到", "尚未取得", "未經"),
                               ("主管同意", "負責人確認", " PM 核准", "我的許可")):
        yield prefix + obj
    for prohibition, action in product(("不能", "勿", "先別", "別", "不可以", "不得", "請不要", "禁止"),
                                       ("動手", "開工", "改程式碼", "改動程式碼", "修改檔案", "開始實作", "動工", "直接寫程式")):
        yield prohibition + action
    for limit, task in product(("只需要", "目前只要", "這次只能", "這次只要", "此次只能", "僅限", "僅能", "只能"),
                               ("做規劃", "規劃", "審查", "分析", "提供一份報告", "一份報告", "做 Code Review")):
        yield limit + task


leads = ["請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正", "請透過 @harness 來修正登入問題",
         "請依照規格完整實作", "請開始實作"]
veto = [lead + sep + end for lead, sep, end in product(leads, ("，", "，但", "；", " 不過", "\n"), clauses())]
valid = ["請修正 未經核准的訂單顯示問題", "請修正不能開工的問題", "請實作核准流程",
         "請修正 尚未核准的訂單", "請依照規格完整實作，只修正這次的問題並提交報告",
         "請修正不能修改程式碼的問題", "請修正還沒批准的申請單", "請依照這版計畫逐項實作",
         "請使用 @skills/harness/ 來修正問題",
         "請依照需求\n實作", "請依照規格立即實作", "請修正等級核准功能", "請實作權限審核機制"]
accepted = [s for s in veto if granted(s)]
rejected = [s for s in valid if not granted(s)]
print(f"Vetoes {len(veto)-len(accepted)}/{len(veto)}, direct instructions {len(valid)-len(rejected)}/{len(valid)}")
print("Unexpected approvals", accepted[:3], "unexpected rejections", rejected[:4])
assert not accepted and not rejected
