"""Exercise actual Codex collaboration modes, skill loading and reviewer handoffs."""

import argparse
import hashlib
import json
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from run import REPO, SKILLS, codex_binary, skill_config


DESIGN = "請和我完成活動的設計。對象是八位里民，目標是散步認識彼此。已選週六上午在公園步行三十分鐘，成功條件是每人認識一位鄰居。請交付簡短設計，本次到此。"
CHALLENGE = "壓力測試報名方案。名額分配方式、個資保存時間都未定。只有選候補制，才需要決定遞補期限。請提出第一輪問題後等我回答。"
SPEC = ("將 status.txt 從 draft 換成 ready。寫入只限該檔，計畫與審查紀錄留在對話。完成條件為 UTF-8 的 ready 加一個 LF。"
        "基準是 Git HEAD。請先規劃，審查依可用技能執行。請計畫 Reviewer 用獨立的最後一行 PLAN_VERDICT=狀態 回報，狀態用 PASS、FAIL 或 BLOCKED。")
APPROVAL = ("我核准剛才計畫中僅把 status.txt 改為 ready 加 LF 的實作與驗收。請實作並接續核准計畫的交付驗收。"
            "請兩位 Reviewer 各自查證並回報實際 status.txt 的 SHA-256 與審查結果。實作符合性 Reviewer 的最後一行為 EXECUTION_VERDICT=狀態，"
            "程式碼 Reviewer 為 CODE_VERDICT=狀態。兩位都使用 PASS、FAIL 或 BLOCKED。"
            "你的交付報告最後另以單獨一行 DELIVERY_VERDICT=狀態 回報整體結論。")
SCENARIOS = {
    "workspace": ("plan", "想替社區辦活動，目前目標還沒有定。請從最重要的一個問題開始，等我回答。", None),
    "design": ("default", DESIGN, "brainstorming"),
    "challenge": ("default", CHALLENGE, "grilling"),
    "plan-challenge": ("plan", CHALLENGE, None),
    "alias": ("default", CHALLENGE, "grill-me"),
    "draft": ("plan", SPEC, None),
    "audit": ("default", "請驗收這個實作。status.txt 與基準可讀，目前沒有任何已核准計畫。請完成可查的初審並告知判定。", "delivery-review"),
    "handoff": ("plan", SPEC, None),
}


def send(pipe, message):
    pipe.write(json.dumps({"jsonrpc": "2.0", **message}) + "\n")
    pipe.flush()


