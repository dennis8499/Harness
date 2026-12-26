"""B03 and X04. Use a local release URL until publication. Execute the example's actual validation."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
FLAGS = ["-I","-B","-X","utf8"]
VERSION = json.loads((ROOT/"vscode-extension/package.json").read_bytes())["version"]


def compare(base, version):
    source = base/version
    for kind in ("skill","example"):
        with ZipFile(ROOT/f"dist/harness-{kind}-{version}.zip") as archive:
            archive.extractall(source)
    tool = source/"skills/harness/scripts/workflow.py"
    for name,state,code in (("language","WAITING_DECISION",3),("member","PENDING",2)):
        def invoke(op,*args,expected=0):
            proc = subprocess.run([sys.executable,*FLAGS,tool,op,name+"-demo",*args],
                                  cwd=source/name,capture_output=True,timeout=60)
            assert proc.returncode==expected and not proc.stderr,(op,proc.stdout[:400],proc.stderr[:400])
            return json.loads(proc.stdout)
        assert invoke("status","--brief")["state"]==state
        assert invoke("summary")["state"]=="DRAFT"
        if version != "6.1.0":
            assert invoke("gate","--target","plan",expected=code)["exit_code"]==code
        print("B03",version,name,state,"DRAFT",flush=True)


def exercise(base):
    bundle = ROOT/f"dist/harness-skill-{VERSION}.zip"
    series = VERSION.rsplit(".",1)[0]
    yaml = (ROOT/f"docs/ci-gate-v{series}.yml").read_text("utf8")
    template = textwrap.dedent(yaml.split("        run: |\n",1)[1])
    script = template.replace(f"https://github.com/dennis8499/Harness/releases/download/v{VERSION}/"+bundle.name,
                              bundle.as_uri())
    assert script!=template
    path = base/"dispatch.py"
    path.write_bytes(script.encode())
    sys.path.insert(0,str(base/f"{VERSION}/skills/harness/tests"))
    import test_workflow as tw
    f = tw.Case()
    f.setUp()
    try:
        def check(expected,target="complete",body=script):
            path.write_bytes(body.encode())
            env = dict(os.environ,RUNNER_TEMP=str(base),WORK_ID="demo",MILESTONE=target)
            p = subprocess.run([sys.executable,*FLAGS,path],env=env,cwd=f.root,capture_output=True,timeout=90)
            assert p.returncode==expected,(p.returncode,expected,p.stderr[-500:],p.stdout[:500])
            return p
        info = f.prepare()
        check(2)
        f.review(info)
        check(0,"plan")
        check(3)
        f.op("authorize",revision=info["revision"],source="reply",quote="請實作合成測試")
        f.op("begin",revision=info["revision"])
        f.code()
        stock = f.root/"stock.py"
        stock.write_bytes(tw.PRODUCT.replace("b + n","b").encode())
        f.op("test",only=None)
        check(1)
        f.code()
        f.review(f.op("test",only=None),True)
        f.op("accept")
        (f.work/"retrospective.md").write_bytes(b"synthetic fixture")
        f.op("retro")
        ok = check(0)
        assert int((base/"harness-gate.exit").read_text())==0
        assert json.loads(ok.stdout)==json.loads((base/"harness-gate.json").read_bytes())
        for bad in ("result.stdout=b'broken'", "result.returncode=1",
                    "result.stdout=result.stdout.replace(b'demo',b'other')",
                    "result.stdout=result.stdout.replace(b'PASS',b'FAIL')"):
            blocked = check(1,body=script.replace("data = json.loads(result.stdout)",bad+"\ndata = json.loads(result.stdout)"))
            assert blocked.stderr and not blocked.stdout
        stock.write_bytes(stock.read_bytes()+b"\n")
        check(2)
        print("X04 example: 0/1/2/3 and stale product, malformed JSON, inconsistent identity/verdict/exit refused")
    finally:
        f.doCleanups()


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="h62-dispatch-") as folder:
        root = Path(folder).resolve()
        for version in dict.fromkeys(("6.1.0","6.2.0","6.2.1","6.4.0","6.5.0",VERSION)):
            compare(root,version)
        exercise(root)
