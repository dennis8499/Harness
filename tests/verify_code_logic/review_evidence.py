"""Summarize local test runs without publishing transcripts or project data."""

import hashlib
import json
import re
import sys
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]


def read(p):
    return json.loads(p.read_text("utf-8-sig"))


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def dialogue(folder):
    terms = {
        "V-start": ["詞彙", "規格帳", "實作帳", "Python", "Z3", "Hypothesis", "CrossHair"],
        "V-batch": ["order.py", "test_order.py", "核准", "調整", "暫緩"],
        "V-repair": ["90", "91", "12", "全案", "增量", "重驗"],
    }
    groups = {}
    for arm in ("control", "previous", "current"):
        cases = {}
        for path in sorted((folder / arm).glob("*.json")):
            data = read(path)
            assert data["ok"] and data["case"] in terms
            if arm == "current":
                assert data["skill_sha256"] == digest(ROOT / "skills/verify-code-logic/SKILL.md")
            body = " ".join(e.get("text", "") for e in data["events"])
            outputs = cases.setdefault(data["case"], {})
            outputs[data["model"]] = dict(
                missing=[k for k in terms[data["case"]] if k not in body],
                response_sha256=hashlib.sha256(body.encode()).hexdigest(),
            )
        assert len(cases) == 3 and all(len(row) == 3 for row in cases.values())
        groups[arm] = dict(
            cases=cases, matched=sum(not x["missing"] for c in cases.values() for x in c.values())
        )
    return dict(terms=terms, arms=groups)


def report(base):
    package = ROOT / "dist/verify-code-logic-2.3.0.zip"
    sha = digest(package)
    assert package.with_suffix(".sha256").read_text("ascii").split()[0] == sha
    with ZipFile(package) as z:
        files = len(z.namelist())
        for name in z.namelist():
            assert z.read(name) == (ROOT / "skills" / name).read_bytes(), name
    smoke = (base / "package-final.log").read_text("utf-8-sig")
    assert sha in smoke and "2.2 upgrade" in smoke and "replay --full --check discount REPRODUCED" in smoke
    checks = {}
    for group, log in [
        ("engine", "release-final.log"),
        ("overlay", "extra.log"),
        ("dialogue", "dialogue-tests.log"),
    ]:
        result = (base / log).read_text("utf-8-sig").strip()
        assert result.endswith("OK"), group
        checks[group] = int(re.search(r"Ran (\d+) tests", result)[1])
    assert "18 C# cases passed" in (base / "cs2.log").read_text("utf-8-sig")
    checks["dotnet"] = 18
    assert (base / "packaged-cycle.log").read_text("utf-8-sig").strip().endswith("OK")
    old = read(base / "legacy.json")
    assert not old["verified"] and old["state"] == "HISTORICAL"
    git = read(base / "wiki-git.json")
    assert len(git["samples"]) == 5
    assert all(
        "missing executable git" in r["unverified"] and not r.get("confirmed")
        for r in git["samples"].values()
    )
    tracker = []
    for v in ("3.11", "3.14"):
        inputs = [
            read(base / "tracker" / (v + "-" + part + ".json"))
            for part in ("fixtures", "approved", "parallel")
        ]
        a, b, c = inputs
        assert a["python"] == b["python"] == c["python"]
        assert all(row["match"] for row in c["cases"].values())
        tracker.append(
            dict(
                python=a["python"],
                fixtures=a["fixtures"],
                approved=b["scenarios"],
                operations=b["operations"],
                parallel=len(c["cases"]),
            )
        )
    dotnet = read(base / "symphony/recheck.json")
    native = dotnet["native"]
    assert (dotnet["pairs"], native["at_least"], native["branches"]) == (34, 938, 1021)
    renderer = {}
    for path in (base / "renderer-compare/before").glob("*.json"):
        before = read(path)["samples"]
        after = read(base / "renderer-compare/after" / path.name)["samples"]
        assert [(s["args"], s["expected"]) for s in before] == [(s["args"], s["expected"]) for s in after]
        assert all(
            s["reproduced"] and s["actual"] == s["repeat"] and s["actual"] != s["expected"] for s in before
        )
        assert all(s["expected"] == s["actual"] for s in after)
        renderer[path.stem] = dict(reproduced_before=len(before), match_after=len(after))
    assert len(renderer) == 6 and sum(r["match_after"] for r in renderer.values()) == 15
    snapshots = []
    for phase in ("pause", "resume"):
        item = read(base / "tracker-cycle" / (phase + ".json"))
        folder = Path(item["report"]).parent
        (link,) = read(folder / "supplements.json")["links"]
        progress = read(folder / "coverage.json")["progress"]
        assert item["state"] == "PAUSED" and not item["complete"] and link["states"] == ["MATCH"]
        snapshots.append(
            dict(
                run=item["run"],
                state=item["state"],
                batches=progress["batches"],
                product_samples=sum("actual" in x for x in link["samples"]),
                workflow=link["states"],
            )
        )
    assert snapshots[0]["run"] == snapshots[1]["run"] and snapshots[1]["batches"] > snapshots[0]["batches"]
    suites = read(base / "release-renderer/summary.json")
    assert sum(r["fixed"] for r in suites) == 72 and sum(r["checks"] for r in suites) == 28
    return dict(
        version="2.3.0",
        package=dict(files=files, sha256=sha),
        checks=checks,
        dialogue=dialogue(base / "dialogue-release"),
        historical_candidates=len(old["inputs"]["cases"]),
        git=dict(functions=git["functions"], missing_git=len(git["samples"])),
        tracker=tracker,
        linked_check=snapshots,
        dotnet=dict(
            pairs=dotnet["pairs"],
            observed_branches_min=native["at_least"],
            branch_total=native["branches"],
            native_passed=native["passed"],
            native_tests=native["tests"],
        ),
        renderer=dict(batches=suites, before_after=renderer),
    )


if __name__ == "__main__":
    summary = report(Path(sys.argv[1]).resolve())
    Path(sys.argv[2]).write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", "utf8")
    print(summary["checks"], summary["package"])
