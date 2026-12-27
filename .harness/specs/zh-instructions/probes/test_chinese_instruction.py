"""Exercise Chinese repair instructions through the same entry points as authorize."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from intake import collect, implementation_instruction


REQUEST = "請幫我透過 @harness 將中文指令語序辨識的問題也一起修正"
PREVIOUS = "請幫我透過 @harness 將額外發現的空決議清單問題也一起修正"
PREFIX = "請幫我透過 @harness "


class ChineseInstruction(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name).resolve()

    def request(self, message, files=()):
        data = collect(self.work, message, files)
        (self.work / "request.json").write_text(json.dumps(data), encoding="utf8")

    def instruction(self, quote=None):
        try:
            return implementation_instruction(self.work, "request" if quote is None else "reply", quote)
        except ValueError as exc:
            self.assertIn("缺少明確實作指示", str(exc))
            return None

    def test_request(self):
        for text in (REQUEST, PREVIOUS):
            self.request(text)
            self.assertEqual(self.instruction(), text, "object-first request lost")
            with self.assertRaisesRegex(ValueError, "原始指示"):
                implementation_instruction(self.work, "request", "請實作其他功能")

    def test_reply(self):
        for text in (PREVIOUS, REQUEST, "請將登入問題修正", "請把這兩個問題一併修復。",
                     "請幫我透過@harness將匯出問題修好", "請透過 @Harness 來將這 12 個問題也一起修正！",
                     "請協助透過 @harness 把 A-1 問題 一併 修正", "請幫我透過 @harness 修正登入問題",
                     "$harness 請將這個問題一起修正", "請使用 @skills/harness/ 將登入問題修好"):
            self.assertEqual(self.instruction(text), text, "repair reply lost")

    def test_intent(self):
        for text in (REQUEST + "嗎？", REQUEST + "嗎", REQUEST + "，等我確認", REQUEST + "，先不要實作",
                     REQUEST + "前先評估風險", REQUEST + "的做法列成計畫", REQUEST + "？",
                     PREFIX + "將登入問題也一起討論", PREFIX + "將登入問題是否一起修正",
                     PREFIX + "將待討論的問題也一起修正", PREFIX + "將先評估再處理的問題修正",
                     PREFIX + "將暫緩處理的問題也一起修正", PREFIX + "將計畫書中的問題修正",
                     PREFIX + "將不要改的問題也一起修正", PREFIX + "將未確認的問題一併修正",
                     PREFIX + "將登入問題先不要修正", PREFIX + "將登入問題修正，僅做規劃"):
            self.assertIsNone(self.instruction(text), "non-command authorized")

    def test_sources(self):
        for text in (REQUEST.replace("@harness", "@harness-old"), REQUEST.replace("@harness", "@harness2"),
                     REQUEST.replace("@harness", "@harness/tools"), "`" + REQUEST + "`",
                     "「" + REQUEST + "」是範例", "示例\n```text\n" + REQUEST + "\n```",
                     PREFIX + "將登入問題也一起`修正`", PREFIX + "將登入問題", PREFIX + "將修正"):
            self.assertIsNone(self.instruction(text), "invalid source authorized")
        file = self.work / "example.txt"
        file.write_text(REQUEST, encoding="utf8")
        self.request("", [file])
        self.assertIsNone(self.instruction(), "attachment authorized")
        self.request("只做規劃", [file])
        self.assertIsNone(self.instruction(), "attachment overrode instruction")

    def test_planning_target(self):
        for text in ("請把計畫書中的問題修好", "請把待討論的問題修好", "請把規格文件中的例子修好",
                     "請把未確認的問題修好", "請把需先評估的問題修好"):
            self.assertIsNone(self.instruction(text), "planning target authorized")

    def test_quoted_target(self):
        for text in ("請把「登入問題修好」列為待討論事項", "請把『登入問題修好』列為待討論事項",
                     "請把問題修好當成範例", "請把登入問題修好列為待討論事項"):
            self.assertIsNone(self.instruction(text), "quoted target authorized")

    def test_legacy(self):
        for text in ("請幫我透過 @harness來修正這12個問題", "請把問題修好", "請依這版計畫實作",
                     "請把這個 bug 修好", "請把登入問題修好並補測", "請把匯出的錯誤修好，謝謝",
                     "請使用 @skills/harness/ 修正問題", "請開始實作", "please fix the parser"):
            self.assertEqual(self.instruction(text), text, "legacy instruction lost")
        for text in ("請開始執行", "請實作前先評估", "請幫我透過 @harness來修正這12個問題嗎？"):
            self.assertIsNone(self.instruction(text), "legacy veto lost")
