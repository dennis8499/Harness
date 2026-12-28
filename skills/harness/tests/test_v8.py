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
        self.assertEqual(wf.workflow(self.root/"fresh",args)["state"],"NEW")
        self.assertEqual(self.op("revoke",quote="先停下來")["state"],"WAITING_DECISION")
        self.assertEqual(self.op("gate",target="plan")["exit_code"],3)
        self.assertRaises(ValueError,self.op,"authorize",revision="old",source="request")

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
        for text,action in (("請修正這個 Bug","apply"),("只要規劃","plan"),("目前進度","status"),
                            ("重新驗證","verify"),("釐清需求","explore"),("接續昨天的工作","continue")):
            self.assertEqual(self.op("guide",message=text,view=None)["intent"],action)
        self.assertFalse((self.work/"progress.jsonl").exists())
        with self.assertRaises(ValueError):
            self.op("guide",message="$harness apply another",view=None)

    def test_resume_and_view_equivalence(self):
        def choose(view):
            return wf.workflow(self.root,argparse.Namespace(command="guide",work=None,message="$harness",view=view))
        views=[choose(v) for v in ("精簡","標準","詳細")]
        self.assertEqual(len({(v["work"],v["next"],v["verdict"],v["reason"]) for v in views}),1)
        self.assertEqual(len(views[-1]["phases"]),11)
        self.assertEqual(choose(None)["presentation"],"詳細")
        wf.workflow(self.root,argparse.Namespace(command="init",work="other",title="修正標題",kind="bugfix"))
        self.assertEqual({c["work"] for c in choose(None)["choices"]},{"order","other"})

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
