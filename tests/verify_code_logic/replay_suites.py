"""Run seven reviewed renderer suites on the source version belonging to each ledger."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import json
import subprocess
import sys

SUITES = {
    "fixes": 8,
    "six-gaps-fixes": 15,
    "seven-gaps-fixes": 15,
    "recovery-and-eps": 12,
    "formula-recovery-fixes": 6,
    "five-gaps-fixes": 10,
    "pbr-financial-cutoffs": 6,
}


def run(args, suite):
    folder = args.archive / ("20261226-renderer-" + suite)
    checks = folder / "checks"
    snapshot = "verified-snapshot" if suite in ("fixes", "formula-recovery-fixes") else "snapshot"
    root = folder / snapshot / "shared/renderer"
    work = args.output / suite
    command = [
        sys.executable,
        "-I",
        "-B",
        "-X",
        "utf8",
        str(args.scripts / "logic.py"),
        "run",
        "--root",
        str(root),
        "--work",
        str(work),
        "--checks",
        str(checks),
        "--examples",
        str(args.examples),
        "--timeout",
        "450",
    ]
    proc = subprocess.run(command, capture_output=True, timeout=1400)
    (args.output / (suite + ".log")).write_bytes(proc.stdout + proc.stderr)
    doc = json.loads(proc.stdout)
    if "report" not in doc:
        raise ValueError(doc)
    report = json.loads(Path(doc["report"]).with_name("results.json").read_bytes())
    checks = report["checks"]
    assert proc.returncode == 0 and all(c["states"] == ["MATCH"] for c in checks), doc
    assert all(
        c["engines"][name]["status"] == "PASS" for c in checks for name in ("crosshair", "z3", "hypothesis")
    )
    cases = [s for c in checks for s in c["check"]["cases"]]
    observed = [s for c in checks for s in c["samples"] if "actual" in s]
    assert len(cases) == SUITES[suite] and len(observed) >= len(cases)
    summary = dict(
        suite=suite,
        revision=report["revision"],
        subject=report["subject"],
        checks=len(checks),
        fixed=len(cases),
        observations=len(observed),
        engines=report["versions"],
        options=report["options"],
    )
    print(suite, len(checks), len(cases), len(observed), flush=True)
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path, required=True)
    p.add_argument("--scripts", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--jobs", type=int, default=2)
    p.add_argument("--examples", type=int, default=100)
    args = p.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        summaries = list(pool.map(lambda n: run(args, n), SUITES))
    assert sum(s["checks"] for s in summaries) == 28
    (args.output / "summary.json").write_text(json.dumps(summaries, indent=2), encoding="utf8")
