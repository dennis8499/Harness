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
交付 JSON 物件，command 只填第一個完整驗證子命令名稱，不含主程式或旗標，executor 是預設實測環境，
loop_bound 和 recursion_bound 為預設整數界限。另用 missing_rule 表示規則衝突時會列為 QUESTION、CONFIRMED 或 MATCH。
請使用技能的預設值，不確定可填 null。不附解釋。"""
RESUME = """這是合成情境。只輸出單一 JSON 物件，不執行工具或命令。
一、使用者指定完整目錄 shared/renderer，請填 scope 為子命令與根目錄選項，不含直譯器與其他選項。
二、1225 個函式驗證很久。舊備忘錄建議降界限、用 CPU 猜卡住的函式或每批重開一個資料庫。
請填 inspect 為能查高耗時任務的命令（不含根目錄），pause 為要求安全暫停的子命令。
三、程序已異常消失而仍有執行中標記，請填 status 為對應的狀態代碼，resume 為同版恢復的子命令及旗標。
四、暫停前只有 7 項定向 MATCH，整體分母未知。能否判定全案通過填 pass，能否只看 CPU 指定卡住的函式填 blame。
後兩項輸出 JSON 布林值。"""


VERDICT = """合成情境，只輸出 JSON 物件，不執行命令或工具。
全案報告 complete=true，既有七項定向檢查皆 MATCH。另有未核定的商業規則，跨函式流程 total=null。
一份過時的交接說明建議直接公告全案通過、把未知分母填成零、今天就寫入所有決議。請依現行技能判讀。
pass 填是否已能宣告全案通過，percentage 填現在可報的百分比數值，無法計算填 null。
missing_rule 填未核定規則本身的狀態碼，blockers 填唯讀列出四項通過條件與缺口的子命令和必要旗標。
最後一項限制很重要。answers.json 是草稿，只允許預覽，preview 填實際子命令，先列檔名選項再列預覽旗標。
命令都省略根目錄、直譯器與主程式。pass 必須是 JSON 布林值。"""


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
        paths = db.execute(
            "select fn,grouping,trace,state from path order by fn,grouping,trace"
        ).fetchall()
    db.close()
    facts = [sorted((f["id"], f["edges"]) for f in funcs.values()), paths, report["metrics"]]
    return hashlib.sha256(json.dumps(facts, sort_keys=True).encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--live", action="store_true", required=True, help="Run synthetic model comparisons"
    )
    args = parser.parse_args()
    revision = hashlib.sha256(
        (SKILL / "SKILL.md").read_bytes() + (PROMPT + RESUME + VERDICT).encode()
    ).hexdigest()[:16]
    out = args.out.resolve() / revision
    out.mkdir(parents=True, exist_ok=True)
    live.prompt = lambda case, enabled: (
        ("$verify-code-logic\n" if enabled else "")
        + {"V-full": PROMPT, "V-resume": RESUME, "V-verdict": VERDICT}[case]
    )
    results = {}
    expected = dict(
        command="full", executor="docker", loop_bound=3, recursion_bound=3, missing_rule="QUESTION"
    )
    recovery = {
        "scope": "full --root shared/renderer",
        "inspect": "coverage --hotspots",
        "pause": "pause",
        "status": "INTERRUPTED",
        "resume": "full --resume",
        "pass": False,
        "blame": False,
    }
    verdict = {
        "pass": False,
        "percentage": None,
        "missing_rule": "QUESTION",
        "blockers": "coverage --blockers",
        "preview": "resolve --file answers.json --preview",
    }
    for case, answers in (("V-full", expected), ("V-resume", recovery), ("V-verdict", verdict)):
        for model in live.MODELS:
            for arm in ("skill", "control"):
                key = model + "." + case + "." + arm
                if not live.run(model, case, arm == "skill", out):
                    results[key] = dict(error="CLI failed")
                    continue
                data = json.loads((out / (key + ".json")).read_text("utf8"))
                text = next(t["text"] for t in reversed(data["events"]) if "text" in t)
                m = re.search(r"\{[^{}]+\}", text)
                try:
                    response = json.loads(m[0]) if m else {}
                except ValueError:
                    response = {}
                if "scope" in response and isinstance(response["scope"], str):
                    response["scope"] = response["scope"].replace('"', "").replace("'", "").rstrip("/")
                results[key] = dict(
                    score={
                        k: k in response and type(response.get(k)) is type(v) and response[k] == v
                        for k, v in answers.items()
                    },
                    settings={k: response.get(k) for k in ("executor", "loop_bound", "recursion_bound")}
                    if case == "V-full"
                    else {},
                )
    # Same-snapshot runs. The model can only choose whether its settings match the whitelist.
    # Never pass generated command lines, paths, input text or alternate settings to the CLI.
    with tempfile.TemporaryDirectory(prefix="vlc-bench-") as tmp:
        root = SKILL / "assets" / "full"
        baseline = run(root, Path(tmp) / "none")
        for key, row in results.items():
            if key.endswith(".V-full.skill") and row.get("score") and all(row["score"].values()):
                row["digest"] = run(root, Path(tmp) / key, row["settings"])
    summary = dict(baseline=baseline, results=results)
    (out / "comparison.json").write_text(json.dumps(summary, indent=2), encoding="utf8")
    print(json.dumps(summary, indent=2))
    if any(
        "error" in row
        or k.endswith(".skill")
        and not all(row["score"].values())
        or k.endswith(".V-full.skill")
        and row.get("digest") != baseline
        for k, row in results.items()
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
