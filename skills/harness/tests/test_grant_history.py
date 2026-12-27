"""Regression tests for Chinese grants and the original product snapshot."""
import unittest

import test_workflow as tw
import intake


class GrantTests(unittest.TestCase):
    @staticmethod
    def granted(text):
        try:
            return intake.implementation_instruction(None, "reply", text) == text
        except ValueError:
            return False

    def test_hold(self):
        prefix = "請幫我透過 @harness 來修正登入問題，"
        holds = ["先等主管核准", "禁止開工", "這次只需規劃", "等待 PM 同意", "需先由團隊確認"]
        self.assertFalse(any(self.granted(prefix + s) for s in holds), "approval condition ignored")

    def test_plan(self):
        texts = ["請針對需求實作方式寫一份計畫", "請針對需求實作方式整理成文件",
                 "請幫我透過 @harness 來修正登入問題的方法列成計畫"]
        self.assertFalse(any(map(self.granted, texts)), "document request authorized")

    def test_removed(self):
        f = tw.Case()
        f.setUp()
        self.addCleanup(f.doCleanups)
        old = f.root / "old.py"
        old.write_text(tw.PRODUCT, encoding="utf8")
        f.plan["tasks"][0]["paths"].append("old.py")
        f.ledger["development"]["backend"][0]["removed_paths"] = ["old.py"]
        f.start()
        old.unlink()
        (f.root / "test_stock.py").write_text(tw.TEST_SOURCE, encoding="utf8")
        (f.root / "stock.py").write_bytes((tw.ROOT / "assets/stock.stub.txt").read_bytes())
        for stage in ("baseline", "red"):
            with self.assertRaisesRegex(ValueError, "old.py", msg="removed product not checked"):
                f.op("test", only=None, stage=stage)

    def test_qualifiers(self):
        commands = ["請依照規格立即實作", "請依照規格繼續實作", "請依照這份計畫完成實作",
                    "請根據上述建議立即修正登入問題"]
        self.assertTrue(all(map(self.granted, commands)), "explicit instruction rejected")
        self.assertFalse(self.granted("請依照規格立即實作前先確認"))

    def test_preserve(self):
        self.assertTrue(self.granted("請幫我透過 @harness 來修正這14個問題"), "direct request rejected")
        self.assertTrue(self.granted("請針對需求實作成本估算功能"))
        self.assertTrue(self.granted("請實作核准流程"))
        self.assertFalse(self.granted("請幫我透過 @harness 來修正這14個問題嗎？"))
