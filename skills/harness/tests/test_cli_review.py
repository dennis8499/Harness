"""Regression coverage for Chinese implementation instructions and CLI trace projections."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "skills/harness/scripts").is_dir())
SCRIPTS = ROOT / "skills/harness/scripts"
sys.path.insert(0, str(SCRIPTS))
import intake
import workflow


class CliReview(unittest.TestCase):
    @staticmethod
    def granted(text):
        try:
            return intake.implementation_instruction(None, "reply", text) == text
        except ValueError:
            return False

    def test_hold(self):
        start = "請幫我透過 @harness 來修正登入問題，"
        suffixes = ("但是未經主管核准不能開工", "未經我同意不得修改", "尚未獲得主管批准",
                    "未取得 PM 授權，請先等候", "還沒得到我的確認", "目前不能開工",
                    "但目前尚未獲得主管批准", "但僅限規劃", "但這次只要審查",
                    "請先審查，不得修改任何檔案", "若未經主管核准，不能修改")
        self.assertFalse(any(self.granted(start + s) for s in suffixes), "pending approval accepted")

    def test_qualified(self):
        texts = ("請依照這版計畫逐項實作", "請依照需求直接開始實作", "請根據這份文件立即開始實作",
                 "請依照規格完整實作", "請依照需求逐一修正", "請依照需求 直接 開始實作")
        self.assertTrue(all(map(self.granted, texts)), "qualified implementation lost")

    def test_review_and_fix(self):
        texts = ("請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit，請重複這個輪迴直到你覺得不用再修正為止，然後最後產生一份報告書，其內容是說明你發生了什麼問題，你修正了甚麼",
                 "請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit",
                 "請透過 @skills/harness/ 來修正登入問題", "請使用 @skills/harness/ 來修正問題",
                 "請先審查本專案，再透過 @harness 來修正問題", "請幫我透過 @skills/harness/ 修正登入問題")
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder).resolve()
            received = []
            for text in texts:
                data = intake.collect(work, text, [])
                (work / "request.json").write_text(json.dumps(data), encoding="utf8")
                try:
                    received.append(intake.implementation_instruction(work, "request", None))
                except ValueError:
                    received.append(None)
        self.assertEqual(received, list(texts), "review and repair request lost")

    def test_limits(self):
        lead = "請幫我 $review-agent 這個專案，並透過 @skills/harness/ "
        invalid = [lead + s for s in ("來修正嗎？", "來修正，等我核准", "來修正問題的方法列成計畫",
                                     "來修正，僅做規劃", "來`修正`", "來修正 PLAN.md", "來修正，先不要動手",
                                     "來修正，但目前尚未獲得主管批准", "來修正，但僅限規劃",
                                     "來修正，但這次只要審查", "來修正，請先審查，不得修改任何檔案",
                                     "來修正，若未經主管核准，不能修改", "來修正，但請勿更動程式碼",
                                     "來修正，但只做檢視", "來修正，但是尚未獲得批准", "來修正，需經核准")]
        invalid += ["請依照規格評估實作方式", "請依照計畫逐項實作前先評估", "請實作前先確認",
                    "請透過 @skills/harness-old/ 來修正", "請幫我 $review-agent 這個專案",
                    "請透過 @skills/harness/ 來修正登入問題，未經主管核准不能開工",
                    "請透過 @skills/harness/ 來修正問題，這次只要報告", "請問能否實作",
                    "請先審查是否實作，再透過 @harness 來修正問題", "請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，但只需分析"]
        self.assertFalse(any(map(self.granted, invalid)), "planning became permission")
        self.assertTrue(self.granted("請實作核准流程"))
        self.assertTrue(self.granted("請修正未經核准的訂單顯示問題"))
        self.assertTrue(self.granted("請修正 未經核准的訂單顯示問題"))
        self.assertTrue(self.granted("請修正不能開工的問題"))
        self.assertTrue(self.granted("請依照規格立即實作"))
        self.assertTrue(self.granted("請開始實作"))

    def test_markdown(self):
        cmd = [sys.executable, "-I", "-B", "-X", "utf8", SCRIPTS / "workflow.py"]
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run([*cmd, "init", "pending"], cwd=folder, capture_output=True, check=True)
            trace = subprocess.run([*cmd, "trace", "pending", "--format", "markdown", "--compact"],
                                   cwd=folder, encoding="utf8", capture_output=True)
        self.assertEqual(trace.returncode, 0, "compact markdown failed")
        self.assertIn("尚未發布計畫", trace.stdout)
        self.assertIn("pending｜雙向一致性報告", trace.stdout)
        self.assertNotIn("## 差異反查", trace.stdout)
        self.assertFalse(trace.stderr)

    def test_change(self):
        row = dict(state="PENDING", subject="review", change="CHANGE-1", location={"path": "rate.py"},
                   original="rate = 2\n", candidate="rate = 3\n")
        args = argparse.Namespace(command="trace", change="CHANGE-1", compact=True, format="json")
        with patch.object(workflow, "_dispatch", return_value=row):
            trace = workflow.workflow(ROOT, args)
        self.assertEqual(trace, row, "selected change disappeared")

    def test_summary(self):
        row = dict(state="DRAFT", phase="discovery", work="pending", metrics={}, changes={}, claims={},
                   gaps=["gap %s" % i for i in range(7)])
        args = argparse.Namespace(command="trace", compact=True, format="json")
        with patch.object(workflow, "_dispatch", return_value=row):
            trace = workflow.workflow(ROOT, args)
        self.assertEqual(trace["gap_count"], 7, "trace count lost")
        self.assertEqual(trace["gaps"], row["gaps"][:5])
        self.assertNotIn("changes", trace)
