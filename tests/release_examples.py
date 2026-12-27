"""Exercise the packaged Skill on disposable projects. Ship only pending work plus separate solutions."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT/"dist"
VERSION = json.loads((ROOT/"vscode-extension/package.json").read_bytes())["version"]
SERIES = VERSION.rsplit(".",1)[0]
PY = [sys.executable, "-I", "-B", "-X", "utf8"]
EXAMPLES = {"member":"member-demo", "transfer":"transfer-demo", "retry":"retry-demo","notification":"notification-demo"}
GUIDE = f"""# Harness {VERSION} 練習專案

選擇 member、transfer、retry 或 notification 作為獨立專案根目錄。用 {VERSION} 版安裝器將 Skill 安裝到所選目錄。
工作已完成規格驗證，仍是待審草稿，沒有授權、審查或驗收紀錄。先從 PLAN.md 核對代表情境與 C1～C3，再用 review-template 檢視審查項目。實作後依同版測試與程式碼審查填寫 code_map，在 TRACEABILITY.md 核對 C4。請從各自的目錄執行下列命令。
四個範例均採用合成詞彙核定，僅供隔離練習使用。language 是未核定的新工作，可練習逐項確認與沿用。

通知練習使用 notification-demo。使用 notification/sample 的 SQLite 測試與記憶體通知記錄器，舊處理器會多呼叫一次。請先跑 red，再用 solutions/notification 對照 sample 下同名檔案。通過 37 項測試與九個反例後可練習回顧，合成核定禁止發布至共用目錄。

兩倉練習使用 transfer-demo，交易重送使用 retry-demo。會員與交易重送的決議為合成資料。要練習從頭提問，另用 retry-example 建立草稿。

~~~sh
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py status member-demo --brief
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py glossary member-demo
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py trace member-demo
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py review-template member-demo
~~~

選擇 language 資料夾為另一個獨立的拋棄式練習專案並安裝 Skill。開啟 .harness/specs/language-demo/FOLLOW-UP.md，核對會員、帳務兩個上下文內的「顯示名稱」及兩個別名。技術對照由 Agent 查驗。可先回答部分題號，再交由 Codex 執行 resolve。全數核定後先用 glossary 查看差異，只有另行同意才共用。另建工作時，請 Codex 依上下文沿用共用詞彙。這份練習停在第 02 階段。

