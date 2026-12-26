"""Attach a real, archived settings workflow and check that a paused whole-project run cannot pass."""

import sys
from pathlib import Path
import subprocess
import json


def write(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, indent=2), "utf8")


def main(skill, root, work):
    rel = "src/task_tracker/config.py"
    checks = work / "checks"
    manifest = work / "evidence.json"
    assert not work.exists()
    assert (root / rel).is_file() and not work.is_relative_to(root)
    quote = "max_open_tasks" + chr(96) + " 必須大於零"
    test = "self.assertEqual(settings.max_open_tasks, 3)"
    write(
        checks / "model.py",
        '''def settings(limit:int, days:int) -> bool:
    """
    pre: -10 <= limit <= 10 and -10 <= days <= 10
    post: __return__ == (limit > 0 and days >= 0)
    """
    if limit < 1:
        return False
    return days > -1
''',
    )
    write(
        checks / "properties.py",
        """from hypothesis import strategies as st
from z3 import Ints,And,Not,Or

def expected_settings(limit,days):
    return not (limit<=0 or days<0)

def inputs_settings():
    return st.tuples(st.integers(-10,10),st.integers(-10,10))

def constraints_settings():
    limit,days=Ints("limit days")
    return {"integers":(And(limit>=-10,limit<=10,days>=-10,days<=10),
            And(limit>=1,days>-1)==Not(Or(limit<=0,days<0)),[limit,days])}
""",
    )
    write(
        checks / "support/probe.py",
        """import json,sys
from pathlib import Path
sys.path.insert(0,"src")
from task_tracker import TaskTrackerSettings
rows=[]
for c in json.load(sys.stdin)["cases"]:
    n,d=c["args"]
    p=Path("synthetic.json")
    p.write_text(json.dumps(dict(max_open_tasks=n,default_due_days=d)),encoding="utf8")
    try:
        cfg=TaskTrackerSettings.from_json(p)
        ok=(cfg.max_open_tasks,cfg.default_due_days)==(n,d)
    except ValueError:
        ok=False
    rows.append(dict(id=c["id"],actual=ok))
print(json.dumps(rows))
""",
    )
    write(
        checks / "ledger.json",
        dict(
            version=1,
            adapters=dict(py=dict(argv=["{python}", "probe.py"])),
            rules=[
                dict(
                    id="valid",
                    kind="contract",
                    text="positive limit and nonnegative delay",
                    basis=dict(path="README.md", quote=quote),
                )
            ],
            checks=[
                dict(
                    id="settings",
                    rule="valid",
                    adapter="py",
                    sources=[dict(path=rel, quote="def from_json(")],
                    tests=[dict(path="tests/test_service.py", quote=test)],
                    cases=[
                        dict(args=pair, expect=value)
                        for pair, value in [([0, 1], False), ([1, 0], True), ([1, -1], False), ([3, 7], True)]
                    ],
                )
            ],
        ),
    )
    tech = "TECH-settings"
    write(
        manifest,
        dict(
            version=1,
            language=dict(
                reviewed=True,
                items=[
                    dict(
                        id=tech,
                        owner="task_tracker.config",
                        name="TaskTrackerSettings",
                        role="class",
                        source=rel,
                        quote="class TaskTrackerSettings:",
                    )
                ],
            ),
            suites=[
                dict(
                    name="configuration",
                    checks="checks",
                    targets=dict(settings=dict(target=rel + "::TaskTrackerSettings.from_json", terms=[tech])),
                )
            ],
        ),
    )
    cmd = [
        sys.executable,
        "-I",
        "-B",
        "-X",
        "utf8",
        str(skill / "scripts/logic.py"),
        "cycle",
        "--root",
        str(root),
        "--work",
        str(work / "records"),
        "--examples",
        "15",
        "--max-batches",
        "1",
        "--evidence",
        str(manifest),
    ]
    for phase, flags in [("pause", []), ("resume", ["--resume"])]:
        raw = subprocess.run(cmd + flags, capture_output=True, timeout=300)
        data = json.loads(raw.stdout)
        write(work / (phase + ".json"), data)
        assert data["state"] == "PAUSED" and not data["complete"], str(data)[:400]
        folder = Path(data["report"]).parent
        supplements = json.loads((folder / "supplements.json").read_bytes())
        [link] = supplements["links"]
        assert link["states"] == ["MATCH"], str(link.get("notes"))[:200]
        assert all(
            link["engines"][engine]["status"] == "PASS" for engine in ("z3", "hypothesis", "crosshair")
        )
        assert len(link["samples"]) >= 4 and all("actual" in s for s in link["samples"])
        assert not all(g["passed"] for g in data["gates"].values())
        print(phase, data["state"], data["run"], len(link["samples"]), link["states"], flush=True)
        if phase == "pause":
            first = data["run"]
        else:
            assert first == data["run"]


if __name__ == "__main__":
    main(*(Path(a).resolve() for a in sys.argv[1:]))
