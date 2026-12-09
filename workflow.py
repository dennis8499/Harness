"""File-based development workflow. Python standard library and local Git only."""

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import uuid

from worktree import capture, covers, digest, inventory, relative, snapshot


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()


@contextmanager
def write_lock(work):
    work.mkdir(parents=True, exist_ok=True)
    path = work / ".write.lock"
    try:
        lock = path.open("x")
    except FileExistsError:
        raise ValueError(f"writer lock exists: {path}; verify the owner before recovering")
    try:
        with lock:
            lock.write(str(os.getpid()))
        yield
    finally:
        path.unlink()


def ids(items, field):
    values = [item["id"] for item in items]
    require(values and all(isinstance(i, str) and re.fullmatch(r"[\w.-]+", i) for i in values)
            and len(set(values)) == len(values), f"empty, duplicate or invalid {field} id")
    return set(values)


def validate(plan):
    require(plan["mode"] in {"repo", "group"} and plan["goal"].strip() and plan["id"].strip(),
            "mode, work id and goal required")
    require(isinstance(plan["decisions"], list), "decisions must be a list")
    repos = ids(plan["repos"], "repo")
    if plan["mode"] == "repo":
        require(len(repos) == 1, "single-repository plan must name one repository")
    else:
        require(bool(plan.get("group")), "group id required")
    acs = plan["acs"]
    require(isinstance(acs, dict) and acs and all(isinstance(v, str) and v.strip() for v in acs.values()),
            "observable acceptance criteria required")
    ids(plan["requirements"], "requirement")
    require(all(r["text"].strip() and r["acs"] for r in plan["requirements"])
            and {a for r in plan["requirements"] for a in r["acs"]} == set(acs),
            "requirements must trace to all acceptance criteria")
    for repo in plan["repos"]:
        require(repo["path"] and isinstance(repo["allow"], list), "repo path and allowed paths required")
        for field in ("allow", "inputs", "outputs"):
            for path in repo.get(field, []):
                relative(path)
        require(not any(covers(i, repo.get("outputs", [])) for i in repo.get("inputs", [])),
                "an input cannot be excluded as an output")
    ids(plan["checks"], "check")
    covered = set()
    for check in plan["checks"]:
        require(check["repo"] in repos and check["acs"] and set(check["acs"]) <= set(acs),
                "unknown repository or acceptance id in check")
        uses = check.get("uses", [check["repo"]])
        require(isinstance(uses, list) and check["repo"] in uses and set(uses) <= repos,
                "check dependencies must name participating repositories including cwd")
        covered.update(check["acs"])
        require(isinstance(check["argv"], list) and check["argv"] and
                all(isinstance(x, str) and x for x in check["argv"]) and check["expect"].strip(),
                "check requires argv and an observable expected output")
        require(check.get("type", "command") in {"command", "unittest"}, "unsupported check type")
    require(covered == set(acs), "acceptance criteria without a check")


def plan_files(work):
    paths = list((work / "plans").glob("v*.json"))
    require(all(re.fullmatch(r"v[1-9]\d*", p.stem) for p in paths), "invalid plan revision filename")
    return sorted(paths, key=lambda p: int(p.stem[1:]))


def load_plan(work):
    paths = plan_files(work)
    require(paths, "no plan")
    raw = paths[-1].read_bytes()
    plan = json.loads(raw)
    validate(plan)
    require(plan["version"] == int(paths[-1].stem[1:]), "plan version disagrees with filename")
    return plan, digest(raw)


