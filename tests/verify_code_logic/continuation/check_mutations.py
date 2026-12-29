"""Run the actual inventory regression suite against four disposable transfer mutations."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile


def require(value, reason):
    if not value:
        raise ValueError(reason)


def replay(root, report):
    index = json.loads((report / "inventory.json").read_bytes())
    image = json.loads((report / "environment.json").read_bytes())["images"]["py"]
    require(re.fullmatch("python@sha256:[a-f0-9]{64}", image), "unlocked image")
    test = "tests/verify_code_logic/test_harness_inventory.py"
    source = "skills/harness/assets/model-template.py"
    variants = [
        ("baseline", None, None), ("boundary", "if n > a:", "if n >= a:"),
        ("wrong_destination", "return [a - n, b + n]", "return [a - n, b - n]"),
        ("partial", "return [a, b]", "return [0, b + a]"),
        ("lost", "return [a - n, b + n]", "return [a - n, b]")
    ]
    results = []
    with tempfile.TemporaryDirectory(prefix="negative-inventory-") as tmp:
        folder = Path(tmp).resolve()
        for name in (source, "skills/harness/assets/retry/stock.py", "skills/harness/assets/retry/mutants.py", test):
            raw = (root / name).read_bytes()
            if name != test:
                require(hashlib.sha256(raw).hexdigest() == index["files"][name]["sha256"], name)
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).write_bytes(raw)
        text = (folder / source).read_text("utf8")
        for label, before, after in variants:
            if before:
                require(text.count(before) == 1, "unsupported source")
                (folder / source).write_text(text.replace(before, after), encoding="utf8", newline="\n")
            cmd = ["docker", "run", "--rm", "--network=none", "--pull=never", "--read-only",
                   "--user=65534:65534", "--pids-limit=96", "--memory=512m", "--cap-drop=ALL",
                   "--security-opt=no-new-privileges", "--tmpfs", "/tmp:rw,size=64m,mode=1777",
                   "--mount", f"type=bind,src={folder},dst=/input,readonly", "-w", "/input",
                   image, "python", "-I", "-B", "-X", "utf8", test, "-v"]
            p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf8", timeout=150)
            failures = p.stderr.count("FAIL:")
            require("Ran 4 tests" in p.stderr and "ERROR" not in p.stderr, "incomplete suite")
            require((before is None and p.returncode == 0 and failures == 0) or
                    (before and p.returncode == 1 and failures > 0), "incorrect outcome " + label)
            results.append(dict(case=label, exit=p.returncode, failures=failures))
    return results


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, required=True)
    cli.add_argument("--report", type=Path, required=True)
    args = cli.parse_args()
    print(json.dumps(replay(args.root, args.report)))
