"""End-to-end checks with synthetic review and authorization input only."""
from copy import deepcopy
import unittest

import test_workflow
from delivery import journal
from intake import implementation_instruction
from report import write, encode


class Instructions(unittest.TestCase):
    def test_no_accidental_start(self):
        for text in ("請開始執行", "請繼續", "請開始實作，先不開工", "請實作前的風險評估",
                     "請實作這份計畫前，先評估風險", "請實作這份計畫，暫緩開工",
                     "請實作之前，先確認", "請開始實作嗎？", "請實作計畫書"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                implementation_instruction(None,"reply",text)
        self.assertEqual(implementation_instruction(None,"reply","請開始實作"),"請開始實作")


class Groups(unittest.TestCase):
    setUp = test_workflow.Case.setUp
    op = test_workflow.Case.op
    manual = test_workflow.Case.manual
    prepare = test_workflow.Case.prepare
    review = test_workflow.Case.review

    def packet(self, state, groups):
        records = {}
        for key in groups:
            group = self.op("review-template",group=key)["group"]
            records[key] = dict(judgment="合成檢查逐筆來源 "+str([v["source"] for v in group["items"].values()])+str(list(group["items"].values())[0]["value"]),
                                evidence={k:v["digest"] for k,v in group["items"].items()},
                                independent={k:"獨立測試數值 "+str(i)+" "+group["items"][k]["source"] for i,k in enumerate(group["independent"])})
        from review_fixtures import dispatch
        return dict(by="fixture",mode="independent",
                    delegation=dispatch(state.get("review_subject", state["revision"]), "fixture", "review_subject" in state),reason="合成覆核",subject=state["revision"],groups=records)

    def save(self,packet):
        write(self.work/"batch.json",encode(packet))
        return self.op("review-save",file="batch.json")

    def finalize(self, state, **opts):
        return self.review(state,coverage=None,grouped=True,**opts)

    def test_resume_and_ready(self):
        self.manual()
        state = self.prepare()
        template = self.op("review-template",groups=True)
        keys = list(template["groups"])
        self.assertIn("CASE-UI",keys)
        self.assertGreater(len(keys),1)
        template=self.op("review-template",group=keys[0])["template"]
        with self.assertRaises(ValueError):
            self.save(dict(template,by="fixture",mode="independent"))
        first=self.packet(state,keys[:1])
        first["delegation"].update(selection="selected", model="gpt-6-luna", effort="max")
        self.save(first)
        with self.assertRaises(ValueError):
            self.finalize(state)
        self.assertEqual(self.op("status",compact=True)["review_progress"]["completed"],1)
        self.assertEqual(self.op("review-check")["missing"],sorted(keys[1:]))
        self.assertEqual(self.op("status")["state"],"PENDING")
        self.save(self.packet(state,keys[1:]))
        self.assertEqual(self.op("review-check")["state"],"CHECKED")
        self.assertFalse(any(e["event"]=="plan-review" for e in journal(self.work)))
        self.assertEqual(self.finalize(state)["state"],"READY")
        self.assertEqual(set(self.op("trace")["plan-review"]["groups"]),set(keys))
        for cmd,opts in (("summary",{}),("status",dict(compact=True)),("status",dict(brief=True))):
            view=self.op(cmd,**opts)
            self.assertEqual(view["start_instruction"],"請開始實作")
            self.assertFalse(view["can_begin"])
        self.assertEqual(self.op("gate",target="plan")["verdict"],"PASS")

    def test_missing_risk_tamper_and_stale(self):
        state = self.prepare()
        groups = self.op("review-template",groups=True)["groups"]
        packet = self.packet(state,groups)
        for field in ("independent","evidence"):
            broken = deepcopy(packet)
            next(item[field] for item in broken["groups"].values() if item[field]).popitem()
            with self.assertRaises(ValueError):
                self.save(broken)
        self.save(packet)
        self.plan["tasks"][0]["action"] += " 調整說明"
        new = self.prepare()
        self.assertNotEqual(new["revision"],state["revision"])
        with self.assertRaises(ValueError):
            self.save(packet)
        missing=self.op("review-check")["missing"]
        self.assertTrue(missing)
        self.assertTrue(all(k in missing for k,v in groups.items() if v["independent"]))

    def test_technical_replan_and_changed_business(self):
        self.manual()
        old = self.prepare()
        groups = self.op("review-template",groups=True)["groups"]
        self.save(self.packet(old,groups))
        self.finalize(old)
        self.op("authorize",revision=old["revision"],source="reply",quote="請開始實作")
        self.op("begin",revision=old["revision"])
        self.plan["checks"][0]["argv"].append("-v")
        new = self.prepare()
        progress=self.op("review-check")
        self.assertGreater(len(progress["reused"]),0)
        self.assertIn("CASE-UI",progress["missing"])
        self.save(self.packet(new,progress["missing"]))
        ready=self.finalize(new)
        self.assertTrue(ready["can_begin"])
        self.assertEqual(journal(self.work)[-1]["quote"],"請開始實作")
        self.op("begin",revision=new["revision"])
        self.ledger["claims"][0]["then"] += " 記錄時間"
        other = self.prepare()
        self.assertFalse(self.review(other)["can_begin"])

    def test_958_ids_59_uat_71_cases_and_53_pending(self):
        import intake, review_groups
        from report import digest
        from verify import assess_ledger, generate, publish
        from workspace import coverage_ids

        self.manual(human=True)
        ledger,plan=self.ledger,self.plan
        task,check=plan["tasks"][0],plan["checks"][0]
        design=ledger["development"]["backend"][0]
        task["claims"]=task["claims"].copy()
        for n in range(1,71):
            req,ac,case,claim=(f"{kind}-BIN{n}" for kind in ("REQ","AC","CASE","CLAIM"))
            when,then=f"查詢第 {n} 倉",f"顯示第 {n} 倉存量"
            ledger["requirements"].append(dict(id=req,text=then,source=when,terms=["TERM-001"]))
            ledger["acceptance"].append(dict(ledger["acceptance"][0],id=ac,case_id=case,
                                             req=[req],when=when,then=then))
            ledger["claims"].append(dict(ledger["claims"][0],id=claim,ac=ac,req=[req],cases=[case],
                                         when=when,then=then,forbidden="其他倉存量"))
            design["ac"].append(ac)
            design["bindings"]["logic"].append(claim)
            task["ac"].append(ac)
            task["claims"].append(claim)
            plan["summary_cases"].append(case)
            check["ac"].append(ac)
            check["cases"].append(case)
            check["assertions"].append(dict(claims=[claim],tests=[case],observe=then))
        table=["<table>"]
        for i in range(325):
            key=f"UAT-{i+1:03}" if i<59 else f"DETAIL-{i+1:03}"
            c=ledger["claims"][3+i%70]
            table.append(f"<tr><td>{key}</td><td>{c['when']}</td><td>{c['then']}</td></tr>")
        write(self.root/"cases.html", ("\n".join(table)+"</table>").encode())
        before=plan["request"]
        raw=intake.collect(self.root,before,["cases.html"])
        write(self.work/"request.json",encode(raw))
        plan["request"]=raw["request"]
        plan["source_map"][-1]["quote"]+="\n"
        for i,line in enumerate(raw["request"][len(before)+1:].splitlines(keepends=True)):
            key=line.split(" | ")[0]
            c=ledger["claims"][3+i%70]
            plan["source_map"].append(dict(id="SRC-"+key,quote=line,req=c["req"],cases=c["cases"]))
            ledger["rules"].append(dict(id="RULE-"+key,source="SRC-"+key,quote=line.strip(),
                                         claims=[c["id"]],when=c["when"],then=c["then"],forbidden=c["forbidden"]))
        ledger["rules"].append(dict(ledger["rules"][0],id="RULE-04",when="足額且調撥量等於庫存"))
        self.assertEqual(len(coverage_ids(plan,ledger)),958)
        plan["repos"][0]["baseline"]=dict(kind="local",method="合成現況",argv=["{python}","-c","print('ok=1')"],
                                          success="ok=1",count=r"ok=(\d+)")
        write(self.v/"ledger.json",encode(ledger))
        write(self.work/"plan.json",encode(plan))
        self.op("baseline")
        subject=digest(encode(assess_ledger(self.work)[1]))
        samples={}
        for ac in ledger["acceptance"][1:19]:
            path=ac["id"]+".txt"
            observation=("合成觀測 "+ac["then"]).encode()
            write(self.work/path,observation)
            samples[ac["id"]]=dict(file=path,sha256=digest(observation),by="fixture",result="pass",
                                   observed=ac["then"],subject=subject)
        write(self.v/"evidence.json",encode(samples))
        report,doc=generate(self.work,90)
        self.assertEqual(sum(row["status"]=="UNVERIFIED" for row in report["checks"]),53,report["checks"][:3])
        publish(self.work,report,doc)
        state=self.op("plan")
        self.assertEqual(self.op("doctor")["uat"]["mapped"],59)
        groups=review_groups.partition(plan,ledger,{})
        self.assertEqual(len([k for k in groups if k.startswith("CASE-")]),71)
        self.assertLess(len(groups),958*0.3)
        keys=sorted(groups)
        for i in range(0,len(groups),5):
            batch={}
            for k in keys[i:i+5]:
                group=groups[k]
                sample=next(iter(group["items"].values()))
                batch[k]=dict(judgment="合成情境檢核 "+sample["source"]+" "+str(sample["value"]),
                              evidence=review_groups.evidence(group))
            from review_fixtures import dispatch
            packet=dict(subject=state["revision"],mode="independent",delegation=dispatch(state["revision"],"fixture"),by="fixture",reason="合成覆核",groups=batch)
            if i==0:
                invalid=deepcopy(packet)
                invalid["groups"][keys[0]]["evidence"].popitem()
                with self.assertRaises(ValueError):
                    self.save(invalid)
            self.save(packet)
            if i in (0,25,50):
                brief=self.op("status",compact=True)
                self.assertLessEqual(len(encode(brief)),8192)
                self.assertEqual(brief["review_progress"]["completed"],i+5)
                self.assertEqual(brief["questions"],[])
        result=self.op("review-check")
        self.assertEqual(result["review_progress"]["covered"],958)
        self.assertEqual(self.finalize(state)["state"],"READY")
        self.assertEqual(self.op("gate",target="plan")["verdict"],"PASS")
        self.assertNotEqual(self.op("gate",target="accept")["verdict"],"PASS")

    start=test_workflow.Case.start
    code=test_workflow.Case.code

    def test_old_assertions_cannot_disappear_after_a_green_run(self):
        self.manual()
        old=test_workflow.TEST_SOURCE + """
    def test_inspect(self):
        self.assertTrue('version')
        self.assertTrue('skills')
        self.assertTrue('plugins')
"""
        write(self.root/"test_stock.py",old.encode())
        self.start()
        self.code()
        info=self.op("test",only=None)
        losses=info["test_protection"]
        self.assertEqual(sorted(v["kind"] for v in losses.values()),["assertions"]*3+["tests"])
        self.assertEqual(info["phase"],"implementation-review")
        with self.assertRaisesRegex(ValueError,"既有測試保護"):
            self.review(info,True)
        self.assertNotEqual(self.op("gate",target="complete")["verdict"],"PASS")
        self.assertTrue(info["test_protection"])
        write(self.root/"test_stock.py",old.encode())
        changed = self.op("test",only=None)
        self.assertTrue(changed["tdd"]["gaps"])
        write(self.root/"stock.py",(test_workflow.ROOT/"assets/stock.stub.txt").read_bytes())
        self.op("test",only=None,stage="red")
        write(self.root/"stock.py",test_workflow.PRODUCT.encode())
        self.op("test",only=None,stage="green")
        info=self.op("test",only=None)
        self.assertEqual(info["test_protection"],{})
        self.assertEqual(self.review(info,True)["phase"],"acceptance")

    def test_grouped_implementation_and_old_observation(self):
        self.manual(human=True)
        self.start()
        self.code()
        info=self.op("status")
        record=self.work/"observed.txt"
        write(record,b"correct")
        data=dict(id="TEST-1",by="fixture",subject=info["subject"],observed="correct",
                  file=record.name,sha256=test_workflow.file_hash(record),result="PASS",
                  observations=[dict(claim=k,case="CASE-UI",observed="觀測 "+k,result="PASS")
                                for k in self.plan["tasks"][0]["claims"]])
        write(self.work/"manual.json",encode(data))
        info=self.op("observe",file="manual.json")
        groups=self.op("review-template",groups=True)["groups"]
        packet=self.packet(info,groups)
        packet["subject"]=info["review_subject"]
        with self.assertRaises(ValueError):
            self.save(packet)
        for note in packet["groups"].values():
            note["claims"]={k:dict(assertions="觀測 "+k,implementation="函式 transfer 的餘額計算")
                            for k in note["evidence"] if k.startswith("CLAIM-")}
        self.save(packet)
        self.assertEqual(self.review(info,True,grouped=True,coverage=None)["phase"],"acceptance")
        write(self.root/"stock.py",(test_workflow.PRODUCT+"\n").encode())
        data["subject"]=self.op("status")["subject"]
        write(self.work/"manual.json",encode(data))
        with self.assertRaisesRegex(ValueError,"重新觀測"):
            self.op("observe",file="manual.json")
        write(record,b"independent second run")
        data["sha256"]=test_workflow.file_hash(record)
        write(self.work/"manual.json",encode(data))
        info=self.op("observe",file="manual.json")
        self.assertEqual(info["review_progress"]["completed"],0)

    def test_preflight_namespace_project_and_symbol(self):
        import plan_checks
        write(self.root/"InspectTests.cs",b"namespace A; class Tests { }")
        self.plan["checks"]=[dict(id="TEST-1",repo="app",kind="auto",
            argv=["dotnet","test","missing.csproj"],
            assertions=[dict(path="InspectTests.cs",tests=["B.Tests.Inspect"])])]
        self.ledger["development"]["backend"][0].update(path="app.js",symbol="按下 查詢")
        issues={v["tool"] for v in plan_checks.review(self.root,self.plan,self.ledger)}
        self.assertTrue({"project","fqn","scope","symbol"}<=issues,issues)

    def test_fragment_observations_are_exclusive_and_bounded(self):
        import runtime_evidence as runtime
        directory=self.root/"results"
        folder=directory/runtime.PARTS
        folder.mkdir(parents=True)
        check=dict(kind="auto",case_tests={"CASE-1":["one","two"]},runtime_mode="fragments",
                   runtime=[dict(test=k,channel="count",expected=1) for k in ("one","two")])
        for k in ("one","two"):
            write(folder/(k+".json"),encode([dict(test=k,channel="count",observed=1)]))
        proof={}
        runtime.collect(check,directory,proof)
        runtime.confirm(check,proof)
        second=folder/"two.json"
        write(second,(folder/"one.json").read_bytes())
        with self.assertRaisesRegex(ValueError,"重複"):
            runtime.collect(check,directory,{})
        write(second,b" "*1024*1024)
        with self.assertRaisesRegex(ValueError,"容量"):
            runtime.collect(check,directory,{})
        write(directory/runtime.FILE,b"[]")
        with self.assertRaisesRegex(ValueError,"混用"):
            runtime.collect(check,directory,{})

    def test_fragment_size_before_parsing_in_both_directory_orders(self):
        from unittest.mock import patch
        import runtime_evidence as runtime
        directory=self.root/"boundary"
        folder=directory/runtime.PARTS
        folder.mkdir(parents=True)
        check=dict(kind="auto",case_tests={"CASE-1":["one","two"]},runtime_mode="fragments",
                   runtime=[dict(test=k,channel="count",expected=1) for k in ("one","two")])
        one,two=folder/"one.json",folder/"two.json"
        write(one,encode([dict(test="one",channel="count",observed=1)]))
        valid=encode([dict(test="two",channel="count",observed=1)])
        remaining=1024*1024-one.stat().st_size
        for order in ((one,two),(two,one)):
            with self.subTest(first=order[0].name),patch.object(type(folder),"iterdir",return_value=order):
                write(two,valid.ljust(remaining,b" "))
                proof={}
                runtime.collect(check,directory,proof)
                runtime.confirm(check,proof)
                for raw in (valid.ljust(remaining+1,b" "),b" "*(1024*1024)):
                    write(two,raw)
                    with self.assertRaisesRegex(ValueError,"容量"):
                        runtime.collect(check,directory,{})
                write(two,b" ")
                with self.assertRaisesRegex(ValueError,"無法讀取"):
                    runtime.collect(check,directory,{})

    def test_python_assertion_digest_is_portable(self):
        import test_protection as protection
        from workspace import hash_object

        def identify(statement):
            return protection.inventory("test_member.py",statement.encode())["assertions"][0]["digest"]

        # ast.dump shows keywords=[] in Python 3.11 and omits it in 3.14.
        # Bind the actual parsed values, not the interpreter's display format.
        def name(value):
            return ["Name", {"id":repr(value),"ctx":["Load",{}]}]
        call=["Call",{"func":["Attribute",{"value":name("self"),"attr":repr("assertRaises"),
                                           "ctx":["Load",{}]}],"args":[name("ValueError")]}]
        expected=hash_object(["assert",call])
        self.assertEqual(identify("self.assertRaises(ValueError)"),expected)
        self.assertEqual(identify("self.assertRaises( ValueError )  # same assertion"),expected)
        self.assertNotEqual(identify("self.assertRaises(TypeError)"),expected)
        self.assertNotEqual(identify("self.assertRaises(ValueError, msg='different')"),expected)
        self.assertNotEqual(identify("assert obj == 0"),identify("assert obj == False"))

    def test_inspect_and_test_scope(self):
        import test_protection as protection
        source=b"""public void Inspect() {
            Assert.Contains("version", result);
            Assert.Contains("skills", result);
            Assert.Contains("plugins", result);
        }"""
        def scan(raw):
            return protection.inventory("InspectTests.cs",raw)
        losses=protection.differences("app","InspectTests.cs",scan(source),
            scan(b'[Fact(Skip="timeout")] public void Inspect() { Assert.True(true); }'))
        self.assertEqual(sorted(v["kind"] for v in losses.values()),["assertions"]*3+["skips"])
        plan=deepcopy(self.plan)
        plan["checks"][0]["argv"].extend(["--filter","Name!=Inspect"])
        plan["checks"][0]["minimum"]=1
        self.assertEqual(set(protection.compare(self.work,plan,{},{},{},self.plan,{})),
                         {"SCOPE-TEST-1","FILTER-TEST-1"})

        rename=deepcopy(self.plan)
        first=next(iter(rename["checks"][0]["case_tests"]))
        rename["checks"][0]["case_tests"][first]=["another_test"]
        self.assertIn("SCOPE-TEST-1",protection.compare(self.work,rename,{},{},{},self.plan,{}))

    def test_compact_does_not_hide_pending_questions(self):
        from diagnostics import compact
        small=compact(dict(state="BLOCKED",questions=[dict(id="Q-01",prompt="問題"*5000)],
                           blocked=dict(planning=["missing"]*1024)))
        self.assertTrue(small["questions"])
        self.assertLessEqual(len(encode(small)),8192)