def save_plan(work, draft):
    validate(draft)
    with write_lock(work):
        discoveries = [e for e in history(work) if e["kind"] == "discovery"]
        if discoveries:
            require(authentic(work, discoveries[-1]) and not discoveries[-1].get("open_questions"),
                    "unresolved or unverifiable discovery decision")
        paths = plan_files(work)
        version = int(paths[-1].stem[1:]) + 1 if paths else 1
        plan = {**draft, "version": version, "repos": [dict(r) for r in draft["repos"]]}
        for repo in plan["repos"]:
            try:
                repo["baseline"] = capture(repo, work)
            except (OSError, ValueError) as exc:
                dependent = [f"{c['id']} [{', '.join(c['acs'])}]" for c in plan["checks"]
                             if repo["id"] in c.get("uses", [r["id"] for r in plan["repos"]])]
                raise ValueError(f"{repo['id']}: {exc}; needed by {', '.join(dependent)}") from exc
        current = snapshot(plan, work)
        require(not current["issues"], "; ".join(current["issues"]))
        data = encode(plan)
        path = work / "plans" / f"v{version}.json"
        path.parent.mkdir(exist_ok=True)
        temporary = path.with_name(f".v{version}.{uuid.uuid4().hex}.tmp")
        try:
            with temporary.open("xb") as out:
                out.write(data)
                out.flush()
                os.fsync(out.fileno())
            require(not path.exists(), "plan revision already exists")
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)
        return {"path": str(path), "plan": digest(data), "snapshot": current["id"]}


def history(work):
    path = work / "evidence.jsonl"
    if not path.exists():
        return []
    raw = path.read_bytes()
    require(not raw or raw.endswith(b"\n"), "incomplete final evidence line; recover before continuing")
    events = [json.loads(line) for line in raw.splitlines()]
    seen = set()
    for event in events:
        require(event["id"] not in seen, "duplicate event id in ledger")
        seen.add(event["id"])
    return events


def source(work, path):
    location = (work / path).resolve(strict=True)
    require(location.is_file() and location.stat().st_size, f"empty evidence source: {path}")
    return {"path": path, "sha256": digest(location.read_bytes())}


def authentic(work, event):
    try:
        ref = event["source"]
        return source(work, ref["path"]) == ref
    except (KeyError, OSError, ValueError):
        return False


