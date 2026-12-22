"""Check the distribution, old-work protections, and Markdown links using only local artifacts."""
import hashlib
import json
import os
import shutil
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT/"dist"
VERSION = json.loads((DIST.parent/"vscode-extension/package.json").read_bytes())["version"]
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
    with ZipFile(DIST/f"harness-skill-{VERSION}.zip") as z, ZipFile(DIST/f"harness-workflow-{VERSION}.vsix") as ext:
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
    for p in [ROOT/"README.md",ROOT/"docs/verification-v6.1.md",*(ROOT/"docs/example-v6.1").rglob("*.md"),*SKILL.rglob("*.md")]:
        for link in re.findall(r"\[[^\]\n]*\]\(([^)\n]+)\)",p.read_text("utf-8-sig")):
            name = link.split("#",1)[0]
            if not name or ":" in name or "{" in name or "<" in name:
                continue
            # Template links are relative to the work where the document is rendered.
            base = ROOT/"docs/example-v6.1" if p == SKILL/"assets/development-spec.md" else p.parent
            assert (base/name).exists(), (p.name,name)
            total += 1
    print(f"{total} links resolved",flush=True)


def check_examples():
    """Verify the shipped receipts and the public commands, in a disposable project."""
    with ZipFile(DIST/f"harness-example-{VERSION}.zip") as examples:
        for name in ("language", "member", "transfer", "retry"):
            assert b"/backups/" in examples.read(name+"/.harness/.gitignore")
        for path in examples.namelist():
            assert not any(part in path for part in ("/docs/specs/", "/.harness/cache/",
                                                      "/.harness/backups/", "/.verify-requirements/")), path
        sheet = examples.read("language/.harness/specs/language-demo/FOLLOW-UP.md")
        assert sheet == (ROOT/"docs/language-demo-v6.1.md").read_bytes()
        assert sheet.count(b"### Q-UL-") == 6 and "。。" not in sheet.decode("utf-8")
        for name, count, mutations, faults in (("member",19,11,8),("transfer",5,4,3),("retry",2,2,2)):
            prefix=f"{name}/.harness/specs/{name}-demo/"
            def load(path):
                return json.loads(examples.read(prefix+path))
            ledger=load("verification/ledger.json")
            report=load("verification/results.json")
            assert report["rerun_command"].endswith(f".harness/specs/{name}-demo")
            plan=load("plan.json")
            assert ledger["version"]==plan["version"]==6
            scenarios=load("scenarios.json")["scenarios"]
            assert len(scenarios)==count and all(c["terms"] for c in scenarios)
            assert b"@TERM-" in examples.read(prefix+"scenarios.feature")
            assert b"TECH-" in examples.read(prefix+"GLOSSARY.md")
            assert load("verification/language-base.json")["sample"]
            language=next(r["language"] for r in report["checks"] if r["engine"]=="semantics")
            assert language["state"]=="READY" and language["confirmed"]==language["total"]>0
            assert report["status"]=="VERIFIED" and not report["questions"]
            engines=report["checks"]
            assert all(row["status"]=="PASS" for row in engines)
            killed={r["id"]:r["killed_by"] for r in engines if r["engine"]=="mutation"}
            assert len(killed)==mutations and all(killed.values()),(name,killed)
            installed={f["id"] for c in plan["checks"] for f in c.get("faults",[])}
            assert len(installed)==faults
            for decision in ledger["decisions"]:
                assert decision["case"] in killed[decision["mutation"]]
                assert decision["fault"] in installed
            assert not any(p.startswith(prefix+"reviews/") for p in examples.namelist())
            if name=="member":
                actual={k:v for row in engines if row["engine"]=="hypothesis" for k,v in row["fixed"].items()}
                assert actual["CASE-14"]["args"]!=actual["CASE-01"]["args"]
                assert actual["CASE-14"]["actual"][:2]==[422,0]
                assert actual["CASE-01"]["actual"][:2]==[200,1]
            if name=="retry":
                assert load("verification/answers.json")[0]["answers"][0]["choice"]=="A"
            print(name,count,"cases,",len(killed),"mutations,",faults,"product faults defined",flush=True)

    with tempfile.TemporaryDirectory(prefix="harness6-follow-up-") as temp:
        root=Path(temp)
        with ZipFile(DIST/f"harness-skill-{VERSION}.zip") as z:
            z.extractall(root)
        def command(*args, expected=0):
            result=subprocess.run([*PY,root/"skills/harness/scripts/workflow.py",*args],
                                  cwd=root,capture_output=True,timeout=45)
            assert result.returncode==expected,(args,result.stdout,result.stderr)
            return json.loads(result.stdout)
        for key,title,questions in (("open","顯示名稱必填，未說明空格如何處理。",1),
                                    ("clear","顯示名稱必填，僅含半形空格視為空值。",0)):
            command("init",key,"--kind","feature","--title",title)
            assert not (root/"docs").exists() and not (root/".verify-requirements").exists()
            before=snapshot(root/".harness")
            result=command("explore",key)
            assert len(result["questions"])==questions and not result["can_begin"]
            assert before==snapshot(root/".harness")
        with ZipFile(DIST/f"harness-example-{VERSION}.zip") as sample:
            key = "language-demo"
            work = root/".harness/specs"/key
            for name in sample.namelist():
                if name.startswith("language/.harness/specs/"):
                    target = root/name.removeprefix("language/")
                    target.parent.mkdir(parents=True,exist_ok=True)
                    target.write_bytes(sample.read(name))
        preview = command("glossary",key)
        assert preview["state"]=="WAITING_DECISION" and len(preview["language"]["pending"])==6
        assert not preview["proposal"]
        assert command("status",key,"--brief")["phase"]=="context-engineering"
        shared = root/".harness/ubiquitous-language.json"
        for n, left in [(2,4),(4,0)]:
            draft = command("follow-up",key)
            questions = draft["language"]["questions"][:n]
            answers=[dict(id=q["id"],choice="A",source="reply",quote=q["id"]+" 選 A") for q in questions]
            (work/"reply.json").write_bytes(json.dumps(dict(work=key,revision=draft["revision"],answers=answers)).encode())
            result=command("resolve",key,"--file","reply.json")
            assert len(result["language"]["questions"])==left and not result["can_begin"]
            progress=command("status",key,"--brief")
            assert progress["phase"]==("context-engineering" if left else "specification"),progress
            assert progress["language"]["confirmed"]==6-left and not progress["can_begin"]
            assert not shared.exists()
        approved=command("glossary",key)
        assert approved["state"]=="READY" and len(approved["changes"])==6
        args=["glossary",key,"--apply",approved["proposal"]]
        command(*args,expected=2)
        assert not shared.exists()
        assert command(*args,"--quote","同意更新專案詞彙表")["state"]=="UPDATED"
        command(*args,"--quote","同意更新專案詞彙表",expected=2)
        command("init","reuse","--title","會員資料上的暱稱與顯示名稱")
        ledger=root/".harness/specs/reuse/verification/ledger.json"
        data=json.loads(ledger.read_bytes())
        selected=[dict(e["item"],source="project") for e in command("glossary","reuse")["available"]
                  if e["item"]["id"] in ("TERM-001","ALIAS-001")]
        for term in selected:
            del term["quote"]
        data["language"].update(reviewed=True,items=selected)
        ledger.write_bytes(json.dumps(data).encode())
        status=command("explore","reuse")["language"]
        assert status["state"]=="READY" and status["confirmed"]==2 and not status["questions"]
        print("UL: 6 confirmations, partial reply, separate publication, stale replay blocked, 2 reused",flush=True)
        # Two new works start with the same project glossary, then propose different
        # meanings for one new entry. Neither can silently replace the other's decision.
        proposals = {}
        for job, definition in (("profile", "核對會員歸屬的名稱"), ("billing", "帳單上的買方名稱")):
            command("init", job, "--title", "釐清客戶名稱")
            folder = root/".harness/specs"/job
            path = folder/"verification/ledger.json"
            data = json.loads(path.read_bytes())
            item = dict(id="TERM-003", name="客戶名稱", context="客服", definition=definition,
                        source="request.json", quote="客戶名稱")
            data["language"].update(reviewed=True, items=[item])
            path.write_bytes(json.dumps(data).encode())
            draft = command("follow-up", job)
            qid, = draft["language"]["pending"]
            answer = dict(id=qid, choice="A", source="reply", quote=qid+" 選 A")
            (folder/"reply.json").write_bytes(json.dumps(dict(work=job, revision=draft["revision"],
                                                             answers=[answer])).encode())
            command("resolve", job, "--file", "reply.json")
            proposals[job] = command("glossary", job)["proposal"]
            assert proposals[job]
        consent = ("--quote", "同意更新專案詞彙表")
        command("glossary", "profile", "--apply", proposals["profile"], *consent)
        published = shared.read_bytes()
        assert len(json.loads(published)["entries"]) == 7
        command("glossary", "billing", "--apply", proposals["billing"], *consent, expected=2)
        conflict = command("glossary", "billing")
        assert conflict["publication_gaps"] and not conflict["proposal"]
        assert shared.read_bytes() == published
        pinned = command("glossary", "reuse")
        assert len(pinned["available"]) == 6 and pinned["language"]["confirmed"] == 2
        print("UL: concurrent conflicting write refused, unrelated entries retained, original work pinned", flush=True)
        command("retry-example","demo")
        work=root/".harness/specs/demo"
        draft=command("follow-up","demo","--write")
        assert draft["state"]=="WAITING_DECISION"
        sheet=work/draft["file"]
        reply=sheet.read_text("utf-8").replace("＿＿＿＿","Q-01 選 A")
        sheet.write_text(reply,encoding="utf-8")
        assert command("follow-up","demo","--write")["file"]=="FOLLOW-UP.pending.md"
        assert sheet.read_text("utf-8")==reply
        packet=dict(work="demo",revision=draft["revision"],answers=[
            dict(id="Q-01",choice="A",source="FOLLOW-UP.md",quote="Q-01 選 A")])
        (work/"reply.json").write_text(json.dumps(packet),encoding="utf-8")
        answered=command("resolve","demo","--file","reply.json",expected=2)
        assert answered["answers"][0]["choice"]=="A" and not answered["can_begin"]
        assert not answered["questions"] and answered["state"]=="BLOCKED"
        before=snapshot(work)
        command("resolve","demo","--file","reply.json",expected=2)
        assert before==snapshot(work)
        print("CLI: explicit vs unresolved, sheet preservation, answer, stale replay blocked",flush=True)


