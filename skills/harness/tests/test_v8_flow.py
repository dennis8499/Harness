"""Disposable real model and product, synthetic external events only. Not a human approval."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import test_workflow as tw
import intake
import phase_evidence as pe
import review_trust
import release_check
from copy import deepcopy
from delivery import append,archive,archived,journal,last
from report import encode,write
from workspace import hash_object


class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.f=f=tw.Case()
        f.setUp()
        self.addCleanup(f.doCleanups)
        # Deliberately promote the isolated practice template to test strict enforcement.
        f.plan["evidence_version"]=8
        write(f.work/pe.POLICY,encode(dict(version=8,work="demo",instance="a"*32,
                                      request_sha256=hash_object(tw.read_json(f.work/"request.json")))))
        check=f.plan["checks"][0]
        check["runtime"]=[dict(test=case[0],channel="兩倉讀值",expected=True) for case in check["case_tests"].values()]
        path=f.root.parent/"events.jsonl"
        self.log=path
        context=patch.dict(os.environ,HARNESS_HOST_EVENTS=str(path))
        context.start()
        self.addCleanup(context.stop)

    def approve(self, info, impl=False):
        f=self.f
        stage="implementation-review" if impl else "plan-review"
        subject=info["review_subject" if impl else "revision"]
        by="isolated test reviewer"
        d=dict(agent_id=by, dispatch_id="test-event-"+stage, stage=stage, subject=subject,
               selection="host_default", model="host_default", effort="host_default",
               rationale="僅用於隔離目錄整合測試", limitation="測試使用合成事件")
        with self.assertRaises((ValueError,OSError)):
            f.review(info,impl,by=by,delegation=d)
        saved=tw.read_json(f.work/"review.json")
        with self.log.open("a",encoding="utf8") as out:
            out.write(json.dumps(review_trust.statement(f.work,saved,stage))+"\n")
        return f.review(info,impl,by=by,delegation=d)

    def test_explicit_request_stops_at_reviewed_plan_until_new_reply(self):
        f=self.f
        # Use a real imperative in the initial text, so parsing alone would grant it.
        request=f.plan["request"].replace("設計","請實作",1)
        f.plan["request"]=request
        for item in (f.plan["source_map"][0],f.ledger["rules"][0]):
            item["quote"]=item["quote"].replace("設計","請實作",1)
        original=intake.collect(f.root,request,[])
        policy=tw.read_json(f.work/pe.POLICY)
        policy["request_sha256"]=hash_object(original)
        write(f.work/"request.json",encode(original))
        write(f.work/pe.POLICY,encode(policy))
        self.assertEqual(intake.implementation_instruction(f.work,"request",None),request)
        info=f.prepare()
        revision=info["revision"]
        self.approve(info)
        for op in ("status","summary"):
            with self.subTest(op=op,step="before replay"):
                pending=f.op(op)
                self.assertEqual(pending["state"],"UNVERIFIED")
                self.assertNotIn("start_instruction",pending)
                self.assertEqual(pending["next"],"replay demo --through 06")
        self.assertRaises(ValueError,f.op,"authorize",revision=revision,source="reply",quote="請開始實作")
        self.assertEqual(f.op("replay",through="06")["verdict"],"PASS")
        self.assertEqual(f.op("gate",target="plan")["verdict"],"PASS")
        f.op("trace",write=True)
        audit=f.op("audit",write=True)
        with self.subTest(step="original request"):
            with self.assertRaisesRegex(ValueError,"交付"):
                f.op("authorize",revision=revision,source="request")
        self.assertIsNone(last(journal(f.work),"authorize"))
        self.assertRaises(ValueError,f.op,"begin",revision=revision)
        self.assertEqual(f.op("gate",target="verify")["reasons"][0]["code"],"AUTHORIZATION_REQUIRED")
        self.assertEqual(audit["verdict"],"WAITING_DECISION")
        self.assertEqual(audit["phases"][6]["state"],"PENDING")
        self.assertEqual(audit["next"],"gate demo --target plan")
        self.assertIn("請開始實作",(f.work/"OVERVIEW.md").read_text("utf8"))
        for status in (f.op("status"),f.op("status",compact=True),f.op("summary")):
            self.assertEqual(status["target"],"plan")
            self.assertFalse(status["can_begin"] or status["can_edit"])
            self.assertEqual(status["start_instruction"],"請開始實作")
            self.assertIn("請開始實作",status["next"])
            self.assertEqual(status["audit"]["next"],audit["next"])
        self.assertEqual(f.op("summary")["state"],"PLAN READY")
        for message in ("好","繼續","請開始執行","$harness continue","$harness plan","$harness apply other"):
            with self.subTest(message=message):
                self.assertRaises(ValueError,f.op,"authorize",revision=revision,source="reply",quote=message)
        for message in ("$harness continue","$harness status",request,"$harness apply demo"):
            guide=f.op("guide",message=message,view=None)
            self.assertEqual((guide["phase"],guide["target"],guide["next"]),("06","plan",audit["next"]))
            self.assertEqual(guide["start_instruction"],"請開始實作")
        self.assertIsNone(last(journal(f.work),"begin"))
        self.assertFalse((f.root/"stock.py").exists())
        self.assertFalse((f.root/"test_stock.py").exists())

        # A previously recorded request on an unstarted revision must not bypass the pause.
        events=journal(f.work)
        append(f.work,events,"authorize",revision=revision,review=last(events,"plan-review")["digest"],
               source="request",quote=request)
        self.assertFalse(f.op("status")["can_begin"])
        self.assertRaises(ValueError,f.op,"begin",revision=revision)
        self.assertRaises(ValueError,f.op,"authorize",revision="old",source="reply",quote="請開始實作")
        grant=f.op("authorize",revision=revision,source="reply",quote="請依計畫書實作")
        self.assertTrue(grant["can_begin"])
        self.assertEqual(grant["authorization"]["source"],"reply")
        for message in ("$harness plan","只到出開發計畫書為止"):
            guide=f.op("guide",message=message,view=None)
            self.assertEqual((guide["phase"],guide["target"],guide["next"]),("06","plan",audit["next"]))
            self.assertFalse(guide["can_begin"])
        self.assertEqual(f.op("guide",message="$harness continue",view=None)["next"],
                         f"begin demo --revision {revision}")
        self.assertEqual(f.op("begin",revision=revision)["state"],"STARTED")

    def test_strict_flow(self):
        f=self.f
        info=f.prepare()
        self.assertEqual(info["state"],"PENDING",info)
        ready=self.approve(info)
        self.assertFalse(ready["can_begin"])
        self.assertNotEqual(f.op("gate",target="plan")["exit_code"],0)
        with self.assertRaises(ValueError):
            f.op("authorize",revision=info["revision"],source="reply",quote="$harness apply")
        self.replay(6)
        self.assertEqual(f.op("gate",target="plan")["verdict"],"PASS")
        f.op("authorize",revision=info["revision"],source="reply",quote="$harness apply")
        f.op("revoke",quote="請先暫停")
        self.assertRaises(ValueError,f.op,"begin",revision=info["revision"])
        self.assertEqual(f.op("gate",target="complete")["exit_code"],3)
        self.assertRaises(ValueError,f.op,"authorize",revision=info["revision"],source="request")
        f.op("authorize",revision=info["revision"],source="reply",quote="請實作")
        f.op("begin",revision=info["revision"])
        test = tw.TEST_SOURCE.replace("from stock import transfer", """from stock import transfer
