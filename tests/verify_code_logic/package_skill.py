"""Build or verify the standalone ZIP and exercise it outside this checkout."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[2]
NAME = "verify-code-logic"
SKILL = ROOT / "skills" / NAME
ARCHIVE = ROOT / "dist" / f"{NAME}-2.3.12.zip"
SUM = ARCHIVE.with_suffix(".sha256")
PY = [sys.executable, "-I", "-B", "-X", "utf8"]
sys.path.insert(0, str(SKILL / "scripts"))
from install import manifest


def check(ok, message):
    if not ok:
        raise ValueError(message)


def files():
    paths = {}
    for rel in manifest(SKILL):
        path = SKILL / rel
        if path.suffix == ".md":
            for link in re.findall(r"\]\(([^)]+)\)", path.read_text("utf-8")):
                if "://" not in link:
                    dest = (path.parent / link).resolve()
                    check(dest.is_relative_to(SKILL) and dest.is_file(), f"broken link {link}")
        if path.suffix == ".py":
            compile(path.read_bytes(), str(path), "exec")
        check(
            not {"obj", "bin", "node_modules", ".venv"} & set(Path(rel).parts),
            f"unexpected artifact {rel}",
        )
        paths[NAME + "/" + rel] = path.read_bytes()
    return paths


def checksum(archive):
    return hashlib.sha256(archive.read_bytes()).hexdigest() + "  " + archive.name + "\n"


def check_history(directory):
    """Verify older ZIPs against their own sidecars, not today's source tree."""
    archives = set(directory.glob(f"{NAME}-*.zip")) - {directory / ARCHIVE.name}
    sums = set(directory.glob(f"{NAME}-*.sha256")) - {directory / SUM.name}
    unmatched = {p.with_suffix(".sha256") for p in archives} ^ sums
    check(not unmatched, f"unpaired archives/checksums: {sorted(p.name for p in unmatched)}")
    for archive in sorted(archives):
        check(archive.with_suffix(".sha256").read_text("ascii") == checksum(archive),
              f"checksum mismatch: {archive.name}")
        with ZipFile(archive) as z:
            check(len(z.namelist()) == len(set(z.namelist())) and z.testzip() is None,
                  f"invalid ZIP: {archive.name}")
    print(f"{len(archives)} historical archives verified", flush=True)


def build():
    contents = files()
    ARCHIVE.parent.mkdir(exist_ok=True)
    with ZipFile(ARCHIVE, "w") as z:
        for name, data in contents.items():
            z.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED, compresslevel=9)
    SUM.write_text(checksum(ARCHIVE), encoding="ascii", newline="\n")


def upgrade_smoke(base: Path):
    old = ARCHIVE.with_name("verify-code-logic-2.2.0.zip")
    check(
        hashlib.sha256(old.read_bytes()).hexdigest()
        == "99b9113228c4f1aba9077df9b4d6a3d322af5596c74c461db6cab58ef519c670",
        "unexpected 2.2 archive",
    )
    project = base / "upgrade"
    project.mkdir()
    with ZipFile(old) as z:
        z.extractall(base / "old")

    def install(version, code):
        proc = subprocess.run(
            [*PY, version / NAME / "scripts/install.py", "--target", project],
            cwd=base,
            encoding="utf8",
            capture_output=True,
            timeout=60,
        )
        check(proc.returncode == code, proc.stderr)
        return json.loads(proc.stdout) if code == 0 else proc.stderr

    before = install(base / "old", 0)
    installed = Path(before["destination"])
    baseline = manifest(installed)
    updated = install(base, 0)
    check(
        updated["action"] == "update" and manifest(Path(updated["backup"])) == baseline, "upgrade backup"
    )
    check(
        manifest(installed) == manifest(SKILL) and install(base, 0)["action"] == "current",
        "upgrade content",
    )
    (installed / "custom.md").write_text("keep my file", encoding="utf8")
    customized = manifest(installed)
    check(
        "自訂" in install(base, 1) and manifest(installed) == customized, "customized install overwritten"
    )
    print("2.2 upgrade, backup, idempotence and custom file protection OK", flush=True)


