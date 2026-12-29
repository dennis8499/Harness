"""Run fresh workspaces twice. The second run launches in an independent portable tree."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import concurrent.futures
import platform
import subprocess
import tempfile
from common import HERE, ROOT, SKILL, VERSION, PY, now, tree, sha, stamp
from fixtures import get, put, PROMPT
from collect import capture, GROUPS
from audit import registry, gold, public_surface, surface_ok, require


def sources():
    return {
        **{"skills/verify-code-logic/" + key: value for key, value in tree(SKILL).items()},
        **{"benchmarks/verify_code_logic/" + p.name: sha(p.read_bytes()) for p in HERE.glob("*.py")},
        **{name: sha((ROOT / name).read_bytes()) for name in ("README.md", "docs/verify-code-logic.md")},
    }


def freeze(groups, fetch):
    return dict(
        version=VERSION,
        source=sources(),
        skill=tree(SKILL),
        entry=all(
            PROMPT in p.read_text("utf8")
            for p in (ROOT / "README.md", ROOT / "docs/verify-code-logic.md", SKILL / "agents/openai.yaml")
        ),
        requirements=stamp(registry()),
        oracle=stamp(gold()),
        groups=groups,
        fetch=fetch,
        created=now(),
        python=sys.version.split()[0],
        platform=platform.system(),
        arch=platform.machine(),
        workers=["primary", "portable"],
        capabilities=public_surface(),
    )


def round_of_tests(dest, groups, index, fetch, jobs):
    def task(group):
        r = capture(group, fetch)
        put(dest / f"{group}-{index}.json", r)
        print(index, group, r.get("incomplete", ""), flush=True)

    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(task, groups))


def work(dest, groups=GROUPS, fetch=False, jobs=3):
    dest = dest.resolve()
    dest.mkdir(parents=True, exist_ok=False)
    locked = freeze(groups, fetch)
    put(dest / "locked.json", locked)
    print("freeze", stamp(locked), flush=True)
    print("public surface", surface_ok(locked["capabilities"]), flush=True)
    round_of_tests(dest, groups, 1, fetch, jobs)
    with tempfile.TemporaryDirectory(prefix="vcl-portable-") as d:
        tmp = Path(d).resolve()
        for name, digest in locked["source"].items():
            p = tmp / name
            p.parent.mkdir(exist_ok=True, parents=True)
            payload = (ROOT / name).read_bytes()
            require(sha(payload) == digest, "source changed during collection")
            p.write_bytes(payload)
        runner = tmp / "benchmarks/verify_code_logic/runner.py"
        subprocess.run([*PY, runner, "portable", dest, str(jobs)], cwd=tmp, check=True)
    require(locked["source"] == sources(), "snapshot changed")
    put(
        dest / "done.json",
        dict(
            lock=stamp(locked),
            finished=now(),
            portable=True,
            captures={p.stem: sha(p.read_bytes()) for p in dest.glob("*-?.json")},
        ),
    )


if __name__ == "__main__" and sys.argv[1:2] == ["portable"]:
    target = Path(sys.argv[2])
    plan = get(target / "locked.json")
    require(sources() == plan["source"], "portable snapshot")
    round_of_tests(target, plan["groups"], 2, plan["fetch"], int(sys.argv[3]))
