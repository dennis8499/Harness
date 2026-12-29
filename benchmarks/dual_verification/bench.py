"""Dual verification. Verification reads data only and never starts a model or a product."""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capture import archive_v, collect, release_h
from experiment import ENV, HERE, PIN, PY, ROOT, command, load, sha, tree, validate
from fixtures import build, names
from name_probe import IMAGE
from oracle import expected, require, tag, wire
from reporting import pretty, render

DISTRIBUTION = ROOT / "docs/dual-verification"
VCL = ROOT / "benchmarks/verify_code_logic/bench.py"
TESTS = ROOT / "tests/v8"


def judges():
    files = [p for p in HERE.rglob("*") if p.is_file() and p.suffix in (".py", ".txt", ".json")]
    files += [TESTS / k for k in ("check_receipts.py", "reproduce_linux.py", "ux_probe.py")]
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in files}


def binding(data):
    require(tag(data["baseline"]) == validate() == PIN, "frozen reference changed")
    require(
        data["entries"] == load(TESTS / "entry_cases.json")
        and data["test_hash"] == sha(HERE / "adapters/test_transfer.py.txt")
        and all(k["image"] == IMAGE for k in data["names"]),
        "probe dependency mismatch",
    )
    require(
        data["linux_log"].startswith(data["harness"]["zip"] + "  /input/dist/")
        and data["linux_log"].endswith("OK\n"),
        "Linux package mismatch",
    )
    # Independently reconstruct the exact products, routes and inputs as bytes, without executing them.
    with tempfile.TemporaryDirectory(prefix="dual-input-") as tmp:
        product, checks = build(Path(tmp))
        subjects, inputs = tree(product), tree(checks)
        routes = load(product / "routes.json")
    for row in data["observations"]:
        require(
            row["inputs"]["subject"] == subjects and row["inputs"]["checks"] == inputs,
            "different VCL fixture",
        )
        for term in row["technical"]["bindings"]:
            require(
                [term["owner"], term["name"]] == routes[term["id"].removeprefix("TECH-")], "binding drift"
            )
    truths = expected()
    batch = {name: [*routes[name], [r["args"] for r in truths[group]]] for name, group in names().items()}
    targets = {routes[k][0] for k in names()} | {"reconcile.py"}
    direct = {k: subjects[k] for k in targets}
    direct["direct.py"] = sha(HERE / "adapters/direct.py")
    require(
        all(h["input_hash"] == tag(batch) and h["source"] == direct for h in data["direct"]),
        "different direct fixture",
    )


def files(folder):
    require(folder.is_dir() and not folder.is_symlink(), "expected an evidence folder")
    records = {}
    for p in folder.rglob("*"):
        require(not p.is_symlink() and not (hasattr(p, "is_junction") and p.is_junction()), "linked evidence")
        if p.is_file() and p != folder / "manifest.json":
            records[p.relative_to(folder).as_posix()] = sha(p)
    return records


def manifest(folder, anchor=None):
    file = folder / "manifest.json"
    require(file.is_file() and not file.is_symlink(), "missing manifest")
    observed = sha(file)
    require(anchor is None or observed == anchor.lower(), "manifest hash mismatch")
    doc = load(file)
    require(
        doc == {"schema": 1, "baseline": PIN, "judges": judges(), "files": files(folder)},
        "file missing, added or modified, or grader drift",
    )
    return observed


def reconcile(folder):
    data = load(folder / "observations.json")
    require(
        set(data)
        == {
            "baseline",
            "identities",
            "observations",
            "direct",
            "transfers",
            "names",
            "test_hash",
            "linux",
            "linux_log",
            "entries",
            "ux",
        },
        "unexpected data schema",
    )
    bundle = folder / "verifier.zip"
    h = folder / "harness-raw"
    data.update(verifier=archive_v(bundle), harness=release_h(h))
    binding(data)
    # Use the two trusted source-tree readers. No scripts from an archive are loaded.
    for script, args in (
        (VCL, ["verify", "--bundle", bundle, "--anchor", sha(bundle)]),
        (TESTS / "check_receipts.py", ["--automated", h]),
    ):
        process = subprocess.run(
            [*PY, script, *args], cwd=ROOT, env=ENV, timeout=180, capture_output=True, check=False
        )
        log = (process.stdout + process.stderr).decode("utf8", "replace")
        if script == VCL:
            result = json.loads(process.stdout)
            require(
                process.returncode in (0, 1)
                and result.get("integrity") == "VERIFIED"
                and result["metrics"] == data["verifier"]["card"]["metrics"],
                "original verifier receipt",
            )
        else:
            require(
                process.returncode == 0 and "PASS automated receipt consistency" in log,
                "original Harness receipt " + log[-160:],
            )
    return data


