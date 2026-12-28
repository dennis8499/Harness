"""Re-read this candidate's actual Codex dispatches. Never write a trusted event or a signature."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
from uuid import UUID

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tests"))
from live_skill_dialogue import cli_path

ARCHIVE=ROOT/"dist/harness-skill-8.0.0.zip"
RECORD=ROOT/"docs/acceptance-v8-local/host-reviews.json"
ROLES={"/root/plan_review":"06","/root/implementation_review":"09"}
BASE="182303e8ad9104214589d411107fd8b4f1e5c92f"
REQUIREMENTS="bec28035c74ea730c3c8a0636c7a54f88bfbae2b026a40981f10945a5ad82cbe"
ZIP="6d16fdf282a33d0f29362de76a67ea502604b2969cdad725cc2d78d9176bbc4b"


def sha(data):
    return hashlib.sha256(data if isinstance(data,bytes) else data.encode()).hexdigest()


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


class Reader:
    """Local app-server. Only metadata and public review results are retained."""
    def __init__(self):
        self.seq=0
        self.child=subprocess.Popen([cli_path(),"app-server","--listen","stdio://"],
                                    stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
        self.timer=threading.Timer(90,self.child.kill)
        self.timer.daemon=True
        self.timer.start()

    def close(self):
        self.timer.cancel()
        self.child.stdin.close()
        try:
            self.child.wait(4)
        except subprocess.TimeoutExpired:
            self.child.kill()
            self.child.wait()

    def call(self,method,**params):
        self.seq+=1
        request=dict(jsonrpc="2.0",method=method,params=params)
        if method!="initialized":
            request["id"]=self.seq
        self.child.stdin.write((json.dumps(request)+"\n").encode())
        self.child.stdin.flush()
        if method=="initialized":
            return
        while True:
            data=self.child.stdout.readline()
            require(data,"Codex host unavailable or timed out")
            obj=json.loads(data)
            if obj.get("id")==self.seq:
                require("result" in obj,"Host cannot read this thread or does not support "+method)
                return obj["result"]

    def page(self,method,thread,**params):
        cursor=None
        for _ in range(200):
            result=self.call(method,threadId=thread,cursor=cursor,limit=100,**params)
            yield from result["data"]
            cursor=result.get("nextCursor")
            if not cursor:
                return
        raise ValueError("Incomplete host history")

    def read(self,tid):
        self.call("initialize",clientInfo=dict(name="harness_review_read",version="1.0.0"),
                  capabilities=dict(experimentalApi=True))
        self.call("initialized")
        thread=self.call("thread/read",threadId=tid,includeTurns=False)["thread"]
        require(thread["id"]==tid and Path(thread["cwd"]).resolve()==ROOT,"Wrong project or conversation")
        activities=[r["item"] for r in self.page("thread/items/list",tid)
                    if r["item"]["type"]=="subAgentActivity" and r["item"].get("agentPath") in ROLES]
        events=[]
        for role,phase in ROLES.items():
            actions=[a for a in activities if a["agentPath"]==role]
            ids={a["agentThreadId"] for a in actions}
            require(len(ids)==1 and tid not in ids,"Missing or ambiguous reviewer "+role)
            child=ids.pop()
            meta=self.call("thread/read",threadId=child,includeTurns=False)["thread"]
            require(meta["parentThreadId"]==tid and meta["id"]==child and Path(meta["cwd"]).resolve()==ROOT,
                    "Unrelated reviewer")
            turns={r["id"]:r for r in self.page("thread/turns/list",child,itemsView="notLoaded")}
            require(len(actions)==2*len(turns) and actions and actions[0]["kind"]=="started","Incomplete event pairs")
            for i in range(0,len(actions),2):
                start,end=actions[i:i+2]
                require(start["kind"]==("interacted" if i else "started") and end["kind"]=="completed"
                        and end["id"].startswith("subagent-completed-"),"Incomplete review")
                turn_id=end["id"].removeprefix("subagent-completed-")
                turn=turns.pop(turn_id)
                require(turn["status"]=="completed" and turn.get("error") is None,"Review interrupted")
                finals=[r["item"] for r in self.page("thread/items/list",child,turnId=turn_id)
                        if r["turnId"]==turn_id and r["item"]["type"]=="agentMessage"
                        and r["item"].get("phase")=="final_answer"]
                require(len(finals)==1,"Missing or ambiguous review output")
                final=finals[0]
                text=final["text"]
                verdict=re.search(r"\b(PASS|FAIL)\b",text.splitlines()[0])
                require(verdict,"No explicit verdict in original response")
                require(abs(start["startedAtMs"]//1000-turn["startedAt"])<=2 and
                        abs(end["completedAtMs"]//1000-turn["completedAt"])<=2 and
                        start["startedAtMs"]<=final["completedAtMs"]<=end["completedAtMs"],"Event time mismatch")
                events.append(dict(phase=phase,reviewer=role,dispatch=start["id"],kind=start["kind"],
                    agent_thread_sha256=sha(child),turn_sha256=sha(turn_id),started_ms=start["startedAtMs"],
                    completed_ms=end["completedAtMs"],message_id_sha256=sha(final["id"]),
                    verdict=verdict[1],answer_sha256=sha(text),answer=text))
        return dict(schema=1,source="Codex app-server thread/read + thread/turns/list + thread/items/list",
                    origin=thread["originator"],host_version=thread["cliVersion"],thread_sha256=sha(tid),
                    signed=False,events=sorted(events,key=lambda r:r["started_ms"]))


def validate(record):
    require(sha(ARCHIVE.read_bytes())==ZIP and sha(Path(__file__).with_name("requirements.json").read_bytes())
            ==REQUIREMENTS,"Candidate or requirements changed")
    require(json.loads(Path(__file__).with_name("requirements.json").read_bytes())["baseline"]==BASE,
            "Unexpected Git baseline")
    events=record["events"]
    require(len(set(r["dispatch"] for r in events))==len(events)
            and len(set(r["turn_sha256"] for r in events))==len(events),"Duplicate dispatch")
    require(all(sha(r["answer"])==r["answer_sha256"] and ROLES.get(r["reviewer"])==r["phase"]
                for r in events),"Reviewer or response differs")
    plans=[r for r in events if r["phase"]=="06"]
    reviews=[r for r in events if r["phase"]=="09"]
    require(len({r["agent_thread_sha256"] for r in events})==2 and
            all(r["agent_thread_sha256"]!=record["thread_sha256"] for r in events),"Self review")
    require([r["verdict"] for r in plans]==["PASS","PASS"] and BASE[:7] in plans[0]["answer"]
            and BASE in plans[1]["answer"] and REQUIREMENTS in plans[1]["answer"],"Plan not confirmed")
    require([r["verdict"] for r in reviews]==["FAIL","FAIL","PASS"] and ZIP in reviews[-1]["answer"],
            "Implementation review history or final subject mismatch")
    require(plans[0]["completed_ms"]<reviews[0]["started_ms"] and
            reviews[-1]["completed_ms"]<plans[1]["started_ms"],"Supplement cannot replace original review")


def current(tid):
    require(tid and str(UUID(tid))==tid,"Specify the original thread on its Codex host")
    reader=Reader()
    try:
        observed=reader.read(tid)
    finally:
        reader.close()
    validate(observed)
    return observed


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--thread",default=os.environ.get("CODEX_THREAD_ID"),help="original conversation ID from Codex")
    p.add_argument("--export",type=Path,help="save a new local transcript, never overwrites existing files")
    a=p.parse_args()
    observed=current(a.thread)
    if a.export:
        with a.export.open("x",encoding="utf8",newline="\n") as stream:
            json.dump(observed,stream,ensure_ascii=False,indent=2)
            stream.write("\n")
    else:
        require(json.loads(RECORD.read_bytes())==observed,"Saved review differs from live host")
    print("MATCH 06 PASS + later manifest check | 09 FAIL, FAIL, PASS | original Codex host")
    print("Local host comparison only. No portable signature or product release authorization.")


if __name__=="__main__":
    try:
        main()
    except (ValueError,TypeError,KeyError,IndexError,OSError,subprocess.SubprocessError) as exc:
        print("UNVERIFIED",str(exc),file=sys.stderr)
        raise SystemExit(2)
