"""Build in a fresh staging directory, verify payload equality and print SHA-256."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DIST = ROOT / "dist"
SKILL = ROOT / "skills/harness"
META = json.loads((HERE / "package.json").read_text(encoding="utf8"))
VERSION = META["version"]


def package():
    DIST.mkdir(exist_ok=True)
    output = DIST / f"harness-workflow-{VERSION}.vsix"
    archive = DIST / f"harness-skill-{VERSION}.zip"
    with tempfile.TemporaryDirectory(prefix="harness-package-") as temp:
        stage = Path(temp)
        for name in ("package.json", "extension.js", "runner.js", "README.md"):
            shutil.copyfile(HERE / name, stage / name.lower())
        shutil.copytree(HERE / "media", stage / "media")
        skill = stage / "skills/harness"
        shutil.copytree(SKILL, skill, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".harness-install.json"))
        files = {p.relative_to(stage).as_posix(): p.read_bytes() for p in stage.rglob("*") if p.is_file()}
        crlf = [name for name,body in files.items() if b"\0" not in body and b"\r\n" in body]
        if crlf:
            raise RuntimeError(f"Use LF to match .gitattributes before packaging: {crlf}")
        build_env = os.environ.copy()
        if os.environ.get("VSCE_JS"):
            tool = ["node", os.environ["VSCE_JS"]]
        else:
            npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
            if not npm:
                raise RuntimeError("Install npm or provide VSCE_JS")
            # cmd.exe drops a long inherited PATH before npm can resolve vsce.
            if os.name == "nt" and len(build_env.get("PATH","")) > 8000:
                system = Path(os.environ["SystemRoot"])
                tools = [str(Path(p).parent) for p in (npm,shutil.which("node"),shutil.which("git")) if p]
                build_env["PATH"] = os.pathsep.join(dict.fromkeys([*tools,str(system/"System32"),str(system)]))
            tool = [npm, "exec", "--yes",
                    "--package=@vscode/vsce@3.6.2", "--", "vsce"]
        temp_vsix = stage / output.name
        subprocess.run(tool + ["package", "--no-dependencies", "--allow-missing-repository",
                                "--skip-license", "--out", str(temp_vsix)], cwd=stage, check=True, env=build_env)
        with ZipFile(temp_vsix) as z:
            actual = {n.removeprefix("extension/") for n in z.namelist() if n.startswith("extension/")}
            if (z.testzip() or actual != files.keys() or len(z.namelist()) != len(set(z.namelist()))
                    or not {"extension.vsixmanifest", "[Content_Types].xml"} <= set(z.namelist())):
                raise RuntimeError(f"Incorrect VSIX contents: {actual ^ files.keys()}")
            for name, data in files.items():
                if z.read("extension/" + name) != data:
                    raise RuntimeError(f"Payload mismatch: {name}")
        shutil.copyfile(temp_vsix, output)
        with ZipFile(archive, "w", ZIP_DEFLATED) as z:
            for name, data in sorted(files.items()):
                if name.startswith("skills/"):
                    z.writestr(name, data)
    # Keep earlier runnable releases and the independently verified example in the index.
    artifacts = sorted(f for f in DIST.glob("harness-*") if f.suffix in (".zip", ".vsix") and f.is_file())
    hashes = "".join(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}\n" for f in artifacts)
    (DIST/"SHA256SUMS.txt").write_text(hashes,encoding="ascii")
    print(hashes)


if __name__ == "__main__":
    package()
