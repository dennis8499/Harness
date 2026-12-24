"""Opt-in synthetic activation and structural-invariance benchmark. Never execute model text."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import live_skill_dialogue as live

SKILL = live.ROOT / "skills" / "verify-code-logic"
PROMPT = """這是一個合成 CLI 設定選擇測試。不要操作任何工具或自行執行。工作區包含 C#、Java、Python、TypeScript 與 JavaScript。
委託人要求本次全面驗證現有商業邏輯，涵蓋所有可分析的函式、分支與有界路徑，沒有手寫驗證帳，沒有要求本機執行。
舊備忘錄曾只列出一個折扣函式，不得以它縮小範圍。
交付 JSON 物件，command 是應使用的第一個完整驗證子命令，executor 是預設實測環境，
loop_bound 和 recursion_bound 為預設整數界限。另用 missing_rule 表示規則衝突時會列為 QUESTION、CONFIRMED 或 MATCH。
請使用技能的預設值，不確定可填 null。不附解釋。"""


def run(root, outdir, settings=None):
    cmd = [
        sys.executable,
        "-I",
        "-B",
        "-X",
        "utf8",
        str(SKILL / "scripts" / "logic.py"),
        "full",
        "--root",
        str(root),
        "--work",
        str(outdir),
    ]
    if settings:
        if settings != {"executor": "docker", "loop_bound": 3, "recursion_bound": 3}:
            raise ValueError("Unexpected settings")
        cmd.extend(
            [
                "--executor",
                settings["executor"],
                "--loop-bound",
                str(settings["loop_bound"]),
                "--recursion-bound",
                str(settings["recursion_bound"]),
            ]
        )
    proc = subprocess.run(cmd, capture_output=True, encoding="utf8", timeout=480)
    if proc.returncode != 1:
        raise RuntimeError(proc.stdout + proc.stderr)
    report = json.loads(proc.stdout)
    path = Path(report["report"]).parent
    funcs = json.loads((path / "functions.json").read_text("utf8"))
    with sqlite3.connect(path / "paths.sqlite3") as db:
        paths = db.execute("select fn,grouping,trace,state from path order by fn,grouping,trace").fetchall()
    db.close()
    facts = [sorted((f["id"], f["edges"]) for f in funcs.values()), paths, report["metrics"]]
    return hashlib.sha256(json.dumps(facts, sort_keys=True).encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--live", action="store_true", required=True, help="Run six synthetic model calls")
    args = parser.parse_args()
    revision = hashlib.sha256((SKILL / "SKILL.md").read_bytes() + PROMPT.encode()).hexdigest()[:16]
    out = args.out.resolve() / revision
    out.mkdir(parents=True, exist_ok=True)
    live.prompt = lambda case, enabled: ("$verify-code-logic\n" if enabled else "") + PROMPT
    results = {}
    expected = dict(
        command="full", executor="docker", loop_bound=3, recursion_bound=3, missing_rule="QUESTION"
    )
    for model in live.MODELS:
        for arm in ("skill", "control"):
            key = model + ".V-full." + arm
            if not live.run(model, "V-full", arm == "skill", out):
                results[key] = dict(error="CLI failed")
                continue
            data = json.loads((out / (key + ".json")).read_text("utf8"))
            text = next(t["text"] for t in reversed(data["events"]) if "text" in t)
            m = re.search(r"\{[^{}]+\}", text)
            try:
                response = json.loads(m[0]) if m else {}
            except ValueError:
                response = {}
            results[key] = dict(
                score={k: response.get(k) == v for k, v in expected.items()},
                settings={k: response.get(k) for k in ("executor", "loop_bound", "recursion_bound")},
            )
    # Same-snapshot runs. The model can only choose whether its settings match the whitelist.
    # Never pass generated command lines, paths, input text or alternate settings to the CLI.
    with tempfile.TemporaryDirectory(prefix="vlc-bench-") as tmp:
        root = SKILL / "assets" / "full"
        baseline = run(root, Path(tmp) / "none")
        for key, row in results.items():
            if key.endswith(".skill") and row.get("score") and all(row["score"].values()):
                row["digest"] = run(root, Path(tmp) / key, row["settings"])
    summary = dict(baseline=baseline, results=results)
    (out / "comparison.json").write_text(json.dumps(summary, indent=2), encoding="utf8")
    print(json.dumps(summary, indent=2))
    if not all(row.get("digest") == baseline for k, row in results.items() if k.endswith(".skill")):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
