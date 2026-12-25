"""Install the real VSIX in a new VS Code profile and test it without modifying user settings."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
VSIX = ROOT / "dist" / ("harness-workflow-" + json.loads((HERE.parent/"package.json").read_text("utf8"))["version"] + ".vsix")
CODE = Path(shutil.which("code") or "code").resolve()
APP = CODE.parents[1]/"Code.exe" if os.name=="nt" else CODE
PY = Path(sys.executable)


def run():
    tmp = Path(tempfile.mkdtemp(prefix="harness-vsix-smoke-")).resolve()
    print(tmp,flush=True)
    workspace = tmp/"project"
    workspace.mkdir()
    args = ["--user-data-dir",str(tmp/"profile"),"--extensions-dir",str(tmp/"extensions")]
    env={k:v for k,v in os.environ.items() if not k.startswith("VSCODE_") and k!="ELECTRON_RUN_AS_NODE"}
    flags = {"env":env,"cwd":str(tmp)}
    if os.name=="nt":
        info=subprocess.STARTUPINFO()
        info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        info.wShowWindow = subprocess.SW_HIDE
        flags.update(startupinfo=info,creationflags=subprocess.CREATE_NO_WINDOW)
    subprocess.run([str(CODE),*args,"--install-extension",str(VSIX)],**flags,timeout=120,check=True)
    installed, = (tmp/"extensions").glob("local-harness.harness-workflow-*")
    receipt=tmp/"host.json"
    bootstrap=installed/"skills/harness/scripts/bootstrap.py"
    def setup(flag):
        ready=subprocess.check_output([str(PY),"-I","-B","-X","utf8",str(bootstrap),flag],**flags,timeout=180)
        assert ready.startswith(b"READY "),ready
        return ready.decode().strip()[6:]
    python=setup("--setup-only")
    setup("--setup-csharp")
    env.update(HARNESS_RECEIPT=str(receipt),HARNESS_EXTENSION=str(installed),HARNESS_PYTHON=python)
    command=[str(APP),*args,"--disable-updates","--disable-workspace-trust","--disable-gpu",
             "--skip-welcome","--skip-release-notes","--disable-telemetry",
             "--extensionDevelopmentPath="+str(installed),"--extensionTestsPath="+str(HERE/"host.js"),str(workspace)]
    with (tmp/"vscode.log").open("wb") as output:
        proc=subprocess.run(command,stdout=output,stderr=subprocess.STDOUT,timeout=420,**flags)
    if not receipt.is_file():
        print((tmp/"vscode.log").read_text("utf8",errors="replace")[-2200:])
        raise RuntimeError(f"Missing extension-host results (exit {proc.returncode})")
    result=json.loads(receipt.read_text("utf8"))
    result.update(vsix_sha256=hashlib.sha256(VSIX.read_bytes()).hexdigest(),exit=proc.returncode)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if not result.get("ok") or proc.returncode:
        raise SystemExit(1)


if __name__ == "__main__":
    run()
