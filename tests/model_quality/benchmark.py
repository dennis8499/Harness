"""Opt-in Codex trials. No gold labels, executable tools or other responses in model context."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fixtures
from fixtures import GOLD, HERE, MODELS, ROOT, SKILLS, candidates, digest, encode, packet, read, save, skill_text
from live_skill_dialogue import cli_path
from rubric import RUBRIC, outlines

FLAGS = ["--ask-for-approval", "never", "exec", "--ephemeral", "--json", "--ignore-user-config",
         "--sandbox", "read-only", "--skip-git-repo-check", "--no-read-memories",
         "--no-subagents", "--disable", "multi_agent", "--disable", "plugins", "--disable", "apps",
         "--disable", "shell_tool", "--web-search", "disabled", "-c", "mcp_servers={}", "--effort", "max"]
TIMEOUT = 600


def schedule():
    for repeat in (1, 2):
        for n, key in enumerate(GOLD):
            for model in (MODELS if (repeat+n) % 2 else reversed(MODELS)):
                yield f"{key}-{repeat}-{model}", key, repeat, model


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def expected_packets(skills, data):
    """Reproduce the original prompts without changing the sealed fixture generator."""
    packets = {}
    for prefix, name in SKILLS.items():
        keys = [key for key in GOLD if key.startswith(prefix)]
        path = f"skills/{name}/SKILL.md"
        if sha(ROOT / path) == skills[name]:
            packets.update({key: packet(key, data[key]) for key in keys})
            continue
        sources = {
            "harness": "dist/harness-skill-7.0.0.zip",
            "verify-code-logic": "docs/verify-code-logic-benchmark/2.3.5/evidence.zip",
        }
        if name not in sources:
            raise ValueError("技能版本不符")
        # Read only the exact Markdown covered by the frozen trial manifest.
        with zipfile.ZipFile(ROOT / sources[name]) as archive:
            original = zipfile.Path(archive)
            if sha(original / path) != skills[name]:
                raise ValueError("技能版本不符")
            with patch.object(fixtures, "ROOT", original):
                packets.update({key: packet(key, data[key]) for key in keys})
    return packets


def freeze(out, tasks, cli):
    forms = {k: packet(k, v) for k, v in tasks.items()}
    payload = dict(schema=1, models=list(MODELS), efforts=["max"], rounds=2, timeout=TIMEOUT,
                   cli=subprocess.check_output([cli, "--version"], encoding="utf8").strip(),
                   flags=FLAGS, skills={n: sha(ROOT/"skills"/n/"SKILL.md") for n in SKILLS.values()},
                   files={p: sha(HERE/p) for p in ("fixtures.py", "rubric.py")},
                   inputs={k: digest(v) for k, v in forms.items()}, gold=GOLD, rubric=RUBRIC,
                   schedule=[job[0] for job in schedule()])
    path = out/"manifest.json"
    if path.exists():
        if read(path) != payload or read(out/"inputs.json") != forms:
            raise ValueError("題目、版本或規則已改變。不可混合不同實驗。")
    else:
        if out.exists() and any(out.iterdir()):
            raise ValueError("請使用空的輸出目錄")
        save(out/"inputs.json", forms)
        save(path, payload)
    return forms


def collect(stdout):
    answers, meta = [], {}
    for line in stdout.splitlines():
        if not line.startswith(b"{"):
            continue
        e = json.loads(line)
        if e["type"] == "thread.started":
            if "thread_id" in e:
                meta["thread_sha256"] = digest(e["thread_id"])
            for k in ("model", "reasoning_effort"):
                if e.get(k):
                    meta[k+"_reported"] = e[k]
        if e["type"] == "turn.completed":
            meta["usage"] = e.get("usage")
        if e["type"] == "item.completed":
            item = e["item"]
            if item["type"] == "agent_message":
                answers.append(item["text"])
            elif item["type"].endswith(("tool_call", "execution")):
                meta["unexpected_tool"] = True
    if answers:
        meta["response"] = answers[-1]
    return meta


def run(cli, out, forms, tasks, job):
    token, key, repeat, model = job
    path = out/"runs"/(token+".json")
    path.parent.mkdir(parents=True, exist_ok=True)
    row = dict(id=token, key=key, repeat=repeat, model=model, effort="max", packet=digest(forms[key]),
               status="STARTED", started=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    # Reserve before spawning. Restarts must never spend another turn on an existing slot.
    with path.open("x", encoding="utf8") as f:
        f.write(encode(row))
    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="blind-") as temp:
        folder = Path(temp).resolve()
        save(folder/"response.json", forms[key]["schema"])
        name = SKILLS[key[0]]
        entry = folder/".agents"/"skills"/name/"SKILL.md"
        entry.parent.mkdir(parents=True)
        entry.write_bytes((skill_text(name)+"\n").encode())
        options = [f'{{name="{s}",enabled=false}}' for s in (*SKILLS.values(), "verify-requirements")]
        options.append('{path='+json.dumps(str(entry))+',enabled=true}')
        cmd = [str(cli), *FLAGS, "-c", "skills.config=["+",".join(options)+"]",
               "--model", model, "--output-schema", "response.json", "-"]
        try:
            p = subprocess.run(cmd, cwd=folder, input=forms[key]["prompt"].encode(),
                               capture_output=True, timeout=TIMEOUT)
            row.update(exit_code=p.returncode, **collect(p.stdout))
            if p.returncode or not row.get("usage") or "response" not in row:
                row["status"] = "CLI_ERROR"
                # Only print a short diagnostic locally. Do not save process logs to the report.
                print(token, "CLI error", p.returncode, p.stderr.decode("utf8", "replace")[-280:], flush=True)
            elif (row.get("unexpected_tool") or row.get("model_reported", model) != model
                  or row.get("reasoning_effort_reported", "max") != "max"):
                row["status"] = "PROTOCOL_ERROR"
            else:
                answer = json.loads(row["response"])
                outlines(key, tasks[key], answer)
                row.update(status="OK", answer=answer)
                del row["response"]
        except subprocess.TimeoutExpired:
            row["status"] = "TIMEOUT"
        except OSError:
            row["status"] = "CLI_ERROR"
        except (ValueError, KeyError, TypeError) as exc:
            row.update(status="INVALID", detail=str(exc)[:160])
    row["seconds"] = round(time.monotonic()-start, 2)
    save(path, row)
    print(token, row["status"], row["seconds"], row.get("usage", {}), flush=True)
    return row["status"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--live", action="store_true", help="Spend quota on up to 48 new independent sessions")
    parser.add_argument("--limit", type=int, default=48, help="Cap additional sessions in this invocation")
    parser.add_argument("--workers", type=int, default=2, choices=(1, 2, 3, 4))
    args = parser.parse_args()
    cli, tasks = cli_path(), candidates()
    out = args.out.resolve()
    forms = freeze(out, tasks, cli)
    pending = [j for j in schedule() if not (out/"runs"/(j[0]+".json")).exists()]
    print("Manifest", sha(out/"manifest.json"), "remaining", len(pending), flush=True)
    if not args.live:
        return
    pending = pending[:max(0, args.limit)]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for i in range(0, len(pending), args.workers):
            batch = pending[i:i+args.workers]
            states = list(pool.map(lambda j: run(cli, out, forms, tasks, j), batch))
            if any(x in ("CLI_ERROR", "PROTOCOL_ERROR", "TIMEOUT") for x in states):
                raise SystemExit("Paused after a provider/transport failure. Existing turns are never retried.")


if __name__ == "__main__":
    main()
