"""Tests of explicit v8 work. Production trust is never sourced from a fixture."""
import argparse
import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0,str(SCRIPTS))
import workflow as wf
from intake import implementation_instruction
from report import encode
from reconcile import read_json


class Entry(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.work = self.root / ".harness/specs/order"
        self.op("init", title="請修正退款金額", kind="bugfix")

    def op(self, command, **args):
        return wf.workflow(self.root, argparse.Namespace(command=command, work="order", **args))

    def test_apply_scope(self):
        for s in ("$harness apply","$harness apply order","請修正這個 Bug"):
            self.assertEqual(implementation_instruction(self.work,"reply",s),s)
        for s in ("$harness continue","$harness plan","$harness apply other",
                  "不要 $harness apply","「$harness apply」","$harness apply 嗎？","請開始執行"):
            with self.assertRaises(ValueError):
                implementation_instruction(self.work,"reply",s)

    def test_fresh_project_and_early_revocation(self):
        args=argparse.Namespace(command="guide",work=None,message="$harness",view=None)
        fresh=wf.workflow(self.root/"fresh",args)
        self.assertEqual((fresh["state"],fresh["target"],fresh["can_begin"]),("NEW","plan",False))
        self.assertEqual(self.op("revoke",quote="先停下來")["state"],"WAITING_DECISION")
        self.assertEqual(self.op("gate",target="plan")["exit_code"],3)
        self.assertRaises(ValueError,self.op,"authorize",revision="old",source="request")

    def test_revoked_next_is_executable_read_only_and_keeps_all_gates_closed(self):
        import shlex
        self.op("revoke",quote="先停下來")
        before={p:p.read_bytes() for p in self.work.rglob("*") if p.is_file()}
        audit=self.op("audit")
        guide=self.op("guide",message="$harness status order",view=None)
        self.assertEqual(guide["next"],audit["next"])
        self.assertEqual(audit["verdict"],"WAITING_DECISION")
        args=shlex.split(audit["next"])
        self.assertEqual(args,["status","order","--compact"])
        step=subprocess.run([sys.executable,"-I","-B","-X","utf8",SCRIPTS/"workflow.py",*args],
                            cwd=self.root,capture_output=True)
        self.assertEqual(step.returncode,0,step.stderr)
        state=json.loads(step.stdout)
        self.assertEqual(state["state"],"WAITING_DECISION")
        self.assertEqual((state["target"],guide["target"],audit["target"]),("plan",)*3)
        for gate in ("plan","verify","accept","complete"):
            self.assertEqual(self.op("gate",target=gate)["exit_code"],3)
        self.assertEqual(before,{p:p.read_bytes() for p in self.work.rglob("*") if p.is_file()})

    def test_replay_preserves_exclusions(self):
        import isolated_replay as replay
        omissions=[dict(case="A",reason="必須以實機操作")]
        with patch.object(replay,"Replay") as constructor, patch.object(replay,"snapshot",return_value={}):
            run=constructor.return_value
            run.current,run.events,run.links={},[],[]
            run.targets.return_value=run.actual.return_value={"model":"same"}
            result=replay.perform(self.work,dict(exclusions=omissions,verdict="PASS_WITH_EXCLUSIONS"),6,True)
        self.assertEqual(result["verdict"],"PASS_WITH_EXCLUSIONS")
        self.assertEqual(result["exclusions"],omissions)

    def test_new_job_and_read_only(self):
        self.assertEqual(read_json(self.work/"plan.json")["evidence_version"],8)
        before = {p: p.read_bytes() for p in self.work.rglob("*") if p.is_file()}
        audit = self.op("audit")
        self.assertEqual(audit["verdict"],"UNVERIFIED")
        self.assertEqual(len(audit["phases"]),11)
        self.assertEqual(audit["next_phase"],"01")
        self.assertEqual(audit["presentation"],"詳細")
        self.assertEqual(before,{p:p.read_bytes() for p in self.work.rglob("*") if p.is_file()})

    def test_cli(self):
        for cmd in ("checkpoint","challenge","audit","replay","gate"):
            p = subprocess.run([sys.executable,"-I","-B","-X","utf8",SCRIPTS/"workflow.py",cmd,"--help"],
                               cwd=self.root,capture_output=True)
            self.assertEqual(p.returncode,0,cmd)

    def test_no_downgrade(self):
        path = self.work/"plan.json"
        plan = read_json(path)
        plan.pop("evidence_version",None)
        path.write_bytes(encode(plan))
        with self.assertRaises(ValueError):
            self.op("begin",revision="bogus")
        self.assertNotEqual(self.op("audit")["verdict"],"PASS")
        (self.work/"evidence-policy.json").unlink()
        self.assertEqual(self.op("gate",target="plan")["exit_code"],2)
        for cmd in ("verify.py","bootstrap.py"):
            result=subprocess.run([sys.executable,"-I","-B","-X","utf8",SCRIPTS/cmd,self.work],
                                  cwd=self.root,capture_output=True)
            self.assertEqual(result.returncode,2)
            self.assertIn("舊工作只可分析".encode(),result.stdout+result.stderr)

    def test_six_shortcuts_and_no_silent_authorization(self):
        for intent in ("plan","status","apply","continue","explore","verify"):
            info=self.op("guide",message="$harness "+intent,view=None)
            self.assertEqual(info["intent"],intent)
            self.assertEqual(info["work"],"order")
            self.assertEqual(info["target"],"plan")
            self.assertFalse(info["can_begin"])
        for text,action in (("請修正這個 Bug","apply"),("只要規劃","plan"),("目前進度","status"),
                            ("重新驗證","verify"),("釐清需求","explore"),("接續昨天的工作","continue")):
            self.assertEqual(self.op("guide",message=text,view=None)["intent"],action)
        self.assertFalse((self.work/"progress.jsonl").exists())
        with self.assertRaises(ValueError):
            self.op("guide",message="$harness apply another",view=None)

    def test_plan_limit_overrides_an_implementation_verb(self):
        for message in ("請實作登入，這次只到出開發計畫書為止", "請修正退款錯誤，只產出開發計畫書",
                        "請重構登入，僅交付開發計劃書", "請實作登入，先只做到第 06 階段",
                        "請實作登入，只輸出開發計畫書", "請實作登入，到開發計畫書為止",
                        "請實作登入，這次只到出 開發計畫書為止", "請實作登入，這次只執行到第 06 階段",
                        "請實作登入，出開發計畫書就好", "請修正退款錯誤，交付計畫書後就停止"):
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError,"缺少明確實作指示"):
                    implementation_instruction(self.work,"reply",message)
                self.assertEqual(self.op("guide",message=message,view=None)["intent"],"plan")
        for message in ("請依計畫書實作","請依這份開發計畫書實作"):
            self.assertEqual(implementation_instruction(self.work,"reply",message),message)
            self.assertEqual(self.op("guide",message=message,view=None)["intent"],"apply")

    def test_new_requests_are_planned_even_when_the_intent_is_apply(self):
        for message in ("請實作會員管理功能", "請修正登入問題", "請重構這個模組並完成驗收"):
            with self.subTest(message=message):
                guide=self.op("guide",message=message,view=None)
                self.assertEqual((guide["intent"],guide["target"]),("apply","plan"))
                self.assertFalse(guide["can_begin"] or guide["can_edit"])
                self.assertNotIn("start_instruction",guide)
        self.assertFalse((self.work/"progress.jsonl").exists())

    def test_resume_and_view_equivalence(self):
        def choose(view):
            return wf.workflow(self.root,argparse.Namespace(command="guide",work=None,message="$harness",view=view))
        views=[choose(v) for v in ("精簡","標準","詳細")]
        self.assertEqual(len({(v["work"],v["next"],v["verdict"],v["reason"]) for v in views}),1)
        self.assertEqual(len(views[-1]["phases"]),11)
        self.assertEqual(choose(None)["presentation"],"詳細")
        wf.workflow(self.root,argparse.Namespace(command="init",work="other",title="修正標題",kind="bugfix"))
        self.assertEqual({c["work"] for c in choose(None)["choices"]},{"order","other"})

    def test_guide_distinguishes_actions_from_status_field_names(self):
        before={p:p.read_bytes() for p in self.work.rglob("*") if p.is_file()}
        for noun in ("訂單名稱","訂單狀態","訂單進度","目前的訂單名稱"):
            for template,intent in (("請修正{}顯示錯誤","apply"),("請重新驗證{}","verify"),
                                    ("只要規劃{}變更","plan"),("請釐清{}的規則","explore"),
                                    ("請查詢{}的目前進度","status"),("請接續昨天的{}工作","continue")):
                message=template.format(noun)
                with self.subTest(message=message):
                    self.assertEqual(self.op("guide",message=message,view=None)["intent"],intent)
        self.assertEqual(self.op("guide",message="請重新驗證訂單查詢狀態",view=None)["intent"],"verify")
        for query in ("請查詢重新驗證的進度","請問目前修正進度如何？","釐清需求的進度如何？","只想看重新驗證進度",
                      "目前尚未驗證的有哪些？","請只查詢規劃的進度","請修正訂單狀態嗎？"):
            with self.subTest(query=query):
                self.assertEqual(self.op("guide",message=query,view=None)["intent"],"status")
        self.assertEqual(before,{p:p.read_bytes() for p in self.work.rglob("*") if p.is_file()})

    def test_default_financial_display_and_unchanged_verdict(self):
        for i,issue in enumerate(("退款金額錯誤","付款失敗時重複扣款的問題","銀行轉帳失敗時重複扣款的問題",
                                  "信用卡重複扣款的問題","跨行匯款錯誤","權限判斷錯誤",
                                  "銀行支付失敗時重複扣款的問題","銀行轉帳失敗","支付失敗","會員暱稱錯字")):
            work=f"case{i}"
            def run(command,**kwargs):
                return wf.workflow(self.root,argparse.Namespace(command=command,work=work,**kwargs))
            run("init",title="請修正"+issue,kind="bugfix")
            info=run("guide",message="$harness status",view=None)
            small=issue=="會員暱稱錯字"
            with self.subTest(issue=issue):
                self.assertEqual(info["presentation"],"精簡" if small else "詳細")
                self.assertEqual(len(info.get("phases",[])),0 if small else 11)
                self.assertEqual(info["verdict"],"UNVERIFIED")
                compact=run("guide",message="$harness status",view="精簡")
                for key in ("next","reason","verdict"):
                    self.assertEqual(info[key],compact[key])

    def test_runtime_denominator(self):
        from phase_evidence import runtime_plan
        c=dict(kind="auto",cases=["A","B"],case_tests={"A":["case_a"],"B":["case_b"]},
               runtime=[dict(test="case_a",channel="寫入次數",expected=0)])
        plan=dict(checks=[c])
        with self.assertRaisesRegex(ValueError,"B"):
            runtime_plan(plan,dict(claims=[]))
        c["runtime"].append(dict(test="case_b",channel="寫入次數",expected=1))
        runtime_plan(plan,dict(claims=[]))
        with self.assertRaisesRegex(ValueError,"高風險"):
            runtime_plan(plan,dict(claims=[dict(id="R",risk="access")]))

    def test_size_and_plain_language_batch(self):
        import phase_evidence as pe
        plan=dict(repos=[{}],tasks=[{}],request="修正標題")
        ledger=dict(kind="bugfix",claims=[])
        self.assertEqual(pe.presentation(plan,ledger),"精簡")
        self.assertEqual(pe.presentation(dict(plan,tasks=[{}]*6),ledger),"詳細")
        self.assertEqual(pe.presentation(dict(plan,request="修正退款"),ledger),"詳細")
        path=self.work/"verification/ledger.json"
        data=read_json(path)
        data["language"].update(reviewed=True,items=[
            dict(id=f"TERM-{n}",name=name,context="訂單",definition="確認"+name,source="request.json",quote=name)
            for n,name in enumerate(("退款","金額"),1)])
        path.write_bytes(encode(data))
        sheet=self.op("follow-up",write=True)
        self.assertEqual(len(sheet["language"]["questions"]),2)
        for quote in ("都同意","以上詞彙全部同意"):
            (self.work/"batch.json").write_bytes(encode(dict(work=self.work.name,
                revision=sheet["revision"],batch=dict(quote=quote))))
            if quote=="都同意":
                with self.assertRaises(ValueError):
                    self.op("resolve",file="batch.json")
            else:
                self.assertEqual(self.op("resolve",file="batch.json")["language"]["confirmed"],2)

    def test_original_snapshot_is_frozen(self):
        f=self.work/"request.json"
        original=read_json(f)
        original["request"]="另一件工作"
        f.write_bytes(encode(original))
        self.assertEqual(self.op("audit")["verdict"],"UNVERIFIED")

    def test_partial_cannot_release(self):
        import gate,release_check
        excluded=[dict(category="ui",case="A",check="test",reason="實機")]
        result=gate.response("order","complete",0,dict(exclusions=excluded,state="COMPLETE"))
        self.assertEqual((result["exit_code"],result["verdict"]),(0,"PASS_WITH_EXCLUSIONS"))
        with self.assertRaisesRegex(ValueError,"V01"):
            release_check.validate(dict(gate=result,audit={},work="order"))
