"""Validation of plan inputs and local product snapshots. No project code is loaded."""
from __future__ import annotations

import os
import ntpath
from pathlib import Path, PureWindowsPath
import re
import subprocess

from reconcile import read_json, require, text, reconcile
from report import digest, encode, file_hash

SKILL = Path(__file__).resolve().parents[1]
SKIP = {".git", ".hg", ".svn", ".venv", ".verify-requirements", "__pycache__",
        ".pytest_cache", ".hypothesis", "node_modules", ".mypy_cache", ".ruff_cache"}


def reserved_component(name):
    if hasattr(ntpath, "isreserved"):
        return ntpath.isreserved(name)
    return PureWindowsPath(name).is_reserved()


def identifier(s):
    require(text(s) and re.fullmatch(r"[\w][\w.-]{0,79}", s) and
            not s.endswith(".") and not reserved_component(s), f"無效代號 {s}")
    return s


def child(base, rel, *, dot=False):
    """Paths in the portable plan use /, with a single explicit workspace root."""
    require(text(rel) and "\\" not in rel and ":" not in rel and "\x00" not in rel,
            f"路徑須相對於工作區 {rel}")
    if dot and rel == ".":
        return base
    require(all(part and part.rstrip(" .") == part and part.casefold() != ".git"
                and not reserved_component(part) for part in rel.split("/")),
            f"路徑含不允許的區段 {rel}")
    path = base / rel
    require(path.resolve() == path and path.is_relative_to(base), f"路徑越界或連結 {rel}")
    return path


def reserved(name):
    parts = [part.lower() for part in name.split("/")]
    return (bool(set(parts) & SKIP) or parts[:2] == ["docs", "specs"]
            or parts[:3] == [".agents", "skills", "harness"]
            or name.endswith((".pyc", ".pyo")))


def rows(data, key):
    result = {}
    items = data.get(key)
    require(isinstance(items, list) and items, f"{key} 不可空白")
    for item in items:
        require(isinstance(item, dict), f"{key} 必須為物件清單")
        name = identifier(item.get("id"))
        require(name not in result, f"{key} 重複編號 {name}")
        result[name] = item
    return result


def strings(items, label, empty=False):
    require(isinstance(items, list) and (empty or items) and all(map(text, items))
            and len(set(items)) == len(items), f"{label} 須有不重複的文字清單")
    return items


def fields(row, *keys):
    for k in keys:
        require(text(row.get(k)), f"{row.get('id', 'plan')} 缺少 {k}")


def matches(path, patterns):
    return any(path == p or (p.endswith("/") and path.startswith(p)) for p in patterns)


