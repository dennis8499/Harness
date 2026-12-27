"""Inventory one project's Harness storage. Only an exact preview can authorize removal."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import changes
import install
import layout
from reconcile import read_json, require

DAY = 86400
RETENTION = {layout.CACHE: 30, layout.BACKUPS: 90}


def checked(path):
    info = path.lstat()
    require(not stat.S_ISLNK(info.st_mode) and
            not (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
            and path.resolve(strict=True) == path, f"略過清理，發現連結或重新解析點 {path.name}")
    require((stat.S_ISDIR(info.st_mode) and not os.path.ismount(path)) or
            (stat.S_ISREG(info.st_mode) and info.st_nlink == 1),
            f"略過清理，發現掛載點、硬連結或特殊檔案 {path.name}")
    return info


def children(folder):
    if not os.path.lexists(folder):
        return []
    require(stat.S_ISDIR(checked(folder).st_mode), f"不是目錄 {folder.name}")
    return sorted(folder.iterdir())


def inventory(folder, *, hashes=False):
    """Preorder allows removal of exactly the reviewed entries in reverse order."""
    entries = []

    def visit(path):
        info = checked(path)
        directory = stat.S_ISDIR(info.st_mode)
        sha = None
        if hashes and not directory:
            with path.open("rb") as stream:
                sha = hashlib.file_digest(stream, "sha256").hexdigest()
        entries.append((path.relative_to(folder).as_posix(), directory, info.st_mtime_ns,
                        0 if directory else info.st_size, sha))
        if directory:
            for item in sorted(path.iterdir()):
                visit(item)

    visit(folder)
    return entries


def size(entries):
    return sum(row[3] for row in entries)


def managed(folder, bucket, entries):
    if not entries[0][1]:
        return False
    files = {name: sha for name, directory, _, _, sha in entries if not directory}
    if bucket == layout.CACHE:
        return (re.fullmatch(r"hypothesis-[a-z0-9_]{8}", folder.name) is not None
                and files.get(layout.SCRATCH_MARK) == hashlib.sha256(folder.name.encode()).hexdigest())
    if not re.fullmatch("[0-9a-f]{32}", folder.name) or install.MARK not in files:
        return False
    del files[install.MARK]
    try:
        return ({"SKILL.md", "scripts/workflow.py", "scripts/verify.py.lock", "agents/openai.yaml"}
                <= files.keys() and read_json(folder / install.MARK) == files)
    except ValueError:
        return False


def plan(root, now):
    report = dict(work=[], storage=[], reclaimable_bytes=0, token=None)
    targets = {}
    if not children(root / layout.HARNESS):
        return report, targets
    for work in children(root / layout.SPECS):
        # Never infer that a completed or malformed journal makes a baseline disposable.
        data = inventory(work)
        baseline = changes.cache_directory(work)
        cached = inventory(baseline) if os.path.lexists(baseline) else []
        report["work"].append(dict(id=work.name, work_bytes=size(data), baseline_bytes=size(cached)))

    for bucket, days in RETENTION.items():
        rows = []
        for folder in children(root / bucket):
            entries = inventory(folder, hashes=True)
            last = max(row[2] for row in entries)
            rows.append((folder, entries, last, managed(folder, bucket, entries)))
        newest = max((last for _, _, last, owned in rows if owned), default=None)
        for folder, entries, last, owned in rows:
            name = folder.relative_to(root).as_posix()
            if not owned:
                reason = "unknown-or-modified"
            elif bucket == layout.BACKUPS and last == newest:
                reason = "latest-backup"
            elif last / 1e9 > now - days * DAY:
                reason = "recent"
            else:
                reason = "expired"
                targets[name] = entries
                report["reclaimable_bytes"] += size(entries)
            report["storage"].append(dict(path=name, bytes=size(entries), reason=reason))
    if targets:
        data = json.dumps([str(root), RETENTION, targets], sort_keys=True).encode()
        report["token"] = hashlib.sha256(data).hexdigest()
    return report, targets


def maintain(root, apply=None):
    root = root.resolve(strict=True)
    report, targets = plan(root, time.time())
    if apply is None:
        return report
    require(targets and apply == report["token"], "清理預覽不符或已過期，請重新預覽")
    for name, entries in targets.items():
        folder = root / name
        require(folder.parent in (root / layout.CACHE, root / layout.BACKUPS)
                and folder.resolve(strict=True) == folder
                and inventory(folder, hashes=True) == entries, "清理目標已有變動")
        for rel, directory, *_ in reversed(entries):
            path = folder / rel
            checked(path)
            if directory:
                path.rmdir()
            else:
                path.unlink()
    return dict(removed=list(targets), removed_bytes=report["reclaimable_bytes"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--apply", metavar="TOKEN", help="僅清除本次預覽列為 expired 的項目")
    args = parser.parse_args()
    try:
        print(json.dumps(maintain(Path.cwd(), args.apply), ensure_ascii=False, indent=2))
    except (OSError, ValueError) as error:
        sys.exit(str(error))
