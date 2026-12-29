"""Verify byte-for-byte transport into fresh offline Python containers, without running the project."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time


CHECK = """
from pathlib import Path
import sys, json, hashlib
want = json.load(sys.stdin)
seen = {p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('.').rglob('*') if p.is_file()}
print(json.dumps(dict(files=len(seen), equal=seen==want)))
sys.exit(0 if seen==want else 1)
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--scripts", type=Path, default=Path(__file__).resolve().parents[2] /
                        "skills/verify-code-logic/scripts")
    parser.add_argument("--timeout", type=int, default=150)
    args = parser.parse_args()
    sys.path.insert(0, str(args.scripts.resolve(strict=True)))
    from catalog import digest, local, read, require
    from product import ISOLATION, invoke

    root = args.root.resolve(strict=True)
    index = read(args.inventory)
    files = {p: v["sha256"] for p, v in index["files"].items()}
    require(files, "empty inventory")
    ISOLATION.set("docker")
    failed = False
    for run in (1, 2):
        with tempfile.TemporaryDirectory(prefix="vcl-copy-") as temp:
            replica = Path(temp).resolve()
            for name, expected in files.items():
                data = local(root, name).read_bytes()
                require(digest(data) == expected, "input drift: " + name)
                output = local(replica, name)
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_bytes(data)
            start = time.perf_counter()
            try:
                result = invoke(["{python}", "-I", "-B", "-c", CHECK], replica, args.timeout, files)
                observed = json.loads(result.stdout) if result.stdout.strip() else {}
                passed = result.returncode == 0 and observed == dict(equal=True, files=len(files))
                status = "PASS" if passed else "FAIL"
                if not passed:
                    print(result.stderr[-600:], file=sys.stderr)
            except subprocess.TimeoutExpired:
                status = "TIMEOUT"
            failed |= status != "PASS"
            print(json.dumps(dict(run=run, expected=len(files), revision=index["revision"], state=status,
                                  seconds=round(time.perf_counter() - start, 3))), flush=True)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
