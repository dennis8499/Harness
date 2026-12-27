"""Recheck a historical Harness gate in a disposable local clone, leaving the checkout untouched."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def restore_endings(root, commit):
    # Git normalized these pre-existing files before this review. The snapshot
    # was taken over the actual working bytes, including mixed line endings.
    for name, rule in json.loads((HERE / "line-endings.json").read_bytes()).items():
        path = (root / name).resolve()
        if not path.is_relative_to(root) or git("rev-parse", f"{commit}:{name}").decode().strip() != rule["git"]:
            raise ValueError(f"Unexpected source for {name}")
        lines = path.read_bytes().split(b"\n")
        exceptions = set(rule["flip"])
        for i in range(1, len(lines)):
            if rule["crlf"] != (i in exceptions):
                lines[i - 1] += b"\r"
        path.write_bytes(b"\n".join(lines))


def replay(work, commit):
    if not re.fullmatch("[a-z][a-z0-9-]*", work):
        raise ValueError("Expected a work name")
    if not commit:
        journal = f".harness/specs/{work}/progress.jsonl"
        commit = git("log", "-1", "--format=%H", "--", journal).decode().strip()
    if not re.fullmatch("[0-9a-f]{7,40}", commit):
        raise ValueError("Use a local commit ID with the complete work record")
    with TemporaryDirectory() as temp:
        root = Path(temp).resolve() / "review"
        git("clone", "--local", "--no-hardlinks", "--no-checkout", "--quiet", str(ROOT), str(root))
        subprocess.run(["git", "-C", str(root), "-c", "core.autocrlf=false", "-c", "core.longpaths=true",
                        "checkout", "--quiet", "--detach", commit], check=True)
        restore_endings(root, commit)
        scripts = root / "skills/harness/scripts"
        env = dict(os.environ, LOCALAPPDATA=str(root.parent / "local"))
        if work == "cli-review":
            # The original checksum list was a CRLF working copy. These exact
            # bytes match both the recorded digest and the original local cache.
            original_list = git("show", "55ffdbea3d5af047a707d70ecb628c0c3f6d31fd:dist/SHA256SUMS.txt").replace(b"\n", b"\r\n")
            recorded = "b22c8044792eea0557d708fc37f140f37a82e81b6bb54222f4948d4fdc4a7875"
            if sha256(original_list).hexdigest() != recorded:
                raise ValueError("Original 7.0.6 checksums unavailable")
            location = root / ".harness/specs" / work
            cache = Path(env["LOCALAPPDATA"]) / "Harness/v7" / sha256(str(location).encode()).hexdigest()
            cache.mkdir(parents=True)
            (cache / recorded).write_bytes(original_list)
            tools = root.parent / "tools"
            with ZipFile(root / "dist/harness-skill-7.0.6.zip") as skill:
                skill.extractall(tools)
            patch = root / ".harness/specs/cli-review/runner.patch"
            subprocess.run(["git", "-c", "core.autocrlf=false", "apply", "--unidiff-zero", str(patch)],
                           cwd=tools, check=True)
            scripts = tools / "skills/harness/scripts"
            original = "ea9e0d19429db716bd545406fc473681a533e534362c43db4e10be3bbe8474fa"
            if sha256((scripts / "intake.py").read_bytes()).hexdigest() != original:
                raise ValueError("The frozen runner differs from the original")
        print(work, commit, flush=True)
        cmd = [sys.executable, "-I", "-B", "-X", "utf8", str(scripts / "workflow.py")]
        subprocess.run([*cmd, "gate", work, "--target", "complete"], cwd=root, env=env, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", nargs="?", default="cli-review")
    parser.add_argument("--commit", help="Local Git commit ID. Default is the most recent change to this work's journal.")
    args = parser.parse_args()
    replay(args.work, args.commit)
