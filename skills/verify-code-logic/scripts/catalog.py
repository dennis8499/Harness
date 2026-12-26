"""Read a local working tree without importing it. Signals are leads, never verdicts."""
from __future__ import annotations

import ast
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

IGNORE = {".git", ".hg", ".svn", ".venv", "venv", ".hypothesis", "__pycache__", ".pytest_cache",
          ".mypy_cache", ".ruff_cache", "node_modules", "vendor", "bin", "obj", "dist", "build",
          ".verify-code-logic", ".harness", ".agents", ".next", "coverage", ".codex", ".idea"}
CODE = set(".py .cs .ts .tsx .js .jsx .mts .cts .mjs .cjs .java .kt .go .rb .php .rs .fs .vb "
           ".scala .c .cpp .h .swift .dart .vue .svelte .html .cshtml .sql .prisma .proto .graphql".split())
DOC = {".md", ".txt", ".rst", ".adoc"}
CONFIG = set(".csproj .props .targets .sln .slnx .xml .toml .json .yaml .yml .ini .lock .gradle".split())
TEST = re.compile(r"(?:^|/)(?:tests?|specs?|__tests__)(?:/|$)|(?:^|/)test_|(?:[_.-]test|[_.-]spec)s?\.|(?:tests?|specs?)\.(?:cs|java|kt|fs|vb)$", re.I)
ASSERT = re.compile(r"\b(?:assert(?:[A-Z_]\w*)?|Assert|expect|Expect|Should|Verify|require|toThrow|toEqual)\s*[.( ]")
SIGNALS = {
    "數量異動": r"(?i)\b(?:transfer|stock|quantity|balance|amount|credit|debit|inventory)\b|庫存|調撥|金額",
    "重送或狀態": r"(?i)retry|idempoten|duplicate|transition|state|cancel|重送|狀態",
    "資料寫入或回滾": r"(?i)\b(?:transaction|commit|rollback|insert|delete|update|savechanges|publish|notify|write)\b|回滾",
    "欄位限制": r"(?i)maxlength|max_length|stringlength|varchar|nullable|not null|required|必填",
}
MAX_READ = 2 * 1024 * 1024


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def strict(text):
    def unique(items):
        data = {}
        for k, v in items:
            require(k not in data, f"重複 JSON 欄位 {k}")
            data[k] = v
        return data

    value = json.loads(text, object_pairs_hook=unique)
    json.dumps(value, allow_nan=False)
    return value


def read(path):
    return strict(path.read_text("utf-8-sig"))


def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, indent=2) + "\n"


def save(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w", newline="\n",
                                     encoding="utf-8") as f:
        f.write(content if isinstance(content, str) else encode(content))
    os.replace(f.name, path)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def signature(data):
    return digest(encode(data).encode())


def local(base, name):
    require(isinstance(name, str) and name and not any(c in name for c in (":", "\\", "\0"))
            and all(p and p not in (".", "..") and p.rstrip(" .") == p
                    and not re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(?:\..*)?", p)
                    for p in name.split("/")), f"相對路徑無效 {name}")
    path = base / name
    require(path.resolve() == path and path.is_relative_to(base), f"不可經過連結 {name}")
    return path


def excluded(parts):
    name = parts[-1].lower()
    return (bool(set(map(str.lower, parts)) & IGNORE) or name.startswith((".env", ".secret"))
            or name.endswith((".min.js", ".g.cs", ".generated.cs", ".pem", ".key", ".pfx"))
            or re.search(r"(?i)(?:secret|credential|password|private[-_]key|^appsettings\.(?!example))", name))


def paths(root):
    if any((p / ".git").exists() for p in (root, *root.parents)):
        listing = subprocess.run(["git", "--no-optional-locks", "-C", str(root), "ls-files", "-z",
                                  "--cached", "--others", "--exclude-standard", "--", "."],
                                 check=True, timeout=60, capture_output=True)
        for name in sorted(set(listing.stdout.decode().split("\0")) - {""}):
            candidate=root/name
            # A nested Git worktree can appear as a single gitlink or a directory.
            if candidate.is_dir() and candidate.resolve()==candidate and (candidate/".git").exists():
                if not excluded(Path(name).parts):
                    for subpath in paths(candidate):
                        yield (Path(name)/subpath).as_posix()
            else:
                yield name
    else:
        def fail(error):
            raise error
        for folder, dirs, files in os.walk(root, onerror=fail):
            here = Path(folder)
            if here!=root and (here/".git").exists():
                dirs.clear()
                for subpath in paths(here):
                    yield (here.relative_to(root)/subpath).as_posix()
                continue
            dirs[:] = sorted(d for d in dirs if d.lower() not in IGNORE and (here/d).resolve() == here/d)
            for name in sorted(files):
                yield (here/name).relative_to(root).as_posix()


