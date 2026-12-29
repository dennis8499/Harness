"""Export observations, not a product verdict, for the portable recalculation."""

import json
import re
import zipfile

from experiment import HERE, HV, ROOT, VV, load, sha, tree, validate
from oracle import require, tag, wire


def measured(directory):
    info = load(directory / "inputs.json")
    d = load(directory / "experiment.json")
    run = directory / "work/runs" / d["run"]["id"]
    require(run.resolve().parent == (directory / "work/runs").resolve(), "unexpected report path")
    require(
        info["pin"] == d["pin"]
        and info["subject"] == tree(directory / "product")
        and info["checks"] == tree(directory / "checks"),
        "changed fixture",
    )
    require(
        d["run"]["results_sha"] == sha(run / "results.json")
        and d["run"]["counterexamples_sha"] == sha(run / "counterexamples.json"),
        "report changed",
    )
    rows = {}
    results = load(run / "results.json")
    for row in results["checks"]:
        name = row["check"]["id"]
        require(name not in rows, "duplicate measurement")
        rows[name] = {
            "states": row["states"],
            "samples": row["samples"],
            "engines": {n: m["status"] for n, m in row["engines"].items()},
            "basis": bool(row["rule"].get("basis")),
            "runtime": bool(row["check"].get("adapter")),
        }
    return {
        "summary": d,
        "inputs": info,
        "results": rows,
        "technical": load(directory / "technical.json"),
        "counterexamples": load(run / "counterexamples.json"),
    }


def portable_event(row):
    o = row.get("stdout")
    fields = (
        "state",
        "run",
        "complete",
        "revision",
        "counts",
        "processed",
        "observed",
        "pending",
        "waiting",
        "full_state",
        "remaining",
        "assessments",
        "conflicts",
    )
    out = {n: o[n] for n in fields if isinstance(o, dict) and n in o}
    if isinstance(o, dict) and isinstance(o.get("next"), dict):
        out["next"] = o["next"].get("action")
    out.update(exit=row["exit"], unmodified=row["before"] == row["after"])
    if isinstance(row.get("files"), dict) and "results" in row["files"]:
        results = row["files"]["results"]
        out["results"] = tag(results)
        if isinstance(results, dict) and "processed" in out:
            records = [s for group in results.values() for s in group.get("samples", [])]
            out["samples"] = sorted([[s.get("sample_key"), tag(s)] for s in records if "sample_key" in s])
    return out


def release_v(folder):
    raw = folder / "captures"
    frozen = load(raw / "locked.json")
    require(frozen["skill"] == tree(VV) and not frozen["fetch"], "VCL release source mismatch")
    done = load(raw / "done.json")
    require(
        done["portable"] and all(sha(raw / (k + ".json")) == h for k, h in done["captures"].items()),
        "missing VCL release capture",
    )
    return archive_v(folder / "evidence.zip")


def archive_v(bundle):
    with zipfile.ZipFile(bundle) as z:
        manifest = json.loads(z.read("MANIFEST.json"))
        frozen, done = manifest["lock"], manifest["receipt"]
        require(frozen["skill"] == tree(VV) and not frozen["fetch"], "VCL bundle subject")
        card = json.loads(z.read("SCORECARD.json"))
        requirements = json.loads(z.read("REQUIREMENTS.json"))
        require(not z.testzip() and len(z.namelist()) == len(set(z.namelist())), "invalid VCL zip")
        batches = {k: json.loads(z.read(f"observations/{k}.json")) for k in done["captures"]}
    result = {
        "sha": sha(bundle),
        "version": frozen["version"],
        "skill": tag(frozen["skill"]),
        "metadata": done,
        "card": card,
        "criteria": requirements,
        "events": [],
    }
    for i in (1, 2):
        turn = {}
        for group in ("decisions", "cycle", "resume", "proof", "layers"):
            batch = batches[f"{group}-{i}"]
            turn[group] = {name: portable_event(row) for name, row in batch["events"].items()}
        result["events"].append(turn)
    return result