def check_published_example():
    """Reopen the completed member example with its original, path-bound local baseline."""
    with tempfile.TemporaryDirectory(prefix="harness6-completed-") as temp:
        project=Path(temp).resolve()/"project"
        work=project/".harness/specs/member-demo"
        with ZipFile(DIST/f"harness-skill-{VERSION}.zip") as z:
            z.extractall(project/".agents")
        shutil.copytree(ROOT/"docs/example-v6.1",work)
        cache=Path(temp).resolve()/"cache"
        env=dict(os.environ, LOCALAPPDATA=str(cache))
        command=[*PY,project/".agents/skills/harness/scripts/workflow.py"]
        def run(op,*args,expected=0):
            result=subprocess.run([*command,op,work.name,*args],cwd=project,env=env,
                                  capture_output=True,timeout=60)
            assert result.returncode==expected,(op,result.stdout[:500],result.stderr[:500])
            return json.loads(result.stdout)

        before=snapshot(work)
        lost=run("status","--brief",expected=2)
        assert lost["state"]=="BLOCKED" and "開工基準" in lost["reason"],lost
        # Recover only the four original synthetic files from the pending archive.
        # The CLI independently checks their hashes against the original snapshot.
        location=cache/"Harness/v6"/hashlib.sha256(str(work).encode()).hexdigest()
        location.mkdir(parents=True,exist_ok=True)
        with ZipFile(DIST/f"harness-example-{VERSION}.zip") as z:
            for filename in ("member.py","profile.html","schema.sql","test_current.py"):
                raw=z.read("member/.harness/specs/member-demo/sample/"+filename)
                (location/hashlib.sha256(raw).hexdigest()).write_bytes(raw)
        status=run("status","--brief")
        trace=run("trace")
        assert status["state"]==trace["state"]=="COMPLETE" and not trace["gaps"],status
        assert trace["regressions"]["DEC-01"]["verified"]
        assert all(received==expected for received,expected in trace["metrics"].values())
        assert snapshot(work)==before
        print("Completed member example: missing baseline blocked, original files restored, COMPLETE",flush=True)


