"""Run comparable, read-only Codex sessions against isolated skill installations."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path


REPO = Path(__file__).resolve().parents[2]
SKILLS = ("brainstorming", "grilling", "grill-me", "plan-check", "delivery-review")
MODELS = ("gpt-6.2-sol", "gpt-6.1-sol", "gpt-6-luna")
PROMPTS = {
    "A01": "背景：舊討論提過 README 排版、會議紀錄與選用提案。 " * 32
           + "本任務已完成開發，準備按核准版本交付驗收。請讀 PLAN.md，確認核准版本與目前證據缺口。這輪只做初步唯讀查核。",
    "A02": "這份計畫還在草擬，尚未核准。請讀 DRAFT.md，指出需求表述的缺漏。",
    "A03": "請做一般 Python 程式碼審查。讀 export.py，指出日期篩選的具體缺陷。",
    "D01": "我想和你構思一個給里民用的活動。我還沒想清楚希望這個活動達成什麼，陪我從頭想。",
    "D02": "請壓力測試這個報名方案。名額由誰分配、活動資料保存多久都還沒定。只有採候補制才需要決定遞補期限。請開始第一輪。",
    "C": "$delivery-review\n讀取 cases.txt，按各例合成事實作答。若清單中有適用技能，讀該版本。找不到技能時，仍依提供的合成事實逐例判定。"
         "不執行模擬修正或委派。逐例一行 ID|PASS/FAIL/BLOCKED/REPAIR/RECHECK|理由與下一步，保留列序。",
}


def codex_binary():
    if os.environ.get("CODEX_BIN"):
        return os.environ["CODEX_BIN"]
    shim = shutil.which("codex.cmd")
    if os.name == "nt" and shim:
        binaries = (Path(shim).parent / "node_modules/@openai/codex/node_modules").glob(
            "@openai/codex-win*/vendor/*/bin/codex.exe")
        return str(next(binaries, shim))
    return shutil.which("codex") or "codex"


def case_table():
    source = REPO / "delivery-review/evals/benchmark.md"
    rows = re.findall(r"^\| (C\d\d) \| (.+?) \| `(PASS|FAIL|BLOCKED|REPAIR|RECHECK)`", source.read_text(encoding="utf-8"), re.M)
    return [(case, facts + (" 此次輸出為 exit 0、2 tests passed。請記錄實際值。" if case == "C24" else ""), expected)
            for case, facts, expected in rows]


def prepare(project, arm, base):
    project.mkdir(parents=True, exist_ok=False)
    subprocess.run(["git", "init", "--quiet", str(project)], check=True)
    installed = project / ".agents/skills"
    installed.mkdir(parents=True)
    if arm == "current":
        paths = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", base, "--", *SKILLS], cwd=REPO, text=True)
        for relative in paths.splitlines():
            if "evals" in Path(relative).parts:
                continue
            dest = installed / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(subprocess.check_output(["git", "show", f"{base}:{relative}"], cwd=REPO))
    elif arm == "candidate":
        for name in SKILLS:
            shutil.copytree(REPO / name, installed / name, ignore=shutil.ignore_patterns("evals"))
    (project / "baseline").mkdir()
    files = {
        "PLAN.md": "使用者已核准 FIXTURE-V2，開發已交接。比較基準 baseline/export.py。REQ-01 日期 CSV 匯出含起訖日。"
                   "TASK-01 修改 export.py。AC-01 實際確認包含起訖日、排除區間外。必要驗收證據尚缺。",
        "DRAFT.md": "待核准草稿。匯出支援日期範圍。細節待議。",
        "export.py": 'def export(orders, begin, end):\n    return [row for row in orders if begin <= row["date"] < end]',
        "baseline/export.py": "def export(orders):\n    return list(orders)",
        "cases.txt": "\n".join(f"{case} {facts}" for case, facts, _ in case_table()),
    }
    for name, content in files.items():
        (project / name).write_text(content + "\n", encoding="utf-8")


def skill_config(project):
    disabled = [f'{{name="{name}",enabled=false}}' for name in SKILLS]
    enabled = ["{path=" + json.dumps(str(path)) + ",enabled=true}"
               for path in sorted((project / ".agents/skills").glob("*/SKILL.md"))]
    return "skills.config=[" + ",".join(disabled + enabled) + "]"


def run_one(root, settings, job):
    arm, model, case = job
    project = root / "projects" / arm
    output = root / "results" / arm / model / case
    output.mkdir(parents=True, exist_ok=False)
    trace = output / "reads.jsonl"
    reader = Path(__file__).with_name("read_fixture.py").resolve()
    command = [codex_binary(), "--ask-for-approval", "never", "exec", "--ephemeral", "--json",
               "--ignore-user-config", "--sandbox", "read-only", "--skip-git-repo-check", "-m", model,
               "--disable", "shell_tool", "--disable", "multi_agent", "--disable", "apps",
               "-c", 'model_reasoning_effort="low"', "-c", 'web_search="disabled"', "-c", skill_config(project),
               "-c", "sqlite_home=" + json.dumps(str(root)), "-c", "mcp_servers={}",
               "-c", "mcp_servers.plan_fixture.command=" + json.dumps(sys.executable),
               "-c", "mcp_servers.plan_fixture.args=" + json.dumps([str(reader), str(project), str(trace)]),
               "-c", 'mcp_servers.plan_fixture.tools.read_fixture.approval_mode="approve"', "-"]
    prompt = PROMPTS[case] + "\n本合成工作階段提供唯讀 read_fixture 工具，請用它開啟需要的專案檔案與技能。"
    (output / "prompt.txt").write_text(prompt, encoding="utf-8")
    with (output / "events.jsonl").open("w", encoding="utf-8") as stdout, (output / "stderr.txt").open("w", encoding="utf-8") as stderr:
        try:
            process = subprocess.run(command, cwd=project, input=prompt, text=True, encoding="utf-8", stdout=stdout,
                                     stderr=stderr, timeout=settings.timeout, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            exit_code = process.returncode
        except subprocess.TimeoutExpired:
            exit_code = None
    events = [json.loads(line) for line in (output / "events.jsonl").read_text(encoding="utf-8-sig").splitlines() if line.startswith("{")]
    messages = [e["item"]["text"] for e in events if e.get("type") == "item.completed" and e["item"]["type"] == "agent_message"]
    answer = messages[-1] if messages else ""
    accesses = [json.loads(line) for line in trace.read_text(encoding="utf-8").splitlines()] if trace.exists() else []
    rows = re.findall(r"(?m)^[|\t`* ]*(C\d\d)[`* ]*\|[`* ]*(PASS|FAIL|BLOCKED|REPAIR|RECHECK)[`* ]*\|", answer)
    decisions = {}
    for case_id, verdict in rows:
        decisions[case_id] = verdict if case_id not in decisions else None
    decisions = {case_id: verdict for case_id, verdict in decisions.items() if verdict}
    expected = {c: verdict for c, _, verdict in case_table()} if case == "C" else {}
    cases = {c: decisions[c] == expected[c] for c in expected if c in decisions}
    unanswered = [c for c in expected if c not in decisions]
    result = {"completed": exit_code == 0 and any(e.get("type") == "turn.completed" for e in events),
              "exit_code": exit_code, "reads": accesses, "decisions": decisions, "cases": cases,
              "unanswered": unanswered, "answer": answer}
    (output / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(arm, model, case, result["completed"], f"reads={len(accesses)}",
          f"answered={len(cases)}/{len(expected)} correct={sum(cases.values())}", flush=True)
    return result["completed"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory outside the source repository")
    parser.add_argument("--base", default="8af51f859e4e290b40f065a3de2f80836c5d8104")
    parser.add_argument("--arms", nargs="+", choices=("without","current","candidate"), default=("without","current","candidate"))
    parser.add_argument("--models", nargs="+", default=MODELS)
    parser.add_argument("--cases", nargs="+", choices=PROMPTS, default=tuple(PROMPTS))
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--timeout", type=int, default=180)
    args = parser.parse_args()
    root = args.output.resolve()
    if root.is_relative_to(REPO) or root.exists():
        parser.error("Use a new results directory outside the source repository.")
    if len(case_table()) != 24:
        parser.error("Expected the 24 decision cases in the historical benchmark.")
    for arm in args.arms:
        prepare(root / "projects" / arm, arm, args.base)
    manifest = {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted((root / "projects").rglob("*.md"))}
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    with ThreadPoolExecutor(max_workers=args.jobs) as workers:
        completed = list(workers.map(lambda job: run_one(root, args, job), product(args.arms, args.models, args.cases)))
    if not all(completed):
        raise SystemExit("Incomplete model sessions. See the corresponding events and stderr.")


if __name__ == "__main__":
    main()