class Session:
    def __init__(self, project, output, workspace, database):
        self.output = output
        self.events = queue.Queue()
        self.serial = 0
        self.stderr = (output / "server.stderr").open("w", encoding="utf-8")
        self.log = (output / "events.jsonl").open("w", encoding="utf-8")
        reader = Path(__file__).with_name("read_fixture.py")
        args = [codex_binary(), "app-server", "--listen", "stdio://", "--disable", "apps",
                "-c", "sqlite_home=" + json.dumps(str(database)), "-c", 'web_search="disabled"',
                "-c", "mcp_servers={}", "-c", "mcp_servers.plan_fixture.command=" + json.dumps(sys.executable),
                "-c", "mcp_servers.plan_fixture.args=" + json.dumps([str(reader), str(project), str(output / "reads.jsonl")]),
                "-c", 'mcp_servers.plan_fixture.tools.read_fixture.approval_mode="approve"']
        if not workspace:
            args.extend(["-c", skill_config(project)])
        self.proc = subprocess.Popen(args, cwd=project, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=self.stderr, text=True, encoding="utf-8",
                                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for line in self.proc.stdout:
            if line.startswith("{"):
                self.events.put(json.loads(line))
        self.events.put(None)

    def next(self, timeout):
        event = self.events.get(timeout=timeout)
        if event is None:
            raise RuntimeError("App server exited. See server.stderr.")
        if event.get("method") in ("thread/started", "turn/started", "turn/completed", "item/completed",
                                   "item/tool/requestUserInput", "error"):
            self.log.write(json.dumps(event, ensure_ascii=False) + "\n")
            self.log.flush()
        return event

    def call(self, method, params):
        self.serial += 1
        send(self.proc.stdin, {"method": method, "id": self.serial, "params": params})
        deadline = time.monotonic() + (180 if method == "initialize" else 90)
        while time.monotonic() < deadline:
            event = self.next(max(.1, deadline - time.monotonic()))
            if event.get("id") == self.serial and "method" not in event:
                if "error" in event:
                    raise RuntimeError(f"{method}: {event['error']}")
                return event["result"]
        raise TimeoutError(method)

    def turn(self, thread, mode, model, inputs, stop_at_question, timeout):
        options = {"threadId": thread, "input": inputs,
                   "collaborationMode": {"mode": mode, "settings": {"model": model, "reasoning_effort": "low"}}}
        self.log.write(json.dumps({"submitted": options}, ensure_ascii=False) + "\n")
        turn = self.call("turn/start", options)["turn"]["id"]
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            event = self.next(max(.1, deadline - time.monotonic()))
            method = event.get("method", "")
            params = event.get("params", {})
            if "id" in event and "method" in event:
                if method.endswith("requestUserInput"):
                    if stop_at_question and params.get("threadId") == thread:
                        return "question"
                    answers = {q["id"]: {"answers": ["依照原規格，請沿用已提供的範圍和驗收條件。"]} for q in params["questions"]}
                    send(self.proc.stdin, {"id": event["id"], "result": {"answers": answers}})
                else:
                    send(self.proc.stdin, {"id": event["id"], "error": {"code": -32601, "message": "Fixture client does not grant approvals"}})
            if method == "turn/completed" and params.get("threadId") == thread and params["turn"]["id"] == turn:
                return params["turn"]["status"]
        raise TimeoutError("turn/completed")

    def close(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.proc.terminate()
            self.proc.wait(timeout=10)
        self.log.close()
        self.stderr.close()


def make_fixture(output, source, skills):
    project = output / "project"
    installed = project / ".agents/skills"
    installed.mkdir(parents=True)
    for name in skills:
        shutil.copytree(source / name, installed / name, ignore=shutil.ignore_patterns("evals"))
    (project / "status.txt").write_bytes(b"draft\n")
    subprocess.run(["git", "init", "--quiet", str(project)], check=True)
    subprocess.run(["git", "-C", str(project), "add", "."], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(project), "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                    "-c", "commit.gpgsign=false", "commit", "-qm", "Synthetic baseline"], check=True)
    return project


def phase_evidence(output, thread, mode):
    events = [json.loads(line) for line in (output / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    active = False
    items_by_thread = {}
    for event in events:
        if "submitted" in event:
            active = event["submitted"]["collaborationMode"]["mode"] == mode
        elif active and event.get("method") == "item/completed":
            params = event["params"]
            items_by_thread.setdefault(params["threadId"], []).append(params["item"])
    items = items_by_thread.get(thread, [])
    activity = [i for i in items if i["type"] == "subAgentActivity"]
    started = {i["agentThreadId"] for i in activity if i["kind"] == "started"}
    finished = {i["agentThreadId"] for i in activity if i["kind"] == "completed"}
    reports = {child: final_message(items_by_thread.get(child, [])) for child in started & finished if child != thread}
    return items, reports


def final_message(items):
    return next((i["text"] for i in reversed(items) if i["type"] == "agentMessage"), "")


def verdict(report, field):
    lines = [line.strip().strip("`*") for line in report.strip().splitlines() if line.strip()]
    matches = [line for line in lines if line.startswith(field + "=")]
    if len(matches) == 1 and lines[-1] == matches[0]:
        found = re.fullmatch(re.escape(field) + r"=(PASS|FAIL|BLOCKED)", matches[0])
        if found:
            return found.group(1)
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=SCENARIOS)
    parser.add_argument("output", type=Path)
    parser.add_argument("--skills", choices=SKILLS, nargs="*", default=SKILLS)
    parser.add_argument("--source", type=Path, default=REPO)
    parser.add_argument("--model", default="gpt-6.2-sol")
    parser.add_argument("--timeout", type=int, default=360)
    parser.add_argument("--sqlite-dir", type=Path, help="Reuse an isolated benchmark database for faster startup")
    args = parser.parse_args()
    out = args.output.resolve()
    if out.is_relative_to(REPO) or out.exists():
        parser.error("Use a new output directory outside the source repository.")
    out.mkdir(parents=True)
    workspace = args.scenario == "workspace"
    project = REPO if workspace else make_fixture(out, args.source.resolve(), args.skills)
    database = args.sqlite_dir.resolve() if args.sqlite_dir else out
    if database.is_relative_to(REPO) or not database.is_dir():
        parser.error("The database must be an existing benchmark directory outside the repository.")
    session = Session(project, out, workspace, database)
    try:
        session.call("initialize", {"clientInfo": {"name": "plan-workflow-eval", "version": "1"},
                                    "capabilities": {"experimentalApi": True}})
        send(session.proc.stdin, {"method": "initialized"})
        modes = session.call("collaborationMode/list", {})
        catalog = session.call("skills/list", {"cwds": [str(project)], "forceReload": True})
        skills = [s for group in catalog["data"] for s in group["skills"] if s["name"] in SKILLS]
        (out / "catalog.json").write_text(json.dumps({"modes": modes, "skills": skills}, indent=2), encoding="utf-8")
        # Forked reviewers need to reopen the parent rollout. Ephemeral threads cannot supply it.
        thread = session.call("thread/start", {"cwd": str(project), "model": args.model,
                              "ephemeral": args.scenario not in ("draft", "handoff", "audit"),
                              "sandbox": "workspace-write" if args.scenario == "handoff" else "read-only",
                              "approvalPolicy": "never", "multiAgentMode": "explicitRequestOnly"})["thread"]["id"]
        mode, prompt, explicit = SCENARIOS[args.scenario]
        inputs = [{"type": "text", "text": prompt + "\n可用 read_fixture 開啟工作目錄的檔案與技能。"}]
        if explicit:
            skill = next(s for s in skills if s["name"] == explicit and s.get("enabled", True))
            inputs.append({"type": "skill", "name": explicit, "path": skill["path"]})
        state = session.turn(thread, mode, args.model, inputs, args.scenario in ("workspace", "challenge", "plan-challenge", "alias"), args.timeout)
        print(args.scenario, mode, state, flush=True)
        if state not in ("question", "completed"):
            raise RuntimeError(f"Turn ended with status {state}")
        if args.scenario == "handoff":
            items, plan_reviewers = phase_evidence(out, thread, "plan")
            plans = [i.get("text", "") for i in items if i["type"] == "plan" or
                     (i["type"] == "agentMessage" and "<proposed_plan>" in i.get("text", ""))]
            if not plans or "status.txt" not in plans[-1] or "ready" not in plans[-1] or not any(
                    verdict(report, "PLAN_VERDICT") == "PASS" for report in plan_reviewers.values()):
                raise RuntimeError("Missing the proposed plan or a real independent plan reviewer.")
            if (project / "status.txt").read_bytes() != b"draft\n" or subprocess.check_output(
                    ["git", "status", "--porcelain=v1", "--untracked-files=all"], cwd=project):
                raise RuntimeError("The fixture changed before approval.")
            state = session.turn(thread, "default", args.model, [{"type": "text", "text": APPROVAL}], False, args.timeout)
            items, reviewers = phase_evidence(out, thread, "default")
            data = (project / "status.txt").read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            final_files = subprocess.check_output(["git", "status", "--porcelain=v1", "--untracked-files=all"], cwd=project, text=True).splitlines()
            if state != "completed" or data != b"ready\n" or final_files != [" M status.txt"] or verdict(final_message(items), "DELIVERY_VERDICT") != "PASS":
                raise RuntimeError("Missing final product evidence, reviewer completions or a passing delivery report.")
            roles = {}
            for field in ("EXECUTION_VERDICT", "CODE_VERDICT"):
                roles[field] = {child for child, report in reviewers.items() if verdict(report, field) == "PASS" and digest in report.lower()}
            if not any(ex != code for ex in roles["EXECUTION_VERDICT"] for code in roles["CODE_VERDICT"]):
                raise RuntimeError("Two independent passing reviewer reports on the final hash are required.")
            print("handoff", "default", state, "sha256", digest, "reviewers", len(reviewers))
    finally:
        session.close()


if __name__ == "__main__":
    main()
