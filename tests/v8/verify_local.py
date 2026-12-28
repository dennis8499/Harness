"""Verify the supplemental local evidence. No CI, no writes to the reviewed work, no release approval."""
import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import check_receipts as archive
import host_reviews
from host_reviews import require,sha
from replay_transfer import DEMO_HASH
from transfer_probe import reached_end
from codex_live import TRANSFER

DOCS=HERE.parents[1]/"docs"
WIN=DOCS/"acceptance-v8/automated"
BASE=DOCS/"acceptance-v8-local"
LINUX=BASE/"linux/automated"
CROSS=BASE/"windows-to-linux/transfer"


def read(path):
    return json.loads(path.read_bytes())


def compare_suites():
    for directory in (WIN,LINUX):
        archive.verify(directory)
    def cases(folder):
        return {m[1]:m[2] for log in folder.glob("python-*.log")
                for m in re.finditer(r"(?m)^test_\S+ \(([^)]+)\) \.\.\. (.*)$",log.read_text("utf8"))}
    a,b=cases(WIN),cases(LINUX)
    require(a.keys()==b.keys() and len(a)==367,"Different test inventory")
    skips={k for k,v in a.items() if v.startswith("skipped")}
    require(skips=={"test_bootstrap.Setup.test_shared_cache_directory_is_rejected",
                    "test_guards.Regression.test_R12_symlink"} and all(b[k]=="ok" for k in skips)
            and not any(v.startswith("skipped") for v in b.values()),"Platform-specific tests not run")
    for name in ("matrix.json","faults.json","injections.json","member-0.json","member-1.json"):
        require(read(WIN/name)==read(LINUX/name),"Inconsistent "+name)
    win,linux=[read(d/"replay-11.json") for d in (WIN,LINUX)]
    require(win["environment"]["system"]=="Windows" and linux["environment"]["system"]=="Linux"
            and win["environment"]["lock"]==linux["environment"]["lock"],"Replay systems")
    for name in ("model","TEST-1/red","TEST-1/green","TEST-1/final","prevention"):
        require(win["observed"][name]==linux["observed"][name],"Cross-platform difference "+name)
    require([v["exit"] for v in read(BASE/"linux/reader-challenges.json")]==[0]+[2]*15+[0],"Linux challenge results")
    ux=read(BASE/"linux/ux.json")
    require(ux["verdict"]=="PASS" and len(ux["calls"])==32 and ux["zip"]==host_reviews.ZIP,"Linux UX")
    print("MATCH Windows and Linux | same 367 tests | both Windows skips passed on Linux")


def live(data):
    rows=data["observations"]
    require(data["exit"]==0 and data["skill_sha256"]==host_reviews.ZIP and data["synthetic_project"]
            and data["workspace_unchanged"] and data["verdict"]=="PASS","Unexpected Codex scope or result")
    require([r["operation"] for r in rows]==[c["tool"] for c in data["calls"]]
            and all(c["status"]=="completed" for c in data["calls"]) and all(not r["failed"] for r in rows),
            "Missing live call or error")
    if data["mode"]=="status":
        require({r["operation"] for r in rows}=={"guide","audit"} and all(
            r["result"]["work"]=="receipt-test" and r["result"]["next"]=="checkpoint receipt-test --phase 01"
            and r["result"]["verdict"]=="UNVERIFIED" for r in rows)
            and all(k in data["answer"] for k in ("receipt-test","UNVERIFIED","checkpoint","01")),"Missing live query")
    else:
        require(data["mode"]=="transfer" and data["synthetic_reviews"] and reached_end(rows,data["answer"]),
                "Transfer did not reach the end")
        grants=[r for r in rows if r["operation"]=="authorize_request"]
        require(len(grants)==1 and grants[0]["quote"]==TRANSFER and data["prompt"].startswith("$harness "+TRANSFER),
                "Original authorization not preserved")
        require(rows[-1]["independent_reader"]["verdict"]=="PASS" and
                all(row["synthetic_review"] for row in rows if row["operation"].startswith("review_")),
                "Incorrect review attribution")


def compare_work(data,result,folder=CROSS):
    bundle=BASE/"stock-demo.zip"
    require(sha(bundle.read_bytes())==result["demo"]==data["demo_zip_sha256"]==DEMO_HASH,"Demo inputs changed")
    require(result["skill"]==host_reviews.ZIP and result["synthetic_reviews"] and
            result["verdict"]=="PASS" and len(result["commands"])==9 and
            all(r["exit"]==0 and r["verdict"]=="PASS" for r in result["commands"]),"Recheck did not pass")
    operations={x["operation"]:x for x in data["observations"]}
    with ZipFile(bundle) as z:
        def raw(file):
            return z.read("project/.harness/specs/demo/"+file)
        audit=json.loads(raw("acceptance.json"))
        for key in ("revision","subject"):
            require(result[key]==audit[key]==operations["complete"]["independent_reader"][key],"Changed "+key)
        entries=[json.loads(r) for r in raw("progress.jsonl").splitlines()]
        grants=[e for e in entries if e["event"]=="authorize"]
        require(len(grants)==1 and grants[0]["source"]=="request" and grants[0]["quote"]==TRANSFER
                and grants[0]["digest"]==operations["begin"]["authorization"],"Wrong authorization")
        for n in ("06","11"):
            name=audit["replays"][str(int(n))]
            old=raw(name)
            after=(folder/f"replay-{n}.json").read_bytes()
            previous,current=json.loads(old),json.loads(after)
            record=result["comparisons"][n]
            require(sha(old)==Path(name).stem and previous["run"]==operations["replay_"+n]["run"]==record["original"]
                    and previous["environment"]["system"]=="Windows","Original replay "+n)
            require(current["run"]==record["replayed"] and current["run"]!=previous["run"]
                    and current["environment"]["system"]=="Linux" and current["full"] and current["clean"]
                    and current["through"]==int(n) and current["outcome"]=="PASS" and not current["gaps"]
                    and "evidence/"+sha(after)+".json" in [r["proof"] for r in result["commands"]],"Fresh replay "+n)
            require(record["same_phase_proofs"] and record["same_observations"] and not record["gaps"]
                    and previous["links"]==current["links"]==[r["proof"] for r in audit["phases"][:int(n)]]
                    and previous["observed"]==current["observed"],"Observation mismatch "+n)


