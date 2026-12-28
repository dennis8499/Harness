"""Replay executable evidence from fresh input trees without publishing into the source work."""
from __future__ import annotations
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import changes
import challenges
import delivery
import guards
import layout
import phase_evidence as phases
import static_checks
from delivery import archived, journal, last
from reconcile import equal, read_json, require
from report import digest, file_hash, write
from workspace import child, hash_object, rows, snapshot


def preserve_before(work, roots, origin, current):
    for repo,files in current.items():
        for name,sha in files.items():
            if origin[repo].get(name)==sha:
                continue
            raw=child(roots[repo],name).read_bytes()
            require(digest(raw)==sha and not changes.sensitive(name,raw), "初始測試檔有變動或敏感內容")
            store=child(work,"evidence/before/"+sha)
            store.parent.mkdir(parents=True,exist_ok=True)
            if not store.exists():
                write(store,raw)
            require(file_hash(store)==sha, "修改前測試檔證據異動")
    return current


def model(report):
    return dict(checks=[{k:v for k,v in row.items() if k not in ("detail",)} for row in report["checks"]],
                cases=report["verified_cases"],questions=report["questions"],status=report["status"],
                dependencies={k:v for k,v in report["versions"].items() if k not in ("python","uv")})


def product(info):
    result={k:info[k] for k in ("result","exit","passed","count","case_results","runtime",
                                 "failed_assertions","observed") if k in info}
    result["faults"]={k:{name:row[name] for name in ("claim","test","fault","exit","result")}
                      for k,row in info.get("fault_results",{}).items()}
    return result


class Replay:
    def __init__(self,work,limit):
        self.work,self.limit=work,limit
        self.events=journal(work)
        self.first=last(self.events,"plan")
        self.plan=read_json(child(work,"plan.json"))
        self.repos=rows(self.plan,"repos")
        self.roots={k:child(work.parents[2],r["path"],dot=True) for k,r in self.repos.items()}
        self.current=snapshot(self.roots,self.plan)
        self.frozen=archived(work,self.first["frozen"]) if self.first else None
        self.base=self.frozen["origin"] if self.first else self.current
        self.start=last(self.events,"begin")
        self.links=[last(self.events,"phase-proof",number=n)["proof"] for n in range(1,limit+1)]
        self.facts=[archived(work,link)["evidence"]["fact"] for link in self.links]

    def targets(self):
        expected={"phase-"+f["phase"]:hash_object(f) for f in self.facts}
        if self.limit>=2:
            for k,repo in self.repos.items():
                if repo["baseline"]["kind"]=="local":
                    expected["baseline/"+k]=product(read_json(child(self.work,"evidence/baseline-"+k+".json")))
        if self.limit>=3:
            expected["model"]=model(read_json(child(self.work,"verification/results.json")))
        if self.limit>=7:
            for key,proof in self.facts[6]["inputs"]["tests"].items():
                expected[key]=product(archived(self.work,proof))
        if self.limit>=8:
            for key,proof in self.facts[7]["inputs"]["tests"].items():
                item=archived(self.work,proof)
                if "case_results" in item:
                    expected[key+"/final"]=product(item)
                    expected["lint"]=item["lint"]
        if self.limit==11:
            expected["prevention"]=archived(self.work,self.facts[10]["inputs"]["actions"])
        return expected

    def tree(self,folder,wanted):
        local=child(folder,f"{layout.SPECS}/{self.work.name}")
        local.mkdir(parents=True)
        for path in self.work.rglob("*"):
            name=path.relative_to(self.work).as_posix()
            if path.is_dir() or "__pycache__" in path.parts or name.startswith(("evidence/before/","evidence/originals/")):
                continue
            raw=child(self.work,name).read_bytes()
            require(not changes.sensitive(name,raw), "重跑工作包含敏感檔案，請先去識別")
            dest=child(local,name)
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(raw)
        roots={}
        for k,files in wanted.items():
            root=child(folder,self.repos[k]["path"],dot=True)
            roots[k]=root
            root.mkdir(parents=True,exist_ok=True)
            for name,sha in files.items():
                if self.current[k].get(name)==sha:
                    raw=child(self.roots[k],name).read_bytes()
                elif self.base[k].get(name)==sha:
                    raw=changes.original(self.work,self.roots[k],name,sha,self.start["records"][k][name])
                else:
                    require(len(sha)==64 and sha.isalnum(),"初始版本指紋無效")
                    raw=child(self.work,"evidence/before/"+sha).read_bytes()
                require(digest(raw)==sha and not changes.sensitive(name,raw),f"重建輸入不符或含敏感內容 {name}")
                dest=child(root,name)
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(raw)
                source=child(self.roots[k],name)
                if os.name!="nt" and source.is_file() and source.stat().st_mode & 0o111:
                    dest.chmod(0o700)
        require(snapshot(roots,self.plan)==wanted,"乾淨目錄版本不符")
        return local,roots

    def actual(self,folder):
        status=phases.raw_status(self.work) if self.limit>=6 else None
        actual={}
        for n in range(1,self.limit+1):
            fact=phases.evaluate(self.work,n,self.events,status)
            actual["phase-"+fact["phase"]]=hash_object(fact)
        local,roots=self.tree(folder/"original",self.base)
        if self.limit>=2:
            for k,repo in self.repos.items():
                if repo["baseline"]["kind"]=="local":
                    actual["baseline/"+k]=product(delivery.run_product(repo["baseline"],roots[k],baseline=True))
        if self.limit>=3:
            import bootstrap
            previous=read_json(child(local,"verification/results.json"))
            python=sys.executable
            if not phases.verify.versions()["z3-solver"]:
                python=bootstrap.existing_python(self.work.parents[2])
                require(python,"請先以 bootstrap 準備鎖定的模型環境")
            timeout=previous["timeout_seconds"]
            # No prior results file can be mistaken for the new run.
            for generated in ("verification/results.json","development-spec.md","verification/counterexamples.json",
                              "verification/scenarios.feature","verification/scenarios.json"):
                child(local,generated).unlink(missing_ok=True)
            proc=subprocess.run([python,"-I","-B","-X","utf8",Path(__file__).with_name("verify.py"),
                                 local,"--timeout",str(timeout)],cwd=folder/"original",capture_output=True,
                                timeout=timeout*6+60,env=dict(os.environ,PYTHONHASHSEED="0"))
            fresh=child(local,"verification/results.json")
            require(proc.returncode in (0,2) and fresh.is_file(),"模型重跑失敗，請查鎖定環境與輸入")
            actual["model"]=model(read_json(fresh))
        require(snapshot(roots,self.plan)==self.base,"基準重跑改變測試輸入")
        if self.limit<7:
            return actual
        checks=rows(self.plan,"checks")
        baseline_roots=roots
        local,roots=self.tree(folder/"candidate",self.current)
        for key,proof in self.facts[6]["inputs"]["tests"].items():
            k,stage=key.split("/")
            scope=roots
            if stage!="green":
                before=archived(self.work,proof)["before_snapshot"]
                _,scope=self.tree(folder/("before-"+k),before)
            actual[key]=product(delivery.run_product(checks[k],scope[checks[k]["repo"]],red=stage=="red"))
        if self.limit>=8:
            ledger=self.frozen["ledger"]
            if any(c["kind"]=="auto" for c in checks.values()):
                # Reconstruct the old blobs from the verified baseline. No Git metadata or
                # developer-local content store is available inside the candidate tree.
                records={k:{} for k in self.repos}
                for k,files in self.start["records"].items():
                    for name,ref in files.items():
                        if name not in self.base[k]:
                            continue
                        sha=self.base[k][name]
                        old=child(baseline_roots[k],name).read_bytes()
                        require(digest(old)==sha, "靜態檢查的開工基準已變動")
                        dest=child(local,"evidence/originals/"+sha)
                        dest.parent.mkdir(parents=True,exist_ok=True)
                        write(dest,old)
                        records[k][name]=dict(ref,kind="portable")
                lint=static_checks.scan(local,self.plan,ledger,roots,status["change_inventory"],
                       records,status["subject"],self.frozen["guards"]["rules"],None)
                lint["revision"]=self.first["revision"]
                actual["lint"]=lint
            for k,c in checks.items():
                if c["kind"]!="auto":
                    continue
                info=delivery.run_product(c,roots[c["repo"]])
                challenges.measure(local,self.plan,roots,self.current,c,info)
                actual[k+"/final"]=product(info)
            if self.limit==11:
                actual["prevention"]=guards.prevention(local,self.events,status,self.plan,ledger,evaluate=True)
        require(snapshot(roots,self.plan)==self.current,"重跑改變產品檔案")
        return actual