def release_h(folder):
    inputs = load(folder / "inputs.json")
    require(inputs["input"] == "zip" and inputs["sources"] == tree(HV), "Harness release source mismatch")
    result = load(folder / "run.json")
    gates = []
    for path in sorted(folder.glob("gates-*.jsonl")):
        for line in path.read_text("utf8").splitlines():
            row = json.loads(line)
            r = row["response"]
            gates.append(
                [
                    row["case"],
                    r["target"],
                    row["exit"],
                    r["exit_code"],
                    r["verdict"],
                    bool(r.get("exclusions")),
                ]
            )
    tests = {}
    status = []
    for shard in result["suites"]:
        require(re.fullmatch(r"python-\d+\.log", shard["log"]), "unexpected test log")
        path = folder / shard["log"]
        body = path.read_text("utf8", errors="replace")
        # Some tests print their receipt location between unittest's header and verdict.
        for match in re.finditer(
            r"(?ms)^test_\S+ \(([^)\n]+)\)[^\n]*? \.\.\. (.*?)(?=^test_\S+ \(|^[-=]{12,}|\Z)", body
        ):
            name, output = match.groups()
            statuses = re.findall(r"(?m)^(ok|skipped|FAIL|ERROR)(?: .*)?$", output)
            require(len(statuses) == 1, "ambiguous test outcome " + name)
            state = statuses[0]
            require(name not in tests, "duplicate test " + name)
            tests[name] = state
        status.append(
            {
                "log": path.name,
                "sha": sha(path),
                "count": shard["tests"],
                "exit": shard["exit"],
                "skips": len(shard["skipped"]),
                "ok": bool(re.search(r"(?m)^OK(?: \(skipped=\d+\))?\s*\Z", body)),
            }
        )
    audit = load(folder / "synthetic/acceptance.json")
    release = load(folder / "synthetic/release-check.json")

    def proof(rel):
        require(re.fullmatch(r"evidence/[0-9a-f]{64}\.json", rel), "unsafe receipt")
        p = folder / "synthetic" / rel
        require(sha(p) == p.stem, "broken receipt")
        return load(p)

    phase_data = []
    for r in audit["phases"]:
        p = proof(r["proof"])
        fact = p["evidence"]["fact"]
        mutation = fact["counterexample"]
        first, second = fact["expected"], fact["observed"]
        differences = [
            key
            for key, val in first.items()
            if key not in mutation["mutated"] or wire(val) != wire(mutation["mutated"][key])
        ]
        phase_data.append(
            {
                "id": r["phase"],
                "state": r["state"],
                "control": fact["control"],
                "proof": r["proof"],
                "previous": p["evidence"]["previous_phase"],
                "fact_id": fact["phase"],
                "run": r["run"],
                "proof_run": p["run"],
                "assertion": mutation["assertion"],
                "result": mutation["result"],
                "expected": tag(first),
                "observed": tag(second),
                "changed": differences,
            }
        )
    repeated = {}
    for n in (6, 11):
        replay = proof(audit["replays"][str(n)])
        require(replay == load(folder / f"replay-{n:02d}.json"), "replay link")
        repeated[str(n)] = {
            k: replay[k] for k in ("run", "operation", "through", "full", "clean", "outcome", "gaps", "links")
        }
    return {
        "sources_unchanged": result["sources_unchanged"],
        "zip": inputs["zip"],
        "skill": tag(inputs["sources"]),
        "platform": inputs["platform"],
        "python": inputs["python"],
        "requirements": inputs["requirements"],
        "cases": load(ROOT / "tests/v8/requirements.json"),
        "review": inputs["review_source"],
        "suites": status,
        "tests": tests,
        "gates": gates,
        "phases": phase_data,
        "verdict": audit["verdict"],
        "release": release["verdict"],
        "paired": all(release[k] == audit[k] for k in ("subject", "revision")),
        "replays": repeated,
        "matrix": load(folder / "matrix.json"),
        "injections": load(folder / "injections.json"),
        "faults": load(folder / "faults.json"),
        "member": [load(folder / f"member-{k}.json") for k in (0, 1)],
    }


def cli_ux(path):
    raw = load(path)
    calls = []
    for row in raw["calls"]:
        r = row["result"]
        calls.append(
            {
                "ux": row["ux"],
                "operation": row["args"][0],
                "exit": row["exit"],
                "state": r["state"],
                "intent": r.get("intent"),
                "view": r.get("presentation"),
                "verdict": r.get("verdict"),
                "phase_count": len(r.get("phases", [])),
                "can_begin": r.get("can_begin"),
                "questions": len(r.get("language", {}).get("questions", [])),
            }
        )
    return {
        "zip": raw["zip"],
        "interface": raw["interface"],
        "verdict": raw["verdict"],
        "report": raw["report"],
        "calls": calls,
    }


def collect(work):
    validate()
    ids = []
    for i in (1, 2):
        h = work / f"h-probe{i}"
        v = work / f"s{i}"
        direct = load(h / "harness.json")
        require(
            direct["source"] == tree(h / "direct")
            and all(load(h / f"logs/{key}.log") == direct[key] for key in ("direct", "entry", "previous")),
            "Harness raw output changed",
        )
        (run,) = (v / "work/runs").iterdir()
        require(
            load(run / "results.json")["checks"][0]["samples"] == load(v / "transfer.json")["samples"],
            "supplement samples changed",
        )
        ids.append(
            {"init": sha(h / "logs/init.log"), "ux": sha(work / f"ux-full{i}.json"), "transfer": run.name}
        )
    linux = work / "h-posix/linux-targeted.log"
    log = linux.read_text("utf8")
    require(
        log.startswith(sha(ROOT / "dist/harness-skill-8.0.1.zip") + "  ")
        and "Ran 2 tests" in log
        and log.rstrip().endswith("OK"),
        "Linux receipt",
    )
    return {
        "baseline": load(HERE / "baseline.json"),
        "identities": ids,
        "observations": [measured(work / f"session{i}") for i in (2, 3)],
        "direct": [load(work / f"h-probe{i}/harness.json") for i in (1, 2)],
        "transfers": [load(work / f"s{i}/transfer.json") for i in (1, 2)],
        "names": [load(work / f"name{i}/observations.json") for i in (1, 2)],
        "test_hash": sha(HERE / "adapters/test_transfer.py.txt"),
        "verifier": release_v(work / "v1"),
        "harness": release_h(work / "h1"),
        "linux": re.findall(r"(?m)^test_\S+ \(([^)]+)\) \.\.\. ok\s*$", log),
        "linux_log": log,
        "entries": load(ROOT / "tests/v8/entry_cases.json"),
        "ux": [cli_ux(work / f"ux-full{i}.json") for i in (1, 2)],
    }
