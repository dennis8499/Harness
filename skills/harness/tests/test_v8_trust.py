"""Production trust paths, using only generated disposable identities and local synthetic event log."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import independent
import review_trust
from report import encode


class Origin(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root=Path(temp.name).resolve()
        self.root=root
        self.work=root/"project/.harness/specs/current"
        self.work.mkdir(parents=True)
        (self.work/"evidence-policy.json").write_bytes(encode(dict(instance="a"*32)))
        self.plan=dict(evidence_version=8,authors=["author-test"])
        self.stage="plan-review"
        self.d=dict(agent_id="test-reviewer",dispatch_id="independent-review-001",
                    stage=self.stage,subject="a"*64,selection="host_default",model="host_default",
                    effort="unknown",rationale="隔離驗證審查記錄",limitation="測試平台未指定模型")
        self.review=dict(by=self.d["agent_id"],subject=self.d["subject"],mode="independent",
                         summary="測試審查",delegation=self.d,verdict="PASS")

    def validate(self):
        independent.validate(self.review,self.stage,self.d["subject"],self.plan,self.work)

    def test_host(self):
        log=self.root/"host-events.jsonl"
        event=review_trust.statement(self.work,self.review,self.stage)
        with patch.dict(os.environ,HARNESS_HOST_EVENTS=str(log)):
            for wrong in ({},{"work":"other"},{"stage":"implementation-review"},{"by":"author-test"},
                          {"subject":"b"*64},{"instance":"b"*32},{"sha256":"c"*64}):
                log.write_text(json.dumps(dict(event,**wrong))+"\n",encoding="utf8")
                if not wrong:
                    self.validate()
                else:
                    with self.assertRaises(ValueError):
                        self.validate()
            log.write_text(json.dumps(event)+"\n",encoding="utf8")
            self.d["dispatch_id"]="synthetic-test-without-host-event-0001"
            with self.assertRaises(ValueError):
                self.validate()
            self.d["dispatch_id"]=event["dispatch_id"]
            self.review["summary"]="事後修改審查結論"
            with self.assertRaises(ValueError):
                self.validate()
            self.review["summary"]="測試審查"
            self.plan["authors"].append(self.review["by"])
            with self.assertRaises(ValueError):
                self.validate()
            self.plan["authors"].pop()
            local=self.work/"events.jsonl"
            local.write_bytes(log.read_bytes())
            os.environ["HARNESS_HOST_EVENTS"]=str(local)
            with self.assertRaises(ValueError):
                self.validate()

    @unittest.skipUnless(shutil.which("ssh-keygen"),"SSH verifier unavailable")
    def test_human_signature(self):
        self.d["selection"]="human"
        key=self.root/"sample"
        payload=self.root/"statement"
        payload.write_bytes(encode(review_trust.statement(self.work,self.review,self.stage)))
        subprocess.run(["ssh-keygen","-q","-t","ed25519","-N","","-f",str(key)],check=True,capture_output=True)
        subprocess.run(["ssh-keygen","-Y","sign","-f",str(key),"-n","harness-review-v8",str(payload)],
                       check=True,capture_output=True)
        allowed=self.root/"allowed_signers"
        allowed.write_text("test-reviewer "+key.with_suffix(".pub").read_text("ascii"),encoding="ascii")
        self.review["signature"]=payload.with_suffix(".sig").read_text("ascii")
        with patch.dict(os.environ,HARNESS_ALLOWED_SIGNERS=str(allowed)):
            self.validate()
            self.review["summary"]="已修改"
            with self.assertRaises(ValueError):
                self.validate()
