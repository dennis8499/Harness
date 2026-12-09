"""Local repository inventory and content snapshots. Never contact a remote."""

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
from urllib.parse import urlsplit


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode()


def git(root, *args):
    result = subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", str(root), *args],
                            capture_output=True)
    if result.returncode:
        raise ValueError(f"{root}: git {args[0]}: {os.fsdecode(result.stderr).strip()}")
    return result.stdout


def repo_root(path):
    path = Path(path).resolve(strict=True)
    top = Path(os.fsdecode(git(path, "rev-parse", "--show-toplevel")).strip()).resolve()
    if top != path:
        raise ValueError(f"{path} is not the repository root ({top})")
    return path


def namespace(root):
    remotes = git(root, "remote").decode().splitlines()
    if "origin" in remotes:
        remote = "origin"
    elif len(remotes) == 1:
        remote = remotes[0]
    else:
        return None
    url = os.fsdecode(git(root, "remote", "get-url", remote)).strip()
    if "://" in url:
        parts = urlsplit(url)
        if not parts.hostname:
            return None
        host = parts.hostname.lower()
        defaults = {"ssh": 22, "http": 80, "https": 443}
        if parts.port is not None and parts.port != defaults.get(parts.scheme):
            host += f":{parts.port}"
        path = parts.path
    else:
        match = re.fullmatch(r"(?:[^@/]+@)?([\w.-]+):(.+)", url)
        if not match or len(match[1]) == 1:
            return None
        host, path = match[1].lower(), match[2]
    segments = path.strip("/").split("/")
    return "/".join([host, *segments[:-1]]) if len(segments) > 1 else None


def workspace_folders(path):
    # JSONC comments and trailing commas are allowed in .code-workspace files.
    token = r'"(?:\\.|[^"\\])*"|//[^\r\n]*|/\*.*?\*/'
    raw = path.read_text(encoding="utf-8-sig")
    clean = re.sub(token, lambda m: m[0] if m[0].startswith('"') else " ", raw, flags=re.S)
    clean = re.sub(r'"(?:\\.|[^"\\])*"|,\s*(?=[}\]])',
                   lambda m: m[0] if m[0].startswith('"') else "", clean)
    return [(path.parent / entry["path"]).resolve() for entry in json.loads(clean)["folders"]]


def inventory(path):
    path = Path(path).resolve(strict=True)
    if path.is_file():
        candidates = workspace_folders(path)
    elif (path / ".git").exists():
        candidates = [path]
    else:
        candidates = [p for p in sorted(path.iterdir()) if (p / ".git").exists()]
    found = []
    for p in dict.fromkeys(candidates):
        try:
            root = repo_root(p)
            found.append({"path": str(root), "group": namespace(root),
                          "head": git(root, "rev-parse", "HEAD").decode().strip()})
        except (OSError, ValueError) as exc:
            found.append({"path": str(p), "issue": str(exc)})
    return found


def relative(name):
    if not isinstance(name, str) or not name or "\\" in name or ":" in name:
        raise ValueError(f"expected a repository-relative path, got {name!r}")
    path = PurePosixPath(name)
    if path.is_absolute() or not path.parts or any(p in {".git", ".."} for p in path.parts):
        raise ValueError(f"invalid repository-relative path {name!r}")
    if str(path) != name.rstrip("/"):
        raise ValueError(f"non-canonical path {name!r}")
    return name


def covers(name, rules):
    return any(name == rule or (rule.endswith("/") and name.startswith(rule)) for rule in rules)


def workflow_output(path, work):
    if not path.is_relative_to(work):
        return False
    name = path.relative_to(work).as_posix()
    return (name in {"evidence.jsonl", ".write.lock"} or
            re.fullmatch(r"plans/v[1-9]\d*\.json", name) is not None or
            re.fullmatch(r"plans/\.v[1-9]\d*\.[0-9a-f]{32}\.tmp", name) is not None or
            name.startswith("receipts/"))


def file_digest(path, root):
    if path.is_symlink():
        target = path.resolve(strict=True)
        if not target.is_relative_to(root) or not target.is_file():
            raise ValueError(f"cannot freeze linked input {path}")
        return "link:" + digest(os.fsencode(os.readlink(path)) + b"\0" + file_digest(target, root).encode())
    if not path.is_file():
        raise ValueError(f"unsupported product input {path} (declare nested repositories separately)")
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    executable = os.name != "nt" and path.stat().st_mode & 0o111
    return ("x:" if executable else "f:") + h.hexdigest()


def capture(repo, work, root=None):
    root = root or repo_root(work / repo["path"])
    head = git(root, "rev-parse", "HEAD").decode().strip()
    names = git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard").split(b"\0")
    paths = {os.fsdecode(n) for n in names if n} | set(repo.get("inputs", []))
    files = {}
    for name in sorted(paths):
        path = root / relative(name)
        if not path.parent.resolve().is_relative_to(root):
            raise ValueError(f"input leaves repository: {name}")
        if workflow_output(path, work) or covers(name, repo.get("outputs", [])):
            continue
        if path.exists() or path.is_symlink():
            files[name] = file_digest(path, root)
        elif name in repo.get("inputs", []):
            raise ValueError(f"missing required product input: {path}")
    return {"head": head, "files": files}


def snapshot(plan, work):
    versions, changes, issues = {}, {}, []
    seen = set()
    for repo in plan["repos"]:
        name = repo["id"]
        try:
            root = repo_root(work / repo["path"])
            if root in seen:
                raise ValueError("same repository listed twice")
            seen.add(root)
            if plan["mode"] == "group":
                group = repo.get("member_group") or namespace(root)
                if group != plan["group"]:
                    raise ValueError(f"group {group!r} differs from {plan['group']!r}")
            current = capture(repo, work, root)
            versions[name] = {"head": current["head"], "content": digest(canonical(current["files"]))}
            before, after = repo["baseline"]["files"], current["files"]
            changed = sorted(p for p in before.keys() | after.keys() if before.get(p) != after.get(p))
            changes[name] = changed
            outside = [p for p in changed if not covers(p, repo["allow"])]
            if outside:
                issues.append(f"{name}: changes outside approved paths: {', '.join(outside)}")
        except (ValueError, OSError) as exc:
            issues.append(f"{name}: {exc}")
    return {"id": digest(canonical(versions)), "repos": versions, "changes": changes, "issues": issues}
