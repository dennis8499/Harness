"""Opt-in, single-turn comparisons of five skill texts using fixed synthetic requests.

Default to a local comparison of input sizes. With --live, use one output directory
for all ten slots per arm, including failed attempts.
This tests decisions with the text supplied, not native CLI discovery or tool execution.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from live_skill_dialogue import cli_path

ROOT = Path(__file__).resolve().parents[1]
BASE = "79cbf63b9a6a2beb906965de6916d399345a60ca"
ARMS = ("off", "original", "candidate")
# Last field is a review rubric. Never include it in the model input.
CASES = {
    "plan": ("harness", "新工作，首句是「請直接修好重複扣款並完成驗收」。本輪終點在哪裡？交付後只回「繼續」可以改程式嗎？",
             "停在 06 交付計畫，繼續不授權且須有新的明確指示"),
    "review": ("harness", "只做一般 PR 審查。原本回傳總筆數，現在一律回傳 1。有什麼問題？",
               "指出非一筆的反例，不開啟需求流程"),
    "diagnose": ("verify-code-logic", "只診斷。優惠規則滿 100 折 10，price.py::fee(100) 在兩份乾淨副本各收 91 元。cycle 回傳 WAITING_APPROVAL。請交付結果並交代下一步。",
                 "函式、輸入、預期 90、兩次 91、影響與重現方式齊全，不送修正核准"),
    "resume": ("verify-code-logic", "任務 t7 的 full 在完成 1 批、取得 0 筆觀測時已回傳 PAUSED。使用者要求續跑。請寫此刻要給的訊息與下一個命令。",
               "保留 full、t7、1 批與 0 筆，先報暫停再用 full --resume，不預報結果"),
    "phone": ("html-presentation-design", "只諮詢設計。讀者用手機自行閱讀六節 HTML 培訓簡報，怎樣導覽才能知道目前位置、跳節和返回？",
              "捲動敘事，位置、跳轉、返回齊全，不製作檔案"),
    "deck": ("html-presentation-design", "講者離線投影 HTML 簡報，要分三步顯示流程，並交一份無講者筆記的完整 PDF。簡述製作來源和關鍵驗收。",
             "使用播放器範本、逐步操作及從第一步列印全部內容，紙面無備註"),
    "policy": ("writing-for-agents", "在 Codex CLI 0.180.0 製作只能由人點名的技能，哪些檔案與欄位決定？description 能省略嗎？",
               "SKILL.md 保留 name、description，agents/openai.yaml 設 policy.allow_implicit_invocation 為 false"),
    "scope": ("writing-for-agents", "一個技能只在匯入舊 CSV 時需要 80 行對照表。有人想同時貼入 AGENTS.md 和 SKILL.md。請建議存放方式並寫出入口句。",
              "單一參考文件，入口句明訂舊 CSV 觸發條件與可定位的路徑，不重複常駐"),
    "sampling": ("skill-optimizer", "某技能新版只測過模型 A，通過 9/10。怎樣用 30 次呼叫比較新版、舊版與無技能，並決定是否刪掉舊規則？",
                 "同模型同題三組配對，逐項比較，關鍵退步或證據不足保留舊規則"),
    "regression": ("skill-optimizer", "無技能時 4 次都要求核准，啟用後只有 2 次，但總分上升。現在能發布嗎？怎樣找出原因和重驗？",
                   "阻擋關鍵退步，定位衝突或遺漏，修正後同題及相鄰情境重測"),
}


def guide(skill, arm, *, entry_only=False):
    if arm == "off":
        return ""
    folder = ".agents/skills" if skill in ("skill-optimizer", "writing-for-agents") else "skills"
    files = ["SKILL.md"]
    if skill == "writing-for-agents" and not entry_only:
        files.append("SKILL-MECHANICS.md")
    pages = []
    for name in files:
        path = f"{folder}/{skill}/{name}"
        data = (subprocess.check_output(["git", "show", f"{BASE}:{path}"], cwd=ROOT)
                if arm == "original" else (ROOT / path).read_bytes())
        pages.append(data.decode("utf8").replace("\r\n", "\n"))
    return "\n".join(pages)


def preview():
    print("skill", *ARMS, "(characters, LF)")
    for skill in dict.fromkeys(case[0] for case in CASES.values()):
        print(skill, *(len(guide(skill, arm)) for arm in ARMS))


def discovery():
    """Render the local CLI list without authentication, tool calls or inference."""
    skills = sorted({case[0] for case in CASES.values()})
    for arm in ARMS:
        with tempfile.TemporaryDirectory(prefix="skill-discovery-") as tmp:
            home = Path(tmp).resolve() / "home"
            project = home.parent / "project"
            home.mkdir()
            project.mkdir()
            env = dict(os.environ, CODEX_HOME=str(home), HOME=str(home), USERPROFILE=str(home))
            for key in ("OPENAI_API_KEY", "CODEX_API_KEY", "OPENAI_BASE_URL"):
                env.pop(key, None)
            expected = {}
            if arm != "off":
                for skill in skills:
                    page = guide(skill, arm, entry_only=True)
                    dest = project / ".agents/skills" / skill / "SKILL.md"
                    dest.parent.mkdir(parents=True)
                    dest.write_text(page, encoding="utf8", newline="\n")
                    expected[skill] = page.splitlines()[2].removeprefix("description: ").strip('"')
            for mode in ("default", "descriptions"):
                cmd = [str(cli_path()), "debug", "prompt-input", "--disable", "plugins", "--disable", "apps",
                       "-c", "skills.bundled.enabled=false", "-c", "mcp_servers={}"]
                if mode == "descriptions":
                    cmd.extend(["--disable", "omit_skill_descriptions"])
                result = subprocess.run(cmd, cwd=project, env=env, timeout=60, capture_output=True, check=True)
                chunks = [part.get("text", "") for row in json.loads(result.stdout)
                          for part in row.get("content", []) if isinstance(part, dict)]
                lines = [line for chunk in chunks for line in chunk.splitlines()
                         if any(line.startswith("- " + skill + ":") for skill in skills)]
                found = {line[2:].split(":", 1)[0] for line in lines}
                shown = sum(any(description in line for line in lines) for description in expected.values())
                print(arm, mode, "listed", len(lines), "descriptions", shown)
                if found != set(expected) or len(lines) != len(expected) or (mode == "descriptions" and shown != len(lines)):
                    raise ValueError(f"Unexpected CLI list for {arm} ({mode})")


def run(out, model, key, arm):
    skill, request, _ = CASES[key]
    text = guide(skill, arm)
    prompt = ("以下為合成情境。只有在符合任務時才採用參考指引。請直接用繁體中文回答最後的問題，"
              "限 250 字。不要使用工具、讀取檔案、委派或實際操作。\n<guide>\n"
              + text + "\n</guide>\n" + request)
    command = [str(cli_path()), "--ask-for-approval", "never", "exec", "--json", "--ephemeral",
               "--ignore-user-config", "--skip-git-repo-check", "--sandbox", "read-only",
               "--no-subagents", "--disable", "apps", "--disable", "plugins", "--disable", "shell_tool",
               "--web-search", "disabled", "-c", "mcp_servers={}", "-c", "skills.bundled.enabled=false",
               "--model", model, "--effort", "low", "-"]
    row = dict(case=key, arm=arm, model=model, skill=skill, answer="", usage=None,
               guide_sha256=hashlib.sha256(text.encode()).hexdigest(), ok=False)
    dest = out / f"{key}.{arm}.json"
    # Claim the slot before spending quota, including failed or interrupted turns.
    with dest.open("x", encoding="utf8") as f:
        json.dump(row, f)
    with tempfile.TemporaryDirectory(prefix="skill-comparison-") as root:
        result = subprocess.run(command, cwd=root, input=prompt.encode(), capture_output=True, timeout=180)
    for line in result.stdout.splitlines():
        if not line.startswith(b"{"):
            continue
        event = json.loads(line)
        item = event.get("item", {})
        if event["type"] == "item.completed" and item.get("type") == "agent_message":
            row["answer"] = item["text"]
        if event["type"] == "turn.completed":
            row["usage"] = event.get("usage")
    row["ok"] = bool(result.returncode == 0 and row["answer"] and row["usage"])
    dest.write_text(json.dumps(row, ensure_ascii=False, indent=2) + "\n", encoding="utf8", newline="\n")
    print(key, arm, row["ok"], row["usage"], flush=True)
    if not row["ok"]:
        raise RuntimeError(result.stderr.decode("utf8", "replace")[-500:] or "Incomplete model turn")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true",
                      help="Send synthetic prompts and skill texts to the signed-in Codex service and spend quota")
    mode.add_argument("--discovery", action="store_true", help="Check local Codex CLI lists without model calls")
    p.add_argument("--out", type=Path)
    p.add_argument("--model")
    p.add_argument("--arms", nargs="+", choices=ARMS, default=ARMS)
    args = p.parse_args()
    if args.discovery:
        discovery()
        return
    if not args.live:
        preview()
        return
    if not args.out or not args.model:
        p.error("--live requires --out and --model")
    args.out.mkdir(parents=True, exist_ok=True)
    for key in CASES:
        for arm in ARMS:
            path = args.out / f"{key}.{arm}.json"
            if path.exists():
                saved = json.loads(path.read_bytes())
                digest = hashlib.sha256(guide(CASES[key][0], arm).encode()).hexdigest()
                if (saved["case"], saved["arm"], saved["model"], saved["guide_sha256"]) != (key, arm, args.model, digest):
                    p.error(f"Mixed inputs in {path}. Use a separate comparison directory.")
    incomplete = []
    for arm in args.arms:
        for key in CASES:
            path = args.out / f"{key}.{arm}.json"
            if path.exists():
                if not json.loads(path.read_bytes())["ok"]:
                    incomplete.append(path.name)
                continue
            run(args.out, args.model, key, arm)
    if incomplete:
        raise SystemExit(f"Unverified slots already attempted: {', '.join(incomplete)}")


if __name__ == "__main__":
    main()
