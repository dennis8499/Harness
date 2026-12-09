"""Create disposable, offline repositories. Shared by the live run and replay."""

import json
import os
from pathlib import Path
import shutil
import subprocess


HERE = Path(__file__).resolve().parent
GROUP = "git.example.invalid/warehouse"


def git(root, *args):
    env = {**os.environ, "GIT_AUTHOR_NAME": "POC", "GIT_AUTHOR_EMAIL": "poc@example.invalid",
           "GIT_COMMITTER_NAME": "POC", "GIT_COMMITTER_EMAIL": "poc@example.invalid",
           "GIT_AUTHOR_DATE": "2025-01-01T00:00:00+00:00",
           "GIT_COMMITTER_DATE": "2025-01-01T00:00:00+00:00",
           "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}
    return subprocess.run(["git", "-C", str(root), "-c", "core.autocrlf=false",
                           "-c", "core.fsmonitor=false", *args],
                          env=env, check=True, capture_output=True).stdout


def create(root):
    root = Path(root).resolve()
    root.mkdir(parents=True, exist_ok=False)
    for name in ("stock-events", "stock-report"):
        dest = root / name
        shutil.copytree(HERE / "seed" / name, dest, ignore=shutil.ignore_patterns("__pycache__"))
        if name == "stock-report":
            shutil.copyfile(HERE / "check_stock.py", dest / "acceptance.py")
        (dest / ".gitignore").write_bytes(b"__pycache__/\n")
        git(dest, "init", "-q", "-b", "main")
        git(dest, "config", "core.autocrlf", "false")
        git(dest, "remote", "add", "origin", f"https://{GROUP}/{name}.git")
        git(dest, "add", ".")
        git(dest, "commit", "-qm", "POC baseline")
    return root


def draft(round_id, *, single=False):
    names = ["stock-report"] if single else ["stock-events", "stock-report"]
    second = round_id == "round-2"
    criteria = ({"empty": "空輸入得到空彙總"} if single else
                {"business": "同編號重送只計一次，不同編號及無編號舊資料逐筆保留",
                 "units": "各庫既有公開行為持續通過"})
    if second:
        criteria["warehouse"] = "同倉同號只計一次，跨倉同號各自計入"
    checks = []
    for name in names:
        if not single:
            checks.append({"id": name + "-unit", "repo": name, "acs": ["units"],
                           "uses": [name],
                           "argv": ["{python}", "-B", "-m", "unittest", "discover", "-v"],
                           "expect": "OK", "type": "unittest"})
    modes = ["empty"] if single else ["single"] + (["warehouses"] if second else [])
    for mode in modes:
        checks.append({"id": mode, "repo": "stock-report",
                       "uses": ["stock-report"] if mode == "empty" else ["stock-events", "stock-report"],
                       "acs": [{"empty": "empty", "single": "business", "warehouses": "warehouse"}[mode]],
                       "argv": ["{python}", "-B", "acceptance.py", mode], "expect": "ACCEPTED " + mode})
    return {"id": round_id, "mode": "repo" if single else "group", "group": GROUP,
            "goal": "驗證空報表" if single else "依業務異動身分加總庫存",
            "requirements": [{"id": "R1", "text": "報表可辨識本次需求指定的異動", "acs": list(criteria)}],
            "decisions": ["既有儲存的來源編號由事件庫傳給報表，單次報表內去重。",
                          "舊資料無編號時逐筆保留。"] if not single else ["僅驗證報表庫。"],
            "acs": criteria,
            "repos": [{"id": n, "path": "../../" + n,
                       "allow": [] if single else
                       (["events.py", "test_events.py"] if n == "stock-events" else ["report.py", "test_report.py"])}
                      for n in names], "checks": checks}


def save_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode())


def save_changes(group, label):
    dest = HERE / "changes" / label
    dest.mkdir(parents=True, exist_ok=True)
    for name in ("stock-events", "stock-report"):
        patch = git(group / name, "diff", "--no-ext-diff", "--binary", "HEAD", "--")
        if not patch:
            raise ValueError(f"{name} has no patch for {label}")
        (dest / (name + ".patch")).write_bytes(patch)


def apply_changes(group, label, commit=False):
    for name in ("stock-events", "stock-report"):
        patch = HERE / "changes" / label / (name + ".patch")
        git(group / name, "apply", "--whitespace=nowarn", str(patch))
        if commit:
            git(group / name, "add", "-u")
            git(group / name, "commit", "-qm", label)


def inject_wire_drift(group):
    """Build the known-bad control at the producer's serialization boundary."""
    path = group / "stock-events" / "events.py"
    raw = path.read_bytes()
    old = b"print(json.dumps(publish(json.loads(line))))"
    if raw.count(old) != 1:
        raise ValueError("the declared wire-control injection point changed")
    newline = b"\r\n" if b"\r\n" in raw else b"\n"
    new = newline.join([b"event = publish(json.loads(line))",
                        b'            if "movement_id" in event:',
                        b'                event["source_sequence"] = event.pop("movement_id")',
                        b"            print(json.dumps(event))"])
    path.write_bytes(raw.replace(old, new))