def assertion_lines(path, text):
    if path.suffix.lower() == ".py":
        try:
            nodes = ast.walk(ast.parse(text))
            return sorted({n.lineno for n in nodes if isinstance(n, ast.Assert)
                           or isinstance(n, ast.Call) and
                           (getattr(n.func, "attr", "").startswith("assert") or
                            getattr(n.func, "attr", "") == "raises")})
        except (SyntaxError, ValueError):
            pass
    return [n for n, line in enumerate(text.splitlines(), 1)
            if not line.lstrip().startswith(("#", "//", "*", "import ", "using ")) and ASSERT.search(line)]


def _relative_path(node, variables=None):
    """Read a literal project-relative path from a sys.path expression."""
    variables = variables or {}
    if isinstance(node, ast.Name):
        return variables.get(node.id)
    if isinstance(node, ast.Call):
        if isinstance(node.func, ast.Name) and node.func.id == "str" and len(node.args) == 1:
            return _relative_path(node.args[0], variables)
        if isinstance(node.func, ast.Name) and node.func.id == "Path" and len(node.args) == 1:
            return _relative_path(node.args[0], variables)
        if isinstance(node.func, ast.Attribute) and node.func.attr == "joinpath":
            base = _relative_path(node.func.value, variables)
            parts = [_relative_path(arg, variables) for arg in node.args]
            if all(part is not None for part in parts):
                return (base or Path()).joinpath(*parts)
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        raw = node.value.replace("\\", "/")
        path = Path(raw)
        if raw and not path.is_absolute() and all(p not in ("", ".", "..") for p in path.parts):
            return path
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        left, right = _relative_path(node.left, variables), _relative_path(node.right, variables)
        if right is not None:
            return (left or Path()) / right
        return left
    return None


def _path_variables(tree):
    variables = {}
    assignments = [node for node in ast.walk(tree)
                   if isinstance(node, (ast.Assign, ast.AnnAssign))]
    for _ in range(min(8, len(assignments) + 1)):
        changed = False
        for node in assignments:
            value = _relative_path(node.value, variables) if node.value is not None else None
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name) and value is not None and variables.get(target.id) != value:
                    variables[target.id] = value
                    changed = True
        if not changed:
            break
    return variables


def _local_search_dirs(root, source_path, tree):
    dirs = [source_path.parent.as_posix() if source_path.parent.parts else ""]
    variables = _path_variables(tree)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        owner = node.func.value
        if not (isinstance(owner, ast.Attribute) and owner.attr == "path"
                and isinstance(owner.value, ast.Name) and owner.value.id == "sys"):
            continue
        if node.func.attr == "insert" and len(node.args) >= 2:
            values = [node.args[1]]
        elif node.func.attr == "append" and node.args:
            values = [node.args[0]]
        elif node.func.attr == "extend" and node.args and isinstance(node.args[0], (ast.List, ast.Tuple)):
            values = list(node.args[0].elts)
        else:
            continue
        for value in values:
            relative = _relative_path(value, variables)
            if relative is None:
                continue
            name = relative.as_posix()
            try:
                path = local(root, name)
            except ValueError:
                continue
            if path.is_dir() and name not in dirs:
                dirs.append(name)
    return dirs