def compare_host(saved,host):
    host_reviews.validate(saved)
    if host is not None:
        require(saved==host,"Host and saved review records differ")


def negative_controls(saved,observed,flow,result):
    def change_subject(x):
        final=x["events"][3]
        final["answer"]=final["answer"].replace(host_reviews.ZIP,"0"*64)
        final["answer_sha256"]=sha(final["answer"])
    def rewrite(x):
        entry=x["events"][0]
        entry["answer"]+="（變造）"
        entry["answer_sha256"]=sha(entry["answer"])
    tests=[
        ("omit prior FAIL",saved,lambda x:x["events"].pop(1),lambda x:compare_host(x,observed)),
        ("replace ZIP and recompute message digest",saved,change_subject,lambda x:compare_host(x,observed)),
        ("rewrite plan review and recompute digest",saved,rewrite,lambda x:compare_host(x,observed)),
        ("substitute reviewer identity",saved,lambda x:x["events"][0].update(reviewer="/root"),lambda x:compare_host(x,observed)),
        ("replace initial grant with reply",flow,lambda x:next(v for v in x["observations"]
             if v["operation"]=="authorize_request").update(source="reply"),live),
        ("remove observed call",flow,lambda x:x["calls"].pop(),live),
        ("substitute product subject",result,lambda x:x.update(subject="other"),lambda x:compare_work(flow,x)),
        ("reuse Windows run ID",result,lambda x:x["comparisons"]["11"].update(
            replayed=x["comparisons"]["11"]["original"]),lambda x:compare_work(flow,x))]
    log=[]
    for label,original,mutate,test in tests:
        test(original)
        specimen=deepcopy(original)
        mutate(specimen)
        try:
            test(specimen)
        except ValueError as exc:
            log.append(dict(challenge=label,verdict="REJECTED",reason=str(exc)))
        else:
            raise ValueError("Fault accepted: "+label)
    return log


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--thread",default=os.environ.get("CODEX_THREAD_ID"))
    parser.add_argument("--files-only",action="store_true",help="Check files without claiming live host verification")
    parser.add_argument("--record-challenges",type=Path,help="Write new observed negative controls")
    args=parser.parse_args()
    if not args.record_challenges:
        archive.inventory(BASE)
    archive.inventory(WIN.parent)
    compare_suites()
    for file in ("live-status.json","live-transfer.json","live-transfer-2.json"):
        live(read(BASE/file))
    flow=read(BASE/"live-transfer-2.json")
    result=read(CROSS/"result.json")
    compare_work(flow,result)
    second=BASE/"second-replay/transfer"
    repeat=read(second/"result.json")
    compare_work(flow,repeat,second)
    for n in ("06","11"):
        require(result["comparisons"][n]["replayed"]!=repeat["comparisons"][n]["replayed"],"Repeated run ID")
    print("MATCH one Windows work in two fresh Linux containers | revision, subject, phase proofs and observations")
    saved=read(host_reviews.RECORD)
    require(read(BASE/"codex-retest.json")["verdict"]=="UNVERIFIED","Shell failure missing")
    if not args.record_challenges:
        decision=read(BASE/"decision.json")
        require(decision["ci"]=="OUT_OF_SCOPE" and decision["native_shell"]=="UNVERIFIED"
                and decision["signed"] is False and decision["release_authorized"] is False
                and decision["skill_sha256"]==host_reviews.ZIP and decision["synthetic_demo"] is True
                and decision["linux"]==dict(tests=367,passed=367,skipped=0)
                and decision["host_records"]==len(saved["events"])==5,"Decision scope mismatch")
        for name,checksum in decision["verification_tools"].items():
            require(Path(name).name==name and name.endswith(".py") and sha((HERE/name).read_bytes())==checksum,
                    "Test tool differs from the recorded version")
    if args.files_only:
        compare_host(saved,None)
        print("File checks PASS | no live Codex host comparison | no release decision")
        return
    observed=host_reviews.current(args.thread)
    compare_host(saved,observed)
    log=negative_controls(saved,observed,flow,result)
    if args.record_challenges:
        with args.record_challenges.open("x",encoding="utf8",newline="\n") as f:
            json.dump(log,f,ensure_ascii=False,indent=2)
            f.write("\n")
    else:
        require(read(BASE/"challenges.json")==log,"Negative controls changed")
    print("MATCH live Codex host | 06 and 09 | 8/8 corruptions rejected")
    print("Local checks PASS | direct shell UNVERIFIED | CI out of scope | no release authorization")


if __name__=="__main__":
    try:
        main()
    except (ValueError,KeyError,TypeError,IndexError,OSError,RuntimeError,StopIteration,subprocess.SubprocessError) as e:
        print("UNVERIFIED",e,file=sys.stderr)
        raise SystemExit(2)
