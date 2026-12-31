"""Portable data-only validation. Files in an input archive are never executed or extracted."""

import json
from pathlib import PurePosixPath
import re
import zipfile

from common import HERE, ROOT, VERSION, sha, stamp, get
from registry import CLAIMS
from audit import registry, gold, require, GROUPS, SLOTS
from score import calculate
from presentation import markdown, webpage
from live import EFFORT, MODEL, PROTOCOL


def json_bytes(doc):
    return (json.dumps(doc, indent=2, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n").encode()


def strict(raw):
    def pairs(items):
        d = dict(items)
        require(len(d) == len(items), "duplicate json key")
        return d

    def reject(_):
        raise ValueError("non-finite number")

    return json.loads(raw.decode("utf8"), object_pairs_hook=pairs, parse_constant=reject)


def checksums(files):
    return "".join(
        f"{sha(raw)}  {name}\n" for name, raw in sorted(files.items()) if name != "SHA256SUMS"
    ).encode()


def safe_name(name):
    p = PurePosixPath(name)
    return (
        not p.is_absolute()
        and p.as_posix() == name
        and ".." not in p.parts
        and "\\" not in name
        and ":" not in name
        and not any(ord(x) < 32 for x in name)
    )


def archive(path, files):
    require(not path.exists() and not path.with_suffix(".sha256").exists(), "output already exists")
    path.parent.mkdir(exist_ok=True, parents=True)
    with zipfile.ZipFile(path, "x") as z:
        for name, value in sorted(files.items()):
            require(safe_name(name), "unsafe name")
            z.writestr(zipfile.ZipInfo(name), value, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    digest = sha(path.read_bytes())
    path.with_suffix(".sha256").write_text(f"{digest}  {path.name}\n", encoding="ascii", newline="\n")
    return digest


def read(path, anchor=None):
    require(path.is_file() and path.stat().st_size < 80_000_000, "bundle not found or too large")
    if not anchor:
        anchor = path.with_suffix(".sha256").read_text("ascii").split()[0]
    require(
        re.fullmatch(r"[0-9a-fA-F]{64}", anchor) and sha(path.read_bytes()) == anchor.lower(),
        "external SHA-256 mismatch",
    )
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        require(len(infos) < 4000 and sum(i.file_size for i in infos) < 160_000_000, "oversize archive")
        require(
            len(infos) == len({i.filename.casefold() for i in infos})
            and all(safe_name(i.filename) for i in infos),
            "unsafe or duplicate path",
        )
        return {i.filename: z.read(i) for i in infos}


def derived(lock, records, trials):
    card, controls, attacks = calculate(lock, records, trials)
    outputs = {
        "SCORECARD.json": json_bytes(card),
        "REPORT.md": markdown(card, lock, attacks).encode(),
        "REPORT.html": webpage(card, lock, attacks).encode(),
        "challenges/results.json": json_bytes(attacks),
        "challenges/controls.json": json_bytes(controls),
        "usability/results.json": json_bytes({k: v for k, v in card["rows"].items() if k.startswith("UX")}),
        "reviews/gaps.json": json_bytes(
            {k: v for k, v in {**card["rows"], **card["trials"]}.items() if v["status"] != "PASS"}
        ),
        "counterexamples/product.json": json_bytes(
            {k: v["observed"] for k, v in card["rows"].items() if k.startswith("C") or k == "E03"}
        ),
        "reproduce/commands.json": json_bytes({k: v["procedure"] for k, v in CLAIMS.items()}),
    }
    for name, d in records.items():
        outputs[f"execution-logs/{name}.json"] = json_bytes(
            {
                k: {
                    key: v[key]
                    for key in ("start", "end", "command", "exit", "stderr", "before", "after", "input")
                }
                for k, v in d["events"].items()
            }
        )
        outputs[f"fixtures/{name}.json"] = json_bytes(d["inputs"])
    return card, outputs


# The initial cohort predates command-preserving pause/resume in the transport.
# Include its exact client as evidence only. It is never executed by the verifier.
INITIAL_CLIENT = "2cc40d190608abf6659d22e634fa3e308c28c9c5e6d9da0ffd83f13e1788ec94"
PREVIOUS_SUMS = "8f6ee07eeadf7d3d2948ffd324ca0559c91b51773dca6110bad8764da8ab8e86"


# Older snapshots must match their entire original source manifest.
# Each interface is regraded by the local versioned registry.
PRIOR_SOURCES = {
    "2.3.11": "d8fbdd944d4d8335506bb8205237faa9534d810f709502f0c40114c3e87d8273",
    "2.3.10": "0b3abdca1970b898d8a90d6963afc3983422e03c1f9d64c15428dbfa3f69febf",
    "2.3.9": "c5e3e75ca6a8285230146262b82d360952b868ea346ce6fa1d081a53de2609ef",
    "2.3.5": "96585eb61fec3297d67acdaf27520f33ea421809770936d1ff04623e82a1a2cc",
    "2.3.8": "d24ebf3fa67778f9b265c91db0cdf1fb8e44b3aa248bcc85ce7c14e821b08f96",
    "2.3.6": "035d98b98ce9c9b04fa72fb3eb5bcd785c2795a405d70dce748a28579a7ffaa3",
    "2.3.7": "85bdb76c434a9eb1264a7c2ca9deb2945f88b94f946f3d1f4473adbf077ecc71",
}


def check_client(plan, client, lock):
    digest = sha(client)
    if lock["version"] == "2.3.5":
        return digest == plan["runner"] == INITIAL_CLIENT and plan.get("protocol", 1) == 1
    expected = {
        name: lock["source"]["benchmarks/verify_code_logic/" + name]
        for name in ("audit.py", "score.py", "oracle.py", "registry.py", "dialogue.py", "fixtures.py")
    }
    return (
        plan.get("protocol") == PROTOCOL
        and digest == plan["runner"] == sha((HERE / "live.py").read_bytes())
        and plan.get("grading") == expected
        and plan.get("oracle") == lock["oracle"]
        and plan.get("requirements") == lock["requirements"]
    )


def materialize(folder, trials_dir=None):
    lock = get(folder / "locked.json")
    seal = get(folder / "done.json")
    require(seal["lock"] == stamp(lock) and seal["portable"] is True, "collection not sealed")
    files = {name: (ROOT / name).read_bytes() for name in lock["source"]}
    require({n: sha(b) for n, b in files.items()} == lock["source"], "source changed since freeze")
    files["CAPABILITIES.json"] = json_bytes(lock["capabilities"])
    files["REQUIREMENTS.json"] = json_bytes(registry())
    files["oracle/reference.json"] = json_bytes(gold())
    files["reproduce/README.md"] = (HERE / "README.md").read_bytes()
    records = {}
    for group in GROUPS:
        for i in ("1", "2"):
            k = group + "-" + i
            path = folder / (k + ".json")
            raw = path.read_bytes()
            require(sha(raw) == seal["captures"][k], "raw changed since capture")
            records[k] = strict(raw)
            files["observations/" + path.name] = raw
    trials = {}
    if trials_dir:
        plan = get(trials_dir / "plan.json")
        files["agent-trials/runner.txt"] = (trials_dir / "runner.txt").read_bytes()
        require(
            plan["slots"] == SLOTS
            and plan["model"] == MODEL
            and plan["effort"] == EFFORT
            and plan["skill"] == stamp(lock["skill"])
            and check_client(plan, files["agent-trials/runner.txt"], lock)
            and plan["fixtures"] == sha((HERE / "fixtures.py").read_bytes()),
            "blind protocol/version mismatch",
        )
        files["agent-trials/plan.json"] = json_bytes(plan)
        require({p.stem for p in trials_dir.glob("AI*.json")} == set(SLOTS), "incomplete trial registry")
        for k in SLOTS:
            r = get(trials_dir / (k + ".json"))
            trials[k] = r
            files["agent-trials/" + k + ".json"] = json_bytes(r)
    card, generated = derived(lock, records, trials)
    meta = dict(
        format=1, lock=lock, receipt=seal, mode=card["mode"], raw={n: sha(v) for n, v in files.items()}
    )
    files["MANIFEST.json"] = json_bytes(meta)
    files.update(generated)
    files["SHA256SUMS"] = checksums(files)
    return files


def verify(files):
    require(files["SHA256SUMS"] == checksums(files), "internal SHA-256 mismatch")
    meta = strict(files["MANIFEST.json"])
    lock = meta["lock"]
    # Regrade only the exact archived cohort with the same trusted local scoring code.
    # The historic launcher is data, never loaded or executed.
    previous = lock["version"] == "2.3.5"
    prior_snapshot = stamp(lock["source"]) == PRIOR_SOURCES.get(lock["version"])
    require(
        meta["format"] == 1
        and (lock["version"] == VERSION or prior_snapshot)
        and meta["mode"] in ("offline", "release"),
        "schema or version",
    )
    require(meta["receipt"]["lock"] == stamp(lock) and meta["receipt"]["portable"] is True, "freeze drift")
    for n, digest in meta["raw"].items():
        require(sha(files[n]) == digest, "raw receipt mismatch " + n)
    require({n: sha(files[n]) for n in lock["source"]} == lock["source"], "source digest")
    prefix = "skills/verify-code-logic/"
    require(
        {n[len(prefix) :]: sha(files[n]) for n in files if n.startswith(prefix)} == lock["skill"],
        "subject digest",
    )
    for p in HERE.glob("*.py"):
        if prior_snapshot and p.name in (
            "bundle.py", "common.py", "audit.py", "registry.py", "score.py", "presentation.py", "collect.py"
        ):
            continue
        if previous and p.name not in (
            "audit.py",
            "score.py",
            "oracle.py",
            "registry.py",
            "dialogue.py",
            "fixtures.py",
        ):
            continue
        if not p.name.startswith("test_"):
            require(
                sha(p.read_bytes()) == lock["source"]["benchmarks/verify_code_logic/" + p.name],
                "trusted grader differs " + p.name,
            )
    require(
        files["REQUIREMENTS.json"] == json_bytes(registry(lock["version"]))
        and files["oracle/reference.json"] == json_bytes(gold())
        and files["CAPABILITIES.json"] == json_bytes(lock["capabilities"]),
        "oracle or denominator changed",
    )
    records = {}
    for g in GROUPS:
        for i in ("1", "2"):
            k = g + "-" + i
            raw = files["observations/" + k + ".json"]
            require(sha(raw) == meta["receipt"]["captures"][k], "receipt replaced " + k)
            records[k] = strict(raw)
    trials = {}
    if meta["mode"] == "release":
        plan = strict(files["agent-trials/plan.json"])
        require(
            plan["slots"] == SLOTS
            and plan["skill"] == stamp(lock["skill"])
            and plan["model"] == MODEL
            and plan["effort"] == EFFORT
            and check_client(plan, files["agent-trials/runner.txt"], lock)
            and plan["fixtures"] == sha((HERE / "fixtures.py").read_bytes()),
            "live source mismatch",
        )
        trials = {s: strict(files["agent-trials/" + s + ".json"]) for s in SLOTS}
    card, generated = derived(lock, records, trials)
    require(
        all(files.get(k) == v for k, v in generated.items()), "regraded summary or derived evidence differs"
    )
    raw = set(lock["source"]) | {
        "CAPABILITIES.json",
        "REQUIREMENTS.json",
        "oracle/reference.json",
        "reproduce/README.md",
    }
    raw.update(f"observations/{k}.json" for k in records)
    if trials:
        raw.update(["agent-trials/plan.json", "agent-trials/runner.txt"])
        raw.update("agent-trials/" + s + ".json" for s in SLOTS)
    require(
        set(meta["raw"]) == raw and set(files) == raw | set(generated) | {"SHA256SUMS", "MANIFEST.json"},
        "unregistered or missing file",
    )
    if previous:
        require(sha(files["SHA256SUMS"]) == PREVIOUS_SUMS, "unrecognized historic receipt")
    return card


def export(files, folder):
    """Only emit reviewed reports and JSON data. No programs from the input."""
    verify(files)
    folder.mkdir(parents=True, exist_ok=False)
    for name, raw in files.items():
        if name in ("REPORT.md", "REPORT.html", "reproduce/README.md") or (
            name.endswith(".json") and not name.startswith(("skills/", "benchmarks/"))
        ):
            dest = folder / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)