def validate(work, plan, ledger, *, started=False):
    root = work.parents[2]
    require(isinstance(plan, dict) and plan.get("version") == 1, "需要 v1 計畫")
    fields(plan, "request", "audience", "outcome", "non_goals", "interfaces", "risks", "rollback")
    reconcile(ledger)
    require(text((work / "context.md").read_text("utf-8-sig")), "上下文不可空白")
    for source in ledger["sources"]:
        path = (work / source).resolve()
        require(not Path(source).is_absolute() and path.is_relative_to(root)
                and (started or (path.is_file() and path.stat().st_size)),
                f"缺少本機來源或來源越界 {source}")
    acs = {ac["id"]: ac for ac in ledger["acceptance"]}
    for ac in acs.values():
        if ledger["kind"] != "feature" and "manual" in ac:
            require(ac.get("role"), f"{ac['id']} 需要舊版角色")
        if ac.get("role") in ("preserve", "reproduce"):
            require(ac.get("baseline") in ledger["sources"], f"{ac['id']} 缺少舊版依據 baseline")
        if ac.get("after_implementation") is not None:
            require("manual" in ac and type(ac["after_implementation"]) is bool,
                    f"{ac['id']} 模型不能延期")
    repos = rows(plan, "repos")
    roots = {}
    for key, repo in repos.items():
        path = child(root, repo.get("path"), dot=True)
        require(path.is_dir() and repo.get("mode") in ("change", "verify"), f"{key} 路徑或角色錯誤")
        require(not any(path.is_relative_to(p) or p.is_relative_to(path) for p in roots.values()),
                f"{key} Repo 重疊")
        roots[key] = path
        fields(repo, "impact")
    writable = {k for k, r in repos.items() if r["mode"] == "change"}
    tasks = rows(plan, "tasks")
    covered, changed, done = set(), set(), set()
    for key, task in tasks.items():
        ref = task.get("repo")
        require(ref in writable, f"{key} 不可修改只驗證或未知的 Repo")
        fields(task, "action", "deliverable")
        for p in strings(task.get("paths"), key):
            child(roots[ref], p.removesuffix("/"))
            require(not reserved(p), f"{key} 不可修改流程或環境路徑")
        ids = set(strings(task.get("ac"), key))
        require(ids <= acs.keys(), f"{key} 引用未知 AC")
        deps = strings(task.get("depends"), key, empty=True)
        require(set(deps) <= done, f"{key} 依賴缺失、循環或順序錯誤")
        covered.update(ids)
        changed.add(ref)
        done.add(key)
    require(covered == acs.keys() and changed == writable, "驗收或修改庫缺少任務")
    checks = rows(plan, "checks")
    verified, tested = set(), set()
    for key, check in checks.items():
        ref = check.get("repo")
        require(ref in roots, f"{key} 未知 Repo")
        fields(check, "method", "threshold", "evidence")
        ids = set(strings(check.get("ac"), key))
        require(ids <= acs.keys(), f"{key} 引用未知 AC")
        kind = check.get("kind")
        require(kind in ("auto", "human"), f"{key} 無效驗收方式")
        if kind == "auto":
            argv = check.get("argv")
            require(isinstance(argv, list) and argv and all(map(text, argv)), f"{key} 需要 argv")
            fields(check, "success", "count")
            require(re.compile(check["count"]).groups == 1, f"{key} count 須有一組測試數量")
            require(not re.search(check["success"], ""), f"{key} 須能辨認成功輸出")
            timeout = check.get("timeout", 120)
            require(type(timeout) is int and 1 <= timeout <= 3600, f"{key} 逾時設定錯誤")
            require(type(check.get("minimum", 1)) is int and check.get("minimum", 1) >= 1,
                    f"{key} 最少須有一項測試")
        verified.update(ids)
        tested.add(ref)
    require(verified == acs.keys() and tested == repos.keys(), "必要驗收或 Repo 缺少產品檢查")
    for t in tasks.values():
        local = {a for c in checks.values() if c["repo"] == t["repo"] for a in c["ac"]}
        require(set(t["ac"]) <= local, f"{t['id']} 所屬庫缺少對應驗收")
    return roots


def sources(path):
    """Include tracked, staged, unstaged and nonignored untracked files."""
    if (path / ".git").exists():
        proc = subprocess.run(["git", "--no-optional-locks", "-C", str(path), "ls-files",
                               "-z", "--cached", "--others", "--exclude-standard"],
                              timeout=60, capture_output=True, check=True)
        names = {s.decode("utf-8") for s in proc.stdout.split(b"\0") if s}
        for name in sorted(names):
            if reserved(name):
                continue
            file = child(path, name)
            if file.exists():
                require(file.is_file(), f"請分開指定子庫 {name}")
                yield name, file
    else:
        def fail(err):
            raise err
        for folder, dirs, files in os.walk(path, onerror=fail):
            here = Path(folder)
            dirs[:] = [d for d in dirs if not reserved((here/d).relative_to(path).as_posix())]
            for d in dirs:
                child(here, d)
            for f in files:
                name = (here/f).relative_to(path).as_posix()
                if not reserved(name):
                    yield name, child(path, name)


def snapshot(roots):
    return {key: {name: file_hash(source) for name, source in sorted(sources(root))}
            for key, root in roots.items()}


def delta(plan, before, after):
    changes = {}
    for key, old in before.items():
        new = after[key]
        paths = sorted(p for p in old.keys() | new.keys() if old.get(p) != new.get(p))
        allowed = [p for t in plan["tasks"] if t["repo"] == key for p in t["paths"]]
        outside = [p for p in paths if not matches(p, allowed)]
        require(not outside, f"{key} 有超出計畫的差異 {outside[:6]}，重新評估上下文")
        changes[key] = paths
    return changes


def hash_object(value):
    return digest(encode(value))


def load(work, *, started=False):
    plan = read_json(child(work, "plan.json"))
    ledger = read_json(child(work, "verification/ledger.json"))
    roots = validate(work, plan, ledger, started=started)
    return plan, ledger, roots