依安裝包內 references/release-7.md 完成獨立計畫審查、實作指示和開工，再練習修改。未取得獨立審查時僅能交付草稿。
會員先套用 solutions/member/test_current.py。兩倉與重送先套用各自的 test_stock.py，並把安裝目錄的 assets/stock.stub.txt 或 assets/retry/stock.stub.txt 原樣複製成 stock.py。各自以 test <id> --stage red 保存指定斷言失敗。再依序套用解答、執行 test <id> --stage green 和 test <id> --stage final。
solutions/member 下的四份檔案對應 member/.harness/specs/member-demo/sample/。
solutions/transfer 和 solutions/retry 分別對應各自的根目錄。參考實作僅供練習，請保留原檔的換行格式。
核對過命令後再執行 test，然後對照 trace、實作審查與驗收。
若跨平台換行或版本不同令工作失效，請以 member-example、retry-example 或 example 另建新代號，重新驗證與審查。
"""


def exercise(project, name, *, walkthrough=False):
    sys.path[:0] = [str(project/".agents/skills/harness"/part) for part in ("scripts","tests")]
    from argparse import Namespace
    from reconcile import read_json
    from report import write, encode
    from review_fixtures import synthetic_notes, member_replacements, member_changes, member_solution, example_map
    from test_workflow import PRODUCT, TEST_SOURCE
    from verify import generate, publish
    from workflow import workflow

    def run(op, **args):
        return workflow(project, Namespace(command=op, work=key, title=key, kind="feature", **args))

    key = EXAMPLES[name]
    if name=="notification":
        from notification_fixture import Notification, RULE
        f = Notification(project,key,sample=True)
        info = f.prepare()
        f.op("trace",write=True)
        out = project.parent/"out"
        shutil.copytree(project/".harness",out/name/".harness")
        shutil.copytree(f.repo,out/name/"sample")
        solution = out/"solutions"/name
        solution.mkdir(parents=True)
        f.launch(info)
        assert f.op("test",only=None,stage="red")["state"]=="RECORDED"
        f.fix(solution)
        assert f.op("test",only=None,stage="green")["state"]=="RECORDED"
        state = f.op("test",only=None)
        assert f.op("summary")["checks"][f.check]["count"]==37
        f.close(state)
        f.save(f.items)
        assert f.op("retro")["state"]=="COMPLETE"
        assert f.op("gate",target="complete")["exit_code"]==0
        try:
            f.op("guard",publish=RULE)
        except ValueError as exc:
            assert "練習" in str(exc),exc
        else:
            raise AssertionError("sample allowed to publish")
        assert not (project/".harness/guards.json").exists()
        print("notification: red -> 37 tests, 9 faults, COMPLETE, sample publication refused",flush=True)
        return
    member = name == "member"
    retry = name == "retry"
    work = project/".harness/specs"/key
    run("member-example" if member else "retry-example" if retry else "example")
    if retry:
        draft = run("follow-up",write=True)
        assert draft["state"]=="WAITING_DECISION" and not draft["can_begin"],draft
        first, _ = generate(work,90)
        assert first["status"]=="WAITING_DECISION", first["checks"]
        answer=dict(work=key,revision=draft["revision"],answers=[
            dict(id="Q-01",choice="A",quote="Q-01 選 A",source="reply")])
        write(work/"synthetic-answer.json",encode(answer))
        acknowledged=run("resolve",file="synthetic-answer.json")
        assert acknowledged["gaps"] and not acknowledged["can_begin"]
        ledger=read_json(work/"verification/ledger.json")
        ledger["probes"]=[dict(id="PROBE-01",kind="retry",rule="RULE-01",case="CASE-01",control="CASE-02",distinct=True)]
        ledger["decisions"]=[dict(id="DEC-01",kind="behavior",question="Q-01",choice="A",source="Q-01 選 A",
            text="同一交易編號只入庫一次。",reason="合成答覆，防止重複入庫。",rule="RULE-01",
            case="CASE-01",args=[5,3,1,1],expect=[8,1],mutation="MUT-1",fault="FAULT-1")]
        ledger["requirements"][0]["text"]="同一編號重送時只入庫一次，不同編號分別計入。"
        ledger["acceptance"][0]["basis"]="合成決議 DEC-01，依不同交易編號數量計算。"
        write(work/"verification/ledger.json",encode(ledger))
        write(work/"context.md","合成測試已確認 Q-01 選 A。僅驗證單次處理兩筆請求。\n".encode())
        resolved=run("follow-up",write=True)
        assert not resolved["gaps"] and not resolved["pending"], resolved
        print("retry: question -> simulated answer -> fixed regression",flush=True)
    if member:
        assert run("baseline")["observations"]["member"]["count"] == 3
    report, spec = generate(work, 90)
    assert report["status"] == "VERIFIED", report["checks"]
    publish(work, report, spec)
    plan = run("plan")
    assert plan["state"] == "PENDING", plan
    run("trace", write=True)
    out = project.parent/"out"
    shutil.copytree(work, out/name/".harness/specs"/key)
    shutil.copyfile(project/".harness/.gitignore", out/name/".harness/.gitignore")
    solution = out/"solutions"/name
    solution.mkdir(parents=True)

    def review(state, implemented=False, omitted=None):
        template = run("review-template")
        note = dict(subject=template["subject"], by="QA fixture", mode="independent",
                    reason="隔離環境的合成流程測試，沒有真人核准", summary="合成審查，僅供測試",
                    verdict="PASS", findings=[], derivation="範例的合成需求", challenges="實跑錯誤版本",
                    limits="只驗證流程，不作專案審查依據",
                    coverage=synthetic_notes(work,template["checklist"],state.get("subject")))
        from review_fixtures import dispatch, compare_examples
        note["delegation"] = dispatch(note["subject"], note["by"], implemented)
        if implemented:
            note["case_review"] = compare_examples(template)
            note["code_map"] = example_map(work,state)
            if member:
                note["changes"] = member_changes(state)
                note["test_protection"] = member_replacements(state)
                if omitted:
                    del template["changes"][omitted]
                    del note["changes"][omitted]
            else:
                note["changes"] = {}
                for h,entry in template["changes"].items():
                    part = dict(reason="合成差異 "+h,impact="調撥練習",tasks=entry["tasks"],
                                claims=list(template["claims"]))
                    if entry["path"] == "stock.py":
                        part.update(kind="behavior", designs=["BE-1"])
                    else:
                        part.update(kind="test", cases=read_json(work/"plan.json")["checks"][0]["cases"])
                    note["changes"][h] = part
        if member:
            sys.path.insert(0,str(Path(__file__).resolve().parent))
            from member_review import annotate
            annotate(note,work,template,implemented)
        write(work/"fixture.json", encode(note))
        return run("review-implementation" if implemented else "review-plan", file="fixture.json")

    assert review(plan)["state"] == "READY"
    run("authorize",revision=plan["revision"],source="reply",quote="請實作練習範例（合成流程測試）")
    run("begin",revision=plan["revision"])
    if member:
        target = work/"sample"
        for filename in ("member.py","profile.html","schema.sql","test_current.py"):
            raw = (target/filename).read_bytes()
            write(solution/filename,member_solution(filename,raw))
    elif retry:
        target = project
        for filename in ("stock.py","test_stock.py"):
            shutil.copyfile(project/".agents/skills/harness/assets/retry"/filename,solution/filename)
    else:
        target = project
        write(solution/"stock.py", PRODUCT.encode())
        write(solution/"test_stock.py", TEST_SOURCE.encode())
    if member:
        shutil.copyfile(solution/"test_current.py", target/"test_current.py")
    else:
        shutil.copyfile(solution/"test_stock.py",target/"test_stock.py")
        assets = project/".agents/skills/harness/assets"
        shutil.copyfile((assets/"retry" if retry else assets)/"stock.stub.txt",target/"stock.py")
    red = run("test",only=None,stage="red")
    assert red["state"] == "RECORDED", red["runs"]
    for path in solution.iterdir():
        shutil.copyfile(path,target/path.name)
    assert run("test",only=None,stage="green")["state"] == "RECORDED"
    tested = run("test",only=None)
    assert tested["phase"] == "implementation-review", tested
    assert review(tested,True)["phase"] == "acceptance"
    assert run("accept")["state"] == "ACCEPTED"
    write(work/"retrospective.md","合成流程驗證完成。此範例不能替代實際專案的審查、授權與驗收。\n".encode())
    assert run("retro")["state"] == "COMPLETE"
    trace = run("trace")
    proof = read_json(work/tested["runs"]["TEST-1"]["final"]["proof"])
    assert not trace["gaps"] and all(got == total for got,total in trace["metrics"].values())
    assert trace["metrics"]["architecture"] == [4,4]
    assert trace["metrics"]["code_map"] == ([6,6] if member else [2,2])
    assert "## 6. C3" in (work/"PLAN.md").read_text("utf8")
    assert "## C4" in (work/"TRACEABILITY.md").read_text("utf8")
    assert proof["passed"] == (36 if member else 2 if retry else 5)
    assert len(proof["fault_results"]) == (8 if member else 2 if retry else 3)
    print(json.dumps(dict(project=name, state=trace["state"], tests=proof["passed"],
                          metrics=trace["metrics"], revision=trace["revision"], subject=trace["subject"])))
    if member and not walkthrough:
        shutil.copytree(work,project.parent/"completed",ignore=shutil.ignore_patterns("fixture.json","__pycache__"))

        # Negative controls run only after the published sample has been captured.
        from changes import inspect
        from challenges import measure
        from delivery import journal, last, run_product
        from workspace import snapshot

        # Retain the test name and the exact assertion text, but bypass execution.
        # Test the evidence collector separately from the approved-path gate.
        spec = read_json(work/"plan.json")
        check, = spec["checks"]
        script = target/"accept_profile.py"
        correct = script.read_bytes()
        marker = b"    def test_rollback(self):"
        assert correct.count(marker) == 1
        write(script,correct.replace(marker,marker+b"\n        return"))
        info = run_product(check,target)
        assert info["result"] == "PASS" and info["passed"] == 36
        roots = {"member":target}
        measure(work,spec,roots,snapshot(roots,spec),check,info)
        missed = [k for k,v in info["fault_results"].items() if v["result"] != "PASS"]
        assert info["result"] == "FAILED" and missed == ["FAULT-6"], info
        write(script,correct)
        print("dead rollback assertion: 36 passed, FAULT-6 blocked",flush=True)

        # Add an observable local stand-in for an unapproved notification.
        handler = target/"member.py"
        original = handler.read_bytes()
        success = b"    return 200, name"
        assert original.count(success) == 1
        write(handler,original.replace(success,b'    print("notify: fixture only")\n'+success))
        assert run("test", only=None, stage="green")["state"]=="RECORDED"
        extra = run("test",only=None)
        assert extra["phase"] == "implementation-review", extra
        measured = read_json(work/extra["runs"]["TEST-1"]["final"]["proof"])
        assert measured["passed"] == 36 and len(measured["fault_results"]) == 8
        records = last(journal(work),"begin")["records"]
        notify, = [key for key,h in extra["change_inventory"].items()
                   if "notify: fixture only" in inspect(work,roots,h,records)["candidate"]]
        assert len(extra["change_inventory"]) == 7
        try:
            review(extra,True,omitted=notify)
        except ValueError as error:
            assert "逐段核對所有 CHANGE" in str(error),error
        else:
            raise AssertionError("omitted change unexpectedly approved")
        try:
            run("accept")
        except ValueError as error:
            assert "實作審查" in str(error),error
        else:
            raise AssertionError("unreviewed side effect unexpectedly accepted")
        print("unreviewed notification: 36 passed, 8 faults detected, missing CHANGE blocked",flush=True)


def build():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    with tempfile.TemporaryDirectory(prefix="harness6-examples-") as folder:
        temp = Path(folder).resolve()
        env = dict(os.environ,LOCALAPPDATA=str(temp/"cache"))
        with ZipFile(DIST/f"harness-skill-{VERSION}.zip") as z:
            assert not z.testzip()
            for path in z.namelist():
                assert path.startswith("skills/harness/") and (ROOT/path).read_bytes() == z.read(path)
            z.extractall(temp/"source")
        installer = temp/"source/skills/harness/scripts/install.py"

        def install(project):
            project.mkdir(exist_ok=True)
            subprocess.run([*PY,installer,"--target",project],check=True,env=env,stdout=subprocess.DEVNULL)

        for name in EXAMPLES:
            install(temp/name)
            subprocess.run([*PY,Path(__file__).resolve(),"--fixture",name],cwd=temp/name,env=env,check=True)
        out = temp/"out"
        language = out/"language"
        language.mkdir()
        def command(*args):
            return json.loads(subprocess.check_output(
                [*PY, installer.with_name("workflow.py"),*args],cwd=language,env=env))
        member_name="會員顯示名稱，原型稱暱稱，客服稱會員名稱。"
        billing_name="帳務的顯示名稱用於發票。"
        command("init","language-demo","--title",member_name+billing_name)
        work = language/".harness/specs/language-demo"
        path = work/"verification/ledger.json"
        data = json.loads(path.read_bytes())
        # The exercise starts at context engineering, with the two source statements identified.
        data["requirements"] = [
            dict(id="REQ-1",text=member_name,source="request.json",terms=["TERM-001"]),
            dict(id="REQ-2",text=billing_name,source="request.json",terms=["TERM-002"])]
        (work/"context.md").write_bytes(
            "本練習是空白專案，無舊版程式。依 request.json 分別核對會員管理與帳務的「顯示名稱」。\n".encode())
        data["language"].update(reviewed=True,items=[
            dict(id="TERM-001",context="會員管理",name="顯示名稱",definition="供其他會員辨識的名稱。",
                 distinct=["登入帳號"],source="request.json",quote="會員顯示名稱"),
            dict(id="TERM-002",context="帳務",name="顯示名稱",definition="列印發票的買方名稱。",
                 source="request.json",quote="帳務的顯示名稱用於發票"),
            dict(id="ALIAS-001",name="暱稱",term="TERM-001",source="request.json",quote="原型稱暱稱"),
            dict(id="ALIAS-002",name="會員名稱",term="TERM-001",source="request.json",quote="客服稱會員名稱"),
            dict(id="TECH-001",role="field",owner="會員表單",name="displayName",term="TERM-001",
                 source="request.json",quote="會員顯示名稱"),
            dict(id="TECH-002",role="field",owner="members",name="display_name",term="TERM-001",
                 source="request.json",quote="會員顯示名稱")])
        path.write_bytes((json.dumps(data, ensure_ascii=False, indent=2)+"\n").encode())
        sheet = command("follow-up","language-demo","--write")
        assert sheet["language"]["state"]=="WAITING_DECISION" and len(sheet["questions"])==4
        print("language: four business approvals pending, two bounded contexts",flush=True)
        (out/"README.md").write_bytes(GUIDE.encode())
        for path in [*out.rglob("*"), *(temp/"completed").rglob("*")]:
            if path.is_file():
                assert "cache" not in path.name and path.suffix != ".pyc", path
                assert temp.name.encode() not in path.read_bytes(), path
        archive = temp/f"harness-example-{VERSION}.zip"
        with ZipFile(archive, "w", ZIP_DEFLATED) as z:
            for path in sorted(out.rglob("*")):
                if path.is_file():
                    z.write(path,path.relative_to(out).as_posix())
        with ZipFile(archive) as z:
            assert not z.testzip()
            z.extractall(temp/"check")
        for name,key in EXAMPLES.items():
            project = temp/"check"/name
            install(project)
            command = [*PY,project/".agents/skills/harness/scripts/workflow.py","status",key]
            state = json.loads(subprocess.check_output(command,cwd=project,env=env))
            assert state["state"] == "PENDING" and not state["can_begin"], state
            print(name, "reopened", state["state"],flush=True)
        if "--check" in sys.argv:
            return
        shutil.copyfile(archive,DIST/archive.name)
        sample = ROOT/f"docs/example-v{SERIES}"
        if not sample.exists():
            shutil.copytree(temp/"completed",sample)
        shutil.copyfile(work/"FOLLOW-UP.md", ROOT/f"docs/language-demo-v{SERIES}.md")
        items = sorted(p for p in DIST.glob("harness-*") if p.suffix in (".zip",".vsix") and p.is_file())
        sums = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in items)
        (DIST/"SHA256SUMS.txt").write_text(sums,encoding="ascii")
        replay = subprocess.check_output([*PY, ROOT/"tests/replay_examples.py"])
        (ROOT/f"docs/replay-v{SERIES}.json").write_bytes(replay.replace(b"\r\n", b"\n"))


if __name__ == "__main__":
    if sys.argv[1:2] in (["--fixture"], ["--walkthrough"]):
        project = Path.cwd().resolve()
        assert project.parent.name.startswith("harness6-examples-") and project.name == sys.argv[2]
        exercise(project, sys.argv[2], walkthrough=sys.argv[1] == "--walkthrough")
    else:
        build()