def verify(smoke):
    expected = files()
    receipt = checksum(ARCHIVE)
    check(SUM.read_text("ascii") == receipt, "checksum mismatch")
    with ZipFile(ARCHIVE) as z:
        # Path ordering differs by OS. Sort strings on both sides, retaining duplicates.
        check(sorted(z.namelist()) == sorted(expected) and z.testzip() is None, "zip mismatch")
        for name, data in expected.items():
            check(z.read(name) == data, f"changed file {name}")
        print(receipt.strip(), flush=True)
        if not smoke:
            return
        with tempfile.TemporaryDirectory(prefix="verify-standalone-") as tmp:
            base = Path(tmp).resolve()
            z.extractall(base)
            upgrade_smoke(base)
            project = base / "empty"
            project.mkdir()
            subprocess.run(
                [*PY, base / NAME / "scripts/install.py", "--target", project], check=True, cwd=base
            )
            installed = project / ".agents" / "skills" / NAME
            check(manifest(installed) == manifest(SKILL), "incomplete installation")
            for verb, code in (
                ("scan", 0),
                ("run --preflight", 0),
                ("run", 1),
                ("status", 1),
                ("replay", 0),
            ):
                result = subprocess.run(
                    [
                        *PY,
                        "scripts/logic.py",
                        *verb.split(),
                        "--root",
                        "assets/demo/project",
                        "--checks",
                        "assets/demo/checks",
                        "--work",
                        base / "results",
                    ],
                    cwd=installed,
                    capture_output=True,
                    timeout=240,
                    encoding="utf-8",
                )
                check(result.returncode == code, result.stdout + result.stderr)
                output = json.loads(result.stdout)
                if verb == "run --preflight":
                    check(
                        output["state"] == "READY" and not (base / "results/latest.json").exists(), output
                    )
                if verb in ("run", "status"):
                    check(
                        output["counts"] == {"CONFIRMED": 2, "QUESTION": 1, "GAP": 3, "MATCH": 1}, output
                    )
                if verb == "replay":
                    check(output["state"] == "REPRODUCED" and len(output["results"]) == 4, output)
                print(verb, output["state"], flush=True)
            for action, expected_code in [
                (["full", "--max-batches", "2"], 2),
                (["full", "--resume"], 1),
                (["coverage", "--hotspots", "--blockers"], 1),
                (["paths", "--check", "discount", "--group", "path", "--limit", "1"], 0),
                (["paths", "--check", "checkout", "--group", "flow", "--limit", "1"], 0),
                (["replay", "--full", "--check", "discount"], 0),
            ]:
                result = subprocess.run(
                    [*PY, "scripts/logic.py", *action, "--root", "assets/full", "--work", base / "whole"],
                    cwd=installed,
                    capture_output=True,
                    timeout=480,
                    encoding="utf-8",
                )
                check(result.returncode == expected_code, result.stdout + result.stderr)
                output = json.loads(result.stdout)
                if action[0] == "paths":
                    check(len(output["rows"]) == 1 and output["next_cursor"], output)
                    print("paths", output["group"], output["rows"][0]["state"], flush=True)
                    continue
                if action[0] == "coverage":
                    check(
                        len(output["assessments"]) == 4 and output["blockers"][0]["state"] == "CONFIRMED",
                        "missing assessments",
                    )
                if "--max-batches" in action:
                    check(output["state"] == "PAUSED" and output["processed"] > 0, output)
                    run_id = output["run"]
                elif action[0] != "replay":
                    check(output["run"] == run_id and output["complete"], output)
                    check(output["counts"].get("CONFIRMED") == 2, output)
                    for key, n in (
                        ("functions", 7),
                        ("branches", 16),
                        ("paths", 16),
                        ("flows", 5),
                        ("rules", 7),
                    ):
                        check(output["metrics"][key] == dict(hit=n, total=n), output)
                    check(output["metrics"]["mutation"] == dict(hit=0, total=1), output)
                else:
                    check(output["state"] == "REPRODUCED", output)
                print(" ".join(action), output["state"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    arguments = parser.parse_args()
    if arguments.check:
        check_history(ARCHIVE.parent)
    else:
        build()
    verify(arguments.smoke)