def verify(folder, anchor=None):
    stamp = manifest(folder, anchor)
    out = render(reconcile(folder))
    for name, body in out.items():
        require((folder / name).read_bytes() == body, "cannot reproduce " + name)
    require(manifest(folder, stamp) == stamp, "evidence drift during verification")
    m = json.loads(out["metrics.json"])
    return dict(
        integrity="VERIFIED",
        scope="offline",
        anchor=stamp,
        pinned=anchor is not None,
        **{
            k: m[k]
            for k in (
                "integrated",
                "stages",
                "thresholds",
                "matrix",
                "controls",
                "harness_requirements",
                "verifier_requirements",
            )
        },
    )


def assemble(work, out):
    require(
        not out.exists() and not out.is_relative_to(work),
        "use a new output folder outside the workspace of the run",
    )
    data = collect(work)
    binding(data)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent, prefix=".dual-") as tmp:
        folder = Path(tmp) / "report"
        folder.mkdir()
        h = work / "h1"
        raw = files(h)
        permitted = r"(?:faults|inputs|matrix|injections|replay-06|replay-11|run|member-[01])\.json|gates-\d+\.jsonl|python-\d+\.log|synthetic/(?:[A-Za-z-]+\.(?:json|md)|evidence/[0-9a-f]{64}\.json)"
        require(all(re.fullmatch(permitted, k) for k in raw), "unrecognized raw receipt")
        for rel in raw:
            target = folder / "harness-raw" / rel
            target.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(h / rel, target)
        shutil.copyfile(work / "v1/evidence.zip", folder / "verifier.zip")
        payload = {k: v for k, v in data.items() if k not in ("verifier", "harness")}
        (folder / "observations.json").write_bytes((wire(payload) + "\n").encode())
        require(data == reconcile(folder), "portable observations changed")
        for filename, content in render(data).items():
            (folder / filename).write_bytes(content)
        (folder / "manifest.json").write_bytes(
            pretty({"schema": 1, "baseline": PIN, "judges": judges(), "files": files(folder)})
        )
        result = verify(folder, sha(folder / "manifest.json"))
        require(not out.exists(), "refusing to overwrite previous receipts")
        folder.rename(out)
    return result


def run(work):
    validate()
    require(not work.is_relative_to(ROOT), "use an external work folder")
    work.mkdir(parents=True, exist_ok=False)
    steps = [
        ("v-regression", [VCL, "offline", "--jobs", "2", "--out", work / "v1"]),
        ("h-regression", [TESTS / "run.py", "--workers", "3", "--out", work / "h1"]),
        ("linux-focused", [TESTS / "reproduce_linux.py", "--focused", "--out", work / "h-posix"]),
    ]
    for i in (1, 2):
        steps.extend(
            [
                (f"session{i + 1}", [HERE / "experiment.py", work / f"session{i + 1}"]),
                (f"h-probe{i}", [HERE / "harness_probe.py", work / f"h-probe{i}"]),
                (f"s{i}", [HERE / "supplement.py", work / f"s{i}"]),
                (f"name{i}", [HERE / "name_probe.py", work / f"name{i}"]),
                (f"ux-full{i}", [TESTS / "ux_probe.py", "--out", work / f"ux-full{i}.json"]),
            ]
        )
    for label, args in steps:
        proc = command(work / "driver", label, [*PY, *args], timeout=7200)
        require(
            proc.returncode == 0, "failed step " + label + ", see " + str(work / "driver" / (label + ".err"))
        )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("verify", "assemble", "run"))
    parser.add_argument("--work", type=Path, help="external raw evidence, new folder for run")
    parser.add_argument("--out", type=Path, help="report folder, defaults to the published report for verify")
    parser.add_argument("--anchor", help="trusted SHA-256 of manifest.json")
    parser.add_argument(
        "--require-all", action="store_true", help="exit 2 when required automation or AI evidence is missing"
    )
    args = parser.parse_args(argv)
    if args.mode == "verify":
        require(not args.work, "--work is for run/assemble only")
        result = verify((args.out or DISTRIBUTION).resolve(), args.anchor)
    else:
        require(args.work and args.out and not args.anchor, "supply --work and --out for collection")
        work, out = args.work.resolve(), args.out.resolve()
        require(not out.exists() and not out.is_relative_to(work), "choose a new independent --out folder")
        if args.mode == "run":
            run(work)
        result = assemble(work, out)
    print(pretty(result).decode(), end="")
    if result["integrated"] == "FAIL":
        return 1
    if result["integrated"] != "PASS" and args.require_all:
        return 2
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (
        OSError,
        ValueError,
        KeyError,
        IndexError,
        TypeError,
        AttributeError,
        RuntimeError,
        zipfile.BadZipFile,
        subprocess.SubprocessError,
    ) as error:
        print(
            wire({"integrity": "INVALID", "integrated": "UNVERIFIED", "reason": str(error)[:500]}),
            file=sys.stderr,
        )
        sys.exit(2)
