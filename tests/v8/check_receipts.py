"""Read-only consistency check for the saved v8 qualification. Does not grant production approval."""
from __future__ import annotations
import argparse
from contextlib import nullcontext
import hashlib
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[2]
SAVED=ROOT/"docs/acceptance-v8"
GATES=("3333","2222","1111","0333","0222","0111","0222","0022","0011","0022","0002","0000","2222")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(obj):
    return sha((json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode())


def check(value,label):
    if not value:
        raise ValueError(label)


def verify(folder, *, historical=False):
    def read(name):
        return json.loads((folder/name).read_bytes())
    inputs=read("inputs.json")
    result=read("run.json")
    # Historical evidence belongs to the archived candidate. A new run
    # must match the working tree, even when submitted with a stale ZIP.
    version="8.0.0" if historical else json.loads((ROOT/"vscode-extension/package.json").read_bytes())["version"]
    bundle=ROOT/f"dist/harness-skill-{version}.zip"
    check(inputs["input"]=="zip" and inputs["zip"]==result["zip"]==sha(bundle.read_bytes()),"different package")
    check(inputs["requirements"]==sha(Path(__file__).with_name("requirements.json").read_bytes()),"different plan")
    if historical:
        check(inputs["zip"]=="6d16fdf282a33d0f29362de76a67ea502604b2969cdad725cc2d78d9176bbc4b",
              "historical package changed")
    archived_extension = ZipFile(ROOT/"dist/harness-workflow-8.0.0.vsix") if historical else nullcontext()
    with ZipFile(bundle) as z, archived_extension as extension:
        files=inputs["sources"]
        check(len(z.namelist())==len(files) and set(z.namelist())=={"skills/harness/"+n for n in files},
              "Skill count")
        for name,checksum in files.items():
            path="skills/harness/"+name
            source = extension.read("extension/"+path) if historical else (ROOT/path).read_bytes()
            check(checksum==sha(z.read(path))==sha(source),name)
    check(result["sources_unchanged"] and result["suites"],"sources changed")
    total=skipped=0
    for shard in result["suites"]:
        log=(folder/shard["log"]).read_text("utf8")
        check(shard["tests"]>0 and shard["exit"]==0 and f'Ran {shard["tests"]} tests' in log and
              re.search(r"(?m)^OK(?: \(skipped=\d+\))?\s*\Z",log),shard["log"])
        total+=shard["tests"]
        skipped+=len(shard["skipped"])
    cells=set()
    for file in folder.glob("gates-*.jsonl"):
        for line in file.read_text("utf8").splitlines():
            entry=json.loads(line)
            case=entry["case"]
            g=entry["response"]
            i=("plan","verify","accept","complete").index(g["target"])
            check(1<=case<=13 and int(GATES[case-1][i])==entry["exit"]==g["exit_code"],"unexpected Gate")
            check(g["verdict"]==("PASS_WITH_EXCLUSIONS" if g.get("exclusions") and entry["exit"]==0 else
                  ("PASS","FAIL","UNVERIFIED","WAITING_DECISION")[entry["exit"]]),"wrong Gate verdict")
            cells.add((case,i))
    check(len(cells)==52,"missing Gate")
    audit=read("synthetic/acceptance.json")
    release=read("synthetic/release-check.json")
    check(release["subject"]==audit["subject"] and release["revision"]==audit["revision"]
          and release["verdict"]==audit["verdict"]=="PASS" and not audit["exclusions"],"sample mismatch")
    phases=audit["phases"]
    check(len(phases)==11,"phase count")
    def proof(path):
        check(re.fullmatch(r"evidence/[0-9a-f]{64}\.json",path),"invalid receipt location")
        body=(folder/"synthetic"/path).read_bytes()
        check(sha(body)==Path(path).stem,path)
        return json.loads(body)
    matrix=read("matrix.json")
    check(len(matrix)==66,"missing matrix cells")
    injections=read("injections.json")
    check([r["phase"] for r in injections if r["rejection"]]==list(range(1,12)),"missing injection")
    facts={}
    for i,row in enumerate(phases,1):
        p=proof(row["proof"])
        fact=p["evidence"]["fact"]
        number=f"{i:02d}"
        check(p["evidence"]["previous_phase"]==(phases[i-2]["proof"] if i>1 else None)
              and number==fact["phase"]==row["phase"] and p["run"]==row["run"]
              and row["state"]==fact["control"]=="PASS" and digest(fact["expected"])==digest(fact["observed"]),
              "broken phase "+number)
        bad=fact["counterexample"]
        keys=[k for k,v in fact["expected"].items() if k not in bad["mutated"] or digest(v)!=digest(bad["mutated"][k])]
        check(keys==[bad["assertion"]] and bad["result"]=="REJECTED","negative control "+number)
        expected=dict(normal="PASS",missing="REJECTED",tamper="REJECTED",replay="MATCH",
                      counterexample=keys[0],unrelated="REJECTED")
        check({c:r for n,c,r in matrix if n==i}==expected,"matrix "+number)
        facts["phase-"+number]=digest(fact)
    for n in (6,11):
        replay=proof(audit["replays"][str(n)])
        check(replay==read(f"replay-{n:02d}.json") and replay["clean"] and replay["full"] and
              replay["through"]==n and replay["outcome"]=="PASS" and not replay["gaps"] and
              replay["links"]==[r["proof"] for r in phases[:n]] and
              all(replay["observed"][k]==v for k,v in list(facts.items())[:n]),"replay "+str(n))
    faults=read("faults.json")
    check(len(faults)==14 and all(faults[f"V{i:02d}"].startswith(f"V{i:02d} ") for i in range(1,15)),"faults")
    original=read("member-0.json")
    before,after=(ROOT/"docs"/("example-v"+s) for s in ("7.0","8.0"))
    for path in ("sample/member.py","sample/schema.sql"):
        check((before/path).read_bytes()==(after/path).read_bytes(),"changed member implementation "+path)
    def scenarios(path):
        rows=json.loads((path/"scenarios.json").read_bytes())["scenarios"]
        return [(r["id"],r.get("args"),r.get("expect")) for r in rows]
    check(scenarios(before)==scenarios(after),"member scenario inputs changed")
    check(original==read("member-1.json") and not original["original"]["mismatches"]
          and len(original["original"]["readings"])==20
          and all(original[k]["mismatches"]==["INTERNAL-SPACE"] for k in ("api","db","both")),"member regression")
    print(f"PASS automated receipt consistency | {total-skipped} passed, {skipped} skipped | "
          "11 phases, 66 cells, 11 injections, 52 Gate results, 14 validator negatives, 2 full replays")
    print("Synthetic review identities. No production approval.")


def inventory(directory):
    path=directory/"SHA256SUMS.txt"
    files={p.relative_to(directory).as_posix():sha(p.read_bytes()) for p in directory.rglob("*")
           if p.is_file() and p!=path}
    expected="".join(f"{files[name]}  {name}\n" for name in sorted(files))
    check(path.read_bytes()==expected.encode(),"Acceptance inventory mismatch")
    print("Inventory",len(files),"files",sha(path.read_bytes()))


def interfaces(directory):
    def read(name):
        return json.loads((directory/name).read_bytes())
    package=sha((ROOT/"dist/harness-skill-8.0.0.zip").read_bytes())
    vsix=sha((ROOT/"dist/harness-workflow-8.0.0.vsix").read_bytes())
    ux=read("ux.json")
    check(ux["zip"]==package and ux["verdict"]=="PASS" and len(ux["calls"])==32
          and {r["ux"] for r in ux["calls"]}==set(range(1,13)),"UX coverage")
    blocked=[r["args"][0] for r in ux["calls"] if r["ux"]==10 and r["exit"]==2]
    check(blocked==["authorize","begin","accept","retro",*(["gate"]*4)],"bypassed missing evidence")
    ci=read("ci-local.json")
    check(ci["zip"]==package and ci["template"]==sha((ROOT/"docs/ci-gate-v8.0.0.yml").read_bytes()) and
          ci["verdict"]=="PASS" and [r["exit"] for r in ci["cases"]]==[0]*7+[1]*3,"workflow template")
    a,b=read("vscode.json"),read("vscode-restricted.json")
    check(a["vsix_sha256"]==b["vsix_sha256"]==vsix and a["ok"] and b["ok"] and
          a["trusted"] and not b["trusted"] and b["registered"]==0 and a["audit"]["phases"]==11
          and a["audit"]["verdict"]=="UNVERIFIED","VSIX")
    direct,view=read("codex-direct.json"),read("codex-view.json")
    check(direct["zip"]==view["zip"]==package and direct["verdict"]=="UNVERIFIED"
          and view["mode"]=="recorded-cli-output" and view["verdict"]=="PASS","Codex scope")
    decision=read("decision.json")
    probes=read("reader-challenges.json")
    check([p["exit"] for p in probes]==[0]+[2]*15+[0],"reader negative controls")
    check(decision["verdict"]=="UNVERIFIED" and not decision["release_authorized"]
          and not decision["exclusions"] and decision["missing"] and decision["skill_sha256"]==package
          and decision["vsix_sha256"]==vsix
          and decision["example_sha256"]==sha((ROOT/"dist/harness-example-8.0.0.zip").read_bytes()),
          "release claim differs from evidence")
    print("CLI, VSIX, local CI probes and limited Codex checks consistent. Release:",decision["verdict"])


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--automated",type=Path,help="check a fresh tests/v8/run.py --out directory")
    parser.add_argument("--historical",action="store_true",help="verify a copy of the archived 8.0.0 receipts")
    args=parser.parse_args()
    try:
        historical=args.historical or not args.automated or args.automated.resolve()==(SAVED/"automated").resolve()
        if historical:
            print("Historical Harness 8.0.0 receipts and archived payloads",flush=True)
        if not args.automated:
            inventory(SAVED)
            interfaces(SAVED)
        verify(args.automated or SAVED/"automated",historical=historical)
    except (OSError,ValueError,TypeError,KeyError,IndexError) as error:
        print("UNVERIFIED",error,file=sys.stderr)
        raise SystemExit(2)
