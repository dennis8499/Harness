"""Observe types that the JSON driver cannot encode. No result is credited as a verified path."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

PROGRAM = r'''
import contextlib, importlib, inspect, io, json, os, sys, subprocess, types
from pathlib import Path

out = {}
sys.path.insert(0, ".")
def describe(value, mod):
    typ = type(value).__module__ + "." + type(value).__qualname__
    if hasattr(mod, "_MISSING") and value is mod._MISSING:
        return {"type": typ, "sentinel": "_MISSING"}
    if callable(value):
        return {"type": typ, "symbol": getattr(value, "__qualname__", typ)}
    if isinstance(value, types.ModuleType):
        return {"type": typ, "module": value.__name__}
    if isinstance(value, subprocess.CompletedProcess):
        return {"type": typ, "exit": value.returncode}
    if isinstance(value, (dict, tuple, list, set)):
        body = value.values() if isinstance(value, dict) else value
        return {"type": typ, "length": len(value),
                "members": sorted(set(type(x).__name__ for x in body))}
    return {"type": typ}

readings = json.load(sys.stdin)
with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
    for key, (filename, name, args, kind) in readings.items():
        phase = "import"
        try:
            mod = importlib.import_module(Path(filename).stem)
            if Path(mod.__file__).resolve() != Path(filename).resolve():
                raise AssertionError("wrong module")
            target = getattr(mod, name)
            phase = "binding"
            params = inspect.signature(target)
            given = list(args)
            if any(p.kind == inspect.Parameter.VAR_POSITIONAL for p in params.parameters.values()):
                if not isinstance(given[-1], list):
                    out[key] = {"status": "INVALID_VARARGS"}
                    continue
                given.extend(given.pop())
            try:
                params.bind(*given)
            except TypeError:
                bound = params.bind_partial(*given)
                missing = [p.name for p in params.parameters.values()
                           if p.default == inspect.Parameter.empty
                           and p.kind == inspect.Parameter.KEYWORD_ONLY and p.name not in bound.arguments]
                if not missing:
                    raise
                out[key] = {"status": "MISSING_KEYWORD", "names": missing}
                continue
            if kind != "encode TypeError":
                out[key] = {"status": "BINDING_NOT_REPRODUCED"}
                continue
            phase = "call"
            value = target(*given)
            if name == "extract_key":
                probe = {"outer": {"empty": None, "present": 7}}
                if not (target(probe, "outer.empty") is None and
                        target(probe, "outer.present") == 7 and
                        target(probe, "outer.absent") is mod._MISSING):
                    raise AssertionError("sentinel controls")
            out[key] = {"status": "TYPE_OBSERVED", **describe(value, mod)}
        except BaseException as e:
            out[key] = {"status": "UNVERIFIED", "stage": phase, "error": type(e).__name__}
print(json.dumps(out, allow_nan=False))
'''


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(p):
    return json.loads(p.read_bytes())


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def collect(args):
    meta, index = read(args.replay / "imports.json"), read(args.report / "inventory.json")
    require(index["revision"] == meta["revision"] and args.report.name == meta["run"], "source mismatch")
    image = meta["image"]
    require(re.fullmatch("sha256:[a-f0-9]{64}", image), "unlocked image")
    funcs = read(args.report / "functions.json")
    files = index["files"]
    data = dict(run=meta["run"], revision=meta["revision"], image=image, groups={})
    counts = Counter()
    for parent, item in sorted(meta["digests"].items()):
        path = args.replay / item["file"]
        require(path.parent == args.replay and digest(path.read_bytes()) == item["sha256"], "bad batch")
        one, two = read(path)["trials"]
        probes = {}
        for key, row in one.items():
            kind = row.get("unverified")
            if kind not in ("encode TypeError", "binding TypeError"):
                continue
            require(two[key].get("unverified") == kind and two[key]["args"] == row["args"], "mismatch")
            fn = funcs[key.partition("/")[0]]
            require(Path(fn["path"]).parent.as_posix() == parent, "wrong root")
            probes[key] = [Path(fn["path"]).name, fn["name"], row["args"], kind]
        if not probes:
            continue
        with tempfile.TemporaryDirectory(prefix="return-type-") as td:
            folder = Path(td).resolve()
            staged = {}
            for name in files:
                relative = Path(name)
                if (relative.parent.as_posix() == parent and relative.suffix in (".py", ".json", ".lock")
                        or parent == "skills/verify-code-logic/scripts" and name.startswith(parent+"/native/")
                        or relative.as_posix() == (Path(parent).parent/"scenarios.json").as_posix()):
                    full = (args.root / name).resolve(strict=True)
                    require(full.is_relative_to(args.root.resolve()), "source escape")
                    raw = full.read_bytes()
                    require(digest(raw) == files[name]["sha256"], "source drift")
                    staged[name] = files[name]["sha256"]
                    subdir = "scripts/native" if name.startswith(parent + "/native/") else (
                        "scripts" if relative.parent.as_posix() == parent else "")
                    target = folder / subdir / relative.name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(raw)
            command = ["docker", "run", "--rm", "-i", "--network=none", "--pull=never", "--read-only",
                       "--cap-drop=ALL", "--security-opt=no-new-privileges", "--user=65534:65534",
                       "--pids-limit=128", "--memory=768m", "-w", "/tmp",
                       "--tmpfs", "/tmp:rw,size=192m,mode=1777", "-e", "HOME=/tmp",
                       "--mount", f"type=bind,src={folder},dst=/input,readonly", image,
                       "sh", "-ec", 'cp -R /input/. /tmp && cd scripts && exec python -I -B -X utf8 -c "$1"',
                       "typed", PROGRAM]
            trials = []
            for _ in range(2):
                run = subprocess.run(command, input=json.dumps(probes).encode(), capture_output=True, timeout=150)
                require(run.returncode == 0, run.stderr[-400:])
                obs = json.loads(run.stdout)
                require(set(obs) == set(probes), "missing rows")
                trials.append(obs)
            by_id = {key: trials[0][key]["status"] if trials[0][key] == trials[1][key] else "DIFFERENT"
                     for key in probes}
            counts.update(by_id.values())
            print(parent, dict(Counter(by_id.values())), flush=True)
            data["groups"][parent] = dict(batch=item, staged=staged, status=by_id, trials=trials)
    require(bool(counts), "empty domain")
    data["counts"] = dict(counts)
    with args.out.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(data, stream, ensure_ascii=False, separators=(",", ":"))
        stream.write("\n")
    print("total", sum(counts.values()), dict(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("root", "report", "replay", "out"):
        parser.add_argument("--" + arg, required=True, type=Path)
    collect(parser.parse_args())
