"""Run the candidate ZIP in an isolated Linux filesystem. No project checkout or credentials mounted."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[2]
IMAGE="python@sha256:6d1ef73b35eb9aa9e2e268517bc82e2e8ec7a74dbac397b46c70b020331084d0"
PACKAGE="dist/harness-skill-8.0.1.zip"
PACKAGE_SHA="f3034f957812c3a703425d566b82f7f4e38a9d66c59e66c1ae89566251c34b9f"
FOCUSED="""cd /tmp
python -m zipfile -e /input/dist/harness-skill-8.0.1.zip .
sha256sum /input/dist/*.zip
python -V
cd skills/harness/tests
python -B -X utf8 -m unittest -v test_bootstrap.Setup.test_shared_cache_directory_is_rejected test_guards.Regression.test_R12_symlink
"""
PREPARE="""set -eu
export DEBIAN_FRONTEND=noninteractive
apt-get -qq -o Acquire::Retries=2 update
apt-get -qq -y -o Acquire::Retries=2 install --no-install-recommends git openssh-client >/tmp/packages
mkdir -p /home/candidate /opt/validation
cp -R /input/. /opt/validation/
chown -R 65534:65534 /home/candidate /opt/validation
cd /opt/validation
export HOME=/home/candidate
exec setpriv --reuid=65534 --regid=65534 --clear-groups --no-new-privs sh -euc '
id
python -V
git --version
ssh -V
sha256sum dist/*.zip
"""
SUITE=PREPARE+"""
python -I -B -X utf8 tests/v8/run.py --workers 3 --out /output/automated
python -I -B -X utf8 tests/v8/check_receipts.py --automated /output/automated
python -I -B -X utf8 tests/v8/challenge_receipts.py --automated /output/automated --out /output/reader-challenges.json
python -I -B -X utf8 tests/v8/ux_probe.py --out /output/ux.json
'
"""


def run(out,focused,transfer):
    # The saved transfer is tied to the original 8.0.0 candidate.
    package = "dist/harness-skill-8.0.0.zip" if transfer else PACKAGE
    expected = ("6d16fdf282a33d0f29362de76a67ea502604b2969cdad725cc2d78d9176bbc4b"
                if transfer else PACKAGE_SHA)
    if hashlib.sha256((ROOT/package).read_bytes()).hexdigest()!=expected:
        raise ValueError("Different candidate")
    out.mkdir(parents=True,exist_ok=False)
    with tempfile.TemporaryDirectory(prefix="v8-linux-") as temp:
        source=Path(temp).resolve()
        files=[package]
        if transfer:
            files.extend(["docs/acceptance-v8-local/stock-demo.zip","tests/v8/replay_transfer.py"])
        elif not focused:
            files.extend(["skills/harness","tests/v8","docs/example-v7.0","docs/example-v8.0",
                          "vscode-extension/package.json"])
        for name in files:
            target=source/name
            target.parent.mkdir(exist_ok=True,parents=True)
            original=ROOT/name
            if original.is_dir():
                shutil.copytree(original,target,ignore=shutil.ignore_patterns("__pycache__","*.pyc"))
            else:
                shutil.copyfile(original,target)
        common=["docker","run","--rm","-i","--platform","linux/amd64","--mount",
                f"type=bind,source={source},target=/input,readonly"]
        def execute(options,body,name):
            with (out/name).open("xb") as log:
                subprocess.run([*common,*options,IMAGE,"sh","-eu"],input=body.encode(),stdout=log,
                               stderr=subprocess.STDOUT,check=True)
            print((out/name).read_text("utf8"))
        execute(["--network","none","--read-only","--user","65534:65534","--tmpfs","/tmp:exec,mode=1777"],
                FOCUSED,"linux-targeted.log")
        if not focused:
            label="windows-to-linux" if transfer else "linux"
            dest=out/label
            dest.mkdir()
            (dest/"image.txt").write_text(IMAGE+"\n",encoding="utf8")
            script=PREPARE+"python -I -B -X utf8 tests/v8/replay_transfer.py --out /output/transfer\n'\n" if transfer else SUITE
            if os.name=="posix" and os.getuid()!=0:
                script=script.replace("65534:65534",f"{os.getuid()}:{os.getgid()}").replace(
                    "--reuid=65534 --regid=65534",f"--reuid={os.getuid()} --regid={os.getgid()}")
            execute(["--mount",f"type=bind,source={dest},target=/output"],script,label+"/run.log")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",required=True,type=Path)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--focused",action="store_true",help="just run the two Windows skips without network")
    mode.add_argument("--transfer",action="store_true",help="replay the exact pinned Windows demo in Linux")
    args=parser.parse_args()
    run(args.out.resolve(),args.focused,args.transfer)