def _import_names(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
            yield node.module
            for alias in node.names:
                if alias.name != "*":
                    yield node.module + "." + alias.name


def _dynamic_python_paths(tree):
    variables = _path_variables(tree)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = node.func.attr if isinstance(node.func, ast.Attribute) else (
            node.func.id if isinstance(node.func, ast.Name) else ""
        )
        position = {"spec_from_file_location": 1, "SourceFileLoader": 1, "run_path": 0}.get(name)
        if position is not None and len(node.args) > position:
            relative = _relative_path(node.args[position], variables)
            if relative is not None:
                yield relative.as_posix()


def _support_module(root, name):
    parts = Path(name).parts
    lower = {part.lower() for part in parts}
    if ".agents" not in lower or lower.intersection(IGNORE - {".agents"}):
        return None
    filename = parts[-1].lower()
    if (not filename.endswith(".py") or filename.startswith((".env", ".secret"))
            or filename.endswith((".min.js", ".pem", ".key", ".pfx"))
            or re.search(r"(?i)(?:secret|credential|password|private[-_]key|^appsettings\.(?!example))", filename)):
        return None
    try:
        path = local(root, name)
        if not path.is_file() or path.stat().st_size > MAX_READ:
            return None
        raw = path.read_bytes()
        source = raw.decode("utf-8-sig")
        tree = ast.parse(source)
    except (OSError, UnicodeError, SyntaxError, ValueError):
        return None
    return dict(info=dict(role="support", sha256=digest(raw), lines=len(source.splitlines())),
                source=source, tree=tree)


def _import_support(root, files):
    queue = []
    support_dirs = set()
    explicit_files = set()
    for name, info in files.items():
        if info["role"] not in ("product", "test") or not name.endswith(".py"):
            continue
        source_path = Path(name)
        try:
            tree = ast.parse(local(root, name).read_text("utf-8-sig"))
        except (OSError, UnicodeError, SyntaxError, ValueError):
            continue
        dirs = _local_search_dirs(root, source_path, tree)
        queue.append((source_path, tree, dirs))
        candidates = [Path(d) for d in dirs if ".agents" in {p.lower() for p in Path(d).parts}]
        candidates.extend(
            Path(p) for p in _dynamic_python_paths(tree)
            if ".agents" in {part.lower() for part in Path(p).parts}
        )
        for candidate in candidates:
            try:
                path = local(root, candidate.as_posix())
            except ValueError:
                continue
            if path.is_dir():
                support_dirs.add(candidate.as_posix())
            elif path.suffix.lower() == ".py":
                explicit_files.add(candidate.as_posix())

    seen = set(files)
    for name in sorted(explicit_files):
        loaded = _support_module(root, name)
        if loaded and name not in seen:
            files[name] = loaded["info"]
            seen.add(name)
            path = Path(name)
            queue.append((path, loaded["tree"], _local_search_dirs(root, path, loaded["tree"])))
    while queue:
        source_path, tree, dirs = queue.pop(0)
        for module in _import_names(tree):
            if not all(part.isidentifier() for part in module.split(".")):
                continue
            parts = Path(*module.split("."))
            candidates = []
            for directory in dirs:
                base = Path(directory) / parts
                candidates.extend((base.with_suffix(".py").as_posix(), (base / "__init__.py").as_posix()))
            for name in candidates:
                if name in seen:
                    continue
                loaded = _support_module(root, name)
                if not loaded:
                    continue
                files[name] = loaded["info"]
                seen.add(name)
                path = Path(name)
                nested_dirs = _local_search_dirs(root, path, loaded["tree"])
                queue.append((path, loaded["tree"], nested_dirs))
    return files


def inspect_tree(root):
    require(root.is_dir(), "專案目錄不存在")
    files, skipped = {}, {}
    for name in paths(root):
        p = Path(name)
        ext = p.suffix.lower()
        if excluded(p.parts):
            continue
        if ext not in CODE | DOC | CONFIG:
            skipped["其他檔案"] = skipped.get("其他檔案", 0) + 1
            continue
        if (root/p).resolve() != root/p:
            skipped["連結"] = skipped.get("連結", 0) + 1
            continue
        path = local(root, name)
        if not path.is_file():
            continue
        if path.stat().st_size > MAX_READ:
            skipped["超過 2 MiB"] = skipped.get("超過 2 MiB", 0) + 1
            continue
        raw = path.read_bytes()
        try:
            source = raw.decode("utf-8-sig")
        except UnicodeError:
            skipped["非 UTF-8"] = skipped.get("非 UTF-8", 0) + 1
            continue
        role = ("doc" if ext in DOC else "config" if ext in CONFIG else
                "test" if TEST.search(name) else "product")
        info = dict(role=role, sha256=digest(raw), lines=len(source.splitlines()))
        if role == "test":
            info["assertions"] = assertion_lines(p, source)
            info["mock_lines"] = [i for i, line in enumerate(source.splitlines(), 1)
                                  if re.search(r"(?i)\b(mock|patch|mocked|stub|substitute|magicmock)\b", line)]
        if role == "product":
            info["signals"] = {key: source.count("\n", 0, found.start()) + 1 for key, pattern
                               in SIGNALS.items() if (found := re.search(pattern, source))}
        files[name] = info
    _import_support(root, files)
    return dict(files=files, skipped=skipped, revision=signature(files))


def overview(index):
    files = index["files"]
    return {role: sum(f["role"] == role for f in files.values())
            for role in ("product", "test", "doc", "config")}


def inventory_md(index):
    files = index["files"]
    lines = ["# 現行程式盤點", "", "以下依線索數排列。檔名、關鍵字及斷言位置只供定位，仍須閱讀呼叫端和測試。", ""]
    for role, label in [("product", "產品"), ("test", "測試"), ("doc", "文件"), ("config", "組態與契約")]:
        lines += [f"## {label}（{overview(index)[role]}）", ""]
        for path, info in sorted(files.items(), key=lambda x: (-len(x[1].get("signals", {})), x[0])):
            if info["role"] != role:
                continue
            note = "、".join(f"{k} L{n}" for k, n in info.get("signals", {}).items())
            if role == "test":
                note = "斷言行 " + ", ".join(map(str, info["assertions"][:20])) if info["assertions"] else "待核對斷言"
                if info["mock_lines"]:
                    note += "　模擬行 " + ", ".join(map(str, info["mock_lines"][:20]))
            lines.append(f"- {path}　{note}".rstrip())
        lines.append("")
    return "\n".join(lines) + f"\n略過統計 {index['skipped']}。排除相依套件、工具、產物及常見機敏檔名。\n"
