"""Recreate the 2.3.10 reader alongside a newer skill, without changing either release."""

import argparse
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "docs/dual-verification-offline-v2.zip"
PACKAGE_SHA = "83225ee4ea73090959ab49a469c2431156a651645331dd3d9388b794de95498c"
AI = ROOT / "docs/dual-verification-ai"
AI_SHA = "b6396f56262c98e291636699b969c0a5ec9bfbc6012394eb9d752742a7c1d1bc"
OFFLINE_SHA = "59258f4de6383ade8a9bf62ddda00f6d38f3bc85a603d206e194f225794115cf"


def checked(path, digest):
    payload = path.read_bytes()
    if hashlib.sha256(payload).hexdigest() != digest:
        raise ValueError("Historical release changed: " + path.name)
    return payload


def restore(folder):
    # The fixed, published reader distribution is authenticated before opening.
    # Never load a program from a submitted evidence file.
    with zipfile.ZipFile(io.BytesIO(checked(PACKAGE, PACKAGE_SHA))) as release:
        for name in release.namelist():
            if not name.startswith("docs/dual-verification/"):
                release.extract(name, folder)
    for name in ("dual-verification", "dual-verification-ai"):
        shutil.copytree(ROOT / "docs" / name, folder / "docs" / name, symlinks=True)
    manifest = json.loads(checked(folder / "docs/dual-verification-ai/manifest.json", AI_SHA))
    for name, digest in manifest["source"]["programs"].items():
        dest = folder / name
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_bytes(checked(ROOT / name, digest))
    vsix = "dist/harness-workflow-8.0.1.vsix"
    shutil.copyfile(ROOT / vsix, folder / vsix)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("offline", "ai", "test"))
    parser.add_argument("--host", action="store_true", help="also read the original local review threads")
    parser.add_argument("--thread", help="original Codex thread for --host")
    args = parser.parse_args()
    if args.host and args.action != "ai":
        parser.error("--host requires ai")
    with tempfile.TemporaryDirectory(prefix="harness-2310-") as tmp:
        folder = Path(tmp)
        restore(folder)
        if args.host:
            # The host binds the parent and reviewers to the real checkout.
            sys.path[:0] = [str(ROOT / "tests/dual_verification"), str(ROOT / "benchmarks/dual_verification")]
            from ai_harness import read_host

            if read_host(args.thread) != json.loads((folder / "docs/dual-verification-ai/host-reviews.json").read_bytes()):
                raise ValueError("Original Codex review mismatch")
            print("Original local Codex host matched both archived reviews.", flush=True)
        commands = {
            "offline": [["benchmarks/dual_verification/bench.py", "verify", "--anchor", OFFLINE_SHA]],
            "ai": [["tests/dual_verification/verify_ai.py", "verify", "--anchor", AI_SHA]],
            "test": [["tests/dual_verification/test_dual.py"], ["tests/dual_verification/test_ai.py"]],
        }
        for cmd in commands[args.action]:
            code = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", *cmd], cwd=folder).returncode
            if code:
                return code
    return 0


if __name__ == "__main__":
    sys.exit(main())