def confirm(work, receipt, through):
    require(receipt["through"]==through and receipt["clean"] is True and receipt["full"] is True,
            "局部重跑不得替代完整重跑")
    run=Replay(work,through)
    require(equal(receipt["observed"],run.targets()) and receipt["links"]==run.links,"重跑與現有證據不一致")


def perform(work,view,n,full):
    run=Replay(work,n)
    before=time.monotonic()
    expected=run.targets()
    error=""
    actual={}
    try:
        with tempfile.TemporaryDirectory(prefix="harness-clean-") as d:
            actual=run.actual(Path(d).resolve())
        require(run.current==snapshot(run.roots,run.plan) and expected==run.targets(),
                "重跑期間版本變動")
    except phases.ERRORS as exc:
        error=str(exc) or type(exc).__name__
    gaps=sorted(k for k in expected.keys()|actual.keys() if not equal(expected.get(k),actual.get(k)))
    verdict="UNVERIFIED" if error else "FAIL" if gaps else "PASS"
    data=dict(through=n,full=full,clean=True,outcome=verdict,links=run.links,observed=actual,
              expected_sha256=hash_object(expected),gaps=gaps,reason=error,seconds=round(time.monotonic()-before,3))
    saved=phases.record(work,run.events,"clean-run" if full else "phase-run",data,through=n)
    exclusions=view.get("exclusions",[])
    if verdict=="PASS" and exclusions:
        verdict="PASS_WITH_EXCLUSIONS"
    return dict(work=work.name,phase=f"{n:02d}",state=verdict,verdict=verdict,
                exclusions=exclusions,message=(f"部分通過，另有 {len(exclusions)} 項未驗證"
                                               if verdict=="PASS_WITH_EXCLUSIONS" else verdict),
                proof=saved["proof"],gaps=gaps,reason=error,full=full)
