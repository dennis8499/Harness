"""Execute the unmodified public CLI with the exact distribution's source tree."""
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "docs/acceptance-v8/automated"


from functools import lru_cache
import atexit


@lru_cache(maxsize=1)
def setup():
    tmp = TemporaryDirectory()
    atexit.register(tmp.cleanup)
    root = Path(tmp.name)
    shutil.copytree(ROOT / "tests", root / "tests")
    for release in ("example-v7.0", "example-v8.0"):
        shutil.copytree(ROOT / "docs" / release, root / "docs" / release)
    bundle = Path("dist/harness-skill-8.0.0.zip")
    (root / "dist").mkdir()
    shutil.copyfile(ROOT / bundle, root / bundle)
    if hashlib.sha256((root / bundle).read_bytes()).hexdigest() != "6d16fdf282a33d0f29362de76a67ea502604b2969cdad725cc2d78d9176bbc4b":
        raise ValueError("Unexpected reference package")
    with ZipFile(root / bundle) as package:
        package.extractall(root)
    return root


def run(folder):
    root = setup()
    return subprocess.run(
        [sys.executable, "-I", "-B", "-X", "utf8", root / "tests/v8/check_receipts.py",
         "--automated", folder], capture_output=True, encoding="utf8", cwd=root, timeout=30)


if __name__ == "__main__":
    proc = run(DATA)
    print(proc.stdout, end="")
    print(proc.stderr, file=sys.stderr, end="")
    raise SystemExit(proc.returncode)
