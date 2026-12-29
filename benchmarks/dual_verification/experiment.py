"""Collect a version-bound VCL experiment. All targets are generated in a new work directory."""

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fixtures import HV, ROOT, VV, build, names, save
from oracle import HERE, SPEC, expected, require, tag

PY = [sys.executable, "-I", "-B", "-X", "utf8"]
ENV = dict(
    os.environ,
    UV_OFFLINE="1",
    PIP_NO_INDEX="1",
    GIT_OPTIONAL_LOCKS="0",
    PYTHONDONTWRITEBYTECODE="1",
    PYTHONUTF8="1",
    DOTNET_CLI_TELEMETRY_OPTOUT="1",
    PIP_DISABLE_PIP_VERSION_CHECK="1",
    GIT_TERMINAL_PROMPT="0",
)
ANCHOR = HERE / "baseline.json"
PIN = "4535c373b3627d93a43fc799a6ff33c484a46b5e9ae50a23e37edd187be3ec5b"


def load(path):
    return json.loads(path.read_bytes())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def tree(folder):
    return {
        p.relative_to(folder).as_posix(): sha(p)
        for p in sorted(folder.rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts and p.suffix not in (".pyc", ".pyo")
    }


def snapshot():
    inputs = [
        "contract.json",
        "oracle.py",
        "fixtures.py",
        "models.py.txt",
        "adapters/invoke.py",
        "adapters/direct.py",
    ]
    artifacts = {}
    for product, path, archive, prefix in (
        ("harness", HV, "harness-skill-8.0.1.zip", "skills/harness/"),
        ("verify-code-logic", VV, "verify-code-logic-2.3.10.zip", "verify-code-logic/"),
    ):
        source = tree(path)
        pack = ROOT / "dist" / archive
        with zipfile.ZipFile(pack) as z:
            files = [p for p in z.namelist() if not p.endswith("/")]
            require(
                not z.testzip() and len(files) == len(source) and {prefix + k for k in source} == set(files),
                "package members " + archive,
            )
            for rel, digest in source.items():
                require(hashlib.sha256(z.read(prefix + rel)).hexdigest() == digest, "package mismatch " + rel)
        artifacts[product] = {"source": source, "zip": sha(pack)}
    other = [
        "tests/v8/requirements.json",
        "tests/v8/entry_cases.json",
        "tests/v8/run.py",
        "tests/v8/recheck_entry.py",
        "tests/v8/member_probe.py",
        "dist/harness-skill-8.0.0.zip",
    ]
    support = {key: sha(ROOT / key) for key in other}
    support.update(
        {
            "benchmarks/verify_code_logic/" + p.name: sha(p)
            for p in (ROOT / "benchmarks/verify_code_logic").glob("*.py")
        }
    )
    return {
        "protocol": 1,
        "inputs": {p: sha(HERE / p) for p in inputs},
        "versions": SPEC["packages"],
        "artifacts": artifacts,
        "support": support,
        "truth": tag(expected()),
    }


def validate():
    fresh = snapshot()
    require(
        tag(fresh) == PIN and load(ANCHOR) == fresh,
        "input drift, preserve the old protocol and create a separate version",
    )
    return tag(fresh)


def command(folder, label, args, timeout=3600, cwd=ROOT, data=None):
    folder.mkdir(exist_ok=True, parents=True)
    print(label, flush=True)
    log = folder / (label + ".log")
    require(not log.exists(), "refusing to overwrite " + label)
    p = subprocess.run(
        list(map(str, args)), cwd=cwd, env=ENV, capture_output=True, timeout=timeout, input=data, check=False
    )
    log.write_bytes(p.stdout)
    (folder / (label + ".err")).write_bytes(p.stderr)
    save(
        folder / (label + ".meta"),
        {"exit": p.returncode, "output": sha(log), "error": sha(folder / (label + ".err"))},
    )
    return p


def alignment(folder):
    """Resolve only the technical bindings of this synthetic project, never domain approvals."""
    routes = load(folder / "product/routes.json")
    items = []
    for name in names():
        filename, fn = routes[name]
        items.append(
            {
                "id": "TECH-" + name,
                "owner": filename,
                "name": fn,
                "role": "function",
                "source": filename,
                "quote": "def " + fn + "(",
            }
        )
    spec = folder / "bindings.json"
    save(
        spec,
        {
            "version": 1,
            "language": {"reviewed": True, "items": items},
            "suites": [],
            "causes": {},
            "technical": {},
        },
    )
    p = command(
        folder / "logs",
        "bindings",
        [
            *PY,
            VV / "scripts/logic.py",
            "glossary",
            "--root",
            folder / "product",
            "--work",
            folder / "work",
            "--evidence",
            spec,
        ],
        cwd=folder,
    )
    response = json.loads(p.stdout)
    require(p.returncode == 0 and response["state"] == "READY", str(response)[:400])
    save(
        folder / "technical.json",
        {
            "state": response["state"],
            "revision": response["revision"],
            "bindings": items,
            "approved": response.get("approved", {}),
        },
    )


def check_vcl(folder):
    stamp = validate()
    folder.mkdir(parents=True, exist_ok=False)
    product, checks = build(folder)
    work, logs = folder / "work", folder / "logs"
    subjects = tree(product)
    save(
        folder / "inputs.json",
        {"pin": stamp, "python": platform.python_version(), "subject": subjects, "checks": tree(checks)},
    )
    opts = ["--root", product, "--work", work]

    def cli(label, *args):
        p = command(logs, label, [*PY, VV / "scripts/logic.py", *args, *opts], cwd=folder)
        try:
            doc = json.loads(p.stdout)
        except ValueError as exc:
            raise ValueError(label + " output " + p.stderr.decode("utf8", "replace")[-450:]) from exc
        print(p.returncode, doc.get("state"), str(doc.get("issues", doc.get("reason", "")))[:410], flush=True)
        return p.returncode, doc

    summary = {"pin": stamp}
    for label in ("scan", "prepare", "glossary"):
        code, resp = cli(label, label)
        summary[label] = {"exit": code, "state": resp.get("state")}
    params = ["--checks", checks]
    rc, pre = cli("preflight", "run", "--preflight", "--timeout", "180", *params)
    summary["preflight"] = {"exit": rc, "state": pre.get("state"), "issues": pre.get("issues")}
    require(set(pre.get("issues", {})) == {"no_product"}, "unexpected preflight failure " + str(pre)[:420])
    rc, verdict = cli("measure", "run", "--timeout", "180", "--examples", "12", *params)
    require(verdict.get("report"), str(verdict)[:300])
    report = Path(verdict["report"]).parent
    summaries = load(report / "results.json")
    summary["run"] = {
        "exit": rc,
        "state": verdict["state"],
        "counts": verdict["counts"],
        "revision": verdict["revision"],
        "id": report.name,
        "results_sha": sha(report / "results.json"),
        "counterexamples_sha": sha(report / "counterexamples.json"),
    }
    print([(i["check"]["id"], i["states"], len(i["samples"])) for i in summaries["checks"]], flush=True)
    rc, st = cli("status", "status", *params)
    summary["status"] = {"exit": rc, "state": st.get("state"), "revision": st.get("revision")}
    rc, replay = cli("replay", "replay", "--timeout", "180", *params)
    summary["replay"] = {"exit": rc, "state": replay.get("state"), "results": replay.get("results")}
    require(tree(product) == subjects, "subject changed during run")
    source = product / "crate.py"
    original = source.read_bytes()
    try:
        source.write_bytes(original + b"\n# temporary drift\n")
        rc, changed = cli("drift", "status", *params)
        summary["drift"] = {"exit": rc, "state": changed.get("state")}
    finally:
        source.write_bytes(original)
    rc, reset = cli("restore", "status", *params)
    summary["restore"] = {"exit": rc, "state": reset.get("state"), "revision": reset.get("revision")}
    require(
        tree(product) == subjects
        and tree(checks) == load(folder / "inputs.json")["checks"]
        and validate() == stamp,
        "source drift during test",
    )
    save(folder / "experiment.json", summary)
    # Record a separate technical-only resolution after the unchanged DRAFT control.
    alignment(folder)
    return summary


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    check_vcl(cli.parse_args().out.resolve())
