"""Lifecycle cases use disposable workspaces. The example uses all real engines."""
from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
import os
import py_compile
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from delivery import evaluate, journal
from install import install
from planning import readiness
from reconcile import reconcile, read_json
from report import file_hash, write, encode
from verify import generate, publish
from workflow import workflow
from workspace import child, validate, snapshot

TEST_SOURCE = """
import unittest
from stock import transfer
class Stock(unittest.TestCase):
    def test_enough(self): self.assertEqual(transfer(5,1,3),[2,4])
    def test_exact(self): self.assertEqual(transfer(3,1,3),[0,4])
    def test_refuse(self): self.assertEqual(transfer(2,1,3),[2,1])
"""
PRODUCT = "def transfer(a,b,n):\n    return [a-n,b+n] if a>=n else [a,b]\n"


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="harness-case-")
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve() / "測試 專案"
        self.root.mkdir()
        self.work = self.root / "docs/specs/demo"
        self.v = self.work / "verification"
        self.op("example")
        # Preserve the original three-case v1 lifecycle as a compatibility suite.
        fixtures = ROOT / "tests/fixtures/v1"
        write(self.v / "ledger.json", (fixtures / "ledger.json").read_bytes())
        write(self.work / "plan.json", (fixtures / "example-plan.json").read_bytes())
        (self.v / "mutants.py").unlink(missing_ok=True)
        self.plan = read_json(self.work / "plan.json")
        self.ledger = read_json(self.v / "ledger.json")

    def op(self, command, **kwargs):
        return workflow(self.root, argparse.Namespace(command=command,work="demo",title="測試",kind="feature",
                                                       **kwargs))

    def prepare(self):
        write(self.v / "ledger.json", encode(self.ledger))
        write(self.work / "plan.json", encode(self.plan))
        report, doc = generate(self.work, 90)
        publish(self.work, report, doc)
        return self.op("plan")

    def manual(self, human=False):
        ac = self.ledger["acceptance"][0]
        for key in ("check", "examples"):
            del ac[key]
        ac.update(transfer=False, manual="視覺結果只能在實作後比對", after_implementation=True)
        if human:
            self.plan["checks"][0]["kind"] = "human"
        return ac

    def review(self, info, impl=False, **overrides):
        ids = {row["id"] for key in ("requirements", "acceptance") for row in self.ledger[key]}
        ids.update(t["id"] for t in self.plan["tasks"])
        if impl:
            ids.update(c["id"] for c in self.plan["checks"])
        record = dict(by="isolated fixture", mode="self", reason="合成測試資料", findings=[],
                      subject=info["review_subject" if impl else "revision"], verdict="PASS",
                      coverage={k:"測試用查核" for k in sorted(ids)}, summary="測試用紀錄")
        record.update(overrides)
        write(self.work / "review.json", encode(record))
        return self.op("review-implementation" if impl else "review-plan",file="review.json")

    def start(self):
        info = self.prepare()
        self.assertEqual(info["state"], "PENDING", info)
        self.assertEqual(self.review(info)["state"], "READY")
        self.op("begin", revision=info["revision"], request="請實作")

    def code(self, directory=None):
        directory = directory or self.root
        (directory / "stock.py").write_text(PRODUCT, encoding="utf8")
        (directory / "test_stock.py").write_text(TEST_SOURCE, encoding="utf8")

    def test_real_example_to_retrospective(self):
        self.start()
        self.assertEqual(read_json(self.v/"results.json")["status"], "VERIFIED")
        self.assertFalse((self.root/"stock.py").exists())
        self.code()
        info = self.op("test",only=None)
        self.assertEqual(info["phase"], "implementation-review", info)
        self.assertEqual(self.review(info, True)["phase"], "acceptance")
        self.assertEqual(self.op("accept")["state"], "ACCEPTED")
        (self.work/"retrospective.md").write_text("已測試三種庫存條件。",encoding="utf8")
        self.assertEqual(self.op("retro")["state"], "COMPLETE")
        self.assertEqual(self.op("status")["state"], "COMPLETE")
        (self.root/"stock.py").write_text(PRODUCT+"\n",encoding="utf8")
        self.assertEqual(self.op("status")["state"], "UNVERIFIED")

    def test_only_deferred_observations_can_be_planned(self):
        ac = self.manual()
        ac.pop("after_implementation")
        self.assertEqual(self.prepare()["state"], "BLOCKED")
        ac["after_implementation"] = True
        status = self.prepare()
        self.assertEqual(status["specification"], "UNVERIFIED")
        self.assertEqual(self.review(status)["state"], "READY")
        report = read_json(self.v/"results.json")
        report["checks"][1]["detail"] = "實證檔變更"
        self.assertTrue(readiness(self.ledger, report)[1])

    def test_follow_up_replies_preserve_blocked_plan_until_replanned_and_reviewed(self):
        skill = Path(install(self.root)["destination"])
        self.manual(human=True)
        self.ledger["questions"] = ["AC-1 要核對哪一種畫面？"]
        blocked = self.prepare()
        self.assertEqual(blocked["state"], "BLOCKED")
        plan = self.work / "PLAN.md"
        draft = plan.read_bytes()
        sheet = self.work / "FOLLOW-UP.md"
        self.assertFalse(sheet.exists())

        # Only the agent edits the sheet. Even a fully answered copy cannot approve a plan.
        replies = (skill / "assets/follow-up.md").read_bytes()
        for answer in ("A-01 已提供倉庫清單", "Q-01 核對兩倉餘額畫面"):
            replies += ("\n" + answer + "\n").encode()
            write(sheet, replies)
            self.assertEqual(self.op("status"), blocked)
            self.assertEqual(plan.read_bytes(), draft)
        with self.assertRaisesRegex(ValueError, "阻擋"):
            self.review(blocked)

        decision = "Q-01 依倉管回覆，AC-1 核對兩倉餘額畫面"
        self.ledger["questions"].clear()
        self.ledger["decisions"].append(decision)
        self.ledger["acceptance"][0]["manual"] = "實作後核對兩倉餘額畫面"
        revised = self.prepare()
        self.assertNotEqual(revised["revision"], blocked["revision"])
        self.assertEqual(revised["state"], "PENDING")
        self.assertEqual(self.review(revised)["state"], "READY")
        self.assertIn(decision, plan.read_text("utf-8"))
        self.assertEqual(sheet.read_bytes(), replies)

    def test_human_receipt_and_source_freshness(self):
        self.manual(human=True)
        self.start()
        self.code()
        info = self.op("status")
        with self.assertRaises(ValueError):
            self.op("accept")
        record = self.work / "observed.txt"
        record.write_text("correct",encoding="utf8")
        data = dict(id="TEST-1", by="fixture", subject=info["subject"], observed="correct",
                    file=record.name, sha256=file_hash(record), result="PASS")
        write(self.work/"manual.json", encode(data))
        info = self.op("observe",file="manual.json")
        self.review(info,True)
        self.assertEqual(self.op("accept")["state"],"ACCEPTED")
        record.write_text("changed",encoding="utf8")
        self.assertIn("TEST-1",self.op("status")["missing"])

    def test_bugfix_ui_needs_baseline_and_control(self):
        ac = self.manual(human=True)
        self.ledger.update(kind="bugfix", sources=["old.txt"])
        (self.work/"old.txt").write_text("old observation")
        ac.update(role="reproduce", baseline="old.txt", before="wrong")
        with self.assertRaises(ValueError):
            reconcile(self.ledger)
        self.ledger["acceptance"].append(dict(ac, id="AC-2", role="preserve", before="ok", then="ok"))
        self.plan["tasks"][0]["ac"].append("AC-2")
        self.plan["checks"][0]["ac"].append("AC-2")
        self.start()
        self.ledger["acceptance"][1]["before"] = "wrong"
        with self.assertRaises(ValueError):
            reconcile(self.ledger)

    def test_changed_source_allowed_only_in_declared_scope(self):
        self.manual()
        self.ledger.update(kind="refactor", sources=["../../../stock.py"])
        self.ledger["acceptance"][0].update(role="preserve",baseline="../../../stock.py",
                                             before="same",then="same")
        (self.root/"stock.py").write_text("before")
        self.start()
        self.code()
        self.assertEqual(self.op("status")["phase"], "verification")
        (self.root/"surprise.py").write_text("drift")
        with self.assertRaisesRegex(ValueError,"超出"):
            self.op("status")

    def test_multirepo_consumer(self):
        self.manual()
        for d in ("service","consumer"):
            (self.root/d).mkdir()
        self.plan["repos"][0]["path"]="service"
        self.plan["repos"].append(dict(id="client",path="consumer",mode="verify",impact="API caller"))
        self.plan["checks"].append(dict(self.plan["checks"][0],id="TEST-2",repo="client"))
        self.code(self.root/"consumer")
        self.start()
        self.code(self.root/"service")
        half = self.op("test",only="TEST-1")
        self.assertEqual(half["missing"],["TEST-2"])
        ok = self.op("test",only="TEST-2")
        self.assertEqual(ok["phase"],"implementation-review")
        (self.root/"consumer/stock.py").write_text("unexpected")
        with self.assertRaisesRegex(ValueError,"client"):
            self.op("status")

    def test_orphans_dependencies_and_path_bounds(self):
        for field, value in (("ac", ["bad"]),("paths",["../x"]),("paths",[".git/config"]),
                             ("depends",["TASK-1"]),("repo","unknown")):
            copy = deepcopy(self.plan)
            copy["tasks"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate(self.work,copy,self.ledger)
        for name in ("/absolute","../x", "C:/temp", ".", "a//b", "con.txt", "a\\b"):
            with self.assertRaises(ValueError):
                child(self.root,name)

    def test_no_silent_overwrite(self):
        self.manual()
        pending = self.prepare()
        (self.work/"PLAN.md").write_text("human draft")
        with self.assertRaisesRegex(ValueError,"PLAN.md"):
            self.review(pending)
        with self.assertRaises(ValueError):
            self.op("example")

    def test_no_implementation_without_review_and_authorization(self):
        self.manual()
        info = self.prepare()
        with self.assertRaises(ValueError):
            self.op("begin",revision=info["revision"],request="please build")
        for args in (dict(subject="stale"), dict(coverage={}), dict(mode="self",reason=""),
                     dict(findings=[dict(id="F",severity="P1",trigger="x",impact="y",
                                        evidence="z",resolution="pending",blocking=False)])):
            with self.assertRaises(ValueError):
                self.review(info,**args)
        self.review(info)
        with self.assertRaises(ValueError):
            self.op("begin",revision=info["revision"],request="")
        with self.assertRaises(ValueError):
            self.op("begin",revision="different",request="please build")

    def test_changed_plan_and_corrupt_log(self):
        self.manual()
        self.start()
        old = (self.work/"plan.json").read_bytes()
        write(self.work/"plan.json",encode(dict(self.plan,risks="new")))
        with self.assertRaises(ValueError):
            self.op("status")
        write(self.work/"plan.json", old)
        path = self.work/"progress.jsonl"
        write(path, path.read_bytes().replace(b'"begin"',b'"wrong"'))
        with self.assertRaises(ValueError):
            self.op("status")

    def test_rerun_invalidates_review_even_on_same_source(self):
        self.manual()
        self.start()
        self.code()
        info = self.op("test",only=None)
        self.review(info,True)
        again = self.op("test",only=None)
        self.assertNotEqual(again["review_subject"],info["review_subject"])
        with self.assertRaises(ValueError):
            self.op("accept")

    def test_zero_skipped_and_ambiguous_counts(self):
        check=self.plan["checks"][0]
        for report in ("Ran 0 tests\nOK", "Ran 1 test\nOK", "Ran 3 tests\nOK\nskipped=1",
                       "Ran 3 tests\nOK\nRan 2 tests\nOK", "Ran 3 tests\nfailed", "OK"):
            self.assertEqual(evaluate(check,report,0)[0],"FAILED")
        self.assertEqual(evaluate(check,"Ran 3 tests\nOK",1)[0],"FAILED")

    def test_dry_install_preserves_neighbor_and_local_edits(self):
        self.assertEqual(install(self.root,True)["action"],"install")
        self.assertFalse((self.root/".agents").exists())
        dest=Path(install(self.root)["destination"])
        marker=dest.parent/"other-skill"
        marker.mkdir()
        self.assertEqual(install(self.root)["action"],"current")
        (dest/"SKILL.md").write_text("mine",encoding="utf8")
        with self.assertRaises(ValueError):
            install(self.root)
        self.assertTrue(marker.is_dir())

    def test_greenfield_initialization_and_status_pure(self):
        cmd=[sys.executable,"-I","-B",str(ROOT/"scripts/workflow.py")]
        subprocess.run(cmd+["init","new-one","--title","新功能"],cwd=self.root,check=True,capture_output=True)
        before=snapshot({"project":self.root})
        data=json.loads(subprocess.check_output(cmd+["status","new-one"],cwd=self.root))
        self.assertEqual(data["phase"],"discovery")
        self.assertEqual(before,snapshot({"project":self.root}))
        self.assertFalse((self.root/".verify-requirements").exists())

    def test_fresh_python_bytecode_required(self):
        self.manual()
        self.start()
        self.code()
        stock = self.root / "stock.py"
        py_compile.compile(str(stock), doraise=True, invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
        stat = stock.stat()
        stock.write_text(PRODUCT.replace("a-n", "a+n"), encoding="utf8")
        os.utime(stock, ns=(stat.st_atime_ns,stat.st_mtime_ns))
        self.assertEqual(self.op("test",only=None)["state"],"FAILED")

    def test_replan_after_product_changes_keeps_origin(self):
        self.manual()
        self.start()
        self.code()
        self.plan["risks"]="revised"
        write(self.work/"plan.json",encode(self.plan))
        info=self.op("plan")
        self.review(info)
        self.op("begin",revision=info["revision"],request="continue")
        self.assertEqual(self.op("test",only=None)["phase"],"implementation-review")

    def test_revisions_have_separate_review_limits(self):
        self.manual()
        for i in range(4):
            self.plan["risks"]=str(i)
            self.assertEqual(self.review(self.prepare())["state"],"READY")

    def test_allowed_rename_survives_original_source_removal(self):
        self.manual()
        self.ledger["sources"]=["../../../old.py"]
        self.plan["tasks"][0]["paths"].append("old.py")
        (self.root/"old.py").write_text(PRODUCT)
        self.start()
        (self.root/"old.py").rename(self.root/"stock.py")
        self.assertEqual(self.op("status")["changes"]["app"],["old.py","stock.py"])

    def test_preflight_refuses_started_or_legacy_projects(self):
        self.manual()
        self.assertEqual(self.op("preflight")["state"],"READY")
        self.start()
        with self.assertRaises(ValueError):
            self.op("preflight")
        (self.work/"progress.jsonl").unlink()
        (self.work/"plan.json").unlink()
        with self.assertRaises(FileNotFoundError):
            self.op("preflight")

    def test_interrupted_publication_recovers_without_overwriting_edits(self):
        self.manual()
        with patch("workflow.append",side_effect=OSError("interruption")), self.assertRaises(OSError):
            self.prepare()
        self.assertEqual(self.op("plan")["state"],"PENDING")
        with patch("workflow.append",side_effect=OSError("interruption")), self.assertRaises(OSError):
            self.review(self.op("status"))
        (self.work/"PLAN.md").write_text("human")
        with self.assertRaisesRegex(ValueError,"額外變更"):
            self.op("plan")

    def test_incomplete_receipt_cannot_be_postponed(self):
        self.manual()
        write(self.v/"evidence.json",encode({"AC-1":{"by":"tester","result":"fail","observed":"broken"}}))
        self.assertEqual(self.prepare()["state"],"BLOCKED")

    def test_preplan_status_returns_to_earliest_gap(self):
        self.manual()
        self.ledger["questions"]=["問"]
        write(self.v/"ledger.json",encode(self.ledger))
        self.assertEqual(self.op("status")["phase"],"discovery")
        self.ledger["questions"]=[]
        self.ledger["acceptance"][0]["req"]=["bad"]
        write(self.v/"ledger.json",encode(self.ledger))
        report,doc=generate(self.work,90)
        publish(self.work,report,doc)
        self.assertEqual(self.op("status")["phase"],"specification")

    def test_pending_spec_invalidates_product_gate(self):
        self.manual()
        self.start()
        self.code()
        self.review(self.op("test",only=None),True)
        (self.v/".publish-pending.json").write_text("{}")
        with self.assertRaisesRegex(ValueError,"規格發布中斷"):
            self.op("accept")

    def test_git_snapshot_tracks_untracked_and_staged(self):
        repo=self.root/"git"
        repo.mkdir()
        subprocess.run(["git","init","-q"],cwd=repo,check=True)
        self.code(repo)
        subprocess.run(["git","add","stock.py"],cwd=repo,check=True)
        self.assertEqual(set(snapshot({"repo":repo})["repo"]),{"stock.py","test_stock.py"})
        (repo/"stock.py").unlink()
        self.assertEqual(set(snapshot({"repo":repo})["repo"]),{"test_stock.py"})
