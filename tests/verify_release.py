"""Verify current Harness packages, installation, built-in examples and local links."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
EXT = ROOT / "vscode-extension"
VERSION = json.loads((EXT / "package.json").read_bytes())["version"]
SKILL = ROOT / "skills/harness"
ZIP = f"harness-skill-{VERSION}.zip"
VSIX = f"harness-workflow-{VERSION}.vsix"
PY = [sys.executable, "-I", "-B", "-X", "utf8"]


def payloads():
    """Map archive entries to sources. VSCE itself supplies the two XML manifests."""
    source = {p.relative_to(ROOT).as_posix(): p for p in SKILL.rglob("*") if p.is_file()
              and "__pycache__" not in p.parts and p.suffix != ".pyc" and p.name != ".harness-install.json"}
    payload = {"extension/" + name: path for name, path in source.items()}
    for name in ("package.json", "extension.js", "runner.js", "README.md"):
        payload["extension/" + name.lower()] = EXT / name
    for path in (EXT / "media").rglob("*"):
        if path.is_file():
            payload["extension/" + path.relative_to(EXT).as_posix()] = path
    return {ZIP: (source, set()), VSIX: (payload, {"extension.vsixmanifest", "[Content_Types].xml"})}


def check_archives():
    packages = payloads()
    expected = []
    for name in packages:
        path = DIST / name
        assert path.is_file(), f"Missing {name}. Run vscode-extension/build.py first."
        expected.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {name}")
    assert (DIST / "SHA256SUMS.txt").read_text("ascii").splitlines() == expected, "SHA256SUMS.txt differs"

    for name, (files, extra) in packages.items():
        with ZipFile(DIST / name) as bundle:
            members = bundle.namelist()
            assert len(members) == len(set(members)) and not bundle.testzip(), name
            difference = set(members) ^ (files.keys() | extra)
            assert not difference, sorted(difference)
            for entry, path in files.items():
                assert bundle.read(entry) == path.read_bytes(), entry
    print("ZIP and VSIX match the skill and extension sources")


def check_links():
    pages = [ROOT / "README.md", EXT / "README.md"]
    for folder in (ROOT / "skills", ROOT / ".agents/skills"):
        pages.extend(folder.rglob("*.md"))
    # These three reports are written in the target work directory at verification time.
    generated = {"verification/results.json", "verification/counterexamples.json", "verification/ledger.json"}
    for page in pages:
        for link in re.findall(r"\[[^\]\n]*\]\(([^)\n]+)\)", page.read_text("utf-8-sig")):
            name = link.split("#", 1)[0]
            if not name or "://" in name:
                continue
            if page == SKILL / "assets/development-spec.md" and name in generated:
                continue
            target = (page.parent / name).resolve()
            assert target.exists() and target.is_relative_to(ROOT), (page, link)
            if page.name == "SKILL.md":
                assert target.is_relative_to(page.parent) and target.is_file(), (page, link)
    print(f"Checked local links in {len(pages)} documents")


def check_examples():
    with tempfile.TemporaryDirectory(prefix="harness-check-") as folder:
        base = Path(folder).resolve()
        project = base / "project"
        project.mkdir()
        with ZipFile(DIST / ZIP) as bundle:
            bundle.extractall(base)
        installer = base / "skills/harness/scripts/install.py"

        def invoke(script, *args):
            return json.loads(subprocess.check_output([*PY, script, *args], cwd=project, timeout=60))

        assert invoke(installer, "--target", project, "--check")["action"] == "install"
        assert not any(project.iterdir())
        result = invoke(installer, "--target", project)
        assert result["action"] == "install"
        assert invoke(installer, "--target", project)["action"] == "current"
        workflow = Path(result["destination"]) / "scripts/workflow.py"
        for command, key in (("example", "transfer"), ("member-example", "member"), ("retry-example", "retry")):
            assert invoke(workflow, command, key)["state"] == "DRAFT"
            status = invoke(workflow, "status", key)
            assert not status["can_begin"], status
            assert (project / ".harness/specs" / key / "verification/ledger.json").is_file()
    print("Fresh install and three built-in examples verified")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    check_archives()
    check_links()
    check_examples()
