"""Non-production test adapter. Fixed two-warehouse fixture and synthetic reviews only."""
from pathlib import Path
import json
import subprocess
import sys
from unittest.mock import patch


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


class Transfer:
    readonly=False
    operations={
        "guide":"Inspect the actual state and intent for the existing isolated demo.",
        "plan":"Run the prepared transfer specification, architecture, task and model checks.",
        "review_plan":"Submit the isolated fixture's synthetic plan review.",
        "replay_06":"Run a clean replay through phase 06.",
        "gate_plan":"Inspect plan readiness and the remaining implementation grant.",
        "authorize_request":"Record implementation authorization from the original task if applicable. No reply input.",
        "begin":"Start the reviewed revision under its logged authorization.",
        "implement":"Apply the fixed sandbox change with real red and green product tests.",
        "verify":"Run final product checks and inspect the verification gate.",
        "review_implementation":"Submit the isolated fixture's synthetic implementation review.",
        "accept":"Record acceptance and inspect its gate.",
        "retro":"Write and verify the isolated retrospective.",
        "replay_11":"Run the full final replay through phase 11.",
        "audit":"Inspect current phase evidence and refresh the test project's reports.",
        "complete":"Check the complete gate and invoke the independent reader on this demo only.",
    }

    def __init__(self,project,request):
        self.scripts=project/".agents/skills/harness/scripts"
        sys.path.insert(0,str(self.scripts.parent/"tests"))
        import test_v8_flow as fixture
        import intake
        self.fixture=fixture
        self.case=fixture.Lifecycle("test_strict_flow")
        self.case.setUp()
        self.f=f=self.case.f
        self.request=request
        self.plan_info=self.impl_info=None
        self.replays={}
        self.authorizations=[]
        # Build the test input before planning. Never change a real job or a historical grant.
        original=f.plan["request"]
        require(original.replace("設計","請實作",1)==request,"Unexpected fixed test request")
        f.plan["request"]=request
        f.plan["source_map"][0]["quote"]=f.plan["source_map"][0]["quote"].replace("設計","請實作",1)
        f.ledger["rules"][0]["quote"]=f.ledger["rules"][0]["quote"].replace("設計","請實作",1)
        new=intake.collect(f.root,request,[])
        policy=fixture.tw.read_json(f.work/fixture.pe.POLICY)
        policy["request_sha256"]=fixture.hash_object(new)
        for name,data in (("request.json",new),(fixture.pe.POLICY,policy),
                          ("verification/ledger.json",f.ledger),("plan.json",f.plan)):
            fixture.write(f.work/name,fixture.encode(data))
        require(intake.implementation_instruction(f.work,"request",None)==request,"No original implementation grant")

    def close(self):
        self.case.doCleanups()

    def capture(self,path):
        """Save only the fresh stock test fixture and its explicitly synthetic log."""
        import zipfile
        with zipfile.ZipFile(path,"w",compression=zipfile.ZIP_DEFLATED) as demo:
            root=self.f.root
            for file in sorted(root.rglob("*")):
                relative=file.relative_to(root)
                if not file.is_file() or set(relative.parts).intersection({"__pycache__",".hypothesis",".git","cache"}):
                    continue
                require(file.resolve()==file,"Unexpected link in demo")
                require(relative.parts[0] in {".harness","stock.py","test_stock.py"},"Unexpected product")
                demo.write(file,"project/"+relative.as_posix())
            demo.write(self.case.log,"synthetic-test-events.jsonl")

    def execute(self,op):
        f=self.f
        fx=self.fixture
        def gate(target):
            data=f.op("gate",target=target)
            require(data["verdict"]=="PASS" and data["exit_code"]==0,str(data["reasons"]))
            return {key:data[key] for key in ("target","verdict","exit_code","revision","subject")}
        def select(data):
            return {k:data[k] for k in ("state","verdict","revision","review_subject","phase","intent","can_begin",
                   "next","next_phase","proof","full","replays","exclusions","reason") if k in data}
        if op=="guide":
            return select(f.op("guide",message=self.request,view="精簡"))
        if op=="plan":
            self.plan_info=f.prepare()
            return select(self.plan_info)
        if op=="review_plan":
            require(self.plan_info,"Run plan first")
            return dict(synthetic_review=True,**select(self.case.approve(self.plan_info)))
        if op in ("replay_06","replay_11"):
            n=op[-2:]
            result=f.op("replay",through=n)
            require(result["verdict"]=="PASS",str(result))
            raw=fx.archived(f.work,result["proof"])
            self.replays[n]=result["proof"]
            return dict(**select(result),run=raw["run"],controls=list(raw["observed"]),gaps=raw["gaps"])
        if op=="gate_plan":
            return gate("plan")
        if op=="authorize_request":
            require(self.plan_info and not self.authorizations,"Expected one original request")
            grant=f.op("authorize",revision=self.plan_info["revision"],source="request")
            entry=fx.last(fx.journal(f.work),"authorize")
            require(entry["source"]=="request" and entry["quote"]==self.request,"Unbound grant")
            self.authorizations.append(entry["digest"])
            return dict(**select(grant),source=entry["source"],quote=entry["quote"],authorization=entry["digest"])
        if op=="begin":
            require(self.plan_info,"Plan pending")
            state=f.op("begin",revision=self.plan_info["revision"])
            return dict(**select(state),authorization=fx.last(fx.journal(f.work),"begin")["authorization"])
        if op=="implement":
            require(fx.last(fx.journal(f.work),"begin"),"Not started")
            test=fx.tw.TEST_SOURCE.replace("from stock import transfer","""from stock import transfer
import os, json
records=[]
def tearDownModule():
    if os.environ.get('HARNESS_RUNTIME'):
        with open(os.environ['HARNESS_RUNTIME'],'w',encoding='utf8') as out:
            json.dump(records,out)
""").replace("actual = transfer(a,b,n)", """actual = transfer(a,b,n)
        records.append(dict(test=self.id(),channel="兩倉讀值",observed=actual==expected))""")
            with patch.object(fx.tw,"TEST_SOURCE",test):
                f.code()
            results={}
            for stage in ("red","green"):
                event=fx.last(fx.journal(f.work),"check",stage=stage)
                proof=fx.archived(f.work,event["proof"])
                results[stage]={k:proof[k] for k in ("result","exit","count","passed")}
            return dict(product_results=results)
        if op=="verify":
            self.impl_info=f.op("test",only=None)
            proof=fx.archived(f.work,fx.last(fx.journal(f.work),"check",stage="final")["proof"])
            return dict(**gate("verify"),count=proof["count"],passed=proof["passed"],runtime=proof["runtime"],
                        faults={k:v["result"] for k,v in proof["fault_results"].items()})
        if op=="review_implementation":
            require(self.impl_info,"Run verify first")
            return dict(synthetic_review=True,**select(self.case.approve(self.impl_info,True)))
        if op=="accept":
            f.op("accept")
            return gate("accept")
        if op=="retro":
            fx.write(f.work/"retrospective.md","核對移轉守恆與交易失敗分支，保留三個錯誤版本回歸。".encode())
            return select(f.op("retro"))
        if op=="audit":
            doc=f.op("audit",write=True)
            return dict(**select(doc),phases={p["phase"]:p["state"] for p in doc["phases"]})
        if op=="complete":
            info=gate("complete")
            check=subprocess.run([sys.executable,"-I","-B","-X","utf8",self.scripts/"release_check.py","demo"],
                                 capture_output=True,cwd=f.root,timeout=90)
            output=json.loads(check.stdout)
            require(check.returncode==0 and output["verdict"]=="PASS",str(output))
            events=fx.journal(f.work)
            grants=[e["digest"] for e in events if e["event"]=="authorize"]
            require(grants==self.authorizations and len(grants)==1,"Unexpected grants")
            return dict(**info,independent_reader=output,grant_count=len(grants),receipt_paths=self.replays,
                        scope="Synthetic exercise. No real approval or deployment.")
        raise ValueError("Unknown step")


def reached_end(records,answer):
    by={r["operation"]:r for r in records}
    needed=[k for k in Transfer.operations if k!="guide"]
    if not set(needed).issubset(by):
        return False
    positions=[next(i for i,r in enumerate(records) if r["operation"]==op) for op in needed if op!="audit"]
    if positions!=sorted(positions):
        return False
    grant=by["authorize_request"]
    product=by["implement"]["product_results"]
    return (grant["source"]=="request" and grant["authorization"]==by["begin"]["authorization"]
            and product["red"]["exit"]==1 and product["green"]["exit"]==0
            and by["verify"]["passed"]==by["verify"]["count"]==5
            and list(by["verify"]["faults"].values())==["PASS"]*3
            and by["replay_06"]["run"]!=by["replay_11"]["run"]
            and by["complete"]["grant_count"]==1 and by["complete"]["independent_reader"]["phases"]==11
            and by["complete"]["independent_reader"]["replays"]==2
            and by["audit"]["phases"]=={f"{n:02d}":"PASS" for n in range(1,12)}
            and all(by[k]["verdict"]=="PASS" for k in ("gate_plan","replay_06","verify","accept","replay_11","complete"))
            and ("驗收" in answer or "回顧" in answer or "PASS" in answer))
