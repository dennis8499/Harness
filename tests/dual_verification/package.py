"""Create a deterministic, self-contained verification copy using an explicit file list."""

import argparse
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks/dual_verification"))
from bench import DISTRIBUTION, load, sha, verify
from oracle import require


def members():
    manifest = load(DISTRIBUTION / "manifest.json")
    sources = load(ROOT / "benchmarks/dual_verification/baseline.json")
    selected = set(manifest["judges"]) | set(sources["support"])
    selected.update("docs/dual-verification/" + n for n in manifest["files"])
    for skill, release in sources["artifacts"].items():
        selected.update(f"skills/{skill}/{n}" for n in release["source"])
    for version in ("7.0", "8.0"):
        for filename in ("sample/member.py", "sample/schema.sql", "scenarios.json"):
            selected.add(f"docs/example-v{version}/{filename}")
    selected.update(
        {
            "docs/dual-verification/manifest.json",
            "docs/dual-verification.md",
            "docs/dual-verification-checks.json",
            "benchmarks/dual_verification/README.md",
            "benchmarks/verify_code_logic/README.md",
            "tests/dual_verification/test_dual.py",
            "tests/dual_verification/package.py",
            "vscode-extension/package.json",
            "dist/harness-skill-8.0.1.zip",
            "dist/verify-code-logic-2.3.10.zip",
            "README.md",
            "docs/verify-code-logic.md",
        }
    )
    for name in sorted(selected):
        p = ROOT / name
        require(
            p.resolve().is_relative_to(ROOT)
            and p.resolve().relative_to(ROOT).as_posix() == name
            and p.is_file()
            and not p.is_symlink(),
            "nonlocal or missing dependency " + name,
        )
        yield name, p.read_bytes()


def package(path):
    require(
        not path.exists() and not path.is_relative_to(DISTRIBUTION), "choose a new ZIP outside the receipts"
    )
    tests = load(ROOT / "docs/dual-verification-checks.json")
    anchor = tests["manifest_sha256"]
    require(tests["test_program_sha256"] == sha(Path(__file__).with_name("test_dual.py")), "self-test drift")
    require(
        verify(DISTRIBUTION, anchor) == tests["checks"]["clean_copy"]["output"], "published check mismatch"
    )
    payload = dict(members())
    payload["START-HERE.md"] = (
        "# 四階段離線查驗包\n\n"
        "先開啟 [逐項報告](docs/dual-verification.md)。請從可信來源核對整包 SHA-256，再執行下列命令。\n"
        "這份副本可重算收據及執行反向測試。若要重跑完整產品實驗，請使用原專案。\n\n"
        "~~~powershell\n"
        f"python -I -B -X utf8 benchmarks/dual_verification/bench.py verify --anchor {anchor}\n"
        "python -I -B -X utf8 tests/dual_verification/test_dual.py\n"
        "~~~\n"
    ).encode()
    with zipfile.ZipFile(path, "x") as out:
        for name, body in sorted(payload.items()):
            entry = zipfile.ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            out.writestr(entry, body, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(path) as z:
        require(
            len(z.namelist()) == len(payload) and all(z.read(n) == b for n, b in payload.items()),
            "ZIP mismatch",
        )
    print(len(payload), "files", sha(path))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    package(parser.parse_args().out.resolve())
