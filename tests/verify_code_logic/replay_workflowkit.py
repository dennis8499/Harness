"""Replay the project's JS inputs with WorkflowKit's built-in short idle watchdog."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile


def require(ok, message):
    if not ok:
        raise ValueError(message)


def replay(root, report, scripts, out):
    sys.path.insert(0, str(scripts.resolve(strict=True)))
    from catalog import read
    from executor import IMAGES, SHELL, docker_input, docker_prefix, linked, parse_output, stage

    report = report.resolve(strict=True)
    index = read(report / "inventory.json")
    db = sqlite3.connect((report / "paths.sqlite3").as_uri() + "?mode=ro", uri=True)
    try:
        db.execute("BEGIN")
        meta = {k: json.loads(v) for k, v in db.execute(
            "SELECT key,doc FROM meta WHERE key IN ('identity','revision')"
        )}
        require(meta["revision"] == index["revision"] and meta["identity"]["id"] == report.name, "drift")
        funcs = {k: json.loads(v) for k, v in db.execute("SELECT id,doc FROM task")}
        cases = {k: json.loads(a) for k, f, a in db.execute(
            "SELECT key,fn,args FROM sample WHERE lang='js' ORDER BY key"
        ) if funcs[f]["direct"] or "~" in k}
    finally:
        db.close()
    server = "Reference/WorkflowKit/brainstorming/scripts/server.cjs"
    startup = [k for k in cases if funcs[k.split("/")[0]]["name"] == "startServer"
               and funcs[k.split("/")[0]]["path"] == server]
    require(len(startup) == 1 and not cases[startup[0]], "expected one zero-argument server entry")
    settings = dict(BRAINSTORM_IDLE_TIMEOUT_MS="2000", BRAINSTORM_LIFECYCLE_CHECK_MS="250")
    opts = dict(revision=index["revision"], run=report.name, cases=len(cases), image=IMAGES["js"],
                settings=settings, server_sha256=index["files"][server]["sha256"], startup=startup[0])
    out.mkdir(parents=True, exist_ok=True)
    copies = []
    hashes = []
    for iteration in (1, 2):
        with tempfile.TemporaryDirectory(prefix="vcl-js-") as tmp:
            folder = Path(tmp).resolve()
            stage(folder, root, index, funcs, cases, "js", True)
            with linked((root, index, funcs), folder, True, "docker", 150, stage, docker_prefix,
                        IMAGES["py"]) as network, docker_input(folder, "js") as (source, setup):
                prefix, name = docker_prefix(source, network)
                for k, v in dict(settings, HOME="/tmp").items():
                    prefix += ["-e", f"{k}={v}"]
                try:
                    result = subprocess.run([*prefix, "--entrypoint", "/bin/sh", IMAGES["js"], "-ec",
                                             setup + SHELL["js"]], capture_output=True, cwd=folder, timeout=150)
                except subprocess.TimeoutExpired:
                    subprocess.run([prefix[0], "rm", "-f", name], capture_output=True, timeout=15)
                    raise
            require(result.returncode == 0, "unexpected container exit " + str(result.returncode))
            output = result.stdout.decode("utf8")
            rows = parse_output(output, cases, "__VLC__")
            events = []
            for line in output.splitlines():
                if not line.startswith('{"type":"server-'):
                    continue
                event = json.loads(line)
                events.append((event["type"], event.get("reason"), event.get("idle_timeout_ms")))
            require(events == [("server-started", None, 2000), ("server-stopped", "idle timeout", None)],
                    "invalid server lifecycle")
            require("actual" in rows[startup[0]] and rows[startup[0]]["trace"], "missing server trace")
            # The product may record generated session values. Keep observations private.
            path = out / ("js-" + str(iteration) + ".json")
            path.write_text(json.dumps(rows, allow_nan=False), encoding="utf8")
            hashes.append(hashlib.sha256(path.read_bytes()).hexdigest())
            copies.append(rows)
            print(iteration, len(rows), events, flush=True)
    repeat = Counter()
    for key, a in copies[0].items():
        b = copies[1][key]
        def outcome(row):
            return json.dumps({k: v for k, v in row.items() if k != "trace"}, sort_keys=True)
        repeat["different" if outcome(a) != outcome(b) else
               "returned" if "actual" in a else a.get("stage", "error")] += 1
    opts.update(observations=dict(repeat), sha256=hashes, lifecycle=events, exits=[0, 0])
    (out / "workflowkit.json").write_text(json.dumps(opts, indent=2) + "\n", encoding="utf8", newline="\n")
    print(opts["observations"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("report", "root", "out"):
        cli.add_argument("--" + name, type=Path, required=True)
    cli.add_argument("--scripts", type=Path, default=Path(__file__).resolve().parents[2] /
                     "skills/verify-code-logic/scripts")
    args = cli.parse_args()
    replay(args.root.resolve(strict=True), args.report, args.scripts, args.out)
