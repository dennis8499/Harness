"""Execute the exact released Skill on a clean runner. Keep logs outside product trees."""
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
FLAGS = ["-I","-B","-X","utf8"]
VERSION = json.loads((ROOT/"vscode-extension/package.json").read_bytes())["version"]


def main():
    if not __debug__ or sys.maxsize <= 2**32:
        raise RuntimeError("requires 64-bit Python with assertions")
    print(platform.platform(),platform.python_version(),platform.machine(),flush=True)
    dist = ROOT/"dist"
    bundle = dist/f"harness-skill-{VERSION}.zip"
    digest = hashlib.sha256(bundle.read_bytes()).hexdigest()
    assert f"{digest}  {bundle.name}" in (dist/"SHA256SUMS.txt").read_text("ascii").splitlines()
    print("skill",digest,flush=True)
    with tempfile.TemporaryDirectory(prefix="h62-") as folder:
        base = Path(folder).resolve()
        installed = base/"isolated"
        with ZipFile(bundle) as archive:
            assert not archive.testzip()
            for name in archive.namelist():
                assert name.startswith("skills/harness/") and archive.read(name)==(ROOT/name).read_bytes(),name
            archive.extractall(installed)
        skill = installed/"skills/harness"
        def setup(flag):
            response = subprocess.check_output(
                [sys.executable,*FLAGS,skill/"scripts/bootstrap.py",flag],cwd=installed).decode().strip()
            assert response.startswith("READY "),response
            return response[6:]
        python = setup("--setup-only")
        setup("--setup-csharp")
        if sys.version_info.minor in (12,13):
            args = ["-c","import sys,unittest;sys.path.insert(0,'skills/harness/tests');"
                    "unittest.main(module=None,verbosity=2)","test_static_checks.Syntax",
                    "test_recovery65.Groups.test_python_assertion_digest_is_portable"]
        else:
            args = ["-m","unittest","discover","-s",skill/"tests","-v"]
        log = base/"gates.jsonl"
        env = dict(os.environ,HARNESS_MATRIX_LOG=str(log))
        subprocess.run([python,*FLAGS,*args],cwd=installed,env=env,check=True)
        if sys.version_info.minor in (11,14):
            rows = [json.loads(line) for line in log.read_text("utf8").splitlines()]
            observed = {(r["case"],r["response"]["target"]):r["exit"] for r in rows}
            assert len(observed)==52
            print("52 gate cells",["".join(str(observed[i,t]) for t in
                  ("plan","verify","accept","complete")) for i in range(1,14)],flush=True)
            sys.path.insert(0,str(ROOT/"tests"))
            from verify_release import check_published_example
            check_published_example()
            subprocess.run([python,*FLAGS,ROOT/"tests/check_gate_example.py"],cwd=installed,check=True)


if __name__=="__main__":
    main()
