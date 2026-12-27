"""Follow-up for CASE-01 and CASE-13 after the first independent code review."""
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

scripts = Path(__file__).resolve().parents[4] / "skills/harness/scripts"
# Both tools have a report module. Isolate their imports in a combined discovery run.
with patch.dict(sys.modules), patch.object(sys, "path", [str(scripts), *sys.path]):
    from intake import implementation_instruction


class ApprovalClauses(unittest.TestCase):
    def test_deferred(self):
        for prefix in ("請依照規格立即實作", "請幫我透過 @harness 來修正登入問題"):
            for end in ("，但先等主管核准", "，不過請先等 PM 同意", "，可是仍需主管批准",
                        "，但必須先等主管核准", "但要先等主管核准", "，但請先等主管確認",
                        "，須先經主管核准", "，不准開工", "：先等主管核准", ":先等主管核准"):
                with self.subTest(request=prefix + end):
                    with self.assertRaises(ValueError):
                        implementation_instruction(None, "reply", prefix + end)

    def test_plan(self):
        for end in ("寫一份詳細計畫", "寫個計畫", "列成完整計畫", "整理成一份說明文件"):
            with self.subTest(end=end):
                with self.assertRaises(ValueError):
                    implementation_instruction(None, "reply", "請針對需求實作方式" + end)

    def test_direct(self):
        for quote in ("請依照規格立即實作", "請幫我透過 @harness 來修正登入問題",
                      "請實作核准流程", "請實作主管核准功能", "請依照規格繼續實作"):
            with self.subTest(request=quote):
                self.assertEqual(implementation_instruction(None, "reply", quote), quote)


if __name__ == "__main__":
    unittest.main(verbosity=2)