def append(work, event):
    previous = history(work)
    if any(e["id"] == event["id"] for e in previous):
        raise ValueError(f"event id already recorded: {event['id']}")
    with (work / "evidence.jsonl").open("ab") as out:
        out.write((json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n").encode())
        out.flush()
        os.fsync(out.fileno())
    return event


def discovery_hold(work, events):
    discoveries = [e for e in events if e["kind"] == "discovery"]
    if not discoveries:
        return None
    latest = discoveries[-1]
    if not authentic(work, latest):
        return "BLOCKED", "discover-requirements", ["discovery decision evidence unavailable"]
    if latest.get("open_questions"):
        return "WAITING_DECISION", "discover-requirements", latest["open_questions"]
    if any(e.get("impact") == "replan" for e in discoveries):
        return "BLOCKED", "plan-architecture", ["a confirmed change requires a new plan and approval"]
    return None


def require_settled(work, events):
    hold = discovery_hold(work, events)
    if hold:
        raise ValueError("discovery decision: " + "; ".join(hold[2]))


def common(kind, actor, plan_sha, event_id=None):
    require(isinstance(actor, str) and actor.strip(), "actor required")
    return {"kind": kind, "actor": actor, "plan": plan_sha, "id": event_id or uuid.uuid4().hex,
            "time": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def record(work, data):
    kind = data["kind"]
    require(kind in {"discovery", "approval", "implementation", "review", "retro", "adoption"},
            "unsupported event kind; run checks through the check command")
    with write_lock(work):
        if kind == "discovery" and not plan_files(work):
            sha = None
        else:
            _, sha = load_plan(work)
        require(data.get("plan") == sha, "event does not name current plan digest")
        ev = common(kind, data["actor"], sha, data.get("id"))
        ev["source"] = source(work, data["source"])
        events = [e for e in history(work) if e["plan"] == sha]
        if kind == "discovery":
            questions = data.get("open_questions", [])
            require(isinstance(questions, list) and all(isinstance(q, str) and q.strip() for q in questions),
                    "open_questions must contain real decision questions")
            ev["open_questions"] = questions
            if sha and not questions:
                prior = [e for e in events if e["kind"] == "discovery"]
                if prior and prior[-1].get("open_questions"):
                    require("impact" in data, "closing a decision requires impact unchanged or replan")
                ev["impact"] = data.get("impact", "unchanged")
                require(ev["impact"] in {"unchanged", "replan"}, "unknown discovery impact")
        else:
            require_settled(work, events)
        if kind == "approval":
            require(data.get("decision") in {"approved", "declined"}, "explicit plan decision required")
            ev["decision"] = data["decision"]
        if kind in {"implementation", "review", "retro", "adoption"}:
            plan, _ = load_plan(work)
            current = snapshot(plan, work)
            require(not current["issues"], "; ".join(current["issues"]))
            require(data.get("snapshot") == current["id"], "event snapshot is stale")
            ev["snapshot"] = current["id"]
            require(approved(work, events), "current human plan approval required")
        if kind == "review":
            require(data.get("verdict") in {"PASS", "FAIL"} and isinstance(data.get("findings"), list),
                    "review requires verdict and findings")
            require(bool(data["findings"]) == (data["verdict"] == "FAIL"), "review verdict and findings disagree")
            require(any(e["kind"] == "implementation" and e["snapshot"] == ev["snapshot"]
                        and authentic(work, e) for e in events), "implementation receipt required")
            authors = {e["actor"].casefold() for e in events if e["kind"] == "implementation"}
            require(ev["actor"].casefold() not in authors, "reviewer also implemented this plan")
            ev.update(verdict=data["verdict"], findings=data["findings"])
        if kind == "retro":
            require(status(work)["delivery"] == "PASS", "passing delivery required for completed-work retro")
            require(data.get("decision") in {"project", "candidate", "keep", "declined"}, "invalid retro outcome")
            ev["decision"] = data["decision"]
            if ev["decision"] in {"project", "candidate"}:
                require(data.get("next_work") and data.get("change"), "next work and concrete change required")
                ev.update(next_work=data["next_work"], change=data["change"])
            if ev["decision"] == "candidate":
                ev["candidate_source"] = source(work, data["candidate_source"])
                ev["candidate"] = ev["candidate_source"]["sha256"]
        if kind == "adoption":
            retros = [e for e in events if e["kind"] == "retro" and e["snapshot"] == ev["snapshot"]]
            require(retros and retros[-1]["decision"] == "candidate" and authentic(work, retros[-1]),
                    "no active candidate retro")
            latest = retros[-1]
            require(data.get("decision") in {"adopt", "decline"} and latest.get("candidate") and
                    latest["candidate"] == data.get("candidate") and
                    authentic(work, {"source": latest["candidate_source"]}), "exact candidate and human decision required")
            ev.update(decision=data["decision"], candidate=data["candidate"])
        return append(work, ev)


def approved(work, events):
    decisions = [e for e in events if e["kind"] == "approval"]
    return bool(decisions and decisions[-1]["decision"] == "approved" and authentic(work, decisions[-1]))


def observation(check, receipt):
    if receipt["command"] != check["argv"] or receipt["repo"] != check["repo"] or receipt["exit"] is None:
        return "BLOCKED"
    output = receipt["stdout"] + "\n" + receipt["stderr"]
    if check.get("type") == "unittest":
        match = re.search(r"^Ran (\d+) tests?\b", output, re.M)
        if not match or not int(match[1]) or re.search(r"skipped=[1-9]\d*", output):
            return "BLOCKED"
    return "PASS" if receipt["exit"] == 0 and check["expect"] in output else "FAIL"


def run_check(work, check_id, phase, actor):
    require(phase in {"red", "verification"}, "unknown check phase")
    plan, sha = load_plan(work)
    events = [e for e in history(work) if e["plan"] == sha]
    require_settled(work, events)
    require(approved(work, events), "current human plan approval required")
    check = next((c for c in plan["checks"] if c["id"] == check_id), None)
    require(check, f"unknown check {check_id}")
    before = snapshot(plan, work)
    uses = check.get("uses", [r["id"] for r in plan["repos"]])
    needed_issues = [s for s in before["issues"] if any(s.startswith(r + ":") for r in uses)]
    require(not needed_issues, "; ".join(needed_issues))
    versions = {r: before["repos"][r] for r in uses}
    repo = next(r for r in plan["repos"] if r["id"] == check["repo"])
    argv = [sys.executable if x == "{python}" else x for x in check["argv"]]
    cwd = (work / repo["path"]).resolve()
    try:
        proc = subprocess.run(argv, cwd=cwd, capture_output=True, timeout=check.get("timeout", 120))
        code = proc.returncode
        stdout = proc.stdout.decode("utf-8", "replace")
        stderr = proc.stderr.decode("utf-8", "replace")
    except (OSError, subprocess.TimeoutExpired) as exc:
        code, stdout, stderr = None, "", str(exc)
    combined = stdout + "\n" + stderr
    match = re.search(r"^Ran (\d+) tests?\b", combined, re.M)
    count = int(match[1]) if match else None
    with write_lock(work):
        _, active_sha = load_plan(work)
        events = [e for e in history(work) if e["plan"] == sha]
        current_authority = active_sha == sha and approved(work, events) and not discovery_hold(work, events)
        after = snapshot(plan, work)
        stable = (all(after["repos"].get(r) == version for r, version in versions.items()) and
                  not any(s.startswith(r + ":") for s in after["issues"] for r in uses))
        ev = common("check", actor, sha)
        receipt = {"command": check["argv"], "repo": repo["id"], "exit": code,
                   "stdout": stdout, "stderr": stderr, "count": count}
        path = Path("receipts") / (ev["id"] + ".json")
        (work / path).parent.mkdir(exist_ok=True)
        (work / path).write_bytes(encode(receipt))
        ev.update(check=check_id, phase=phase, snapshot=before["id"], after=after["id"], versions=versions,
                  result=observation(check, receipt) if stable and current_authority else "BLOCKED",
                  source=source(work, path.as_posix()))
        return append(work, ev)


def status(work):
    history_all = history(work)
    result = {"delivery": "PENDING", "next": "discover-requirements", "issues": [], "findings": []}
    if not plan_files(work):
        discoveries = [e for e in history_all if e["kind"] == "discovery"]
        if discoveries:
            latest = discoveries[-1]
            if not authentic(work, latest):
                result.update(delivery="BLOCKED", issues=["discovery evidence unavailable"])
            elif latest.get("open_questions"):
                result.update(delivery="WAITING_DECISION", issues=latest["open_questions"])
            else:
                result["next"] = "plan-architecture"
        return result
    plan, sha = load_plan(work)
    events = [e for e in history_all if e["plan"] == sha]
    current = snapshot(plan, work)
    result.update(plan=sha, snapshot=current["id"], versions=current["repos"], changes=current["changes"])
    issues = result["issues"]
    issues.extend(current["issues"])
    for check in plan["checks"]:
        uses = check.get("uses", [r["id"] for r in plan["repos"]])
        missing = sorted(set(uses) - current["repos"].keys())
        if missing:
            issues.append(f"{check['id']} [{', '.join(check['acs'])}]: missing {', '.join(missing)}")
    active = [e for e in events if e.get("snapshot") == current["id"]]
    prior_reviews = [e for e in events if e["kind"] == "review" and authentic(work, e)]
    if prior_reviews:
        last_review = prior_reviews[-1]
        if last_review["snapshot"] == current["id"]:
            result["findings"] = last_review["findings"]
        elif last_review["findings"]:
            result["prior_findings"] = {"snapshot": last_review["snapshot"], "items": last_review["findings"]}
    hold = discovery_hold(work, events)
    if hold:
        verdict, next_skill, reasons = hold
        result.update(delivery=verdict, next=next_skill)
        issues.extend(reasons)
        return result
    if not approved(work, events):
        result.update(delivery="BLOCKED" if issues else "WAITING_APPROVAL", next="plan-architecture")
        issues.append("current human plan approval required")
        return result
    impl = [e for e in active if e["kind"] == "implementation" and authentic(work, e)]
    if not impl:
        result.update(delivery="BLOCKED" if issues or any(e["kind"] == "implementation" for e in events)
                      else "PENDING", next="implement-slice")
        issues.append("implementation handoff required for current snapshot")
        return result
    checks = {e["check"]: e for e in events if e["kind"] == "check" and e["phase"] == "verification"
              and (e["snapshot"] == current["id"] or
                   (e.get("versions") and all(current["repos"].get(r) == v for r, v in e["versions"].items())))}
    failed = []
    result["checks"] = {}
    for check in plan["checks"]:
        name = check["id"]
        observed = checks.get(name)
        verdict = observed["result"] if observed and authentic(work, observed) else "MISSING"
        if verdict in {"PASS", "FAIL"}:
            raw_verdict = observation(check, read_json(work / observed["source"]["path"]))
            if verdict != raw_verdict:
                verdict = "BLOCKED"
        result["checks"][name] = verdict
        if verdict == "FAIL":
            failed.append(name)
        elif verdict != "PASS":
            issues.append(f"{name}: {verdict}")
    reviews = [e for e in active if e["kind"] == "review"]
    authors = {e["actor"].casefold() for e in events if e["kind"] == "implementation"}
    if not reviews or not authentic(work, reviews[-1]) or reviews[-1]["actor"].casefold() in authors:
        issues.append("current independent review required")
    else:
        result["findings"] = reviews[-1]["findings"]
    if issues:
        result.update(delivery="BLOCKED", next="verify-and-review")
    elif failed or result["findings"]:
        result.update(delivery="FAIL", next="implement-slice")
    else:
        retros = [e for e in active if e["kind"] == "retro" and authentic(work, e)]
        result.update(delivery="PASS", next="improve-workflow")
        if retros:
            last = retros[-1]
            result.update(retro=last["decision"], next_work=last.get("next_work"),
                          next="discover-requirements" if last.get("next_work") else "complete")
            if last["decision"] == "candidate":
                candidate = last.get("candidate")
                adoptions = [e for e in active if e["kind"] == "adoption" and
                             e.get("candidate") == candidate and authentic(work, e)]
                if candidate and authentic(work, {"source": last["candidate_source"]}):
                    result["candidate"] = candidate
                    result["adoption"] = adoptions[-1]["decision"] if adoptions else "WAITING_APPROVAL"
                else:
                    result["adoption"] = "BLOCKED"
    return result


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("inventory").add_argument("path", type=Path)
    for name in ("plan", "record", "status", "snapshot", "check"):
        cmd = commands.add_parser(name)
        cmd.add_argument("work", type=Path)
        if name in {"plan", "record"}:
            cmd.add_argument("input", type=Path)
        if name == "check":
            cmd.add_argument("id")
            cmd.add_argument("--phase", choices=["red", "verification"], default="verification")
            cmd.add_argument("--actor", required=True)
    args = parser.parse_args()
    try:
        if args.command == "inventory":
            result = inventory(args.path)
        else:
            work = args.work.resolve()
            if args.command == "plan":
                result = save_plan(work, read_json(args.input))
            elif args.command == "record":
                result = record(work, read_json(args.input))
            elif args.command == "snapshot":
                result = snapshot(load_plan(work)[0], work)
            elif args.command == "check":
                result = run_check(work, args.id, args.phase, args.actor)
            else:
                result = status(work)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if args.command == "snapshot" and result["issues"]:
            return 1
        if isinstance(result, dict) and (result.get("result") in {"FAIL", "BLOCKED"} or
                                        result.get("delivery") in {"FAIL", "BLOCKED", "WAITING_APPROVAL", "WAITING_DECISION"}):
            return 1
        return 0
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
        print(json.dumps({"error": str(exc), "delivery": "BLOCKED"}, ensure_ascii=True), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
