"""Corrupt an isolated receipt set and verify the independent reader's process exit and reason."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent


def run(source,out):
    results=[]
    history=["--historical"] if source.resolve()==(HERE.parents[1]/"docs/acceptance-v8/automated").resolve() else []
    with tempfile.TemporaryDirectory(prefix="challenge-v8-") as directory:
        sample=Path(directory).resolve()/"copy"
        shutil.copytree(source,sample)
        def probe(name,code,reason):
            response=subprocess.run([sys.executable,"-I","-B","-X","utf8",HERE/"check_receipts.py",
                                     "--automated",sample,*history],capture_output=True,timeout=60)
            message=(response.stdout+response.stderr).decode("utf8").strip()
            if response.returncode!=code or reason not in message:
                raise ValueError((name,response.returncode,message))
            results.append(dict(operation=name,exit=code,response=message))
        def challenge(file,edit,reason):
            path=sample/file
            raw=path.read_bytes()
            try:
                path.write_bytes(edit(raw))
                probe(file,2,reason)
            finally:
                path.write_bytes(raw)
        probe("original",0,"PASS automated receipt consistency")
        audit=json.loads((sample/"synthetic/acceptance.json").read_bytes())
        for row in audit["phases"]:
            challenge("synthetic/"+row["proof"],lambda raw:raw+b" ",row["proof"])
        challenge("matrix.json",lambda raw:json.dumps(json.loads(raw)[:-1]).encode(),"missing matrix cells")
        challenge("replay-11.json",lambda raw:(sample/"replay-06.json").read_bytes(),"replay 11")
        challenge("faults.json",lambda raw:b"{}","faults")
        challenge("member-1.json",lambda raw:b"{}","member regression")
        probe("restored",0,"PASS automated receipt consistency")
    with out.open("x",encoding="utf8",newline="\n") as f:
        json.dump(results,f,ensure_ascii=False,indent=2)
        f.write("\n")
    print("Controlled failures:",len(results)-2,"original and restored PASS")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--automated",type=Path,default=HERE.parents[1]/"docs/acceptance-v8/automated")
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    run(args.automated,args.out)
