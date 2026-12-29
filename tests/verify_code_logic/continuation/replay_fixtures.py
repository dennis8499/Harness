"""Retry unresolved import cases with explicit exercise fixtures on isolated copies only."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
from unittest.mock import patch


def signature(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, allow_nan=False).encode()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def check(ok, why):
    if not ok:
        raise ValueError(why)


def classify(row):
    for key in ("unverified", "actual", "exception", "error"):
        if key in row:
            return key, row[key]
    raise ValueError("missing result")


def supports(parent, files, source):
    additions, setup, generated = {}, "", {}
    if parent.endswith("/shapes/memory-agent/assets"):
        candidate = str(Path(parent).parents[2].as_posix()) + "/scripts/frontmatter.py"
        alternatives = [v["sha256"] for k, v in files.items() if k.endswith("/frontmatter.py")]
        check(len(set(alternatives)) == 1 and candidate in files, "ambiguous frontmatter module")
        additions["frontmatter.py"] = candidate
    elif parent == "skills/harness/assets/member/sample":
        ledger = "skills/harness/assets/member/ledger.json"
        scenarios = [dict(ac=ac["id"], **case) for ac in read(source(ledger))["acceptance"]
                     for case in ac["examples"]]
        check(scenarios and len({c["id"] for c in scenarios}) == len(scenarios), "invalid example table")
        generated["vlc_scenarios.json"] = json.dumps(dict(scenarios=scenarios)).encode()
        setup = "mv vlc_scenarios.json /tmp/scenarios.json && "
    elif parent in ("legacy/verify-requirements/scripts", "verify-requirements/scripts"):
        additions["model.py"] = (Path(parent).parent / "assets/model-template.py").as_posix()
    elif parent == "vscode-extension":
        additions["package.json"] = "vscode-extension/package.json"
    elif parent.endswith("/shapes/script-utility/assets"):
        setup = "mkdir _bmad && "
    elif parent == "skills/verify-code-logic/scripts/native":
        # Both the test driver and the subject driver otherwise consume the same batch recursively.
        # Redirect only the disposable *outer* runner. The input for the nested run is an empty batch.
        setup = ("mv vlc_cases.json outer.json && printf '[]' > vlc_cases.json && "
                 "sed -i 's/\"vlc_cases.json\"/\"outer.json\"/g' vlc_driver.py && "
                 "grep -q 'outer.json' vlc_driver.py && ")
    else:
        return None
    return additions, setup, generated


def run(args):
    sys.path.insert(0, str(args.scripts.resolve(strict=True)))
    from catalog import local
    from executor import ENVIRONMENT, RUNTIME, SHELL, run_cases
    from measure import run_batch

    meta = read(args.replay / "imports.json")
    index = read(args.report / "inventory.json")
    files = index["files"]
    check(meta["run"] == args.report.name and index["revision"] == meta["revision"], "version mismatch")
    import re
    check(re.fullmatch(r"sha256:[0-9a-f]{64}", meta["image"]), "image must be pinned")
    RUNTIME.set(dict(image=meta["image"]))
    db = sqlite3.connect((args.report / "paths.sqlite3").resolve().as_uri()+"?mode=ro", uri=True)
    try:
        funcs = {k: json.loads(doc) for k, doc in db.execute("SELECT id,doc FROM task")}
    finally:
        db.close()
    output = dict(revision=meta["revision"], run=meta["run"], image=meta["image"], groups={})
    counts = Counter()
    for parent, item in sorted(meta["digests"].items()):
        used = {}

        def source(path):
            file = local(args.root.resolve(), path)
            used[path] = hashlib.sha256(file.read_bytes()).hexdigest()
            check(used[path] == files[path]["sha256"], "source drift " + path)
            return file

        resources = supports(parent, files, source)
        if not resources:
            continue
        additions, setup, generated = resources
        batch = local(args.replay.resolve(), item["file"])
        check(hashlib.sha256(batch.read_bytes()).hexdigest() == item["sha256"], "batch altered")
        raw = read(batch)
        check(raw["parent"] == parent and len(raw["trials"]) == 2, "wrong batch")
        first, second = raw["trials"]
        cases = {key: val["args"] for key, val in first.items() if val.get("unverified")
                 and signature(classify(val)) == signature(classify(second[key]))}
        if not cases:
            continue
        with tempfile.TemporaryDirectory(prefix="logic-scope-") as tmp:
            replica = Path(tmp).resolve()
            subset, support = {}, []
            origins = {Path(k).name: k for k in files if Path(k).parent.as_posix() == parent
                       and k.endswith((".py", ".sql", ".html")) and files[k]["role"] == "product"}
            check(not (set(origins) & set(additions)), "collision")
            for name, origin in {**origins, **additions}.items():
                subset[name] = files[origin]
                (replica / name).write_bytes(source(origin).read_bytes())
                if subset[name]["role"] != "product" or not name.endswith((".py", ".sql", ".html")):
                    support.append(name)
            for name, content in generated.items():
                check(name not in subset, "generated support collision")
                subset[name] = dict(role="config", sha256=hashlib.sha256(content).hexdigest())
                support.append(name)
                (replica / name).write_bytes(content)
            targets = {key: dict(f, path=Path(f["path"]).name) for key, f in funcs.items()
                       if f["lang"] == "py" and Path(f["path"]).parent.as_posix() == parent}
            check(all(targets[k.partition("/")[0]]["path"] in subset for k in cases), "missing target")
            ENVIRONMENT.set(dict(image=meta["image"], support=sorted(support)))
            context = replica, dict(files=subset), targets, dict(executor="docker", timeout=150)
            with patch.dict(SHELL, py=setup + SHELL["py"]):
                raw_driver = parent == "skills/verify-code-logic/scripts/native"
                if raw_driver:
                    # Instrumenting the instrumentation hooks causes recursion. Retain observations
                    # from the pristine driver only; these never constitute traced path evidence.
                    trials = [run_cases(replica, dict(files=subset), targets, cases, "py",
                                        "docker", 150, trace=False) for _ in range(2)]
                    for trial in trials:
                        for row in trial.values():
                            if "error" in row:
                                if row.get("stage") in ("call", "execution"):
                                    row["exception"] = row["error"]
                                else:
                                    row["unverified"] = str(row.get("stage")) + " " + row["error"]
                else:
                    trials = [run_batch(context, cases, "py") for _ in range(2)]
            check(all(set(raw) == set(cases) for raw in trials), "missing samples")
            by_id = {}
            for key, args0 in cases.items():
                a, b = [data[key] for data in trials]
                check(all(signature(row["args"]) == signature(args0) for row in (a, b)), "input drift")
                choice = classify(a)[0] if signature(classify(a)) == signature(classify(b)) else "different"
                by_id[key] = choice
            counts.update(by_id.values())
            output["groups"][parent] = dict(files=used, batch=item, setup=setup, traced=not raw_driver,
                                             generated={k: subset[k]["sha256"] for k in generated},
                                             status=by_id, trials=trials)
            print(parent, dict(Counter(by_id.values())), flush=True)
    check(bool(counts), "no applicable inputs")
    output["counts"] = dict(counts)
    with args.out.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(output, stream, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        stream.write("\n")
    print("total", sum(counts.values()), dict(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "report", "out", "replay", "scripts"):
        parser.add_argument("--" + name, type=Path, required=True)
    run(parser.parse_args())
