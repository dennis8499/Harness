"""Offline black-box comparison of packaged CLIs, with no customer files."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

DIST=Path(__file__).resolve().parents[1]/"dist"


def save(path, value):
    path.write_bytes(json.dumps(value,ensure_ascii=False,indent=2).encode("utf8"))


def replay(root, version):
    archive = DIST/f"harness-skill-{version}.zip"
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    assert f"{digest}  {archive.name}" in (DIST/"SHA256SUMS.txt").read_text("ascii").splitlines()
    with ZipFile(archive) as z:
        z.extractall(root)
    cli = root/"skills/harness/scripts/workflow.py"
    project = root/"project"
    project.mkdir()

    def command(verb, work="demo", *args):
        p=subprocess.run([sys.executable,"-I","-B","-X","utf8",cli,verb,work,*args],
                         cwd=project,capture_output=True,timeout=45)
        result=json.loads(p.stdout)
        assert p.returncode in (0,2) and "reason" not in result, (verb,result.get("reason"),p.stderr[:160])
        return result

    command("member-example")
    work = project/".harness/specs/demo"
    path = work/"verification/ledger.json"
    ledger=json.loads(path.read_bytes())
    questions=[dict(id=f"Q-{n:02}",kind="scope",source="request.json",prompt=f"是否納入舊版匯出格式 {n}？",
                    scenario="舊版匯出",observed="尚未納入",impact="本次驗收範圍",
                    options={"A":"納入","B":"排除"},recommend="B",reason="另案處理") for n in range(1,8)]
    ledger["questions"]=questions
    save(path,ledger)
    sheet=command("follow-up","demo","--write")
    answers=[dict(id=q["id"],choice="B",quote=q["id"]+" 選 B",source="reply") for q in questions]
    save(work/"reply.json",dict(work="demo",revision=sheet["revision"],answers=answers))
    done=command("resolve","demo","--file","reply.json")
    assert not done["questions"] and len(done["answers"])==7
    for n,a in enumerate(answers,2):
        ledger["decisions"].append(dict(id=f"DEC-{n:02}",kind="scope",question=a["id"],choice="B",
                                   source=a["quote"],text=f"排除舊版匯出格式 {n-1}",reason="另案處理"))
    save(path,ledger)
    assert not (work/"verification/results.json").exists()
    raw=command("status")
    brief=command("status","demo","--brief")
    assert not raw["can_begin"] and not brief["can_begin"]
    result=dict(version=version,phase=raw["phase"],state=raw["state"],raw_questions=len(raw["questions"]),
                brief_questions=len(brief["questions"]),can_begin=brief["can_begin"])
    html="<h1>驗收條件</h1><table>\n"+"".join(
        f"<tr><td><p>UAT-{n:03}</p>\n</td><td><p>查詢第 {n} 筆</p>\n</td>"
        f"<td><p>讀回第 {n} 筆。</p>\n</td></tr>\n" for n in range(1,60))+"</table>"
    (project/"驗收表.html").write_text(html,encoding="utf8")
    command("init","table","--request-file","驗收表.html")
    view=command("explore","table")
    result.update(fragments=len(view["fragments"]),pipes=sum(f["quote"].strip()=="|" for f in view["fragments"]))
    if version in ("6.4.0","6.5.0"):
        assert raw["owner"]=="agent" and raw["phase"]=="specification"
        assert not raw["questions"] and not brief["questions"]
        small=command("explore","table","--compact")
        assert small["revision"]==view["revision"] and small["can_begin"]==view["can_begin"]
        draft=command("scaffold","table")
        assert draft["uat_count"]==len(draft["ledger"]["acceptance"])==59
        assert not result["pipes"] and not draft["can_begin"]
        sizes=[len(json.dumps(v,ensure_ascii=False,indent=2).encode("utf8")) for v in (view,small)]
        assert sizes[1]*2 < sizes[0]
        result.update(full_bytes=sizes[0],compact_bytes=sizes[1],draft_rows=draft["uat_count"])
    return result


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    with tempfile.TemporaryDirectory(prefix="Harness-pair-") as temp:
        print(json.dumps([replay(Path(temp)/v,v) for v in ("6.3.0","6.4.0","6.5.0")],indent=2))
