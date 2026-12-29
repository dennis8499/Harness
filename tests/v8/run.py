"""Exercise the exact Harness candidate on a fresh copy. Logs belong to one immutable test run."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zipfile import ZipFile
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
VERSION=json.loads((ROOT/"vscode-extension/package.json").read_bytes())["version"]
PLAN=Path(__file__).with_name("requirements.json")
PIN="bec28035c74ea730c3c8a0636c7a54f88bfbae2b026a40981f10945a5ad82cbe"
GATES=["3333","2222","1111","0333","0222","0111","0222","0022","0011","0022","0002","0000","2222"]


def sha(body):
    return hashlib.sha256(body).hexdigest()


def snapshot(base):
    return {p.relative_to(base).as_posix():sha(p.read_bytes()) for p in sorted(base.rglob("*"))
            if p.is_file() and p.suffix!=".pyc" and "__pycache__" not in p.parts and p.name!=".harness-install.json"}


def dump(path,data):
    path.write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+"\n").encode())


def check(ok,reason):
    if not ok:
        raise ValueError(reason)


def run(out,source,workers):
    check(sha(PLAN.read_bytes())==PIN,"frozen R01-R12 list changed")
    out.mkdir(parents=True,exist_ok=False)
    skill=ROOT/"skills/harness"
    expected=snapshot(skill)
    result=dict(requirements=PIN,platform=platform.system(),python=platform.python_version(),
                input="source" if source else "zip",sources=expected,review_source="synthetic test doubles")
    with tempfile.TemporaryDirectory(prefix="v8-check-") as folder:
        tmp=Path(folder).resolve()
        test=tmp/"skills/harness"
        if source:
            shutil.copytree(skill,test,ignore=shutil.ignore_patterns("__pycache__"))
        else:
            bundle=ROOT/f"dist/harness-skill-{VERSION}.zip"
            result["zip"]=sha(bundle.read_bytes())
            with ZipFile(bundle) as z:
                check(set(z.namelist())=={"skills/harness/"+k for k in expected}
                      and len(z.namelist())==len(expected) and not z.testzip(),"incomplete archive")
                z.extractall(tmp)
        check(snapshot(test)==expected,"source and installed bytes differ")
        dump(out/"inputs.json",result)
        if source:
            py=sys.executable
        else:
            def setup(flag):
                p=subprocess.run([sys.executable,"-I","-B","-X","utf8",test/"scripts/bootstrap.py",flag],
                                 cwd=tmp,capture_output=True,timeout=240)
                check(p.returncode==0 and p.stdout.startswith(b"READY "),p.stderr.decode("utf8","replace")[-500:])
                return p.stdout.decode("utf8").strip()[6:]
            py=setup("--setup-only")
            setup("--setup-csharp")
        env=dict(os.environ,HARNESS_V8_TEST_LOG=str(out),PYTHONDONTWRITEBYTECODE="1")
        modules=sorted(p.stem for p in (test/"tests").glob("test_*.py"))
        # One shard owns the matrix log. Never mix outputs from different runs.
        def shard(i):
            names=modules[i::workers]
            log=out/f"python-{i}.log"
            args=[py,"-I","-B","-X","utf8","-c",
                  "import sys, unittest; sys.path.insert(0,sys.argv.pop(1)); unittest.main(module=None)",
                  str(test/"tests"),"-v",*names]
            with log.open("wb") as output:
                status=subprocess.run(args,cwd=tmp,env=dict(env,HARNESS_MATRIX_LOG=str(out/f"gates-{i}.jsonl")),
                                      stdout=output,stderr=subprocess.STDOUT,timeout=2100)
            content=log.read_text("utf8",errors="replace")
            count=re.search(r"Ran (\d+) tests?",content)
            skipped=re.findall(r"(?m)^test_\S+ .* \.\.\. skipped .*$",content)
            return dict(modules=names,exit=status.returncode,tests=int(count[1]) if count else 0,
                        skipped=skipped,log=log.name)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            result["suites"]=list(pool.map(shard,range(workers)))
        result["sources_unchanged"]=snapshot(test)==expected==snapshot(skill)
    result.pop("sources")
    dump(out/"run.json",result)
    check(result["sources_unchanged"] and all(r["tests"] and r["exit"]==0 for r in result["suites"]),"suite failed")
    cells={}
    for p in out.glob("gates-*.jsonl"):
        for line in p.read_text("utf8").splitlines():
            row=json.loads(line)
            i=row["case"]
            j=["plan","verify","accept","complete"].index(row["response"]["target"])
            check(int(GATES[i-1][j])==row["exit"]==row["response"]["exit_code"],"gate mismatch")
            cells[i,j]=row["exit"]
    check(len(cells)==52,"missing Gate combinations")
    matrix=json.loads((out/"matrix.json").read_bytes())
    check(len(matrix)==66 and {(n,c) for n,c,_ in matrix}=={(n,c) for n in range(1,12)
          for c in ("normal","missing","tamper","replay","counterexample","unrelated")},"phase mismatch")
    faults=json.loads((out/"faults.json").read_bytes())
    injections=json.loads((out/"injections.json").read_bytes())
    check([r["phase"] for r in injections if r["rejection"]]==list(range(1,12)),"missing input injections")
    check(set(faults)=={f"V{i:02d}" for i in range(1,15)},"missing validator faults")
    for n in (6,11):
        replay=json.loads((out/f"replay-{n:02d}.json").read_bytes())
        check(replay["through"]==n and replay["outcome"]=="PASS" and replay["full"]
              and len(replay["links"])==n and not replay["gaps"],"invalid clean replay")
    for i in range(2):
        p=subprocess.run([sys.executable,"-I","-B","-X","utf8",Path(__file__).with_name("member_probe.py")],
                         capture_output=True,check=True)
        (out/f"member-{i}.json").write_bytes(p.stdout)
    check((out/"member-0.json").read_bytes()==(out/"member-1.json").read_bytes(),"SQLite/API mismatch")
    print("Tests",sum(s["tests"] for s in result["suites"]),"skipped",sum(len(s["skipped"]) for s in result["suites"]))
    print("Phase cells",len(matrix),"Gate cells",len(cells),"validator negatives",len(faults))
    print("Automated checks finished. Synthetic reviews do not authorize a release.")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True,help="new output directory")
    parser.add_argument("--source",action="store_true",help="development only, use a prepared interpreter")
    parser.add_argument("--workers",type=int,choices=range(1,9),default=3)
    args=parser.parse_args()
    run(args.out.resolve(),args.source,args.workers)
