"""Run an isolated VSIX test or a live Codex probe against the 8.0.1 candidate."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests/v8"))
import codex_live

SKILL = ROOT / "dist/harness-skill-8.0.1.zip"
DIGEST = "f3034f957812c3a703425d566b82f7f4e38a9d66c59e66c1ae89566251c34b9f"
SMOKE = ("vscode-extension/test/host.js", "vscode-extension/test/smoke.py")


def editor(out):
    started = codex_live.now()
    files = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in SMOKE}
    proc = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", SMOKE[1]],
                          cwd=ROOT, stdout=subprocess.PIPE, timeout=1020, check=True)
    text = proc.stdout.decode("utf8")
    receipt = dict(started=started, finished=codex_live.now(), exit=proc.returncode,
                   result=json.loads(text[text.index("{"):]), files=files)
    with out.open("x", encoding="utf8", newline="\n") as f:
        json.dump(receipt, f, ensure_ascii=False, indent=2)
        f.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["editor", "status", "transfer"], required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--capture", type=Path, help="Optional transfer exercise archive")
    args = parser.parse_args()
    if args.out.exists() or (args.capture and args.mode != "transfer"):
        parser.error("Use a new output file and only capture transfer exercises")
    if args.mode == "editor":
        sys.exit(editor(args.out))
    # The historical probe checks this digest before extraction. Its child process
    # only serves the newly extracted test project, it does not load an archive.
    codex_live.ZIP, codex_live.DIGEST = SKILL, DIGEST
    sys.exit(codex_live.run(args.out, args.mode, args.capture))
