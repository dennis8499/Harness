"""Receipt helpers shared by the black-box clients."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone
from fixtures import FLAGS, get as get

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SKILL = ROOT / "skills/verify-code-logic"
PY = [sys.executable, *FLAGS]
HOME = Path.home() / ".verify-code-logic-bench"
VERSION = "2.3.12"


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return json.dumps(
        value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode()


def stamp(value):
    return sha(encode(value))


def tree(root):
    return {
        p.relative_to(root).as_posix(): sha(p.read_bytes())
        for p in sorted(root.rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
    }


def public(data, base):
    if isinstance(data, dict):
        return {public(k, base): public(v, base) for k, v in data.items()}
    if isinstance(data, (list, tuple)):
        return [public(v, base) for v in data]
    if not isinstance(data, (str, Path)):
        return data
    s = str(data)
    for path, name in [(base, "$TMP"), (SKILL, "$SKILL"), (ROOT, "$REPO"), (Path.home(), "$HOME")]:
        for value in {str(path), path.as_posix()}:
            s = s.replace(value, name).replace(value.replace("\\", "\\\\"), name)
    return s


def process(args, base, *, cwd=None, timeout=420, offline=True, interrupt=None, extra=None):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    if offline:
        env.update(
            PIP_NO_INDEX="1",
            UV_OFFLINE="1",
            NUGET_CERT_REVOCATION_MODE="offline",
            DOTNET_CLI_TELEMETRY_OPTOUT="1",
            npm_config_offline="true",
        )
    env.update(extra or {})
    started = now()
    with subprocess.Popen(
        args,
        cwd=cwd or base,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ) as p:
        try:
            if interrupt:
                interrupt(p)
            out, err = p.communicate(timeout=timeout)
            rc = p.returncode
        except subprocess.TimeoutExpired:
            p.kill()
            out, err = p.communicate()
            rc = "timeout"
    value = out.decode("utf8", "replace")
    try:
        value = json.loads(value)
    except ValueError:
        pass
    return public(
        dict(
            command=list(map(str, args)),
            start=started,
            end=now(),
            exit=rc,
            stdout=value,
            stderr=err.decode("utf8", "replace"),
        ),
        base,
    )


def install(base):
    return process([*PY, SKILL / "scripts/install.py", "--target", base / "project"], base)


def cli(base, *args, work="work", root="project", **kw):
    return process(
        [*PY, SKILL / "scripts/logic.py", *args, "--root", base / root, "--work", base / work], base, **kw
    )
