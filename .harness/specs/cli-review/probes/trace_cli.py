"""Smoke test the release CLI on a disposable, synthetic change from the stock fixture."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

ROOT = next(root for root in Path(__file__).resolve().parents if (root / ".harness/specs/cli-review").is_dir())
SKILL = ROOT / "skills/harness"
sys.path.insert(0, str(SKILL / "tests"))
from test_workflow import Case

case = Case()
case.setUp()
try:
    case.start()
    case.code()
    command = [sys.executable, "-I", "-B", "-X", "utf8", SKILL / "scripts/workflow.py", "trace", "demo"]
    def read(*flags):
        return subprocess.check_output([*command, *flags], cwd=case.root, encoding="utf8")

    full = json.loads(read())
    key = next(iter(full["changes"]))
    change = json.loads(read("--change", key))
    compact = json.loads(read("--change", key, "--compact"))
    assert compact == change and change["change"] == key and change["location"]["path"]
    assert change["candidate"] and "original" in change
    brief = read("--compact", "--format", "markdown", "--write")
    published = (case.work / "TRACEABILITY.md").read_text("utf8")
    assert "## 差異反查" in published and "## 差異反查" not in brief
    assert f"{len(full['changes'])} 段差異" in brief
    header, _, body = published.partition("\n")
    assert header == f"<!-- harness-v7 {sha256(body.encode()).hexdigest()} -->"
    assert read("--format", "markdown") == body
    assert "changes" not in json.loads(read("--compact"))
    print("Verified single-change parity, compact Markdown, full publication and JSON summary")
finally:
    case.doCleanups()
