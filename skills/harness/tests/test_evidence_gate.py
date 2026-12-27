"""Authorization, manual history and portable C# receipt checks."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import challenges
import intake
import scope


class GateEvidence(unittest.TestCase):
    @staticmethod
    def granted(quote):
        try:
            return intake.implementation_instruction(None, "reply", quote) == quote
        except ValueError:
            return False

    def test_planning(self):
        requests = [
            "請針對需求實作方式提出三點建議",
            "請針對這個需求實作方式進行詳細討論",
            "請針對這份需求實作前列出風險",
            "請針對需求實作方式，提出三點建議",
            "請針對需求實作方式，進行詳細討論",
            "請幫我透過 @harness來修正這12個問題嗎？",
            "請幫我透過 @harness來修正這12個問題，先不要實作",
            "請幫我透過 @harness-old來修正這12個問題",
        ]
        self.assertFalse(any(map(self.granted, requests)), "planning was authorized")
        self.assertTrue(self.granted("請幫我透過 @harness來修正這12個問題"))

    def test_direct(self):
        self.assertTrue(self.granted("請開始實作"), "direct instruction rejected")
        self.assertTrue(self.granted("請針對需求實作成本估算功能"))
        self.assertTrue(self.granted("請實作成本分析功能"))
        self.assertFalse(self.granted("請針對需求實作方式提出建議"))

    def test_renamed_case(self):
        proof = dict(id="TEST-UI", result="FAILED", observations=[
            dict(case="CASE-UI", claim="CLAIM-UI", observed="重疊", result="FAILED")])
        events = [dict(event="check", check="TEST-UI", proof="receipt", subject="old")]
        current = dict(check="TEST-UI", ac="AC-UI", case="CASE-NEW", observation="現場確認")
        with patch("delivery.archived", return_value=proof):
            excluded = scope.remaining(Path.cwd(), {"TEST-UI": current}, events)
            self.assertEqual(excluded, [], "failed observation was excluded")
            other = dict(current, ac="AC-B", check="TEST-B", case="CASE-B")
            self.assertEqual(scope.remaining(Path.cwd(), {"TEST-B": other}, events), [other])
            renamed = dict(current, check="TEST-RENAMED", case="CASE-UI")
            self.assertFalse(scope.remaining(Path.cwd(), {"TEST-RENAMED": renamed}, events))

        history = [dict(event="plan", frozen="old"), *events, dict(event="plan", frozen="new")]
        def archive(work, key):
            if key == "receipt":
                return proof
            claim = dict(id="CLAIM-UI", ac="AC-UI" if key == "old" else "AC-NEW")
            return dict(ledger=dict(claims=[claim]))

        with patch("delivery.archived", side_effect=archive):
            for ac in ("AC-UI", "AC-NEW"):
                both = dict(current, ac=ac, check="TEST-NEW")
                self.assertFalse(scope.remaining(Path.cwd(), {"TEST-NEW": both}, history))

    def test_portable_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            path = root / "Tests.cs"
            source = "class Tests {\nvoid A() => Assert.True(ok);\nvoid B() => Assert.True(ok);\n}\n"
            path.write_bytes(source.encode())
            check = dict(assertions=[dict(path=path.name, quote="Assert.True(ok);", method="B",
                                          claims=["CLAIM-B"], tests=["Tests.B"])])
            methods = [["B", source.index("void B"), source.index("\n}")]]
            with patch("static_checks.csharp_nodes", return_value=[methods]) as parser:
                proof = dict(assertions=challenges.anchors(check, root))
                parser.assert_called_once()
            self.assertEqual(proof["assertions"][0]["line"], 3)
            with patch("bootstrap.existing_python", return_value=None):
                try:
                    challenges.confirm(check, proof, root)
                    valid = True
                except ValueError:
                    valid = False
                self.assertTrue(valid, "portable receipt requires parser")
                for change in (dict(line=2), dict(sha256="0"*64), dict(tests=["Tests.A"])):
                    altered = dict(assertions=[dict(proof["assertions"][0], **change)])
                    with self.assertRaises(ValueError):
                        challenges.confirm(check, altered, root)
                path.write_bytes(source.replace("void B", "void C").encode())
                with self.assertRaises(ValueError):
                    challenges.confirm(check, proof, root)
