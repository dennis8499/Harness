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
ARCHIVE = ROOT / "dist" / f"{NAME}-2.0.0.zip"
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
                    dest = (path.parent/link).resolve()
                    check(dest.is_relative_to(SKILL) and dest.is_file(), f"broken link {link}")
        if path.suffix == ".py":
            compile(path.read_bytes(), str(path), "exec")
        check(not {"obj","bin","node_modules",".venv"} & set(Path(rel).parts), f"unexpected artifact {rel}")
        paths[NAME+"/"+rel] = path.read_bytes()
    return paths


def checksum():
    return hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() + "  " + ARCHIVE.name + "\n"


def build():
    contents = files()
    ARCHIVE.parent.mkdir(exist_ok=True)
    with ZipFile(ARCHIVE, "w") as z:
        for name, data in contents.items():
            z.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED, compresslevel=9)
    SUM.write_text(checksum(), encoding="ascii", newline="\n")


def verify(smoke):
    expected = files()
    check(SUM.read_text("ascii") == checksum(), "checksum mismatch")
    with ZipFile(ARCHIVE) as z:
        check(z.namelist() == list(expected) and z.testzip() is None, "zip mismatch")
        for name, data in expected.items():
            check(z.read(name) == data, f"changed file {name}")
        print(checksum().strip(), flush=True)
        if not smoke:
            return
        with tempfile.TemporaryDirectory(prefix="verify-standalone-") as tmp:
            base = Path(tmp).resolve()
            z.extractall(base)
            project = base/"empty"
            project.mkdir()
            subprocess.run([*PY, base/NAME/"scripts/install.py", "--target", project], check=True, cwd=base)
            installed = project/".agents"/"skills"/NAME
            check(manifest(installed) == manifest(SKILL), "incomplete installation")
            for verb, code in (("scan", 0), ("run", 1), ("status", 1), ("replay", 0)):
                result = subprocess.run([*PY, "scripts/logic.py", verb, "--root", "assets/demo/project",
                                         "--checks", "assets/demo/checks", "--work", base/"results"],
                                        cwd=installed, capture_output=True, timeout=240, encoding="utf-8")
                check(result.returncode == code, result.stdout + result.stderr)
                output = json.loads(result.stdout)
                if verb in ("run", "status"):
                    check(output["counts"] == {"CONFIRMED":2,"QUESTION":1,"GAP":3,"MATCH":1}, output)
                if verb == "replay":
                    check(output["state"] == "REPRODUCED" and len(output["results"]) == 4, output)
                print(verb, output["state"], flush=True)
            for action, expected_code in [(["full"],1),(["coverage"],1),(["replay","--full","--check","discount"],0)]:
                result=subprocess.run([*PY,"scripts/logic.py",*action,"--root","assets/full","--work",base/"whole"],
                                      cwd=installed,capture_output=True,timeout=480,encoding="utf-8")
                check(result.returncode==expected_code,result.stdout+result.stderr)
                output=json.loads(result.stdout)
                if action[0]!="replay":
                    check(output["counts"].get("CONFIRMED")==2,output)
                    for key,n in (("functions",7),("branches",16),("paths",16),("flows",5),("rules",7)):
                        check(output["metrics"][key]==dict(hit=n,total=n),output)
                    check(output["metrics"]["mutation"]==dict(hit=0,total=1),output)
                else:
                    check(output["state"]=="REPRODUCED",output)
                print(" ".join(action),output["state"],flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    arguments = parser.parse_args()
    if not arguments.check:
        build()
    verify(arguments.smoke)
