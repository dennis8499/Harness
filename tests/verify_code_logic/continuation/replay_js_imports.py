"""Recheck JS imports with a restricted VS Code test double and the pinned TypeScript compiler."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile


HOST = """
const errors = [], handlers = new Map();
module.exports = {
  workspace: {isTrusted: false, workspaceFolders: [{uri: {fsPath: '/tmp/work'}}]},
  window: {createOutputChannel: () => ({appendLine(){}}),
           registerTreeDataProvider: () => ({}), showErrorMessage: s => errors.push(s)},
  EventEmitter: class {},
  commands: {registerCommand: (name, callback) => handlers.set(name, callback)}
};
"""


def require(ok, why):
    if not ok:
        raise ValueError(why)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replay(args):
    os.environ["UV_OFFLINE"] = "1"
    sys.path.insert(0, str(args.scripts.resolve(strict=True)))
    from executor import IMAGES, docker_prefix, docker_input, stage, parse_output
    from frontends import typescript
    from catalog import read
    report = args.report.resolve(strict=True)
    index = read(report / "inventory.json")
    original = read(args.original / "workflowkit.json")
    require(original["revision"] == index["revision"] and original["run"] == report.name, "identity")
    paths = [args.original / f"js-{i}.json" for i in (1, 2)]
    require([sha(p) for p in paths] == original["sha256"], "replay integrity")
    a, b = map(read, paths)
    selected = {k: v["args"] for k, v in a.items()
                if v.get("stage") == b[k].get("stage") == "import" and v["args"] == b[k]["args"]}
    db = sqlite3.connect((report / "paths.sqlite3").as_uri() + "?mode=ro", uri=True)
    try:
        functions = {k: json.loads(row) for k, row in db.execute("SELECT id, doc FROM task")}
        for k, argv in selected.items():
            inputs = db.execute("SELECT args FROM sample WHERE key=?", (k,)).fetchone()
            require(json.loads(inputs[0]) == argv, "input drift")
    finally:
        db.close()
    source = {k: functions[k.partition("/")[0]]["path"] for k in selected}
    require(set(source.values()) == {"vscode-extension/extension.js",
                                    "skills/verify-code-logic/scripts/native/index.cjs"}, "unexpected imports")
    compiler = Path(typescript())
    results = dict(run=report.name, revision=index["revision"], image=IMAGES["js"], host="restricted-double",
                   compiler=sha(compiler), host_sha256=hashlib.sha256(HOST.encode()).hexdigest(), trials=[])
    for _ in range(2):
        with tempfile.TemporaryDirectory(prefix="logic-node-") as work:
            folder = Path(work).resolve()
            stage(folder, args.root.resolve(), index, functions, selected, "js", True)
            module = folder / "node_modules/vscode/index.js"
            require(not module.exists(), "must not replace existing dependency")
            module.parent.mkdir(parents=True, exist_ok=True)
            module.write_text(HOST, encoding="utf8", newline="\n")
            lib = folder / "pinned-compiler.cjs"
            require(not lib.exists(), "compiler collision")
            lib.write_bytes(compiler.read_bytes())
            with docker_input(folder, "js") as (src, setup):
                prefix, name = docker_prefix(src)
                command = [*prefix, "-e", "HOME=/tmp", "--entrypoint", "/bin/sh", IMAGES["js"], "-ec",
                           setup + """printf '[]' | node vlc_driver.cjs /tmp/work/pinned-compiler.cjs"""]
                try:
                    p = subprocess.run(command, capture_output=True, cwd=folder, timeout=150)
                except subprocess.TimeoutExpired:
                    subprocess.run([prefix[0], "rm", "-f", name], capture_output=True, timeout=15)
                    raise
            require(p.returncode == 0, p.stderr[-360:])
            observations = parse_output(p.stdout.decode(), selected, "__VLC__")
            require(set(observations) == set(selected), "sample mismatch")
            results["trials"].append(observations)
    outcomes = {}
    for key in selected:
        x, y = (r[key] for r in results["trials"])
        normalized = lambda v: json.dumps({k: val for k, val in v.items() if k != "trace"}, sort_keys=True)
        result = "different" if normalized(x) != normalized(y) else (
            "returned" if "actual" in x else x.get("stage", "unverified"))
        outcomes[key] = result
    results["status"] = outcomes
    results["groups"] = {name: dict(Counter(outcomes[k] for k, s in source.items() if s == name))
                         for name in sorted(set(source.values()))}
    with args.out.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(results, stream, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        stream.write("\n")
    print(results["groups"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("root", "report", "original", "scripts", "out"):
        parser.add_argument("--" + arg, type=Path, required=True)
    replay(parser.parse_args())