import os, json
records=[]
def tearDownModule():
    if os.environ.get('HARNESS_RUNTIME'):
        with open(os.environ['HARNESS_RUNTIME'],'w',encoding='utf8') as out:
            json.dump(records,out)
""").replace("actual = transfer(a,b,n)", """actual = transfer(a,b,n)
        records.append(dict(test=self.id(),channel="兩倉讀值",observed=actual==expected))""")
        with patch.object(tw,"TEST_SOURCE",test):
            f.code()
        outcome=f.op("test",only=None)
        self.assertEqual(outcome["phase"],"implementation-review",outcome)
        self.assertEqual(f.op("gate",target="verify")["verdict"],"PASS")
        self.assertEqual(f.op("guide",message="$harness verify",view=None)["next"],"replay demo --phase 08")
        self.approve(outcome,True)
        f.op("accept")
        self.assertEqual(f.op("gate",target="accept")["verdict"],"PASS")
        tw.write(f.work/"retrospective.md","核對移轉守恆與交易失敗分支，保留三個錯誤版本回歸。".encode())
        f.op("retro")
        self.assertNotEqual(f.op("gate",target="complete")["exit_code"],0)
        self.replay(11)
        audit=f.op("audit",write=True)
        self.assertEqual(audit["verdict"],"PASS",audit)
        self.assertEqual(f.op("gate",target="complete")["verdict"],"PASS")
        self.assertEqual(f.op("audit"),audit)
        self.assertTrue((f.work/"ACCEPTANCE.md").exists())
        check=subprocess.run([sys.executable,"-I","-B","-X","utf8",release_check.__file__,f.work.name],
                             capture_output=True,cwd=f.root,timeout=150)
        self.assertEqual(check.returncode,0,(check.stdout,check.stderr))
        self.assertEqual(json.loads(check.stdout)["verdict"],"PASS")
        if folder:=os.environ.get("HARNESS_V8_TEST_LOG"):
            base=Path(folder).resolve()/"synthetic"
            (base/"evidence").mkdir(parents=True)
            write(base/"release-check.json",check.stdout)
            for name in ("ACCEPTANCE.md","acceptance.json","OVERVIEW.md","PHASE-EVIDENCE.md",
                         *(r["proof"] for r in audit["phases"]),*audit["replays"].values()):
                write(base/name,(f.work/name).read_bytes())
            for name in ("PLAN.md","TRACEABILITY.md"):
                if (f.work/name).exists():
                    write(base/name,(f.work/name).read_bytes())
            for target in ("plan","verify","accept","complete"):
                write(base/(target+".json"),encode(f.op("gate",target=target)))
        self.matrix(audit)
        self.inject_sources()
        self.faults(audit)
        import isolated_replay
        with patch.object(isolated_replay.Replay,"actual",return_value={}):
            self.assertEqual(f.op("replay",phase="11")["verdict"],"FAIL")
        self.assertEqual(f.op("audit")["verdict"],"FAIL")
        self.assertEqual(f.op("gate",target="complete")["exit_code"],1)
        self.assertEqual(f.op("replay",through="11")["verdict"],"PASS")
        self.assertEqual(f.op("gate",target="complete")["verdict"],"PASS")
        self.log.write_text("",encoding="utf8")
        self.assertRaises(ValueError,f.op,"gate",target="complete")

    def inject_sources(self):
        """Run each real phase validator on one corrupted input in the disposable work."""
        work=self.f.work
        status=pe.raw_status(work)
        output=[]
        for n,pattern in enumerate((
                "原始需求","上下文尚未完成","P03","架構、契約或情境未完成","任務|tasks",
                "同階段同版本","缺少 red","執行期觀測收據","宿主派工","P10","P11"),1):
            events=journal(work)
            normal=pe.evaluate(work,n,events,status)
            files={}
            def replace(name,body):
                file=work/name
                files[file]=file.read_bytes()
                file.write_bytes(body)
            def alter(event,edit,field="proof"):
                record=archived(work,event[field])
                edit(record)
                event[field]=archive(work,"evidence",record)
            try:
                if n==1:
                    replace("request.json",encode(dict(tw.read_json(work/"request.json"),request="changed")))
                if n==2:
                    replace("context.md",b"")
                if n==3:
                    alter(last(events,"plan"),lambda r:r["report"]["verified_cases"]["scenarios"][0]["model"].update(
                        actual="wrong"),"frozen")
                if n in (4,5):
                    plan=tw.read_json(work/"plan.json")
                    if n==4:
                        plan["architecture"]["components"]=[]
                    else:
                        plan["tasks"]=[]
                    replace("plan.json",encode(plan))
                if n==6:
                    alter(last(events,"plan-review"),lambda r:r.update(subject="old-plan"))
                if n==7:
                    events.remove(last(events,"check",stage="red"))
                if n==8:
                    alter(last(events,"check",stage="final"),lambda r:r["runtime"][0].update(observed=False))
                if n==9:
                    alter(last(events,"implementation-review"),lambda r:r.update(verdict="FAIL"))
                if n==10:
                    last(events,"accept")["subject"]="another-product"
                if n==11:
                    replace("retrospective.md",b"another review")
                with self.assertRaisesRegex(ValueError,pattern) as exc:
                    pe.evaluate(work,n,events,status)
                mutation=("改原始需求","清空上下文","改模型結果","移除元件","移除任務","調換審查版本",
                          "移除紅燈事件","改寫執行期觀測","更改審查結論","替換驗收版本","更換回顧內容")[n-1]
                output.append(dict(phase=n,mutation=mutation,rejection=str(exc.exception)))
            finally:
                for file,body in files.items():
                    file.write_bytes(body)
            self.assertEqual(pe.evaluate(work,n,journal(work),status),normal)
        if folder:=os.environ.get("HARNESS_V8_TEST_LOG"):
            write(Path(folder).resolve()/"injections.json",encode(output))

    def faults(self,audit):
        f=self.f
        clean=release_check.collect(f.work,f.op("gate",target="complete"),audit)
        self.assertEqual(release_check.validate(clean)["verdict"],"PASS")
        for name in ("OVERVIEW.md","ACCEPTANCE.md","PHASE-EVIDENCE.md"):
            path=f.work/name
            original=path.read_bytes()
            try:
                path.write_bytes(original+b"PASS")
                with self.assertRaisesRegex(ValueError,"V14"):
                    release_check.collect(f.work,clean["gate"],audit)
            finally:
                path.write_bytes(original)
        mutations=[
            lambda x:x["audit"].update(state="UNVERIFIED"),
            lambda x:x["phases"].pop(3),
            lambda x:x["phases"][2].clear(),
            lambda x:x["products"]["TEST-1"]["runtime"][0].update(expected=True),
            lambda x:x["replays"][1].update(links=x["replays"][0]["links"]),
            lambda x:x["reviews"][0]["delegation"].update(dispatch_id="fixture-001"),
            lambda x:x["ledger"]["requirements"].pop(),
            lambda x:x["plan"]["checks"][0]["assertions"][0].update(quote="assert True"),
            lambda x:x["phases"][7]["evidence"]["fact"]["counterexample"].update(assertion="unrelated"),
            lambda x:x["gate"].update(exclusions=[{"case":"CASE-01"}]),
            lambda x:x["begin"].update(authorization="no-grant"),
            lambda x:x["plan"]["checks"][0]["runtime"].pop(),
            lambda x:x["gate"].update(subject="different"),
            lambda x:x["summary"].update(message="different")]
        log={}
        for index,mutate in enumerate(mutations,1):
            label=f"V{index:02d}"
            with self.subTest(label=label):
                specimen=deepcopy(clean)
                mutate(specimen)
                with self.assertRaisesRegex(ValueError,label) as error:
                    release_check.validate(specimen)
                log[label]=str(error.exception)
        self.assertEqual(len(log),14)
        if folder:=os.environ.get("HARNESS_V8_TEST_LOG"):
            write(Path(folder).resolve()/"faults.json",encode(log))
        print("independent validator rejected",len(log),"faults",flush=True)

    def replay(self,n):
        out=self.f.op("replay",through=f"{n:02d}")
        self.assertEqual(out["state"],"PASS",out)
        print(f"isolated {n:02d} {out['state']} {out['proof']}",flush=True)
        if folder:=os.environ.get("HARNESS_V8_TEST_LOG"):
            path=Path(folder).resolve()
            path.mkdir(parents=True,exist_ok=True)
            write(path/f"replay-{n:02d}.json",encode(archived(self.f.work,out["proof"])))

    def matrix(self,audit):
        f=self.f
        events=journal(f.work)
        status=pe.raw_status(f.work)
        links=[]
        log=[]
        for n,row in enumerate(audit["phases"],1):
            link=row["proof"]
            prev=links[-1] if links else None
            evidence=archived(f.work,link)["evidence"]
            fact=evidence["fact"]
            def check():
                return pe.prove(f.work,events,n,status,prev)["proof"]
            with self.subTest(n=n,case="normal"):
                self.assertEqual(check(),link)
                log.append([n,"normal","PASS"])
            file=f.work/link
            old=file.read_bytes()
            try:
                with self.subTest(n=n,case="missing"):
                    file.unlink()
                    with self.assertRaises((OSError,ValueError)):
                        check()
                    log.append([n,"missing","REJECTED"])
                with self.subTest(n=n,case="tamper"):
                    file.write_bytes(old+b" ")
                    with self.assertRaises(ValueError):
                        check()
                    log.append([n,"tamper","REJECTED"])
            finally:
                file.write_bytes(old)
            with self.subTest(n=n,case="replay"):
                replay=archived(f.work,audit["replays"]["11"])
                self.assertEqual(replay["observed"]["phase-"+row["phase"]],hash_object(fact))
                with self.assertRaises(ValueError):
                    pe.control(n,fact["expected"],{},fact["counterexample"]["mutated"],fact["inputs"])
                log.append([n,"replay","MATCH"])
            with self.subTest(n=n,case="counterexample"):
                r=pe.control(n,fact["expected"],fact["observed"],fact["counterexample"]["mutated"],fact["inputs"])
                self.assertEqual(r["counterexample"]["result"],"REJECTED")
                log.append([n,"counterexample",r["counterexample"]["assertion"]])
            with self.subTest(n=n,case="unrelated"):
                with self.assertRaises(ValueError):
                    pe.control(n,fact["expected"],fact["observed"],dict(fact["observed"],unrelated=False),fact["inputs"])
                log.append([n,"unrelated","REJECTED"])
            links.append(link)
        self.assertEqual(len(log),66)
        if folder:=os.environ.get("HARNESS_V8_TEST_LOG"):
            write(Path(folder).resolve()/"matrix.json",encode(log))
        print("11 x 6 phase checks:",len(log),flush=True)
