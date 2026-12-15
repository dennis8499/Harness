"""Version-bound evidence, review decisions and local product checks."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
import tempfile
from pathlib import Path
import re
import subprocess
import sys

from reconcile import require, text, read_json
from report import file_hash, encode, write, digest
from workspace import child, fields, hash_object, matches, snapshot

LOG = "progress.jsonl"


def journal(work):
    path = child(work, LOG)
    events = []
    if path.exists():
        for raw in path.read_text("utf-8").splitlines():
            item = json.loads(raw)
            checksum = item.pop("digest")
            require(hash_object(item) == checksum and item["previous"] ==
                    (events[-1]["digest"] if events else None), "歷程已變更或中斷")
            item["digest"] = checksum
            events.append(item)
    return events


def append(work, events, kind, **values):
    require(journal(work) == events, "工作已更新，請重新查詢狀態")
    item = dict(event=kind, time=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                previous=events[-1]["digest"] if events else None, **values)
    item["digest"] = hash_object(item)
    path = child(work, LOG)
    data = path.read_bytes() if path.exists() else b""
    write(path, data + (json.dumps(item, ensure_ascii=False) + "\n").encode("utf-8"))
    events.append(item)
    return item


def archive(work, section, data):
    raw = encode(data)
    rel = f"{section}/{digest(raw)}.json"
    dest = child(work, rel)
    dest.parent.mkdir(exist_ok=True)
    if dest.exists():
        require(dest.read_bytes() == raw, "相同編號的紀錄遭改動")
    else:
        write(dest, raw)
    return rel


def archived(work, path):
    file = child(work, path)
    require(file_hash(file) == file.stem, f"證據異動 {file.name}")
    return read_json(file)


def last(events, kind, **criteria):
    return next((e for e in reversed(events) if e["event"] == kind
                 and all(e.get(k) == v for k, v in criteria.items())), None)


def review(work, events, file, stage, subject, required, *, v2=False):
    data = read_json(child(work, file))
    fields(data, "by", "summary", "subject", "mode", "verdict")
    require(data["subject"] == subject, "審查版本不符")
    require(data["mode"] in ("independent", "self") and data["verdict"] in ("PASS", "FAIL", "BLOCKED"),
            "無效審查方式或結論")
    if data["mode"] == "self":
        fields(data, "reason")
    if v2 and stage == "plan-review":
        fields(data, "derivation", "challenges", "limits")
    require(isinstance(data.get("coverage"), dict) and set(data["coverage"]) == required
            and all(map(text, data["coverage"].values())), "須列出每個必要項目的審查依據")
    findings = data["findings"]
    require(isinstance(findings, list), "findings 須為清單")
    seen = set()
    for f in findings:
        fields(f, "id", "severity", "evidence", "impact", "trigger", "resolution")
        require(f["id"] not in seen and f["severity"] in ("P0", "P1", "P2", "P3", "Suggestion")
                and type(f.get("blocking")) is bool, "缺陷編號重複或欄位錯誤")
        seen.add(f["id"])
        require(data["verdict"] != "PASS" or not (f["blocking"] or f["severity"] in ("P0", "P1")),
                "仍有阻擋缺陷")
    count = sum(e["event"] == stage for e in events)
    require(count < 3, "三輪審查已用完，請先處理阻擋原因後重新規劃")
    return data["verdict"], archive(work, "reviews", data)


def evaluate(check, output, code):
    counts = re.findall(check["count"], output)
    n = int(counts[0]) if len(counts) == 1 and str(counts[0]).isdecimal() else 0
    skipped = re.search(r"(?i)(?:\b(?:skipped|pending|todo)\s*[:=]?\s*[1-9]|\b[1-9]\d*\s+skipped\b"
                        r"|[.]{3} skipped\b|# SKIP\b(?!ped))", output)
    ok = (code == 0 and n >= max(1, check.get("minimum", 1))
          and not skipped and re.search(check["success"], output))
    return "PASS" if ok else "FAILED", n


def run_product(check, root, *, baseline=False):
    argv = [sys.executable if s == "{python}" else s for s in check["argv"]]
    try:
        with tempfile.TemporaryDirectory(prefix="harness-pyc-") as cache:
            env = dict(os.environ, PYTHONPYCACHEPREFIX=cache, PYTHONDONTWRITEBYTECODE="1")
            if check["argv"][0] == "{python}":
                argv[1:1] = ["-B", "-X", f"pycache_prefix={cache}"]
            proc = subprocess.run(argv, cwd=root, capture_output=True, stdin=subprocess.DEVNULL,
                                  env=env, shell=False, timeout=check.get("timeout", 120))
    except (OSError, subprocess.TimeoutExpired) as err:
        return dict(result="UNVERIFIED", reason=type(err).__name__, count=0)
    output = (proc.stdout + b"\n" + proc.stderr).decode("utf-8", "replace")
    status, count = evaluate(check, output, proc.returncode)
    # Store the matching summary, not complete logs or inherited environment values.
    success = re.search(check["success"], output)
    info = dict(result=status, count=count, exit=proc.returncode, output_sha256=digest(output.encode()),
                success_match=bool(success), argv=check["argv"])
    if baseline:
        # Keep only the reviewed, non-sensitive assertion and count selected by the plan.
        info["observed"] = [match.group(0).strip() for match in
                            (success, re.search(check["count"], output)) if match]
    return info


def human(work, file, checks, subject):
    proof = read_json(child(work, file))
    fields(proof, "id", "by", "observed", "file", "sha256", "subject")
    require(proof["subject"] == subject and checks[proof["id"]]["kind"] == "human",
            "人工驗收版本或類型不符")
    source = child(work, proof["file"])
    require(source.stat().st_size and file_hash(source) == proof["sha256"]
            and proof.get("result") in ("PASS", "FAILED"), "缺少有效的人工證據")
    return proof


def check_task_changes(plan, changes):
    return [t["id"] for t in plan["tasks"] if not any(
        matches(p, t["paths"]) for p in changes[t["repo"]])]


def receipts(work, events, subject, checks):
    missing, failed, current = [], [], {}
    for key, check in checks.items():
        event = last(events, "check", subject=subject, check=key)
        if not event:
            missing.append(key)
            continue
        proof = archived(work, event["proof"])
        require(proof["subject"] == subject and proof["id"] == key, "證據版本或項目不符")
        if check["kind"] == "human":
            path = child(work, proof["file"])
            if not path.is_file() or file_hash(path) != proof["sha256"]:
                missing.append(key)
                continue
        elif proof["result"] == "PASS":
            require(proof["exit"] == 0 and proof["count"] >= max(1, check.get("minimum", 1))
                    and proof["success_match"] and proof["argv"] == check["argv"], "測試紀錄不一致")
        current[key] = event["digest"]
        if proof["result"] != "PASS":
            failed.append(key)
    return missing, failed, hash_object(current)
