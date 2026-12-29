"""Replay Python import failures or all samples of explicit targets from separate roots, offline."""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import tempfile
from unittest.mock import patch


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def observe(row):
    if row.get("unverified"):
        return "unverified", row["unverified"]
    if "actual" in row:
        return "returned", row["actual"]
    if "exception" in row:
        return "raised", row["exception"]
    return "other", row.get("error")


def replay(args):
    sys.path.insert(0, str(args.scripts.resolve(strict=True)))
    from catalog import local, read
    from executor import ENVIRONMENT, RUNTIME, SHELL
    from measure import run_batch

    image = args.image
    require(re.fullmatch("sha256:[0-9a-f]{64}", image), "use an immutable local image id")
    found = subprocess.check_output(["docker", "image", "inspect", image, "--format", "{{.Id}}"], timeout=60)
    require(found.decode().strip() == image, "image mismatch")
    ENVIRONMENT.set(dict(image=image))
    RUNTIME.set(dict(image=image))
    project = args.root.resolve(strict=True)
    report = args.report.resolve(strict=True)
    inventory = read(report / "inventory.json")
    prepared = read(report / "environment.json")
    db = sqlite3.connect((report / "paths.sqlite3").as_uri() + "?mode=ro", uri=True)
    try:
        db.execute("BEGIN")
        meta = {k: json.loads(v) for k, v in db.execute(
            "SELECT key,doc FROM meta WHERE key IN ('identity','revision','progress')"
        )}
        require(meta["revision"] == inventory["revision"], "different revision")
        require(meta["identity"]["id"] == report.name, "different run")
        funcs = {k: json.loads(v) for k, v in db.execute("SELECT id,doc FROM task")}
        groups = defaultdict(dict)
        original = {}
        selected = sorted(set(getattr(args, "target", None) or ()))
        require(all(fid in funcs and funcs[fid]["lang"] == "py" for fid in selected), "invalid target")
        where = ("fn IN (" + ",".join("?" for _ in selected) + ")"
                 if selected else "json_extract(record,'$.stage')='import'")
        sql = "SELECT key,fn,args,record FROM sample WHERE lang='py' AND " + where + " ORDER BY key"
        for key, fid, inputs, record in db.execute(sql, selected):
            row = json.loads(record)
            require(key.partition("/")[0] == fid and json.loads(inputs) == row["args"], "different input")
            groups[Path(funcs[fid]["path"]).parent.as_posix()][key] = row["args"]
            original[key] = row.get("error")
        if selected:
            require(set(selected) == {k.partition("/")[0] for k in original}, "target has no inputs")
    finally:
        db.close()
    args.out.mkdir(exist_ok=True, parents=True)
    batch = dict(revision=meta["revision"], run=report.name, checkpoint=meta["progress"]["batches"],
                 image=image, inputs=len(original), groups=len(groups), digests={})
    if selected:
        batch["targets"] = selected
    summary = Counter()
    remaining = Counter()
    seen = set()
    for parent, cases in sorted(groups.items(), key=lambda pair: -len(pair[1])):
        root = project if parent == "." else local(project, parent)
        support = set(prepared.get("support", []))
        support.update(prepared.get("python", {}).get("support", []))
        support.update(path for path in inventory["files"] if Path(path).name == "ledger.json")
        files = {Path(path).name: info for path, info in inventory["files"].items()
                 if Path(path).parent.as_posix() == parent and (path.endswith(".py") or path in support)}
        local_support = sorted(Path(path).name for path in support if Path(path).parent.as_posix() == parent
                               and path in inventory["files"])
        extras = {}
        if parent == "skills/verify-code-logic/scripts":
            for name in ("native/driver.py", "requirements.lock"):
                extras[name] = parent + "/" + name
        if parent == "skills/harness/assets" and "model.py" not in files:
            # The example template explicitly calls for a copy named model.py.
            extras["model.py"] = parent + "/model-template.py"
        parent_data = (Path(parent).parent / "scenarios.json").as_posix()
        scenario = Path(parent).name == "sample" and parent_data in inventory["files"]
        if scenario:
            extras["vlc_scenarios.json"] = parent_data
        for name, source in extras.items():
            require(name not in files, "support collision")
            files[name] = inventory["files"][source]
            if not (name.endswith(".py") and files[name]["role"] == "product"):
                local_support.append(name)
        ENVIRONMENT.set(dict(image=image, support=local_support))
        targets = {key: dict(f, path=Path(f["path"]).name) for key, f in funcs.items()
                   if f["lang"] == "py" and Path(f["path"]).parent.as_posix() == parent}
        stamp = digest([image, meta["revision"], parent, files, local_support, cases])
        path = args.out / (stamp + ".json")
        with tempfile.TemporaryDirectory(prefix="replay-input-") as tmp:
            replica = Path(tmp).resolve()
            for filename, info in files.items():
                origin = local(project, extras[filename]) if filename in extras else local(root, filename)
                raw = origin.read_bytes()
                require(hashlib.sha256(raw).hexdigest() == info["sha256"], "source drift " + filename)
                target = local(replica, filename)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
            require(all(targets[key.partition("/")[0]]["path"] in files for key in cases), "missing source")
            if not path.is_file():
                context = replica, dict(files=files), targets, dict(executor="docker", timeout=150)
                trials = []
                # Sample handlers open ../scenarios.json from /tmp/work in the container.
                setup = "mv vlc_scenarios.json /tmp/scenarios.json && " if scenario else ""
                with patch.dict(SHELL, py=setup + SHELL["py"]):
                    for _ in range(2):
                        results = {}
                        keys = sorted(cases)
                        for i in range(0, len(keys), 2048):
                            part = {k: cases[k] for k in keys[i:i+2048]}
                            results.update(run_batch(context, part, "py"))
                        require(set(results) == set(cases), "incomplete replay " + parent)
                        trials.append(results)
                path.write_text(json.dumps(dict(parent=parent, original={k: original[k] for k in cases},
                                                trials=trials), allow_nan=False), encoding="utf8")
        proc = read(path)
        require(proc["parent"] == parent and proc["original"] == {k: original[k] for k in cases}, "drift")
        require(len(proc["trials"]) == 2 and all(set(t) == set(cases) for t in proc["trials"]), "missing")
        batch["digests"][parent] = dict(file=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        count = Counter()
        for k, inputs in cases.items():
            require(k not in seen, "duplicate")
            seen.add(k)
            a, b = [t[k] for t in proc["trials"]]
            require(all(digest(t["args"]) == digest(inputs) for t in (a, b)), "input drift")
            observed = observe(a)
            require(not any("轉接程式路徑衝突" in str(t.get("unverified", "")) for t in (a, b)),
                    "adapter collision " + parent)
            label = observed[0] if digest(observed) == digest(observe(b)) else "different"
            count[label] += 1
            if label == "unverified":
                remaining[observed[1][:100]] += 1
        summary.update(count)
        print(parent, len(cases), dict(count), flush=True)
    require(seen and seen == set(original), "missing samples")
    batch.update(outcomes=dict(summary), remaining=dict(remaining), original=dict(Counter(original.values())))
    (args.out / "imports.json").write_text(json.dumps(batch, ensure_ascii=False, indent=2) + "\n",
                                           encoding="utf8", newline="\n")
    print("Total", len(seen), dict(summary))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--scripts", type=Path, default=Path(__file__).resolve().parents[2] /
                     "skills/verify-code-logic/scripts")
    for name in ("report", "root", "out"):
        cli.add_argument("--" + name, type=Path, required=True)
    cli.add_argument("--image", required=True, help="Local Linux Python image id with dependencies")
    cli.add_argument("--target", action="append", help="Replay every sample for this Python ID. Repeatable.")
    replay(cli.parse_args())
