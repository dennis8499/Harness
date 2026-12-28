"""Read completed Codex reviews live. Report copies never grant trust.

Run against this repository and an extracted run in the same Codex host
session. The workflow reads only the exact public statement lines returned
by the host. Refuse to generate statements from the files under review.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "skills/harness/scripts"
sys.path[:0] = [str(SCRIPTS), str(REPO / "tests/v8")]
import host_reviews
from host_reviews import require, sha
from review_trust import statement

ROLES = {"/root/receipt_plan": "06", "/root/receipt_impl": "09"}
STAGES = {"06": "plan-review", "09": "implementation-review"}


def read(work, tid, through):
    roles = {r: n for r, n in ROLES.items() if n <= through}
    host_reviews.ROLES = roles
    reader = host_reviews.Reader()
    try:
        record = reader.read(tid)
    finally:
        reader.close()
    events = record["events"]
    require(len(set(e["dispatch"] for e in events)) == len(events), "Duplicate dispatch")
    require(len(set(e["turn_sha256"] for e in events)) == len(events), "Repeated review turn")
    require(len(set(e["agent_thread_sha256"] for e in events)) == len(roles), "Reviewer identity reused")
    lines = []
    earlier = 0
    for role, phase in roles.items():
        rows = [e for e in events if e["reviewer"] == role]
        event = rows[-1]
        require(rows[0]["started_ms"] > earlier, "Out-of-order reviews")
        earlier = event["completed_ms"]
        review = json.loads((work / f"review{phase}.json").read_bytes())
        require(review["mode"] == "independent" and review["by"] == role == review["delegation"]["agent_id"]
                and role not in json.loads((work / "plan.json").read_bytes())["authors"],
                "Author or different agent listed as reviewer")
        require(event["phase"] == phase and review["verdict"] == event["verdict"]
                and review["delegation"]["dispatch_id"] == event["dispatch"], "Different review")
        answer = event["answer"]
        require(sha(answer) == event["answer_sha256"] and answer.splitlines()[0].strip() == event["verdict"],
                "Unexpected verdict")
        # Only the reviewer's line from the completed public message may be exported.
        line = answer.splitlines()[1]
        envelope = json.loads(line)
        require(envelope == statement(work, review, STAGES[phase]), "Different subject, work or review content")
        lines.append(line)
    return record, lines


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("through", choices=("06", "09"))
    parser.add_argument("--thread", default=os.environ.get("CODEX_THREAD_ID"))
    parser.add_argument("--save", type=Path, help="Optional public provenance report, never read as trust")
    parser.add_argument("--run", nargs=argparse.REMAINDER, help="workflow.py arguments or release_check")
    args = parser.parse_args()
    root = args.root.resolve()
    work = root / ".harness/specs/receipt-skips"
    require(args.thread, "This check needs the original host session")
    record, lines = read(work, args.thread, args.through)
    if args.save:
        args.save.write_bytes((json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode())
    if not args.run:
        print("Matched live dispatches", len(lines))
        return 0
    env = dict(os.environ)
    env.pop("HARNESS_ALLOWED_SIGNERS", None)
    with tempfile.TemporaryDirectory(prefix="harness-codex-") as directory:
        dest = Path(directory).resolve() / "completed.jsonl"
        require(not dest.is_relative_to(root) and not dest.is_relative_to(REPO), "In-project event path")
        data = ("\n".join(lines) + "\n").encode()
        with dest.open("xb") as stream:
            stream.write(data)
        dest.chmod(stat.S_IREAD)
        try:
            env["HARNESS_HOST_EVENTS"] = str(dest)
            command = args.run.copy()
            tool = "release_check.py" if command[0] == "release_check" else "workflow.py"
            if tool == "release_check.py":
                command.pop(0)
            result = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", SCRIPTS / tool, *command],
                                    cwd=root, env=env)
            require(dest.read_bytes() == data, "Review export changed during validation")
            return result.returncode
        finally:
            dest.chmod(stat.S_IWRITE | stat.S_IREAD)


if __name__ == "__main__":
    raise SystemExit(main())
