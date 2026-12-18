"""Check the distribution, old-work protections, and Markdown links using only local artifacts."""
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT/"dist"
SKILL = ROOT/"skills/harness"
PY = [sys.executable, "-I", "-B", "-X", "utf8"]


def snapshot(folder):
    return {p.relative_to(folder).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for p in folder.rglob("*") if p.is_file()}


def check_archives():
    files = {p.name:p for p in DIST.glob("harness-*") if p.suffix in (".vsix",".zip")}
    sums = (DIST/"SHA256SUMS.txt").read_text(encoding="ascii").splitlines()
    assert sums == [f"{hashlib.sha256(files[n].read_bytes()).hexdigest()}  {n}" for n in sorted(files)]
    for file in files.values():
        with ZipFile(file) as z:
            assert not z.testzip() and len(set(z.namelist())) == len(z.namelist()),file
    with ZipFile(DIST/"harness-skill-4.0.0.zip") as z, ZipFile(DIST/"harness-workflow-4.0.0.vsix") as ext:
        source = {p.relative_to(ROOT).as_posix() for p in SKILL.rglob("*") if p.is_file()
                  and "__pycache__" not in p.parts and p.suffix != ".pyc" and p.name != ".harness-install.json"}
        assert source == set(z.namelist()) == {p[10:] for p in ext.namelist() if p.startswith("extension/skills/")}
        for path in source:
            assert z.read(path) == ext.read("extension/"+path) == (ROOT/path).read_bytes(),path
        for name in ("package.json","extension.js","runner.js","README.md"):
            assert ext.read("extension/"+name.lower()) == (ROOT/"vscode-extension"/name).read_bytes(),name
    print(f"{len(files)} artifacts verified, {len(source)} identical Skill files",flush=True)


def check_links():
    total = 0
    for p in [ROOT/"README.md",ROOT/"docs/verification-v4.md",*(ROOT/"docs/example-v4").rglob("*.md"),*SKILL.rglob("*.md")]:
        for link in re.findall(r"\[[^\]\n]*\]\(([^)\n]+)\)",p.read_text("utf-8-sig")):
            name = link.split("#",1)[0]
            if not name or ":" in name or "{" in name or "<" in name:
                continue
            # Template links are relative to the work where the document is rendered.
            base = ROOT/"docs/example-v4" if p == SKILL/"assets/development-spec.md" else p.parent
            assert (base/name).exists(), (p.name,name)
            total += 1
    print(f"{total} links resolved",flush=True)


def check_legacy():
    with tempfile.TemporaryDirectory(prefix="harness-v4-legacy-") as folder:
        base = Path(folder)
        with ZipFile(DIST/"harness-skill-4.0.0.zip") as z:
            z.extractall(base/"current")
        scripts = base/"current/skills/harness/scripts"
        for version in ("1.0.0","2.0.0","3.0.0","3.2.0"):
            project = base/version
            project.mkdir()
            if version == "3.2.0":
                with ZipFile(DIST/"harness-skill-3.2.0.zip") as z:
                    z.extractall(base/"previous")
                subprocess.run([*PY,base/"previous/skills/harness/scripts/workflow.py","member-example","demo"],
                               cwd=project,capture_output=True,check=True)
            else:
                with ZipFile(DIST/f"harness-example-{version}.zip") as z:
                    z.extractall(project)
            work, = (project/"docs/specs").iterdir()
            key = work.name
            before = snapshot(project)
            for script,args in [("workflow.py",["status",key]), ("workflow.py",["plan",key]),
                                ("workflow.py",["trace",key,"--write"]), ("workflow.py",["test",key]),
                                ("workflow.py",["begin",key,"--revision","obsolete"]),
                                ("bootstrap.py",[str(work)]), ("verify.py",[str(work)])]:
                result = subprocess.run([*PY,scripts/script,*args],cwd=project,capture_output=True,timeout=20)
                assert result.returncode == 2 and b"v4" in result.stdout+result.stderr, (version,script,args,result)
                assert before == snapshot(project), (version,script,args)
            print(version,len(before),"files unchanged across 7 refusals",flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    check_archives()
    check_legacy()
    check_links()
