"""Check the packaged CLI against a disposable synthetic work. No real work is modified."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import subprocess
import sys

archive = Path("dist/harness-skill-7.0.7.zip")
real = Path(".harness/specs/cli-review/request.json")
raw = json.loads(real.read_bytes())["request"].strip()
print("SHA-256", sha256(archive.read_bytes()).hexdigest(), flush=True)
with TemporaryDirectory(prefix="cli-regression-") as temp:
    with ZipFile(archive) as package:
        package.extractall(temp)
    skill = Path(temp) / "skills/harness"
    sys.path.insert(0, str(skill / "tests"))
    from test_workflow import Case
    from delivery import journal
    from intake import implementation_instruction
    assert implementation_instruction(real.parent, "request", None) == raw
    assert implementation_instruction(None, "reply", raw) == raw
    print("Original request and reply preserved", flush=True)
    case = Case()
    case.setUp()
    try:
        prepared = case.prepare()
        ready = case.review(prepared)
        assert ready["state"] == "READY" and not ready["can_begin"]
        def cli(op, *args):
            return subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(skill/"scripts/workflow.py"),
                                   op, "demo", "--revision", ready["revision"], *args],
                                  cwd=case.root, capture_output=True, encoding="utf-8", timeout=60)

        events = case.work / "progress.jsonl"
        base = events.read_bytes()
        issue = "請修正不能修改 `intake.py` 的權限問題並補測"
        for text in ("請依照待核准的計畫開始實作", "請依照未經主管核准不得開工的指示修正登入問題",
                     issue + "，但你不能修改檔案", issue + "，這次只允許你列出問題",
                     issue + "，但主管尚未核准對此功能的修改，請等候", "請修正登入問題並只允許列出發現的問題"):
            proc = cli("authorize", "--source", "reply", "--quote", text)
            assert proc.returncode and "缺少明確實作指示" in proc.stdout + proc.stderr, (text, proc)
            assert events.read_bytes() == base
        assert cli("begin").returncode and events.read_bytes() == base
        print("Six holds left the journal unchanged. Start refused.",flush=True)
        proc = cli("authorize", "--source", "reply", "--quote", issue)
        assert proc.returncode == 0 and json.loads(proc.stdout)["can_begin"], proc
        granted = events.read_bytes()
        assert journal(case.work)[-1]["quote"] == issue and granted != base
        proc = cli("authorize", "--source", "reply", "--quote", issue)
        assert proc.returncode == 0 and events.read_bytes() == granted
        proc = cli("begin")
        assert proc.returncode == 0 and json.loads(proc.stdout)["state"] == "STARTED"
        assert journal(case.work)[-1]["request"] == issue
        print("Exact instruction recorded once. Synthetic work started with the same quote.")
    finally:
        case.doCleanups()
