"""Exercise a separate copy with real transfer assertions. Keep the original GAP intact."""

import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from experiment import PY, command, load, sha, tree, validate
from fixtures import HERE, VV, build, save
from oracle import SPEC, require


def supplement(path):
    path.mkdir(parents=True, exist_ok=False)
    pin = validate()
    product, checks = build(path)
    tests = HERE / "adapters/test_transfer.py.txt"
    shutil.copyfile(tests, product / "test_transfer.py")
    ledger = load(checks / "ledger.json")
    ledger["checks"] = [r for r in ledger["checks"] if r["id"] == "move"]
    ledger["rules"] = [r for r in ledger["rules"] if r["id"] == "rule_move"]
    ledger["checks"][0]["tests"] = [
        {"path": "test_transfer.py", "quote": "self.assertEqual(transfer(5, 2, 5)"}
    ]
    save(checks / "ledger.json", ledger)
    original = tree(product)
    logs = path / "logs"
    data = {"pin": pin, "tests": sha(tests), "source": sha(product / "movement.py"), "controls": {}}
    for label, file in [
        ("positive", "movement"),
        ("threshold", "strict_balance"),
        ("credit", "lost_credit"),
        ("restored", "movement"),
    ]:
        tmp = path / label
        tmp.mkdir()
        shutil.copyfile(product / (file + ".py"), tmp / "movement.py")
        shutil.copyfile(tests, tmp / "test_transfer.py")
        p = command(
            logs,
            label,
            [
                "docker",
                "run",
                "--rm",
                "--pull=never",
                "--network=none",
                "--read-only",
                "--user=65534:65534",
                "--security-opt=no-new-privileges",
                "--cap-drop=ALL",
                "--pids-limit=80",
                "--memory=256m",
                "--tmpfs",
                "/tmp:rw,size=64m,mode=1777",
                "--mount",
                f"type=bind,src={tmp},dst=/input,readonly",
                "-w",
                "/input",
                SPEC["image"],
                "python",
                "-I",
                "-B",
                "-c",
                "import sys,unittest;sys.path.insert(0,'/input');unittest.main(module=None)",
                "-v",
                "test_transfer",
            ],
            timeout=150,
        )
        text = p.stderr.decode("utf8")
        data["controls"][label] = {
            "exit": p.returncode,
            "source": sha(tmp / "movement.py"),
            "ran": "Ran 3 tests" in text,
            "error": "ERROR" in text,
            "failed": [s.split()[1] for s in text.splitlines() if s.startswith("FAIL:")],
        }
    work = path / "work"
    base = ["--root", product, "--work", work]
    definition = {
        "id": "TECH-transfer",
        "owner": "movement.py",
        "name": "transfer",
        "role": "function",
        "source": "movement.py",
        "quote": "def transfer(",
    }
    save(
        path / "evidence.json",
        {
            "version": 1,
            "language": {"reviewed": True, "items": [definition]},
            "suites": [],
            "causes": {},
            "technical": {},
        },
    )
    for label, verbs in [
        ("scan", ["scan"]),
        ("prepare", ["prepare"]),
        ("glossary", ["glossary", "--evidence", path / "evidence.json"]),
        ("preflight", ["run", "--preflight"]),
        ("run", ["run", "--examples", "12"]),
        ("replay", ["replay", "--check", "move"]),
    ]:
        extra = ["--checks", checks, "--timeout", "180"] if label in ("preflight", "run", "replay") else []
        p = command(logs, label, [*PY, VV / "scripts/logic.py", *verbs, *base, *extra], cwd=path)
        v = json.loads(p.stdout)
        print(label, p.returncode, v.get("state"), str(v.get("reason", ""))[:180], flush=True)
        data[label] = {"exit": p.returncode, "state": v.get("state")}
        if label == "run" and v.get("report"):
            r = load(Path(v["report"]).parent / "results.json")["checks"][0]
            data.update(samples=r["samples"], engines={k: t["status"] for k, t in r["engines"].items()})
        if label == "replay":
            data["replayed"] = v.get("results", {}).get("move", {})
    require(tree(product) == original and pin == validate(), "source changed")
    save(path / "transfer.json", data)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    supplement(cli.parse_args().out.resolve())
