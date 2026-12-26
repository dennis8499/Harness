"""Read-only 2.1/2.2 comparison. Keep the detailed exports outside the source checkout."""

from __future__ import annotations
import argparse
import hashlib
import json
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


def read(p):
    return json.loads(p.read_text("utf-8-sig"))


def write(p, data):
    p.parent.mkdir(exist_ok=True, parents=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8", newline="\n")


def load(work, version):
    marker = read(work / "latest-full.json")
    assert marker["format"] == version and marker["id"].isalnum() and not marker["snapshot"]
    folder = work / "full" / marker["id"]
    for name, h in marker["files"].items():
        path = (folder / name).resolve(strict=True)
        assert path.is_relative_to(folder)
        with path.open("rb") as f:
            assert hashlib.file_digest(f, "sha256").hexdigest() == h, name
    coverage = read(folder / "coverage.json")
    assert coverage["complete"] and not coverage["pending"] and not coverage["waiting"]
    return folder, coverage, read(folder / "functions.json")


def samples(folder):
    with closing(sqlite3.connect((folder / "paths.sqlite3").as_uri() + "?mode=ro", uri=True)) as db:
        assert db.execute("pragma quick_check").fetchall() == [("ok",)]
        for key, fn, args, record in db.execute("select key,fn,args,record from sample order by rowid"):
            row = json.loads(record)
            if not row.get("indirect"):
                yield key, fn, json.loads(args), row


def outcome(row):
    return row.get("unverified") or ("return" if "actual" in row else "exception")


def category(reason):
    return reason if reason in ("return", "exception") else "unverified"


def inspect_baseline(work):
    folder, c, fs = load(work, 21)
    baseline = {
        "revision": c["revision"],
        "functions": {k: [f[x] for x in ("path", "line", "name", "direct")] for k, f in fs.items()},
        "cases": [[key, k, fs[k]["path"], args, outcome(r)] for key, k, args, r in samples(folder)],
    }
    assert len(fs) == 1225 and len(baseline["cases"]) == 24946
    assert Counter(category(why) for *_, why in baseline["cases"]) == {
        "return": 8311,
        "exception": 10227,
        "unverified": 6408,
    }
    return baseline, c, fs, folder


def timings(c):
    progress = c["progress"]
    start = datetime.strptime(c["run"], "%Y%m%dT%H%M%S%fZ").replace(tzinfo=timezone.utc)

    def seconds(k):
        return (
            round((datetime.fromisoformat(progress[k]) - start).total_seconds(), 3)
            if k in progress
            else None
        )

    return dict(
        first_return_commit_seconds=seconds("first_return"),
        last_commit_seconds=seconds("last_commit"),
        batches=progress["batches"],
        database_bytes=progress["database_bytes"],
    )


def compare(old, work, output):
    baseline, previous, old_fs, old_folder = old
    folder, c, fs = load(work, 22)
    assert read(folder / "fixed.json") == baseline
    opts = c["options"]
    assert opts["case_timeout"] in (0.08, 0.5) and all(
        opts[k] == previous["options"][k]
        for k in ("batch_size", "executor", "loop_bound", "recursion_bound", "examples", "timeout")
    )
    assert baseline["revision"] == c["revision"] and old_fs.keys() <= fs.keys()
    original = {key: (fid, path, args, why) for key, fid, path, args, why in baseline["cases"]}
    assert len(original) == 24946
    fixed = Counter()
    extra = Counter()
    changed = defaultdict(Counter)
    problems = Counter()
    transitions = []
    sources = {}
    direct = set()
    verified = 0
    # Coding failures in 2.1 could look like product exceptions. Restrict this
    # comparison to successful direct returns on exactly the fixed sample keys.
    before_returned, after_returned = set(), set()
    before_entries, after_entries = set(), set()
    fixed_entries = set()
    for key, k, args, r in samples(old_folder):
        if outcome(r) == "return":
            before_returned.add(k)
            before_entries.update(e[1:] for e in r["trace"] if e.startswith(">"))
    reasons = defaultdict(Counter)
    reclassified = Counter()
    key_host = next(k for k, v in fs.items() if v["name"] == "reserve_host")
    yields = Counter()
    packages = ("jsonschema", "helpers", "lxml", "pymupdf", "_tkinter")
    missing = Counter()
    recovered = defaultdict(Counter)
    for key, k, args, r in samples(folder):
        new = outcome(r)
        cat = category(new)
        if cat == "return":
            direct.add(k)
        if r.get("trace") and not r.get("unverified"):
            for e in r["trace"]:
                if e.startswith(">"):
                    sources.setdefault(e[1:], key)
        if cat == "unverified":
            problems[new] += 1
        if key not in original:
            extra[cat] += 1
            continue
        fn, path, prior, old_result = original.pop(key)
        assert (
            fn == k
            and fs[k]["path"] == path
            and json.dumps(args, sort_keys=True) == json.dumps(prior, sort_keys=True)
        )
        transitions.append([key, old_result, new])
        if cat == "return":
            after_returned.add(k)
            after_entries.update(e[1:] for e in r["trace"] if e.startswith(">"))
        if cat != "unverified":
            fixed_entries.update(e[1:] for e in r["trace"] if e.startswith(">"))
        else:
            for attempted in {k} | {e[1:] for e in r.get("trace", []) if e.startswith(">")}:
                reasons[attempted][new] += 1
            if old_result in ("return", "exception"):
                reclassified[new] += 1
        fixed[cat] += 1
        changed[category(old_result)][cat] += 1
        verified += int(bool(r.get("checks")) and not r.get("conflict") and not r.get("unverified"))
        for module in packages:
            if module in old_result:
                recovered[module][cat] += 1
            if module in new and "Import" in new or module in new and "ModuleNotFound" in new:
                missing[module] += 1
        if old_result == "unknown edge":
            events = r.get("trace", [])
            seq = [v[0] for v in events if v[1:] == key_host]
            yields["balanced_suspend_resume" if seq == [">", "~", "^", "<"] else "incomplete"] += 1
            yields[cat] += 1
    assert not original and sum(fixed.values()) == 24946
    write(output / "cases.json", transitions)
    coverage = {f["id"]: f for f in c["functions"]}
    observations = {}
    issues = defaultdict(list)
    for group in c["blockers"]:
        for target in group["targets"]:
            issues[target["id"]].append(group["reason"])
    for k, prior in old_fs.items():
        f = fs[k]
        before = [prior[x] for x in ("path", "line", "name")]
        assert before == [f[x] for x in ("path", "line", "name")]
        row = coverage[k]
        observations[k] = dict(
            source=before,
            was_direct=prior["direct"],
            direct=f["direct"],
            was_entered="entry" in prior["observed"],
            entered="entry" in f["observed"],
            returned=k in direct,
            via=sources.get(k),
            nested=row["nested"],
            states=row["states"],
            issues=issues[k][:8],
            failures=reasons[k],
            prior_returned=k in before_returned,
            fixed_returned=k in after_returned,
            prior_return_trace=k in before_entries,
            fixed_return_trace=k in after_entries,
            fixed_entry=k in fixed_entries,
            implementations=f.get("implementations", []),
        )
        assert observations[k]["entered"] == bool(sources.get(k))
    write(output / "functions.json", observations)
    modules = fs.keys() - old_fs.keys()
    assert all(fs[k].get("module") for k in modules)
    write(output / "modules.json", [coverage[k] for k in sorted(modules)])
    indirect = [r for r in observations.values() if not r["was_direct"]]
    assert len(indirect) == 384
    questions = read(folder / "questions.json")
    pilot = [f for f in previous["functions"] if f["states"] == ["QUESTION"]]
    draft = [
        dict(
            id=fs[f["id"]]["question"],
            function=f["id"],
            source=observations[f["id"]]["source"],
            inputs=fs[f["id"]]["inputs"],
            old_returns=f["observed"],
            new_returns=coverage[f["id"]]["observed"],
            nested=coverage[f["id"]]["nested"],
            recheck=coverage[f["id"]]["states"],
        )
        for f in pilot
    ]
    write(
        output / "priority.json",
        dict(pilot=draft, priority=[q["id"] for q in questions if q["priority"] <= 2]),
    )

    def totals(name):
        return sum(1 for x in observations.values() if x[name])

    return dict(
        revision=c["revision"],
        case_timeout=opts["case_timeout"],
        state=c["state"],
        complete=c["complete"],
        old_timings=timings(previous),
        timings=timings(c),
        fixed=fixed,
        extra=extra,
        changes=changed,
        prior_successful_trace=len(before_entries),
        fixed_successful_trace=len(after_entries & old_fs.keys()),
        prior_direct_returns=len(before_returned),
        fixed_direct_returns=len(after_returned),
        fixed_entered=len(fixed_entries & old_fs.keys()),
        reclassified=reclassified,
        checked=verified,
        missing_packages=missing,
        recovered=recovered,
        yield_events=yields,
        original=len(observations),
        entered=totals("entered"),
        returned=totals("returned"),
        entered_new=sum(x["entered"] and not x["was_entered"] for x in observations.values()),
        entered_lost=sum(x["was_entered"] and not x["entered"] for x in observations.values()),
        modules=len(modules),
        module_entry=sum(coverage[k]["entry"] for k in modules),
        indirect=Counter(
            "direct"
            if x["direct"]
            else "nested"
            if x["nested"]
            else "entry_only"
            if x["entered"]
            else "blocked"
            for x in indirect
        ),
        unverified=problems,
        questions=c["questions"],
        priority=sum(q["priority"] <= 2 for q in questions),
        pilot_direct=sum(x["new_returns"] > 0 for x in draft),
        pilot_nested=sum(x["nested"] > 0 and not x["old_returns"] for x in draft),
        assessments=c["assessments"],
        applicable_open_local=sum(
            any(s == "仍有未解候選" for s in issues[k])
            and bool(coverage[k]["paths"].get("path", {}).get("OPEN"))
            and coverage[k]["classification"] != "declaration"
            for k in fs
        ),
        declarations=sum(f["classification"] == "declaration" for f in coverage.values()),
        module_returned=len(direct & modules),
        unresolved=len(c["unresolved"]),
        counts=c["counts"],
        rules=c["metrics"]["rules"],
        missing_tests=sum(x["mutation"]["state"] == "NO_TEST" for x in coverage.values()),
        open_local=sum(bool(x["paths"].get("path", {}).get("OPEN")) for x in coverage.values()),
        unknown_flow=sum(bool(x["paths"].get("flow", {}).get("UNKNOWN")) for x in coverage.values()),
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--previous", type=Path, required=True)
    parser.add_argument("--work", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    old = inspect_baseline(args.previous.resolve())
    if not args.work:
        write(args.out / "baseline.json", old[0])
    else:
        summary = compare(old, args.work.resolve(), args.out)
        write(args.out / "summary.json", summary)
        print(
            json.dumps(
                {
                    k: summary[k]
                    for k in (
                        "fixed",
                        "extra",
                        "entered",
                        "returned",
                        "yield_events",
                        "missing_packages",
                        "indirect",
                        "timings",
                    )
                },
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