def check_legacy():
    with tempfile.TemporaryDirectory(prefix="harness-v6-legacy-") as folder:
        base = Path(folder)
        with ZipFile(DIST/f"harness-skill-{VERSION}.zip") as z:
            z.extractall(base/"current")
        scripts = base/"current/skills/harness/scripts"
        for version in ("1.0.0","2.0.0","3.0.0","3.1.0","3.2.0","4.0.0","5.0.0","6.0.0"):
            project = base/version
            project.mkdir()
            if version in ("3.1.0","3.2.0","4.0.0","5.0.0","6.0.0"):
                with ZipFile(DIST/f"harness-skill-{version}.zip") as z:
                    z.extractall(base/("previous-"+version))
                subprocess.run([*PY,base/("previous-"+version)/"skills/harness/scripts/workflow.py","member-example","demo"],
                               cwd=project,capture_output=True,check=True)
            else:
                with ZipFile(DIST/f"harness-example-{version}.zip") as z:
                    z.extractall(project)
            work, = (project/"docs/specs").iterdir()
            key = work.name
            before = snapshot(project)
            for script,args in [("workflow.py",["init",key]), ("workflow.py",["status",key]), ("workflow.py",["plan",key]),
                                ("workflow.py",["trace",key,"--write"]), ("workflow.py",["test",key]),
                                ("workflow.py",["explore",key]),("workflow.py",["follow-up",key,"--write"]),
                                ("workflow.py",["resolve",key,"--file","test.json"]),
                                ("workflow.py",["glossary",key,"--apply","obsolete","--quote","同意更新專案詞彙表"]),
                                ("workflow.py",["begin",key,"--revision","obsolete"]),
                                ("bootstrap.py",[str(work)]), ("verify.py",[str(work)]),
                                ("bootstrap.py",["--status",str(work)]), ("verify.py",["--status",str(work)])]:
                result = subprocess.run([*PY,scripts/script,*args],cwd=project,capture_output=True,timeout=20)
                assert result.returncode == 2 and b"docs/specs" in result.stdout+result.stderr, (version,script,args,result)
                assert before == snapshot(project) and not (project/".harness").exists(), (version,script,args)
            print(version,len(before),"files unchanged across 14 refusals",flush=True)
            if version == "6.0.0":
                installed = project/".agents/skills/harness"
                old = base/("previous-"+version)/"skills/harness/scripts"
                subprocess.run([*PY,old/"install.py","--target",project],check=True,capture_output=True)
                original = snapshot(installed)
                upgrade = [*PY,scripts/"install.py","--target",project]
                assert json.loads(subprocess.check_output([*upgrade,"--check"]))["action"] == "update"
                assert not (project/".harness").exists()
                update = json.loads(subprocess.check_output(upgrade))
                backup = Path(update["backup"])
                assert backup.parent == project/".harness/backups" and snapshot(backup) == original
                assert not (project/".verify-requirements").exists()
                subprocess.run([*PY,installed/"scripts/workflow.py","init","new-case"],
                               cwd=project,check=True,capture_output=True)
                assert (project/".harness/specs/new-case/plan.json").is_file()
                after = snapshot(project)
                assert all(after.get(path) == sha for path,sha in before.items())
                print("6.0.0 installation backed up, old work intact, new work in .harness",flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    check_archives()
    check_examples()
    replay=json.loads(subprocess.check_output([*PY,ROOT/"tests/replay_examples.py"],timeout=45))
    assert replay==json.loads((ROOT/"docs/replay-v6.1.json").read_bytes()),"packaged behavior changed"
    print("Original vs solution: 6 member inputs, 2 retry sequences match the saved observations",flush=True)
    check_published_example()
    check_legacy()
    check_links()
