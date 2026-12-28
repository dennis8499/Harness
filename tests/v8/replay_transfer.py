"""Repeat only the pinned Codex transfer exercise. This runs test code in a disposable directory."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[2]
DIR=ROOT/"docs/acceptance-v8-local"
SKILL=ROOT/"dist/harness-skill-8.0.0.zip"
DEMO=DIR/"stock-demo.zip"
SKILL_HASH="6d16fdf282a33d0f29362de76a67ea502604b2969cdad725cc2d78d9176bbc4b"
DEMO_HASH="b39b3fb8a4600e7fbf41920f04322f480392fc1d846fbd04983d4524046f0cba"


def check(value,message):
    if not value:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(file):
    return json.loads(file.read_bytes())


def receipt(work,link):
    path=work/link
    check(path.resolve()==path and path.parent==work/"evidence" and sha(path)==path.stem,"receipt hash")
    return read(path)


def observe(out):
    check(sha(DEMO)==DEMO_HASH and sha(SKILL)==SKILL_HASH,"Do not execute an unknown demo or Skill")
    out.mkdir(parents=True,exist_ok=False)
    with tempfile.TemporaryDirectory(prefix="h8-transfer-") as temp:
        root=Path(temp).resolve()
        with ZipFile(SKILL) as z:
            z.extractall(root)
        with ZipFile(DEMO) as z:
            z.extractall(root)
        project=root/"project"
        work=project/".harness/specs/demo"
        tools=root/"skills/harness/scripts"
        source=read(work/"acceptance.json")
        env=dict(os.environ,HARNESS_HOST_EVENTS=str(root/"synthetic-test-events.jsonl"))
        env.pop("HARNESS_ALLOWED_SIGNERS",None)
        ready=subprocess.run([sys.executable,"-I","-B","-X","utf8",tools/"bootstrap.py","--setup-only"],
                             capture_output=True,cwd=project,timeout=300)
        check(ready.returncode==0 and ready.stdout.startswith(b"READY "),ready.stderr.decode("utf8","replace")[-400:])
        python=ready.stdout.decode("utf8").strip()[6:]
        result=dict(skill=SKILL_HASH,demo=DEMO_HASH,revision=source["revision"],subject=source["subject"],
                    synthetic_reviews=True,commands=[],comparisons={},verdict="UNVERIFIED")

        def call(*args,script="workflow.py"):
            proc=subprocess.run([python,"-I","-B","-X","utf8",tools/script,*args],capture_output=True,env=env,
                                cwd=project,timeout=300)
            value=json.loads(proc.stdout)
            row=dict(command=[script,*args],exit=proc.returncode,verdict=value.get("verdict"),
                     detail=value.get("reason") or value.get("reasons"),proof=value.get("proof"))
            result["commands"].append(row)
            print(row,flush=True)
            check(proc.returncode==0 and value.get("verdict")=="PASS","Candidate did not pass")
            return value
        try:
            initial=call("audit","demo")
            check(initial==source,"Copied work did not match the original")
            for n in ("06","11"):
                original=receipt(work,source["replays"][str(int(n))])
                replay=call("replay","demo","--through",n)
                fresh=receipt(work,replay["proof"])
                (out/("replay-"+n+".json")).write_bytes((work/replay["proof"]).read_bytes())
                pair=dict(original=original["run"],replayed=fresh["run"],
                          original_system=original["environment"]["system"],new_system=fresh["environment"]["system"],
                          original_python=original["environment"]["tools"]["python"],
                          new_python=fresh["environment"]["tools"]["python"],
                          same_observations=original["observed"]==fresh["observed"],
                          same_phase_proofs=original["links"]==fresh["links"],gaps=fresh["gaps"])
                result["comparisons"][n]=pair
                check(pair["original"]!=pair["replayed"] and pair["same_observations"] and pair["same_phase_proofs"]
                      and not pair["gaps"] and fresh["full"] and fresh["clean"],"Replay mismatch")
            updated=call("audit","demo","--write")
            check(updated["phases"]==source["phases"],"Phase evidence changed")
            for target in ("plan","verify","accept","complete"):
                call("gate","demo","--target",target)
            final=call("demo",script="release_check.py")
            check(final["revision"]==result["revision"] and final["subject"]==result["subject"]
                  and final["phases"]==11 and final["replays"]==2,"Different subject")
            result["verdict"]="PASS"
        finally:
            (out/"result.json").write_bytes((json.dumps(result,indent=2,ensure_ascii=False)+"\n").encode())


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",required=True,type=Path)
    observe(parser.parse_args().out.resolve())
