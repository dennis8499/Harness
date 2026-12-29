"""Run the actual protected-workflow Python block locally with synthetic reviews and no secrets."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import textwrap
import zipfile

ROOT=Path(__file__).resolve().parents[2]
VERSION=json.loads((ROOT/"vscode-extension/package.json").read_bytes())["version"]
TEMPLATE=ROOT/"docs/ci-gate-v8.0.yml"
ZIP=ROOT/f"dist/harness-skill-{VERSION}.zip"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(out):
    body=textwrap.dedent(TEMPLATE.read_text("utf8").split("<<'PY'\n",1)[1]).rsplit("\nPY",1)[0]
    compile(body,"ci-gate-v8.0.yml","exec")
    if f"expected = '{sha(ZIP)}'" not in body:
        raise ValueError("template and ZIP do not match")
    record=dict(mode="local CI Python block, synthetic host events, separate directory on same machine",
                zip=sha(ZIP),template=sha(TEMPLATE),cases=[],verdict="UNVERIFIED")
    with tempfile.TemporaryDirectory(prefix="v8-ci-") as directory:
        tmp=Path(directory).resolve()
        with zipfile.ZipFile(ZIP) as z:
            z.extractall(tmp)
        skill=tmp/"skills/harness"
        sys.path.insert(0,str(skill/"tests"))
        import test_v8_flow
        class Exercise(test_v8_flow.Lifecycle):
            def matrix(self,audit):
                super().matrix(audit)
                project=tmp/"peer"
                shutil.copytree(self.f.root,project,ignore=shutil.ignore_patterns(".git",".venv","__pycache__",".hypothesis"))
                bundle=project/".harness/tools"/ZIP.name
                bundle.parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(ZIP,bundle)
                work=project/".harness/specs/demo"
                for args in (["replay","demo","--through","06"],["replay","demo","--through","11"],
                             ["audit","demo","--write"]):
                    run=subprocess.run([sys.executable,"-I","-B","-X","utf8",skill/"scripts/workflow.py",*args],
                                       cwd=project,capture_output=True,timeout=240)
                    result=json.loads(run.stdout)
                    self.assertEqual((run.returncode,result.get("verdict")),(0,"PASS"),result)
                    if args[0]=="replay":
                        self.assertNotEqual(result["proof"],audit["replays"][str(int(args[-1]))])
                    else:
                        self.assertEqual((result["subject"],result["revision"]),(audit["subject"],audit["revision"]))
                    record["cases"].append(dict(action=" ".join(args),exit=run.returncode,
                                                verdict=result["verdict"],proof=result.get("proof")))
                record.update(subject=audit["subject"],revision=audit["revision"])
                log=self.log.read_text("utf8")
                def probe(target,name,success,events=log):
                    env=dict(os.environ,WORK="demo",TARGET=target,REVIEW_EVENTS=events,SIGNERS="")
                    proc=subprocess.run([sys.executable,"-I","-B","-X","utf8","-"],input=body.encode(),
                                        cwd=project,env=env,timeout=240,capture_output=True)
                    stdout=proc.stdout.decode("utf8","replace")
                    stderr=proc.stderr.decode("utf8","replace")
                    self.assertEqual(proc.returncode,0 if success else 1,(stdout,stderr))
                    if not success:
                        self.assertIn(stderr.strip(),("Invalid Skill archive","Independent acceptance failed",
                                                      "Incomplete, excluded or unverifiable"))
                    record["cases"].append(dict(target=target,action=name,exit=proc.returncode,
                                                stdout=stdout.strip(),stderr=stderr.strip()))
                for target in ("plan","verify","accept","complete"):
                    probe(target,"verified work",True)
                probe("complete","missing host events",False,"")
                report=work/"ACCEPTANCE.md"
                old=report.read_bytes()
                report.write_bytes(old+b"PASS")
                probe("complete","changed Markdown",False)
                report.write_bytes(old)
                bundle.write_bytes(bundle.read_bytes()+b"changed")
                probe("complete","different ZIP",False)
        case=Exercise("test_strict_flow")
        try:
            case.setUp()
            case.test_strict_flow()
        finally:
            case.doCleanups()
    record["verdict"]="PASS"
    with out.open("x",encoding="utf8",newline="\n") as output:
        json.dump(record,output,indent=2,ensure_ascii=False)
        output.write("\n")
    print(len(record["cases"]),"local probes PASS, synthetic host events")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    run(parser.parse_args().out)
