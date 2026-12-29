"""Validate the 8.0.1 interface observations and local Codex review history."""

from datetime import datetime
import json
import os
import re
import zipfile

from codex_candidate import DIGEST, ROOT, SKILL, SMOKE, codex_live
import host_reviews
from transfer_probe import reached_end
from experiment import sha
from oracle import require

BASE = "9baa22674fbea64944bf8e0149855ea3788c6e04"
VCL = "c241e6c9cedb6d9ebf2a587ea5e62b853b1b857c2018a5d2526dee6a9fbf60b4"
VSIX = ROOT / "dist/harness-workflow-8.0.1.vsix"
VSIX_SHA = "b623170dc75370fbc656abb5e0ecedc6c09f5a49129aa53f81a34c0a78931059"


def read_host(thread=None):
    """Read real paired dispatches and public replies. Never create trusted events."""
    thread = thread or os.environ.get("CODEX_THREAD_ID")
    require(thread, "Original Codex thread required")
    reader = host_reviews.Reader()
    try:
        return reader.read(thread)
    finally:
        reader.close()


def reviews(record, subject, last_capture):
    require(record["schema"] == 1 and record["signed"] is False and record["origin"]
            and record["host_version"] and record["source"] ==
            "Codex app-server thread/read + thread/turns/list + thread/items/list", "review source")
    events = record["events"]
    for key in ("dispatch", "message_id_sha256", "turn_sha256"):
        require(len({e[key] for e in events}) == len(events) and all(e[key] for e in events),
                "duplicate or absent " + key)
    roles = {}
    previous = 0
    for e in events:
        require(all(re.fullmatch("[0-9a-f]{64}", s) for s in
                    (record["thread_sha256"], e["agent_thread_sha256"], e["turn_sha256"],
                     e["message_id_sha256"])), "invalid host identifier")
        role = e["reviewer"]
        first = role not in roles
        require(host_reviews.ROLES.get(role) == e["phase"] and
                e["kind"] == ("started" if first else "interacted") and
                previous < e["started_ms"] < e["completed_ms"], "review chronology")
        require(roles.setdefault(role, e["agent_thread_sha256"]) == e["agent_thread_sha256"]
                and record["thread_sha256"] != roles[role], "review identity")
        text = e["answer"]
        require(host_reviews.sha(text) == e["answer_sha256"] and e["verdict"] in ("PASS", "FAIL")
                and text.splitlines()[0].strip() == e["verdict"], "review answer")
        previous = e["completed_ms"]
    plans = [e for e in events if e["phase"] == "06"]
    implementations = [e for e in events if e["phase"] == "09"]
    require(plans and implementations and len(set(roles.values())) == 2
            and events == plans + implementations, "independent review pair")
    require(all(x in plans[-1]["answer"] for x in (BASE, DIGEST, VCL))
            and all(x in implementations[-1]["answer"] for x in (DIGEST, VCL, subject))
            and implementations[-1]["started_ms"] > last_capture, "stale review subject")
    return plans[-1]["verdict"] == implementations[-1]["verdict"] == "PASS"


def editor(receipt):
    r = receipt["result"]
    require(receipt["files"] == {name: sha(ROOT / name) for name in SMOKE}
            and r["extension"] == "8.0.1" and r["vsix_sha256"] == sha(VSIX) == VSIX_SHA
            and sha(SKILL) == DIGEST, "editor candidate")
    with zipfile.ZipFile(VSIX) as extension, zipfile.ZipFile(SKILL) as package:
        meta = json.loads(extension.read("extension/package.json"))
        embedded = [n for n in extension.namelist() if n.startswith("extension/skills/harness/")]
        require(len(embedded) == len(package.namelist()) == 156
                and all(extension.read("extension/" + n) == package.read(n) for n in package.namelist())
                and meta["version"] == r["extension"], "different embedded skill")
    require(receipt["exit"] == r["exit"] == 0 and r["trusted"] is True and r["ok"] is True
            and r["commands"] == len(meta["contributes"]["commands"]) == 41
            and r["vscode"] and r["install"] == "install", "extension host")
    audit = r["extensionAudit"]
    cli = r["cliAudit"]
    require(cli["exit"] == 2 and cli["result"] == audit and audit["evidence"] == []
            and r["writtenAudit"] == {k: v for k, v in audit.items() if k != "evidence"},
            "CLI and extension diverged")
    work = "v8-acceptance"
    require(audit["work"] == work and audit["verdict"] == audit["message"] == "UNVERIFIED"
            and audit["next_phase"] == "01" and audit["next"] == f"checkpoint {work} --phase 01"
            and audit["presentation"] == "詳細" and audit["reason"] == "source_map 不可空白"
            and audit["revision"] is audit["subject"] is None and not audit["replays"]
            and not audit["exclusions"], "unexpected test state")
    phases = audit["phases"]
    require([p["phase"] for p in phases] == [f"{n:02}" for n in range(1, 12)]
            and [p["state"] for p in phases] == ["UNVERIFIED"] + ["PENDING"] * 10,
            "phase coverage")
    lines = r["acceptance"].splitlines()
    require(lines[:7] == [f"# {work} ・ UNVERIFIED", "", "活動　釐清需求　／　詳細呈現",
            "計畫版本　未建立", "產品版本　未建立", f'下一步　`workflow.py {audit["next"]}`', audit["reason"]]
            and [line for line in lines if re.match(r"^\|\d\d ", line)] == [
                f'|{p["phase"]} {p["name"]}|{p["state"]}| {p.get("reason", "")}|'
                f'`replay {work} --phase {p["phase"]}`|' for p in phases
            ] and [line for line in lines if line.startswith("- ")] ==
            ["- 01～06　待驗證", "- 01～11　待驗證"], "Traditional Chinese report differs")
    return r["writtenAudit"]


def codex(receipt, mode, editor_audit=None):
    transfer = mode == "transfer"
    require(receipt["mode"] == mode and receipt["skill_sha256"] == DIGEST
            and receipt["synthetic_project"] is True and receipt["synthetic_reviews"] is transfer
            and receipt["channel"] == "live local MCP, no shell, fixed temporary project"
            and receipt["cli"].startswith("codex-cli "), "Codex candidate or mode")
    records = receipt["observations"]
    require(records and receipt["exit"] == 0 and receipt["workspace_unchanged"] is True
            and all(receipt["started"] <= x["started"] <= x["finished"] <= receipt["finished"]
                    for x in records), "Codex execution")
    operations = [x["operation"] for x in records]
    discovery = {"list_mcp_resources", "list_mcp_resource_templates", "read_mcp_resource"}
    require([x for x in receipt["calls"] if x["tool"] not in discovery] ==
            [dict(tool=r["operation"], status="failed" if r["failed"] else "completed") for r in records],
            "Codex call transcript differs")
    completed = [x["tool"] for x in receipt["calls"] if x["status"] == "completed"]
    answer = receipt["answer"]
    clean = operations == completed and all(not x["failed"] for x in records)
    if transfer:
        # This separate exercise has a stricter zero-error rule. Preserve failed
        # calls, even when the agent eventually completed the demo.
        require(receipt["prompt"].startswith("$harness " + codex_live.TRANSFER), "transfer task")
        ok = clean and reached_end(records, answer)
        require(receipt["verdict"] == ("PASS" if ok else "UNVERIFIED"), "transfer verdict")
        final = records[-1]
        require(final["operation"] == "complete" and not final["failed"]
                and final["verdict"] == final["independent_reader"]["verdict"] == "PASS"
                and final["independent_reader"]["phases"] == 11
                and final["independent_reader"]["replays"] == 2, "exercise recovery")
        return receipt["verdict"]
    require(receipt["prompt"] == codex_live.STATUS and clean and operations == ["guide", "audit"]
            and receipt["verdict"] == "PASS", "live status calls")
    guide, audit = records
    job = "receipt-test"
    command = "checkpoint receipt-test --phase 01"
    require(guide["command"] == ["workflow.py", "guide", "--message", "$harness status"]
            and audit["command"] == ["workflow.py", "audit", job]
            and guide["exit"] == 0 and audit["exit"] == 2
            and audit["result"] == dict(editor_audit, work=job, next=command)
            and guide["result"]["phase"] == "01"
            and all(guide["result"][k] == audit["result"][k]
                    for k in ("work", "verdict", "next", "phases", "reason"))
            and "UNVERIFIED" in answer and command in answer, "Codex and CLI results differ")
    return receipt["verdict"]


def milliseconds(value):
    return datetime.fromisoformat(value).timestamp() * 1000
