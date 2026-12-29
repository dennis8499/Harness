"""Read a local working tree without importing it. Signals are leads, never verdicts."""
from __future__ import annotations

import ast
from collections import namedtuple
from dataclasses import dataclass
from functools import lru_cache
import hashlib
from itertools import chain, repeat
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from python_links import (PATH_METHODS, exported_inputs, forwarded_loader, python_aliases,
                          python_arguments, python_loader, python_name, python_path_change, python_path_copy)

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


def encoded_row(value):
    """An item inside a list in a top-level array, in encode()'s exact format."""
    return ("    " + encode(value).removesuffix("\n").replace("\n", "\n    ")).encode()


def signature_with_rows(fields, *groups):
    """Equivalent to signature([*fields, *lists]) with reusable, ordered JSON rows."""
    if not fields:
        raise ValueError("missing signature prefix")
    h = hashlib.sha256(encode(fields).removesuffix("\n]\n").encode())
    for rows in groups:
        if rows:
            h.update(b",\n  [\n")
            h.update(rows)
            h.update(b"\n  ]")
        else:
            h.update(b",\n  []")
    h.update(b"\n]\n")
    return h.hexdigest()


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


def paths(root, *, support_roots=None):
    if any((p / ".git").exists() for p in (root, *root.parents)):
        # Ignored helpers can be absent from git ls-files. In a repository
        # allow discovery even if the listing has no .agents component.
        if support_roots is not None:
            support_roots.add(root)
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
                for subpath in paths(here, support_roots=support_roots):
                    yield (here.relative_to(root)/subpath).as_posix()
                continue
            if support_roots is not None:
                support_roots.update(here / d for d in dirs if d.lower() == ".agents")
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


_PathObject = namedtuple("_PathObject", "path rooted", defaults=(False,))
_Rooted = namedtuple("_Rooted", "text")


def _location(value):
    """Only validated project-relative names can reach the file resolver."""
    if isinstance(value, _PathObject):
        return value.path
    if isinstance(value, _Rooted):
        value = value.text
    if isinstance(value, str):
        path = Path(value)
        if not path.anchor and ".." not in path.parts:
            return path


def _path_text(value):
    if isinstance(value, _PathObject):
        return str(value.path)
    return value.text if isinstance(value, _Rooted) else value


def _rooted(value):
    return isinstance(value, _Rooted) or isinstance(value, _PathObject) and value.rooted


def _join_path(parts, *, as_object=True):
    # Keep the spelling for os.path.join, including empty trailing parts.
    # An absolute path inside a disposable copy is anchored symbolically.
    rooted, names = False, []
    for part in parts:
        if _location(part) is None:
            return
        if _rooted(part):
            names.clear()
            rooted = True
        names.append(_path_text(part))
    if as_object:
        return _PathObject(Path(*names), rooted)
    if names:
        text = os.path.join(*names)
        return _Rooted(text) if rooted else text


def _parent_index(node):
    return (isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute)
            and node.value.attr == "parents")


def _path_value(node, variables, aliases):
    """Preserve string equality, Path objects and the base of __file__."""
    def value(part):
        return _path_value(part, variables, aliases)

    if node in variables:
        return variables[node]
    if isinstance(node, ast.Name):
        return variables.get(node.id)
    if isinstance(node, ast.Constant) and isinstance(node.value, (str, _PathObject, _Rooted)):
        return node.value
    indexed = _parent_index(node)
    if indexed or isinstance(node, ast.Attribute) and node.attr == "parent":
        base = value(node.value.value if indexed else node.value)
        if not isinstance(base, _PathObject):
            return
        if not indexed and not base.rooted:
            return _PathObject(base.path.parent)
        index = aliases.constants.get(node.slice, node.slice) if indexed else ast.Constant(0)
        if (isinstance(index, ast.Constant) and isinstance(index.value, int)
                and 0 <= index.value < len(base.path.parts)):
            return _PathObject(base.path.parents[index.value], base.rooted)
        return
    if isinstance(node, ast.BinOp):
        if isinstance(node.op, ast.Div):
            return _join_path((value(node.left), value(node.right)))
        if (isinstance(node.op, ast.Add) and all(isinstance(n, ast.Constant) and isinstance(n.value, str)
                                                for n in (node.left, node.right))):
            return node.left.value + node.right.value
        return
    if not isinstance(node, ast.Call):
        return
    func = python_name(node.func, aliases)
    if func in ("Path", "pathlib.Path", "os.path.join"):
        return _join_path(map(value, node.args), as_object=func != "os.path.join")
    if func == "pathlib.Path.cwd" and not node.args:
        return _PathObject(Path(), True)
    if len(node.args) == 1 and func in ("str", "os.fspath", "os.path.dirname", "os.path.abspath",
                                        "os.path.realpath", "os.path.normpath"):
        part = value(node.args[0])
        if _location(part) is None:
            return
        text = _path_text(part)
        if func == "os.path.dirname":
            text = os.path.dirname(text)
        elif func.startswith("os.path."):
            text = os.path.normpath(text)
        return _Rooted(text) if _rooted(part) or func in ("os.path.abspath", "os.path.realpath") else text
    if not isinstance(node.func, ast.Attribute) or node.func.attr not in (
            "resolve", "absolute", "as_posix", "__fspath__", "joinpath", "with_name"):
        return
    base = value(node.func.value)
    if not isinstance(base, _PathObject):
        return
    method = node.func.attr
    if method == "joinpath":
        return _join_path((base, *map(value, node.args)))
    if method == "with_name" and len(node.args) == 1:
        name = value(node.args[0])
        if isinstance(name, str) and name not in ("", ".", "..") and Path(name).name == name and base.path.parts:
            return _PathObject(base.path.with_name(name), base.rooted)
    if not node.args:
        if method in ("resolve", "absolute"):
            return _PathObject(base.path, True)
        if method in ("as_posix", "__fspath__"):
            text = base.path.as_posix() if method == "as_posix" else str(base.path)
            return _Rooted(text) if base.rooted else text


def _path_variables(paths, values, aliases):
    """Resolve a path where it is read, before a later assignment can mask it."""
    for node, constant in aliases.constants.items():
        if isinstance(constant.value, (str, _PathObject, _Rooted)):
            paths[node] = constant.value
    # RHS reads precede their uses in the statement-ordered binding table.
    for node, value in values.items():
        if ((isinstance(node, ast.Name) or node in aliases.indexed)
                and isinstance(value, (ast.Name, ast.Call, ast.Attribute, ast.BinOp, ast.Subscript))):
            part = paths[node] = _path_value(value, paths, aliases)
            if part is not None:
                aliases.constants[node] = ast.Constant(part)


# The driver places the project and src before the interpreter's libraries,
# then adds tests. An appended helper cannot mask a standard library module.
_STDLIB = object()
_EVICTED = object()
# The isolated native/driver.py startup imports these modules directly or
# transitively before it prepends the project. Do not consult the coordinator's
# sys.modules, which also contains the verifier and its dependencies.
_DRIVER_IMPORTS = frozenset("""
    abc ast asyncio base64 bisect bz2 codecs collections concurrent contextlib contextvars
    copy copyreg dataclasses datetime dis encodings enum fnmatch functools genericpath heapq
    importlib inspect io json keyword linecache locale logging lzma ntpath opcode operator os
    pathlib posixpath random re reprlib runpy select selectors shutil signal site socket ssl
    stat string struct subprocess tempfile textwrap threading token tokenize traceback types
    warnings weakref zipimport math zlib binascii
""".split())
if sys.version_info < (3, 14):
    _DRIVER_IMPORTS |= {"typing"}
    if sys.platform.startswith("linux"):
        _DRIVER_IMPORTS |= {"array"}
else:
    _DRIVER_IMPORTS |= {"annotationlib", "codeop", "compression"}
if sys.version_info < (3, 13):
    _DRIVER_IMPORTS |= {"ipaddress", "urllib"}
else:
    _DRIVER_IMPORTS |= {"glob"}


class _SearchList(tuple):
    """Keep the original search strings and distinguish even equal list copies."""
    __slots__ = ()


def _roots(paths):
    return tuple(_location(p) if isinstance(p, (str, _Rooted)) else p for p in paths
                 if not isinstance(p, _PathObject))


def _search_paths(directory, current, change, source, saved, imported):
    """Apply literal list operations, preserving positions even for absent roots."""
    method, index, value, target = change

    def position(expr, default=None):
        expr = source.aliases.constants.get(expr, expr)
        if isinstance(expr, ast.Slice):
            return slice(position(expr.lower), position(expr.upper), position(expr.step))
        try:
            number = ast.literal_eval(expr)
        except (ValueError, TypeError):
            return default
        return number if isinstance(number, int) else default

    def repeat(parts, count):
        # Do not expand an arbitrary multiplier while inspecting source text.
        if count is None or len(parts) * count > 65536:
            raise ValueError
        return parts * count if parts and count > 0 else []

    def reference(node):
        if node in saved:
            return saved[node]
        expr = source.lists.get(node, node)
        if isinstance(expr, ast.Subscript):
            sequence = source.lists.get(expr.value, expr.value)
            key = position(expr.slice)
            if (isinstance(sequence, (ast.Tuple, ast.List)) and isinstance(key, int)
                    and -len(sequence.elts) <= key < len(sequence.elts) and sequence.elts[key] in saved):
                return saved[sequence.elts[key]]
        if (isinstance(node, ast.Name) and source.members.get(node.id) is expr
                and (source.name, node.id) in saved):
            return saved[source.name, node.id]
        if isinstance(expr, str):
            return imported(expr)
        if expr in saved:
            return saved[expr]
        if isinstance(expr, ast.alias):
            name = source.aliases[expr]
            return current if name == "sys.path" else imported(name)
        if python_name(expr, source.aliases) == "sys.path":
            return current

    def entries(node, seen=()):
        resolved = reference(node)
        if resolved is not None:
            yield from resolved
        elif (node in source.aliases.indexed and node not in seen
              and (not isinstance(node, ast.Subscript) or reference(node.value) is None)):
            yield from entries(source.aliases.indexed[node], (*seen, node))
        elif node in source.lists and node not in seen and not isinstance(source.lists[node], str):
            yield from entries(source.lists[node], (*seen, node))
        elif isinstance(node, ast.Subscript) and not _parent_index(node):
            # Slices can be chained or applied to a list copy.
            values = list(entries(node.value, seen))
            key = position(node.slice)
            if isinstance(key, slice):
                yield from values[key]
            else:
                yield values[key] if key is not None else None
        elif isinstance(node, (ast.List, ast.Tuple)):
            for element in node.elts:
                yield from entries(element, seen)
        elif isinstance(node, ast.Starred):
            yield from entries(node.value, seen)
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            if all(isinstance(n, ast.Constant) and isinstance(n.value, str) for n in (node.left, node.right)):
                yield from entries(ast.Constant(value=node.left.value + node.right.value), seen)
            else:
                yield from entries(node.left, seen)
                yield from entries(node.right, seen)
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult):
            part, count = node.left, position(node.right)
            if count is None:
                part, count = node.right, position(node.left)
            yield from repeat(list(entries(part, seen)), count)
        elif isinstance(node, ast.Call) and source.aliases.method(node.func)[1] == "copy":
            obj, _ = source.aliases.method(node.func)
            yield from reference(obj) or ()
        elif isinstance(node, ast.Call) and len(node.args) == 1 and python_name(
                node.func, source.aliases) in ("list", "tuple", "reversed"):
            parts = list(entries(node.args[0], seen))
            yield from reversed(parts) if python_name(node.func, source.aliases) == "reversed" else parts
        else:
            # Import machinery skips non-strings, but pop and remove still
            # see those entries in their original positions.
            item = _path_value(node, source.variables, source.aliases)
            yield item if directory(_location(item)) is not None else None

    try:
        if method in ("save", "assign"):
            if method == "save":
                saved.pop(value, None)
            source_list = reference(value)
            if source_list is None:
                if isinstance(value, ast.alias):
                    return current
                source_list = _SearchList(entries(value))
            if method == "assign":
                member = source.lists.get(target)
                if isinstance(member, str):
                    changed = imported(member, source_list)
                    return changed if changed is not None else current
                return source_list
            saved[value] = source_list
            return current

        original = reference(target)
        if original is None:
            return current
        paths = list(original)
        if method == "pop":
            saved[value] = _SearchList((paths.pop(position(index, -1)),))
        elif method in ("repeat", "add"):
            key = slice(None) if index is None else position(index)
            if isinstance(key, slice):
                if method == "repeat":
                    paths[key] = repeat(paths[key], position(value))
                else:
                    paths[key] += list(entries(value))
            elif isinstance(paths[key], str):
                item = paths[key]
                if method == "repeat":
                    item = "".join(repeat(list(item), position(value)))
                else:
                    item += ast.literal_eval(value)
                paths[key] = next(entries(ast.Constant(value=item)))
        elif method == "delete":
            del paths[position(index)]
        elif method == "remove":
            paths.remove(next(entries(value)))
        elif method == "clear":
            paths.clear()
        elif method == "reverse":
            paths.reverse()
        elif method == "sort":
            paths.sort(key=lambda p: sys.base_prefix if p is _STDLIB else str(p),
                       reverse=bool(position(value, False)))
        else:
            added = list(entries(value))
            if method == "insert":
                paths.insert(position(index, 0), added[0])
            elif method == "slice":
                key = position(index)
                paths[key] = added if isinstance(key, slice) else added[0]
            else:
                paths.extend(added)
    except (IndexError, ValueError, TypeError, StopIteration):
        # An unresolved or invalid edit must not abort static inspection.
        return current
    # Replace only references to this particular list. Imported module
    # lookups and copies made before the edit keep their previous contents.
    updated = _edit_list(original, paths, saved)
    return updated if original is current else current


def _edit_list(original, paths, saved):
    """Mutations are visible to every saved alias of the same list."""
    updated = _SearchList(paths)
    for expr, previous in saved.items():
        if previous is original:
            saved[expr] = updated
    return updated


_ModuleFile = namedtuple("_ModuleFile", "file name")


def _module_files(roots, module, available):
    """Resolve a dotted name, preferring a regular package to a sibling file."""
    name = ""
    for part in module.split("."):
        name = name + "." + part if name else part
        if not part.isidentifier():
            return
        namespace = []
        for directory in roots:
            if directory is None:
                continue
            if directory is _STDLIB:
                if part in sys.stdlib_module_names:
                    return
                continue
            base = directory / part
            if available((base / "__init__.py").as_posix()):
                yield (base / "__init__.py").as_posix(), name
                roots = [base]
                break
            if available(base.with_suffix(".py").as_posix()):
                yield base.with_suffix(".py").as_posix(), name
                return
            namespace.append(base)
        else:
            roots = namespace


def _dotted_import(node, loader, aliases):
    """Normalize imports with a literal module or package name."""
    if isinstance(node, ast.ImportFrom):
        return node.level, node.module or "", [item.name for item in node.names]
    if isinstance(node, ast.Import):
        return 0, node.names[0].name, []
    module = aliases.argument(node, 0, "mod_name" if loader == "run_module" else "name")
    if not isinstance(module, ast.Constant) or not isinstance(module.value, str):
        return None
    name, names = module.value, []
    if loader == "__import__":
        items = aliases.argument(node, 3, "fromlist")
        if items in aliases.containers:
            # Use the contents at this call, including prior list edits.
            members, _ = aliases.containers[items]
            positions = {key[0][0]: value for key, value in members.items()
                         if len(key) == 1 and key[0][1] is not None}
            elements = [positions[index] for index in sorted(positions)]
        else:
            elements = items.elts if isinstance(items, (ast.List, ast.Tuple)) else ()
        for item in elements:
            literal = aliases.constants.get(item, item)
            if isinstance(literal, ast.Constant) and isinstance(literal.value, str):
                names.append(literal.value)
        level = aliases.argument(node, 4, "level")
        if isinstance(level, ast.Constant) and isinstance(level.value, int) and level.value > 0:
            # Never allocate an unbounded prefix from an integer in source.
            if level.value > 1024:
                return None
            return level.value, name, names
    if loader == "import_module" and name.startswith("."):
        package = aliases.argument(node, 1, "package")
        level = len(name) - len(name.lstrip("."))
        if isinstance(package, ast.Name) and package.id == "__package__":
            return level, name[level:], names
        if not isinstance(package, ast.Constant) or not isinstance(package.value, str):
            return None
        parts = package.value.split(".")
        if level > len(parts):
            return None
        name = ".".join(filter(None, [*parts[:len(parts) + 1 - level], name[level:]]))
    return 0, name, names


def _import_name(source, origin, module):
    """A relative import is anchored at the package of its defining module."""
    if not origin or not module.startswith("."):
        return module
    member = module.lstrip(".")
    level = len(module) - len(member)
    package = origin if source.endswith("/__init__.py") else origin.rpartition(".")[0]
    if not package or level > package.count(".") + 1:
        return module
    return ".".join(filter(None, (package.rsplit(".", level - 1)[0], member)))


def _relative_roots(paths, parent, available):
    """A namespace package can span search roots, unlike a regular package."""
    roots = [path for path in _roots(paths) if path is not _STDLIB and path is not None]
    for root in sorted(roots, key=lambda p: len(p.parts), reverse=True):
        if not parent.is_relative_to(root):
            continue
        package = parent.relative_to(root)
        if not package.parts or not all(part.isidentifier() for part in package.parts):
            continue
        # An initializer anywhere above this part fixes the package location.
        if any(available((root.joinpath(*package.parts[:i]) / "__init__.py").as_posix())
               for i in range(1, len(package.parts) + 1)):
            break
        return tuple(base / package for base in roots)
    return (parent,)


def _registered_package(module, loaded):
    """A package installed by file name supplies its own search root."""
    prefix = module
    while prefix:
        file = loaded.get((None, prefix))
        if file and file.endswith("/__init__.py"):
            return prefix, Path(file).parent
        prefix = prefix.rpartition(".")[0]


def _resolver(available, exports):
    """Share path lookups across entry points, never their loaded modules."""
    @lru_cache(maxsize=4096)
    def resolve(paths, name):
        return tuple(_ModuleFile(file, key) for file, key in _module_files(_roots(paths), name, available))

    def bound_paths(module, loaded, current=None, *, run=False):
        # Namespace packages may span directories and gain new children
        # after a path edit. Bind only the first concrete module or package.
        part, _, remaining = module.partition(".")
        while part:
            if part in loaded:
                return loaded[part]
            if current is not None and (files := resolve(current, part)):
                # run_module imports parents and a package containing
                # __main__, but a script is executed in a fresh namespace.
                if not run or remaining or files[-1].file.endswith("/__init__.py"):
                    loaded[part] = current
                break
            if not remaining:
                break
            item, _, remaining = remaining.partition(".")
            part += "." + item
        return current

    def references(node, paths, source, variables, aliases, loaded, origin):
        loader = python_loader(node, aliases)
        if loader == "run_path":
            argument = aliases.argument(node, 0, "path_name")
            item = _path_value(argument, variables, aliases)
            file = _location(item)
            if file is not None:
                if not available(file.as_posix()):
                    yield (file / "__main__.py").as_posix(), item, None
                else:
                    yield file.as_posix(), None, None
            return

        info = _dotted_import(node, loader, aliases)
        if not info:
            return
        level, module, names = info
        binding = node.names[0] if isinstance(node, ast.Import) else node
        if level:
            # Resolve the qualified name against the same cached package
            # as an absolute import, even for a file loaded from elsewhere.
            absolute = _import_name(source, origin, "." * level + module)
            if not absolute.startswith("."):
                level, module = 0, absolute
        prefix = ""
        registered = _registered_package(module, loaded) if not level else None
        if registered:
            parent, root = registered
            if parent == module:
                loaded[binding, module] = loaded[None, module]
            prefix, paths = parent + ".", (root,)
            module = module[len(prefix):]
        elif level:
            path = Path(source)
            if level > len(path.parent.parts):
                return
            parent = path.parents[level - 1]
            paths = _relative_roots(paths, parent, available)
            # Standalone source files have no known import name.
            prefix = ".".join(parent.parts)
            if prefix:
                prefix += "."
            # A later call through this name must see the same namespace
            # portions, including submodules living in a different directory.
            if module:
                loaded.setdefault((source, "." * level + module), paths)
        elif module:
            # Registered modules take precedence over a different file
            # of the same name. Reading them does not rerun their body.
            if (None, module) in loaded and loader != "run_module":
                loaded[binding, module] = loaded[None, module]
                return
            top = module.partition(".")[0]
            if top in sys.builtin_module_names or top in _DRIVER_IMPORTS and (_EVICTED, top) not in loaded:
                return
            paths = bound_paths(module, loaded, paths, run=loader == "run_module")
        package = None
        if module:
            for package, name in resolve(paths, module):
                yield package, None, prefix + name
        elif level or registered:
            package = (paths[0] / "__init__.py").as_posix()
        # A name already defined in __init__.py is an attribute, not a
        # request for a different file with the same name.
        bound = exports.get(package, ()) if package != source else ()
        for item in names:
            if item != "*" and item not in bound:
                name = ".".join(filter(None, (module, item)))
                if (None, prefix + name) in loaded:
                    loaded[binding, prefix + name] = loaded[None, prefix + name]
                    continue
                if level:
                    roots = loaded.setdefault((source, "." * level + name), paths)
                elif registered:
                    roots = paths
                else:
                    roots = bound_paths(name, loaded, paths)
                for file, member in resolve(roots, name):
                    yield file, None, prefix + member
        if loader == "run_module" and (not package or package.endswith("/__init__.py")):
            script = module + ".__main__" if module else "__main__"
            for file, name in resolve(paths, script):
                yield file, None, prefix + name

    return references, resolve, bound_paths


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


def _exports(tree):
    """Only unconditional, top-level definitions can hide a submodule."""
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            yield node.name
        elif isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value:
            for target in node.targets if isinstance(node, ast.Assign) else (node.target,):
                if isinstance(target, ast.Name):
                    yield target.id
        elif isinstance(node, (ast.ImportFrom, ast.Import)):
            for item in node.names:
                yield item.asname or item.name.partition(".")[0]


_Source = namedtuple("_Source", "name aliases variables groups lists functions suspensions decorators members relays forwarded "
                     "arguments signatures sites path_args constructors factories bases compile earlier bound")
_Call = namedtuple("_Call", "module function instance site created origin receiver implicit namespace binding phase",
                   defaults=(False, None, None, None, None, False, None, None, None))
_Method = namedtuple("_Method", "file name implicit namespace derived", defaults=(None,))
_At = namedtuple("_At", "bindings")
_Bind = namedtuple("_Bind", "name target")
_Lookup = namedtuple("_Lookup", "name member default constructed")
_Input = namedtuple("_Input", "expr target original")
_Field = namedtuple("_Field", "instance cls name")
_Transfer = namedtuple("_Transfer", "key source")
_Invoke = namedtuple("_Invoke", "site")
_Directory = namedtuple("_Directory", "expr")
_Script = namedtuple("_Script", "module")
_MainBranch = namedtuple("_MainBranch", "normal script")
_Iteration = namedtuple("_Iteration", "advance body stop")
_Delegate = namedtuple("_Delegate", "advance body")
_RETURN, _SELF, _SUSPEND = object(), object(), object()


def _effects(events):
    """Inspect both arms for potential dependencies without executing either."""
    for event, change in events:
        if isinstance(event, _MainBranch):
            yield from _effects(event.normal)
            yield from _effects(event.script)
        elif isinstance(event, (_Iteration, _Delegate)):
            if isinstance(event, _Delegate):
                yield event.advance, None
            yield from _effects(event.body)
        elif event is not _SUSPEND and not isinstance(event, ast.GeneratorExp):
            yield event, change


def _loaded_module(expr, aliases, loader=None):
    loader = loader or python_loader(expr, aliases)
    if loader in ("import_module", "__import__"):
        info = _dotted_import(expr, loader, aliases)
        if info:
            level, module, names = info
            if loader == "__import__" and not names:
                module = module.partition(".")[0]
            if module or level:
                return _Call("." * level + module, "", binding=expr)


def _qualified(ref, member=""):
    """Resolve a method on an assigned module, class or constructed instance."""
    if not member and not ref.instance:
        return ref
    name = ".".join(filter(None, (ref.function, member or "__call__")))
    return ref._replace(function=name, instance=False, implicit=ref.instance or ref.implicit)


def _module_values(tree, assignments):
    """Keep the defining expression for a saved list or an explicit re-export."""
    members = {}
    for node in tree.body:
        for target, expr in assignments.get(node, ()):
            if isinstance(target, ast.Name):
                members[target.id] = expr
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                members[alias.asname or alias.name] = alias
    return members


def _path_bindings(nodes, aliases, values, members, modules, directory_calls):
    """Identify search list reads, including values exported for another module."""
    for part in nodes:
        if isinstance(part, (ast.Name, ast.Attribute)) and part not in values:
            name = python_name(part, aliases)
            prefix = name.rpartition(".")[0]
            if prefix and prefix != "sys" and (prefix in modules or prefix.partition(".")[0] in modules
                                                 or prefix.rpartition(".")[0] in modules):
                values[part] = name

    def operands(expr):
        # Path construction is handled by _path_value. A function name
        # in e.g. str(Path(...)) is not itself a saved search list.
        pending, seen = [expr], set()
        while pending:
            item = pending.pop()
            if item in seen:
                continue
            seen.add(item)
            if isinstance(item, (ast.Name, ast.Attribute)):
                yield item
            elif isinstance(item, (ast.Subscript, ast.Starred)):
                pending.append(item.value)
            elif isinstance(item, (ast.List, ast.Tuple)):
                pending.extend(item.elts)
            elif isinstance(item, ast.BinOp) and isinstance(item.op, (ast.Add, ast.Mult)):
                pending.extend((item.left, item.right))
            elif isinstance(item, ast.Call):
                obj, method = aliases.method(item.func)
                if method in ("copy", "pop"):
                    pending.append(obj)
                elif python_name(item.func, aliases) in ("list", "tuple", "reversed"):
                    pending.extend(item.args)

    reads, linked, imported = set(), {}, set()
    for expr in set(values.values()) | set(members.values()):
        if isinstance(expr, (str, ast.alias)):
            if python_name(expr, aliases) == "sys.path":
                reads.add(expr)
            else:
                imported.add(expr)
            continue
        for part in operands(expr):
            if python_name(part, aliases) == "sys.path":
                reads.add(expr)
            if part in values:
                linked.setdefault(expr, set()).add(values[part])
                linked.setdefault(values[part], set()).add(expr)

    def related(roots):
        # An alias or a derived list can cross more than one assignment.
        pending = list(roots)
        while pending:
            for ref in linked.get(pending.pop(), ()):
                if ref not in roots:
                    roots.add(ref)
                    pending.append(ref)
        return roots

    # A file which never mentions sys.path can still edit or pass on a
    # list imported from an earlier initializer. Track the operands of its
    # public values and writes, including intermediate local names.
    def directory_literal(expr):
        literal = aliases.constants.get(expr, expr)
        return isinstance(literal, ast.Constant) and isinstance(literal.value, str)

    candidates = {expr for expr in members.values() if not isinstance(expr, (str, ast.alias))}
    edited_dirs = set()
    for node in nodes:
        change = python_path_change(node, aliases, values)
        if not change:
            continue
        target = change[-1]
        if python_name(target, aliases) == "sys.path":
            # Follow a literal result only when its call feeds a path
            # operation. Other functions returning strings are ordinary data.
            item = change[2]
            if isinstance(item, ast.AST):
                for part in ast.walk(item):
                    origin = values.get(part, part)
                    if isinstance(origin, ast.Call):
                        directory_calls.add(origin)
            reads.update(values[part] for part in operands(item) if part in values)
            if isinstance(node, ast.Assign) and len(node.targets) > 1:
                reads.add(node.value)
        elif target in values:
            if change[0] == "assign":
                expr = change[2]
                parts = list(operands(expr))
                if not (isinstance(expr, (ast.List, ast.Tuple)) or any(
                        part in values or python_name(part, aliases) == "sys.path" for part in parts)):
                    continue
                reads.update(values[part] for part in parts if part in values)
            base = values[target]
            candidates.add(base)
            if isinstance(base, ast.List) and change[0] in ("append", "insert", "extend", "add", "slice"):
                item = change[2]
                items = item.elts if isinstance(item, (ast.List, ast.Tuple)) else (item,)
                if any(directory_literal(v) for v in items):
                    edited_dirs.add(base)
    # An extracted directory can be forwarded as a scalar to a helper.
    # Save its value at the subscript, before the next edit of the list.
    for expr in nodes:
        if (not isinstance(expr, ast.Subscript) or not isinstance(expr.ctx, ast.Load)
                or isinstance(expr.slice, ast.Slice) or expr in aliases.indexed):
            continue
        base = values.get(expr.value, expr.value)
        visited = set()
        while isinstance(base, ast.Subscript) and base not in visited:
            visited.add(base)
            base = values.get(base.value, base.value)
        if isinstance(base, ast.List) and (base in edited_dirs or any(directory_literal(x) for x in base.elts)):
            reads.update((expr, base))
    related(reads)
    # A generic list operation in a different file is relevant only if
    # at least one of its imported operands is a known search list.
    relays = {}
    pending = candidates - reads
    while pending:
        group = related({pending.pop()})
        pending.difference_update(group)
        inputs = group & imported
        if inputs:
            names = tuple(ref if isinstance(ref, str) else aliases[ref] for ref in inputs)
            relays.update(dict.fromkeys(group, names))
            reads.update(group)
    return {name: expr for name, expr in values.items() if expr in reads}, reads, relays


def _assignment_edits(node, pairs, aliases, targets, reads, captures):
    # A chained assignment shares one object. An unpacking assignment
    # evaluates the right side in order before changing any targets.
    saves, writes = {}, []
    for target, expr in pairs:
        change = python_path_change(ast.Assign(targets=[target], value=expr), aliases, targets)
        if change:
            writes.append(change)
        # Capture the original list for a bound method. Keep the method
        # itself intact in case this is an ordinary user-defined function.
        if isinstance(expr, ast.Attribute) and (expr.value in reads or python_name(expr.value, aliases) == "sys.path"):
            saves[expr.value] = ("save", None, expr.value, None)
        if expr in reads or (change and len(pairs) > 1):
            if not python_path_change(expr, aliases, targets):
                saves[expr] = ("save", None, expr, None)
    if saves or writes:
        # Read each expression when it finishes, before a later pop can
        # change its value. Synthetic unpacking subscripts run at the end.
        parts = list(ast.walk(node.value))
        mutates = any(isinstance(p, ast.Call) and python_path_change(p, aliases, targets) for p in parts)
        for part in parts:
            if part in saves:
                captures[part] = saves.pop(part)
            elif mutates and part is not node.value and isinstance(
                    part, (ast.Subscript, ast.Starred, ast.List, ast.Tuple, ast.BinOp, ast.Call)):
                if not python_path_change(part, aliases, targets):
                    captures[part] = ("save", None, part, None)
    return [*saves.values(), *writes]


def _same_argument(left, right, saved):
    """Reuse analysis for identical literals and aliases of the same live list."""
    if left == right:
        return True
    if isinstance(left, ast.Constant) and isinstance(right, ast.Constant):
        return type(left.value) is type(right.value) and left.value == right.value
    return (isinstance(left, _Call) and isinstance(right, _Call)
            and left.receiver in saved and saved.get(right.receiver) is saved[left.receiver]
            and left._replace(receiver=right.receiver) == right)


_Slot = namedtuple("_Slot", "parameter keys links", defaults=((),))


def _symbol(arg):
    # A collected argument must not collide with a name in the parsed file.
    return f"<{arg.parameter}{arg.keys!r}>" if isinstance(arg, _Slot) else arg


def _pack_arguments(params):
    """Expose known inputs at their original keys, retaining unknown slots."""
    groups, shared = {}, {}

    def attach(name, keys, value):
        while keys:
            # Only a real sequence has a length. A dictionary may have
            # integer keys of arbitrary magnitude, including negative keys.
            key, size = keys[-1]
            keys = keys[:-1]
            parent = name, keys
            new = parent not in groups
            if new:
                if size is not None:
                    groups[parent] = ast.Tuple(elts=[ast.Constant(None)] * size, ctx=ast.Load())
                else:
                    groups[parent] = ast.Dict(keys=[], values=[])
            group = groups[parent]
            if size is not None:
                group.elts[key] = value
            else:
                group.keys.append(ast.Constant(key))
                group.values.append(value)
            if not new:
                break
            value = group

    for item in params:
        if isinstance(item, _Slot):
            attach(item.parameter, item.keys, ast.Name(id=_symbol(item), ctx=ast.Load()))
            if item.links:
                shared.setdefault(item.parameter, {}).update(item.links)
    for name, links in shared.items():
        for keys, original in links.items():
            if (name, original) in groups:
                attach(name, keys, groups[name, original])
    return {name: group for (name, keys), group in groups.items() if not keys}


def _arguments(node, receiver, site, containers, defined, stack):
    """Match explicit arguments, preserving the slots collected by *args and **kwargs."""
    args = node.args
    slots = [*args.posonlyargs, *args.args][receiver:]
    given = {slot.arg: value for slot, value in zip(slots, site.args)}
    if args.vararg:
        extra = site.args[len(slots):]
        hidden = int(receiver and not args.posonlyargs and not args.args)
        for index, value in enumerate(extra, hidden):
            given[_Slot(args.vararg.arg, ((index, len(extra) + hidden),))] = value
    named = {slot.arg for slot in (*args.args, *args.kwonlyargs)}
    for keyword in site.keywords:
        if keyword.arg in named:
            given[keyword.arg] = keyword.value
        elif keyword.arg is not None and args.kwarg:
            given[_Slot(args.kwarg.arg, ((keyword.arg, None),))] = keyword.value
    positional = args.posonlyargs + args.args
    defaults = dict(zip((p.arg for p in reversed(positional)), reversed(args.defaults)))
    defaults.update((p.arg, value) for p, value in zip(args.kwonlyargs, args.kw_defaults) if value is not None)
    for name, value in {**defaults, **given}.items():
        default = name not in given
        if default:
            # A subscript in a default captures the member at definition.
            # A whole container is read through the active call chain.
            value = defined.indexed.get(value, value)
            packed = defined.prior_defaults.get((site, value))
            if packed is None and defined.prior_defaults:
                for frame in reversed(stack):
                    packed = defined.prior_defaults.get((frame[4], value))
                    if packed is not None:
                        break
            if packed is None:
                packed = defined.containers.get(value)
        else:
            packed = containers.get(value)
        if not packed or not packed[0]:
            yield name, value, default
            continue
        members, links = packed
        prefix = ()
        if isinstance(name, _Slot):
            name, prefix = name.parameter, name.keys
            links = tuple((prefix + keys, prefix + original) for keys, original in links)
        for keys, item in members.items():
            yield _Slot(name, prefix + keys, links), item, default


_FILE_LOADERS = ("spec_from_file_location", "SourceFileLoader")


@dataclass(frozen=True)
class _FileSource:
    file: str
    method: str = ""
    module: bool = False
    name: str = ""


_FILE_METHODS = ("exec_module", "load_module", "get_source", "get_code")
_FileUse = namedtuple("_FileUse", "method via_loader", defaults=(False,))
_Registration = namedtuple("_Registration", "name file preserve", defaults=(False,))
_RegistryRead = namedtuple("_RegistryRead", "name binding fallback", defaults=(None,))


def _file_location(call, loader, variables, aliases, method="", module=False):
    key = "location" if loader == "spec_from_file_location" else "path"
    path = _location(_path_value(aliases.argument(call, 1, key), variables, aliases))
    if path is not None:
        label = aliases.argument(call, 0, "name" if loader == "spec_from_file_location" else "fullname")
        name = label.value if isinstance(label, ast.Constant) and isinstance(label.value, str) else ""
        return _FileSource(path.as_posix(), method, module, name)


def _file_ref(location):
    return _Call("importlib.util", "spec_from_file_location", receiver=location)


def _file_source(expr, aliases, values, variables, indirect=None):
    """Follow a loader, module or bound method to the file selected by its spec."""
    method, module, via_loader = "", False, False
    seen = set()
    while expr not in seen:
        seen.add(expr)
        if isinstance(expr, _FileSource):
            module = module or (expr.module and not via_loader)
            if not (module and method):
                return _FileSource(expr.file, method or expr.method, module, expr.name)
            return
        if expr in aliases.indexed:
            expr = aliases.indexed[expr]
        elif expr in values and not isinstance(values[expr], (str, ast.alias)):
            expr = values[expr]
        elif isinstance(expr, ast.Attribute):
            if expr.attr in _FILE_METHODS:
                method = expr.attr
            elif expr.attr not in ("loader", "__loader__", "__spec__"):
                break
            elif method and indirect:
                # A project module or instance can itself have a field
                # named loader. Keep that field when it owns the method.
                ref = indirect(expr)
                if isinstance(ref, _Field) or (isinstance(ref, _Call) and ref.function == expr.attr):
                    return _Transfer(_FileUse(method), ref)
            if expr.attr in ("loader", "__loader__", "__spec__"):
                via_loader = True
            expr = expr.value
        elif isinstance(expr, ast.Call):
            loader = python_loader(expr, aliases)
            if loader in _FILE_LOADERS:
                return _file_location(expr, loader, variables, aliases, method, module)
            name = python_name(expr.func, aliases)
            if name == "importlib.util.spec_from_loader":
                expr = aliases.argument(expr, 1, "loader")
                continue
            func = values.get(expr.func, expr.func)
            if name == "importlib.util.module_from_spec":
                expr = aliases.argument(expr, 0, "spec")
            elif isinstance(func, ast.Attribute) and func.attr == "load_module":
                expr = func.value
            else:
                break
            # Calls on a module are project functions, even if their names
            # coincide with loader methods. The older load_module also
            # returns the module it executes.
            if module or method and not via_loader:
                return
            module = not via_loader
        else:
            break
    if method and indirect:
        # The receiver can be supplied by an imported module, a call
        # result or an instance. Resolve it in the active caller.
        ref = indirect(expr)
        if ref is not None:
            return _Transfer(_FileUse(method, via_loader), ref)


def _main_guard(test):
    """The driver imports modules normally and can also request script execution."""
    if (isinstance(test, ast.Compare) and len(test.ops) == 1
            and isinstance(test.ops[0], (ast.Eq, ast.NotEq))):
        name, value = test.left, test.comparators[0]
        if isinstance(name, ast.Constant):
            name, value = value, name
        if (isinstance(name, ast.Name) and name.id == "__name__"
                and isinstance(value, ast.Constant) and value.value == "__main__"):
            return isinstance(test.ops[0], ast.Eq)


def _events(tree, aliases, values, assignments, bound, directory_calls, variables):
    """Separate initialization, including defaults, from deferred function bodies."""
    groups, bodies, returned = [[]], {}, {}
    names, methods, modules = {}, {}, set()
    forwarded = {}
    arguments, signatures, path_args = {}, {}, set()
    constructors, sites, factories, bases = set(), set(), [], {}
    relative = set()
    parts = list(ast.walk(tree))
    for node in parts:
        if isinstance(node, ast.Import):
            for alias in node.names:
                modules.add(alias.name)
                if not alias.asname:
                    modules.add(alias.name.partition(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                modules.add("." * node.level + node.module)
            else:
                relative.update(aliases[item] for item in node.names if item in aliases)
    modules.update(relative)

    registry, operations, registry_args = {}, {}, set()
    if any(isinstance(n, ast.Attribute) and n.attr == "modules"
           or isinstance(n, ast.alias) and n.name == "modules" for n in parts):
        for node in parts:
            if (isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load)
                    and python_name(node.value, aliases) == "sys.modules"):
                key = node.slice
            elif isinstance(node, ast.Call):
                obj, method = aliases.method(node.func)
                if not method:
                    base, _, method = python_name(node.func, aliases).rpartition(".")
                else:
                    base = python_name(obj, aliases)
                if base != "sys.modules" or method not in ("get", "pop", "setdefault", "update"):
                    continue
                operations[node] = method
                if method == "update":
                    continue
                key = aliases.argument(node, 0, "key")
            else:
                continue
            key = aliases.constants.get(key, key)
            if isinstance(key, ast.Constant) and isinstance(key.value, str) and key.value:
                registry[node] = _Call(key.value, "", binding=node)
                modules.add(key.value)
            elif isinstance(key, ast.Name):
                registry_args.add(node)

    # A literal module loader returns a module, never an instance of
    # the loader. Its attributes can also hold saved search lists.
    for name, value in values.items():
        loaded = registry.get(value) or _loaded_module(value, aliases)
        if loaded:
            aliases[name] = loaded.module
            modules.add(loaded.module)

    file_inputs = (any(isinstance(value, _FileSource) for value in values.values())
                   or any(isinstance(n, ast.Attribute) and n.attr in _FILE_METHODS
                          or python_loader(n, aliases) in _FILE_LOADERS for n in parts))
    members = _module_values(tree, assignments)
    targets, reads, relays = _path_bindings(parts, aliases, values, members, modules, directory_calls)
    # A later assignment can hide a list still needed by an earlier call.
    stored = aliases.earlier_inputs.union(aliases.indexed.values())
    for versions in aliases.variants.values():
        for prior in versions.values():
            for ref in prior.values():
                expr = ref[0] if isinstance(ref, tuple) else ref
                if isinstance(expr, ast.AST) and python_name(expr, aliases) != "sys":
                    reads.add(expr)
                    if isinstance(expr, (ast.Dict, ast.List, ast.Tuple)):
                        stored.update(ast.walk(expr))
    lists = {name: expr for name, expr in values.items()
             if name in targets or isinstance(expr, (ast.List, ast.Tuple))}

    def call_target(expr, scope):
        if expr in registry:
            return registry[expr]
        expr = aliases.indexed.get(expr, expr)
        if isinstance(expr, ast.GeneratorExp):
            return _Call("", f"<genexpr:{expr.lineno}:{expr.col_offset}>", instance=True, created=expr)
        if isinstance(expr, ast.Subscript):
            steps = values.get(expr.value, expr.value)
            if not isinstance(steps, (ast.List, ast.Tuple)):
                return
            try:
                index = ast.literal_eval(expr.slice)
                if not isinstance(index, int):
                    return
                expr = steps.elts[index]
            except (TypeError, ValueError, IndexError):
                return
        # Both C()() and C().method() apply a descriptor to an instance.
        if isinstance(expr, ast.Call):
            factory = call_target(expr.func, scope)
            if factory:
                return factory._replace(instance=True, created=expr)
            return
        if isinstance(expr, ast.Lambda):
            name = names.setdefault(expr, f"<lambda:{expr.lineno}:{expr.col_offset}>")
            return _Call("", name)
        if isinstance(expr, ast.Attribute):
            if file_inputs:
                loaded = _file_source(expr.value, aliases, values, variables)
                if loaded and loaded.module:
                    return _Call("", expr.attr, origin=loaded.file, namespace=loaded.name)
            base, trail = expr, []
            while isinstance(base, ast.Attribute):
                trail.append(base.attr)
                base = base.value
            if base in registry:
                return _qualified(registry[base], ".".join(reversed(trail)))
            if base in aliases.indexed:
                ref = call_target(aliases.indexed[base], scope)
                if ref:
                    return _qualified(ref, ".".join(reversed(trail)))
            if isinstance(base, ast.Call):
                ref = _loaded_module(base, aliases)
                if not ref:
                    factory = call_target(base.func, scope)
                    if not factory:
                        return
                    ref = factory._replace(instance=True, created=base)
                return _qualified(ref, ".".join(reversed(trail)))
        head, dot, tail = python_name(expr, {}).partition(".")
        base = expr
        while isinstance(base, ast.Attribute):
            base = base.value
        # Prefer the import bound at this exact read to a later reassignment.
        if head in scope and (not aliases.get(base) or base in aliases.bound):
            return _qualified(scope[head], tail) if dot else scope[head]
        binding = scope[head].binding if head in scope else None
        name = python_name(expr, aliases)
        if name.startswith("."):
            member = name.lstrip(".")
            package = name[:len(name) - len(member)]
            if package + member.partition(".")[0] in relative:
                return _Call(package, member, binding=binding)
        if name in modules:
            return _Call(name, "", binding=binding)
        module = name.rpartition(".")[0]
        while module:
            if module in modules:
                return _Call(module, name[len(module) + 1:], binding=binding)
            module = module.rpartition(".")[0]

    assigned = {target.attr for pairs in assignments.values() for target, _ in pairs
                if isinstance(target, ast.Attribute)}
    assigned.update(target.id for cls in parts if isinstance(cls, ast.ClassDef) for stmt in cls.body
                    for target, _ in assignments.get(stmt, ()) if isinstance(target, ast.Name))

    def field(expr, scope):
        if not isinstance(expr, ast.Attribute) or expr.attr not in assigned and expr.attr != "path":
            return
        base = call_target(expr.value, scope)
        if not base or base.module:
            return
        if base.instance:
            return _Field(base.created or _SELF, base.function, expr.attr)
        if base.function in constructors:
            return _Field(None, base.function, expr.attr)

    def value_ref(expr, scope):
        """Keep the identity of a returned value or a saved object member."""
        expr = aliases.indexed.get(expr, expr)
        actual = values.get(expr, expr)
        if file_inputs and (location := _file_source(expr, aliases, values, variables)):
            return _file_ref(location)
        if python_path_copy(expr, aliases):
            captures[expr] = ("save", None, expr, None)
            return _Call("sys", "path", receiver=expr)
        if isinstance(expr, ast.Call):
            return expr if call_target(expr.func, scope) else None
        if isinstance(expr, ast.Subscript) and python_name(expr.value, aliases) == "sys.path":
            captures[expr] = ("save", None, expr, None)
            return _Call("sys", "path.item", receiver=expr)
        if isinstance(expr, ast.Name) and isinstance(actual, (ast.Call, ast.Attribute)):
            if python_path_copy(actual, aliases):
                return _Call("sys", "path", receiver=actual)
            if isinstance(actual, ast.Call) or field(actual, scope):
                return actual
        obj, method = aliases.method(expr)
        name = python_name(expr, aliases)
        if name == "sys":
            return _Call("sys", "")
        if name == "sys.path" or method and python_name(obj, aliases) == "sys.path":
            member = "path" if name == "sys.path" else "path." + method
            return _Call("sys", member, receiver=values.get(obj, obj) if member != "path" else actual)
        slot = field(expr, scope)
        if slot:
            return slot
        if isinstance(expr, (ast.Attribute, ast.Name)):
            ref = call_target(expr, scope)
            if ref and ref.module and ref.function:
                return ref

    def registration(key, value=None, *, preserve=False):
        # Resolve normal imports in the active frame. File-backed modules
        # can be published before their own code actually executes.
        if events is not groups[0] and isinstance(key, ast.Name):
            path_args.add(id(events))
        label = aliases.constants.get(key, key)
        if isinstance(label, ast.Constant) and isinstance(label.value, str):
            name = label.value
        elif isinstance(key, ast.Attribute) and key.attr in ("name", "__name__"):
            spec = _file_source(key.value, aliases, values, variables)
            name = spec and spec.name
        else:
            return
        if name:
            if value is None:
                return _Registration(name, _EVICTED)
            literal = aliases.constants.get(value, value)
            if isinstance(literal, ast.Constant) and literal.value is None:
                return _Registration(name, None, preserve)
            location = _file_source(value, aliases, values, variables)
            if location and location.module:
                return _Registration(name, location.file, preserve)
            ref = _loaded_module(value, aliases) or call_target(value, scope)
            if ref and ref.module and not ref.instance:
                return _Registration(name, ref, preserve)
            if ref and ref.created:
                return _Registration(name, ref.created, preserve)

    def file_action(call, scope):
        # A getter reads the file. Only a later exec of that returned
        # code (or an explicit loader execution) runs its statements.
        func = call.func
        execute = python_name(func, aliases) in ("exec", "builtins.exec")
        if execute:
            code = aliases.argument(call, 0, "source")
            code = values.get(code, code)
            if not isinstance(code, ast.Call):
                return
            func = code.func
        action = _file_source(func, aliases, values, variables, lambda expr: value_ref(expr, scope))
        if isinstance(action, _Transfer):
            if not execute:
                return action
            if action.key.method in ("get_code", "get_source"):
                return _Transfer(action.key._replace(method="exec"), action.source)
        elif action and action.method:
            if not execute:
                return action
            if action.method in ("get_code", "get_source"):
                return _FileSource(action.file, "exec")

    def return_ref(expr, scope):
        # A literal returned by a helper is read at the call, even if a
        # later assignment changes the binding before the import.
        item = aliases.indexed.get(expr, expr)
        if item in registry:
            return registry[item]
        if values.get(item) in registry:
            return registry[values[item]]
        value = aliases.constants.get(item, item)
        if (isinstance(value, ast.Constant) and isinstance(value.value, str)
                or isinstance(value, ast.Subscript) and isinstance(lists.get(value.value), (ast.List, ast.Tuple))):
            return _Directory(expr)
        return value_ref(expr, scope)

    def access(node, scope):
        # Deferred mutations are applied only if their receiver actually
        # resolves to a saved search list or to one of its bound methods.
        if isinstance(node, ast.Call):
            obj, method = aliases.method(node.func)
            if method not in PATH_METHODS:
                if isinstance(node.func, (ast.Attribute, ast.Call)):
                    ref = value_ref(node.func, scope)
                    if isinstance(ref, (_Field, ast.Call)):
                        return _Transfer(_Invoke(node), ref), None
                return
        elif isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Del):
            obj = node.value
        elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            target = node.targets[0] if isinstance(node, ast.Assign) else node.target
            if not isinstance(target, ast.Subscript):
                return
            obj = target.value
        else:
            return
        ref = value_ref(obj, scope)
        if isinstance(ref, (_Field, ast.AST)):
            edit = python_path_change(node, aliases, {obj})
            if edit:
                return _Transfer(None, ref), edit

    def deferred(expr, ref, scope):
        # Each rebinding belongs to its lexical scope. Aliases captured
        # earlier keep their own identity, even with the same target.
        if not changing:
            return ref
        base, trail = expr, []
        while isinstance(base, ast.Attribute):
            trail.append(base.attr)
            base = base.value
        constructed = base if isinstance(base, ast.Call) else None
        head = python_name(base.func if constructed else base, {})
        key = changing.get((head, id(scope.get(head))))
        if key is None:
            return ref
        return _Lookup(key, ".".join(reversed(trail)), ref, constructed)

    packed = {}
    for site in aliases.expanded:
        for expr in python_arguments(site, aliases):
            packed.setdefault(expr, site)

    def capture_inputs(node, scope, unpacked=None):
        # Resolve a default in the defining frame and an explicit argument
        # in the caller. A later declaration cannot replace a saved function.
        for expr in (python_arguments(node, aliases) if unpacked is None else (unpacked,)):
            if expr in arguments:
                sites.add(node)
                continue
            if file_inputs and (location := _file_source(expr, aliases, values, variables)):
                arguments[expr] = _file_ref(location)
                sites.add(node)
                continue
            if isinstance(expr, ast.Subscript) and expr in reads:
                captures[expr] = ("save", None, expr, None)
                sites.add(node)
                continue
            if python_path_copy(expr, aliases):
                captures[expr] = ("save", None, expr, None)
                arguments[expr] = _Call("sys", "path", receiver=expr)
                sites.add(node)
                continue
            if isinstance(expr, ast.Call):
                ref = call_target(expr.func, scope)
                if ref and ref.module and ref.module != "sys" and ref.function:
                    # Delay the decision for an imported constructor until
                    # its provider is known. Most calls just return data.
                    obj = ref._replace(instance=True, created=expr)
                    factories.append((node, expr, obj))
                elif ref and ref.function in constructors:
                    arguments[expr] = ref._replace(instance=True, created=expr)
                    sites.add(node)
                continue
            if not isinstance(expr, (ast.Name, ast.Attribute, ast.Lambda)):
                continue
            if isinstance(expr, ast.Name) and expr not in aliases and expr.id not in scope:
                continue
            obj, method = aliases.method(expr)
            if python_name(expr, aliases) == "sys.path" or method and python_name(obj, aliases) == "sys.path":
                # sys.path and sys.path.pop refer to the particular list
                # available when the argument was evaluated.
                receiver = obj if method and method != "path" else expr
                member = "path." + method if method and method != "path" else "path"
                captured = values.get(receiver, receiver)
                if captured is receiver:
                    captures[receiver] = ("save", None, receiver, None)
                arguments[expr] = _Call("sys", member, receiver=captured)
                sites.add(node)
                continue
            name = python_name(expr, aliases)
            if forwarded_loader(name) or name == "sys":
                module, _, member = name.rpartition(".")
                arguments[expr] = _Call(module or name, member if module else "")
                sites.add(node)
                continue
            target = call_target(expr, scope)
            # Ordinary return values are neither imported objects nor
            # known class instances, even if the factory has a name.
            if target and target.module and target.created:
                factories.append((node, expr, target))
                continue
            if target and (target.created is None or target.function in constructors
                           or not target.instance and target.function.partition(".")[0] in constructors):
                arguments[expr] = target
                sites.add(node)
                # A default reads its enclosing scope when defined. An
                # ordinary argument reads it at the point of the call.
                pending = deferred(expr, target, scope) if isinstance(node, ast.Call) else target
                if pending is not target or target.module and target.function and target.module != "sys":
                    inputs[expr] = _Input(expr, pending, values.get(expr))

    earlier, inputs, changing, updates, class_fields = {}, {}, {}, {}, {}

    def bindings(stmts, outer, prefix="", *, owner=None):
        # A nested definition can hide a function with the same short name.
        # Its body may also refer to a sibling defined later in this scope.
        scope = outer.copy()
        if aliases.branches or any(isinstance(s, ast.If) and _main_guard(s.test) is not None for s in stmts):
            # A known branch executes in the surrounding scope. Definitions
            # inside it remain visible to calls both inside and after the if.
            pending, stmts = list(reversed(stmts)), []
            while pending:
                part = pending.pop()
                if part in aliases.branches:
                    pending.extend(reversed(aliases.branches[part]))
                elif isinstance(part, ast.If) and (main := _main_guard(part.test)) is not None:
                    pending.extend(reversed(part.orelse if main else part.body))
                else:
                    stmts.append(part)

        changes = {}

        def expose(key, ref):
            scope[key] = ref
            changes.setdefault(key, []).append((stmt, ref))
            if owner:
                forwarded[prefix + key] = ref
            elif not prefix:
                forwarded[key] = ref

        # A later definition rebinds a name, not the function object
        # captured by a previous call or assignment. Keep the public
        # spelling on the last definition so imports find that version.
        last = {stmt.name: stmt for stmt in stmts if isinstance(stmt, (ast.FunctionDef, ast.ClassDef))}
        for stmt in stmts:
            if isinstance(stmt, ast.Import):
                for item in stmt.names:
                    module = item.name if item.asname else item.name.partition(".")[0]
                    expose(item.asname or module, _Call(module, "", binding=item))
            elif isinstance(stmt, ast.ImportFrom):
                package = "." * stmt.level + (stmt.module or "")
                for item in stmt.names:
                    if item.name != "*":
                        expose(item.asname or item.name, _Call(package, item.name, binding=stmt))
            elif isinstance(stmt, (ast.FunctionDef, ast.ClassDef)):
                key = prefix + stmt.name
                names[stmt] = key if last[stmt.name] is stmt else f"{key}@{stmt.lineno}"
                if isinstance(stmt, ast.ClassDef):
                    constructors.add(names[stmt])
                    # Class bases are evaluated before the new name is bound.
                    if stmt.bases:
                        refs = (call_target(base.value if isinstance(base, ast.Subscript) else base, scope)
                                for base in stmt.bases)
                        # An unresolved builtin base such as Exception cannot
                        # dispatch super().__init__ to a project class.
                        parents = tuple(ref for ref in refs if ref)
                        if parents:
                            bases[names[stmt]] = parents
                expose(stmt.name, _Call("", names[stmt]))
                if owner and isinstance(stmt, ast.FunctionDef):
                    methods[stmt] = (owner, outer)
            elif isinstance(stmt, (ast.Assign, ast.AnnAssign)):
                for item, value in assignments.get(stmt, ()):
                    if not isinstance(item, ast.Name):
                        continue
                    if owner:
                        class_fields[item] = _Field(None, owner, item.id)
                        # A staticmethod stores the supplied function. It
                        # does not bind the class or instance to the call.
                        if (isinstance(value, ast.Call) and len(value.args) == 1
                                and python_name(value.func, aliases) in ("staticmethod", "builtins.staticmethod")
                                and "staticmethod" not in scope):
                            value = value.args[0]
                    if isinstance(value, ast.Lambda):
                        names[value] = f"{prefix}<lambda:{value.lineno}:{value.col_offset}>"
                        expose(item.id, _Call("", names[value]))
                    elif isinstance(value, (ast.Call, ast.Name, ast.Attribute, ast.Subscript, ast.GeneratorExp)):
                        loaded = registry.get(value) or _loaded_module(value, aliases)
                        if loaded:
                            expose(item.id, loaded)
                            continue
                        construct = isinstance(value, ast.Call)
                        ref = call_target(value.func if construct else value, scope)
                        if ref:
                            expose(item.id, ref._replace(instance=True, created=value) if construct else ref)
        # A statement in the current frame sees earlier assignments.
        # A nested function reads its enclosing cells when called.
        local = {}
        for key, entries in changes.items():
            if len(entries) > 1:
                if not owner:
                    changing[key, id(scope[key])] = prefix + key
                for stmt, ref in entries:
                    local.setdefault(stmt, {})[key] = ref
                    if not owner:
                        updates.setdefault(stmt, []).append(_Bind(prefix + key, ref))
        if local:
            state = scope
            for stmt in stmts:
                if state is not scope:
                    earlier[stmt] = state
                if stmt in local:
                    state = {**state, **local[stmt]}
        return scope

    def resume(expr, scope, phase):
        # Constructing an iterator and advancing it are separate operations.
        if (isinstance(expr, ast.Call) and isinstance(expr.func, ast.Name) and expr.func.id == "iter"
                and "iter" not in scope and len(expr.args) == 1):
            expr = expr.args[0]
        ref = call_target(expr, scope)
        if ref and ref.instance and ref.created:
            return ref._replace(site=ref.created, instance=False, phase=phase)

    def apply_decorators(decorators, scope, events):
        for decorator in decorators:
            ref = call_target(decorator, scope)
            if ref:
                # A factory can either construct a callable object or
                # return a closure. Apply the result after the defaults.
                nodes.append(((ref, None), events, scope))
                if isinstance(decorator, ast.Call):
                    apply = ref._replace(instance=False, site=decorator, phase="decorate")
                    nodes.append(((apply, None), events, scope))

    captures = {}
    # A stored list may be returned or invoked through a later item
    # read. Preserve copies at construction, even if the read is deferred.
    for expr in parts:
        if (python_path_copy(expr, aliases)
                or expr in stored and python_name(expr, aliases) == "sys.path"):
            captures[expr] = ("save", None, expr, None)
    public = bindings(tree.body, {})
    for stmt, key in aliases.epochs.items():
        updates.setdefault(stmt, []).append(_At(key))
    nodes = [(tree, groups[0], public)]
    while nodes:
        node, events, scope = nodes.pop()
        if isinstance(node, tuple):
            events.append(node)
            continue
        final = scope
        scope = earlier.get(node, scope)
        if isinstance(node, ast.If):
            if node in aliases.branches:
                nodes.extend((child, events, scope) for child in reversed(aliases.branches[node]))
                continue
            main = _main_guard(node.test)
            if main is not None:
                script, normal = (node.body, node.orelse) if main else (node.orelse, node.body)
                branch = _MainBranch([], [])
                events.append((branch, None))
                if script:
                    # Collect script dependencies in isolation. They cannot
                    # populate the import cache of another module.
                    groups.append(branch.script)
                    inner = bindings(script, scope, f"<main:{node.lineno}>.")
                    nodes.extend((child, branch.script, inner) for child in reversed(script))
                nodes.extend((child, branch.normal, scope) for child in reversed(normal))
                continue
        if isinstance(node, ast.With):
            # Managers enter left to right and unwind in reverse order.
            begin = []
            for item in node.items:
                expr = item.context_expr
                begin.append((expr, events, scope))
                ref = call_target(expr, scope)
                if ref:
                    begin.append(((_qualified(ref, "__enter__"), None), events, scope))
                    nodes.append(((_qualified(ref, "__exit__"), None), events, scope))
                    if enter := resume(expr, scope, "enter"):
                        begin.append(((enter, None), events, scope))
                        nodes.append(((enter._replace(phase="exit"), None), events, scope))
            nodes.extend((child, events, scope) for child in reversed(node.body))
            nodes.extend(reversed(begin))
            continue
        if isinstance(node, ast.GeneratorExp):
            # Only the outermost iterable runs at construction time.
            body = []
            bodies[call_target(node, scope).function] = body
            events.append((node, None))
            outer = node.generators[0].iter
            advance = resume(outer, scope, "next")
            if advance:
                step = _Delegate(advance, [])
                body.append((step, None))
                body = step.body
            else:
                nodes.append(((_SUSPEND, None), body, scope))
            nodes.append((node.elt, body, scope))
            for item in reversed(node.generators):
                nodes.extend((test, body, scope) for test in reversed(item.ifs))
                if item.iter is not outer:
                    nodes.append((item.iter, body, scope))
            nodes.append((outer, events, scope))
            continue
        if isinstance(node, (ast.Yield, ast.YieldFrom)):
            advance = resume(node.value, scope, "next") if isinstance(node, ast.YieldFrom) else None
            nodes.append(((_Delegate(advance, []) if advance else _SUSPEND, None), events, scope))
        if isinstance(node, (ast.For, ast.ListComp, ast.SetComp, ast.DictComp)):
            loop = isinstance(node, ast.For)
            iterable = node.iter if loop else node.generators[0].iter
            if isinstance(iterable, (ast.Tuple, ast.List)) and not iterable.elts:
                if loop:
                    nodes.extend((child, events, scope) for child in reversed(node.orelse))
                continue
            if advance := resume(iterable, scope, "next"):
                if loop:
                    statements = node.body
                else:
                    expressions = [node.key, node.value] if isinstance(node, ast.DictComp) else [node.elt]
                    statements = node.generators[0].ifs + node.generators[1:] + expressions
                stop = next((i for i, part in enumerate(statements) if isinstance(part, ast.Break)), None)
                if loop and stop is None:
                    nodes.extend((child, events, scope) for child in reversed(node.orelse))
                step = _Iteration(advance, [], stop is not None)
                nodes.append(((step, None), events, scope))
                nodes.extend((child, step.body, scope) for child in reversed(statements[:stop]))
                nodes.append(((advance, None), events, scope))
                nodes.append((iterable, events, scope))
                continue
        if isinstance(node, ast.Starred) and isinstance(node.ctx, ast.Load):
            if ref := resume(node.value, scope, "consume"):
                nodes.append(((ref, None), events, scope))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.args:
            name = node.func.id
            if name not in scope and name in ("next", "list", "tuple", "set", "dict", "sorted", "sum"):
                if ref := resume(node.args[0], scope, "next" if name == "next" else "consume"):
                    nodes.append(((ref, None), events, scope))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "__next__":
            if ref := resume(node.func.value, scope, "next"):
                nodes.append(((ref, None), events, scope))
        if (isinstance(node, ast.For) and isinstance(node.iter, (ast.List, ast.Tuple))
                and isinstance(node.target, ast.Name)):
            # A literal list of initialization steps is a fixed sequence.
            action = node.body[0]
            if (len(node.body) == 1 and isinstance(action, ast.Expr) and isinstance(action.value, ast.Call)
                    and not action.value.args and not action.value.keywords
                    and isinstance(action.value.func, ast.Name) and action.value.func.id == node.target.id):
                refs = [call_target(step, scope) for step in node.iter.elts]
                if all(refs):
                    nodes.extend((item, events, scope) for item in reversed(node.orelse))
                    nodes.extend(((ref, None), events, scope) for ref in reversed(refs))
                    nodes.append((node.iter, events, scope))
                    continue
        if node in packed:
            # An argument container may have been saved before a rebind.
            capture_inputs(packed[node], scope, node)
        if isinstance(node, (ast.Call, ast.arguments)):
            capture_inputs(node, scope)
        if node in inputs:
            nodes.append(((inputs[node], None), events, scope))
        if node in updates:
            nodes.extend(((edit, None), events, scope) for edit in reversed(updates[node]))
        if isinstance(node, ast.ClassDef):
            # Decorator expressions run before the body, applications after.
            apply_decorators(node.decorator_list, scope, events)
            cls = names.get(node, node.name)
            inner = bindings(node.body, scope, cls + ".", owner=cls)
            nodes.extend((child, events, inner) for child in reversed(node.body))
            nodes.extend((child, events, scope) for child in reversed(node.bases + node.keywords))
            nodes.extend((child, events, scope) for child in reversed(node.decorator_list))
            continue
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            body = []
            groups.append(body)
            function = names.get(node)
            if function:
                bodies[function] = body
            decorators = getattr(node, "decorator_list", ())
            apply_decorators(decorators, scope, events)
            nodes.append((node.args, events, scope))
            nodes.extend((child, events, scope) for child in reversed(decorators))
            params = {arg.arg for arg in ast.iter_child_nodes(node.args) if isinstance(arg, ast.arg)}
            outer = methods[node][1] if node in methods else final
            outer = {key: ref for key, ref in outer.items() if key not in params}
            outer.update((_symbol(key), ref) for key, ref in bound.get(node, {}).items() if isinstance(ref, _Call))
            receiver = None
            if node in methods:
                cls = methods[node][0]
                if cls in bases:
                    outer.setdefault("super", _Call("", cls + ".<super>"))
                args = node.args.posonlyargs + node.args.args
                decorators = {python_name(d, aliases) for d in node.decorator_list}
                if (args or node.args.vararg) and "staticmethod" not in decorators:
                    receiver = "class" if "classmethod" in decorators else "instance"
                    if args:
                        outer.setdefault(args[0].arg, _Call("", cls, instance=receiver == "instance"))
                    else:
                        sites.add(node.args)
                if node.name == "__init__":
                    bodies[cls] = body
                    signatures[cls] = (node, "constructor")
            if params and function:
                signatures[function] = (node, receiver)
            if isinstance(node, ast.Lambda):
                ref = return_ref(node.body, outer)
                if ref:
                    nodes.append(((_Transfer(_RETURN, ref), None), body, outer))
                nodes.append((node.body, body, outer))
            else:
                inner = bindings(node.body, outer, (function or node.name) + ".<locals>.")
                end = next((i + 1 for i, stmt in enumerate(node.body)
                            if isinstance(stmt, (ast.Return, ast.Raise))), None)
                nodes.extend((child, body, inner) for child in reversed(node.body[:end]))
            continue
        change = None
        if node in captures:
            nodes.append(((node, captures[node]), events, scope))
        if node in assignments:
            edits = _assignment_edits(node, assignments[node], aliases, targets, reads, captures)
            if events is not groups[0] and any(edit[0] != "save" for edit in edits):
                path_args.add(id(events))
            nodes.extend(((node, edit), events, scope) for edit in reversed(edits))
        else:
            change = python_path_change(node, aliases, targets)
        # Record writes after evaluating their operands. For a return,
        # the receiving call site is known only on entry to the body.
        if isinstance(node, ast.Return) and node.value is not None:
            if isinstance(node.value, (ast.Name, ast.Lambda)):
                ref = call_target(node.value, scope)
                if ref and not ref.module and not ref.instance:
                    returned[id(events)] = ref.function
            result = return_ref(node.value, scope)
            if result is not None:
                nodes.append(((_Transfer(_RETURN, result), None), events, scope))
        if isinstance(node, ast.Delete):
            for target in reversed(node.targets):
                if isinstance(target, ast.Subscript) and python_name(target.value, aliases) == "sys.modules":
                    if update := registration(target.slice):
                        nodes.append(((update, None), events, scope))
        if node in registry_args and events is not groups[0]:
            path_args.add(id(events))
        if node in registry or node in operations:
            method = operations.get(node)
            if method == "update":
                call = aliases.expanded.get(node, node)
                pairs = []
                if call.args:
                    mapping = values.get(call.args[0], call.args[0])
                    if isinstance(mapping, ast.Dict):
                        pairs.extend(zip(mapping.keys, mapping.values))
                pairs.extend((ast.Constant(kw.arg), kw.value) for kw in call.keywords if kw.arg)
                for key, value in reversed(pairs):
                    if update := registration(key, value):
                        nodes.append(((update, None), events, scope))
            else:
                key = aliases.argument(node, 0, "key") if method else node.slice
                default = aliases.argument(node, 1, "default") if method else None
                # Stack order matters. pop returns the previous object,
                # while setdefault returns the object after publication.
                if method == "pop" and (update := registration(key)):
                    nodes.append(((update, None), events, scope))
                if node in registry:
                    fallback = registration(key, default) if default is not None else None
                    read = _RegistryRead(registry[node].module, node, fallback)
                    nodes.append(((read, None), events, scope))
                if method == "setdefault":
                    if update := registration(key, default or ast.Constant(None), preserve=True):
                        nodes.append(((update, None), events, scope))
        if node in assignments:
            for target, value in reversed(assignments[node]):
                if isinstance(target, ast.Subscript) and python_name(target.value, aliases) == "sys.modules":
                    if update := registration(target.slice, value):
                        nodes.append(((update, None), events, scope))
                key = class_fields.get(target) or field(target, scope)
                if key:
                    ref = value_ref(value, scope)
                    if ref is not None or key.instance is not None:
                        nodes.append(((_Transfer(key, ref), None), events, scope))
                if isinstance(target, ast.Name) and isinstance(value, ast.Attribute):
                    ref = field(value, scope)
                    if ref:
                        nodes.append(((_Transfer(value, ref), None), events, scope))
        if not change:
            action = access(node, scope)
            if action:
                nodes.append((action, events, scope))
        if isinstance(node, ast.ImportFrom):
            # 'from module import name' retains the binding at import time,
            # after that module has completed its initialization.
            for item in reversed(node.names):
                if item in reads:
                    nodes.append(((node, ("save", None, item, None)), events, scope))
        if isinstance(node, ast.Import):
            # The first import in "import initialize, rates" can update sys.path.
            events.extend((ast.Import(names=[item]), None) for item in node.names)
        elif python_loader(node, aliases) in _FILE_LOADERS:
            # Creation does not run the file. Preserve literal arguments
            # supplied by a caller when this function constructs a spec.
            if events is not groups[0] and any(
                    isinstance(arg, (ast.Name, ast.Starred)) for arg in python_arguments(node, aliases)):
                path_args.add(id(events))
        elif change or isinstance(node, ast.ImportFrom) or python_loader(node, aliases):
            if events is not groups[0] and (
                    change or any(isinstance(arg, (ast.Name, ast.Starred)) for arg in python_arguments(node, aliases))):
                path_args.add(id(events))
            # Operations such as append(path.pop(0)) evaluate their arguments first.
            nodes.append(((node, change), events, scope))
        elif isinstance(node, ast.Call):
            action = file_action(node, scope) if file_inputs else None
            if action:
                nodes.append(((action, None), events, scope))
            # A forwarded receiver is resolved only in the active frame.
            # Retain its ordinary call if it turns out to be a module.
            ref = call_target(node.func, scope) if not action or isinstance(action, _Transfer) else None
            if ref:
                ref = ref._replace(site=node)
                if events is not groups[0]:
                    ref = deferred(node.func, ref, scope)
                nodes.append(((ref, None), events, scope))
        nodes.extend((child, events, scope) for child in reversed(list(ast.iter_child_nodes(node))))
    if file_inputs:
        for name, expr in members.items():
            location = _file_source(expr, aliases, values, variables)
            if location:
                forwarded[name] = _file_ref(location)
    suspensions, decorators = set(), {}
    for name, body in bodies.items():
        apply = returned.get(id(body))
        if apply in bodies:
            decorators[name] = apply
            if id(bodies[apply]) in path_args:
                path_args.add(id(body))
        if any(event is _SUSPEND or isinstance(event, _Delegate) for event, _ in body):
            suspensions.add(name)
    return (groups, lists, bodies, suspensions, decorators, members, relays, forwarded, arguments,
            signatures, sites, path_args, constructors, factories, bases)


def _class_order(root, parents):
    """Linearize known bases with Python's C3 merge. Ignore cyclic declarations."""
    pending, visiting, order = [(root, None)], set(), {}
    while pending:
        cls, bases = pending.pop()
        if cls in order:
            continue
        if bases is None:
            if cls in visiting:
                return ()
            visiting.add(cls)
            bases = parents(cls)
            pending.append((cls, bases))
            pending.extend((base, None) for base in reversed(bases))
            continue
        visiting.remove(cls)
        if len(bases) <= 1:
            order[cls] = (cls,) + (order[bases[0]] if bases else ())
            continue
        result = [cls]
        groups = [list(order[base]) for base in bases] + [list(bases)]
        while any(groups):
            # A head can be chosen only once its children have been emitted.
            head = next((group[0] for group in groups if group and not any(
                group[0] in other[1:] for other in groups)), None)
            if head is None:
                return ()
            result.append(head)
            for group in groups:
                if group and group[0] == head:
                    del group[0]
        order[cls] = tuple(result)
    return order[root]


_DEFAULT_PATHS = _SearchList((".", "src", _STDLIB, "tests"))


_ALL_KEYS, _ABSENT, _REDIRECTS, _PRIOR_ROOTS = object(), object(), object(), object()
_Reads = namedtuple("_Reads", "bindings files inputs")


class _ImportView(dict):
    """Record which inherited bindings a deferred body actually consults."""
    __slots__ = ("reads",)

    def __init__(self, source, reads):
        super().__init__(source)
        self.reads = reads

    def __contains__(self, key):
        self.reads.add(key)
        return dict.__contains__(self, key)

    def __getitem__(self, key):
        self.reads.add(key)
        return dict.__getitem__(self, key)

    def get(self, key, default=None):
        self.reads.add(key)
        return dict.get(self, key, default)

    def setdefault(self, key, default=None):
        self.reads.add(key)
        return dict.setdefault(self, key, default)

    def items(self):
        self.reads.add(_ALL_KEYS)
        return dict.items(self)

    def values(self):
        self.reads.add(_ALL_KEYS)
        return dict.values(self)


def _redirects(values):
    """Only published names and supplied callables can bypass ordinary import names."""
    if isinstance(values, _ImportView):
        values.reads.add(_REDIRECTS)
    return {key: value for key, value in dict.items(values)
            if isinstance(value, _Call) or isinstance(key, tuple) and key[0] in (None, _EVICTED)}


def _prior_roots(loaded):
    # An import made before a path edit can still lead to that directory.
    if isinstance(loaded, _ImportView):
        loaded.reads.add(_PRIOR_ROOTS)
    searches = {paths for module, paths in dict.items(loaded) if isinstance(module, str)}
    return frozenset(root for paths in searches for root in _roots(paths) if isinstance(root, Path))


def _observed(values, keys):
    # Reading a child snapshot also records its transitive dependencies
    # on a parent view. Distinguish a missing key from a blocked import.
    if _ALL_KEYS in keys:
        return dict(values.items())
    snapshot = {key: values.get(key, _ABSENT) for key in keys if key not in (_REDIRECTS, _PRIOR_ROOTS)}
    if _REDIRECTS in keys:
        snapshot[_REDIRECTS] = _redirects(values)
    if _PRIOR_ROOTS in keys:
        snapshot[_PRIOR_ROOTS] = _prior_roots(values)
    return snapshot


def _walk_imports(sources, visit, *, fixed, start):
    """Pass search paths and the module cache through initializers.

    Each entry point starts a new interpreter. Use an explicit stack for long
    chains and avoid re-running an initializer that is already on that stack.
    """
    # With custom roots, a module that was reached as a dependency can
    # see a different cache of imported names when used as an entry point.
    complete = set()
    for source in sources:
        if fixed and source in complete:
            continue
        active = set()
        stack = [(None, start(source))]
        result = None
        while stack:
            name, events = stack[-1]
            try:
                file, paths, loaded, seen, saved, inputs, module = events.send(result)
            except StopIteration as done:
                result = done.value
                stack.pop()
                if name is not None:
                    active.remove(name)
                continue
            if file in active or (fixed and file in complete):
                result = paths
            else:
                complete.add(file)
                active.add(file)
                stack.append((file, visit(file, paths, loaded, seen, active, saved, inputs, module)))
                result = None


def _fixed_spec(tree, source, call):
    """Accept a direct file spec only where a caller cannot supply the path."""
    if source.aliases.epochs or source.aliases.earlier_inputs:
        return
    definitions = (ast.FunctionDef, ast.AsyncFunctionDef)
    for fn in tree.body:
        if not isinstance(fn, definitions) or any(isinstance(arg, ast.arg)
                                                  for arg in ast.iter_child_nodes(fn.args)):
            continue
        if call not in ast.walk(fn):
            continue
        if any(isinstance(part, (*definitions, ast.Lambda)) and part is not fn for part in ast.walk(fn)):
            return
        return _file_location(call, "spec_from_file_location", source.variables, source.aliases)


_ImportBound = namedtuple("_ImportBound", "names directories passes_sys reads_path")
_SYS_DATA = frozenset(("stdin", "stdout", "stderr", "argv", "executable", "prefix", "_base_executable",
                       "version_info", "dont_write_bytecode", "exit"))


def _import_names(tree, source):
    """Overestimate possible module basenames without assuming a search order."""
    names, specs = set(), {}
    directories, known = set(), set()
    # An initializer may guard a literal insertion with a membership test.
    # Both outcomes are bounded by the same set of possible search roots.
    safe_sys = set()
    passes_sys = reads_path = False
    for stmt in tree.body:
        if (isinstance(stmt, ast.If) and isinstance(stmt.test, ast.Compare)
                and len(stmt.test.ops) == 1 and isinstance(stmt.test.ops[0], ast.NotIn)
                and isinstance(stmt.test.comparators[0], ast.Attribute)
                and python_name(stmt.test.comparators[0], source.aliases) == "sys.path"
                and len(stmt.body) == 1):
            known.add(stmt.test.comparators[0])
            stmt = stmt.body[0]
        if not isinstance(stmt, ast.Expr) or not isinstance(stmt.value, ast.Call):
            continue
        call = stmt.value
        if (isinstance(call.func, ast.Attribute) and len(call.args) == 2
                and python_name(call.func, source.aliases) == "sys.path.insert"):
            directory = _location(_path_value(call.args[1], source.variables, source.aliases))
            if directory is not None:
                directories.add(directory)
                known.add(call.func.value)
    # A loader supplied as a parameter, an alias or a registry entry can
    # select a file whose name occurs in a different module.
    unknown = {"__import__", "import_module", "run_path", "run_module", "SourceFileLoader", "*"}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.level:
                return
            names.update(node.module.split("."))
        elif isinstance(node, ast.alias):
            names.update(node.name.split("."))
            if node.name == "sys" and node.asname:
                passes_sys = True
        elif isinstance(node, (ast.Attribute, ast.Name)):
            word = node.attr if isinstance(node, ast.Attribute) else node.id
            if word in unknown or isinstance(node, ast.Attribute) and word == "modules":
                return
            if isinstance(node, ast.Attribute):
                if word == "sys":
                    passes_sys = True
                if word == "path" and node not in known:
                    if python_name(node, source.aliases) == "sys.path":
                        directories = None
                    reads_path = True
                elif node in known or word in _SYS_DATA:
                    safe_sys.add(node.value)
                elif word in ("abspath", "basename", "dirname", "ismount", "join", "lexists",
                              "normcase", "normpath", "realpath") and python_name(node.value, source.aliases) == "os.path":
                    known.add(node.value)
            if isinstance(node, ast.Name) and node not in safe_sys and python_name(node, source.aliases) == "sys":
                passes_sys = True
            if word == "spec_from_file_location":
                if node not in specs:
                    return
                names.add(specs[node])
        elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "getattr"
              and len(node.args) in (2, 3) and isinstance(node.args[0], ast.Name)
              and isinstance(node.args[1], ast.Constant) and node.args[1].value in _SYS_DATA
              and python_name(node.func, source.aliases) in ("getattr", "builtins.getattr")):
            safe_sys.add(node.args[0])
        elif isinstance(node, ast.Call) and (loader := python_loader(node, source.aliases)):
            if loader != "spec_from_file_location":
                return
            location = _fixed_spec(tree, source, node)
            if location is None:
                return
            specs[node.func] = Path(location.file).stem
            # A file spec bypasses sys.path. Only use a root-restricted
            # proof if that file's parent is included in the search.
            if directories is not None:
                directories.add(Path(location.file).parent)
    if not names.intersection(unknown | {"modules", "spec_from_file_location"}):
        if "path" in names:
            directories = None
        return _ImportBound({word.casefold() for word in names}, directories, passes_sys, reads_path)


def _covered_imports(candidates, bounds, referenced):
    """Check that every possible file in an ordinary import cycle is already known."""
    by_name, parents, checked = {}, {}, {}
    for file in candidates:
        path = Path(file)
        if path.suffix.lower() == ".py":
            parents[file] = path.parent
            by_name.setdefault(path.stem.casefold(), set()).add(file)
            if path.stem.casefold() == "__init__":
                by_name.setdefault(path.parent.name.casefold(), set()).add(file)

    def covered(name, roots=None):
        version = len(bounds), len(referenced), roots
        key = name, roots is None
        if key in checked and checked[key][0] == version:
            return checked[key][1]
        pending, seen = [name], set()
        passes_sys = reads_path = False
        while pending:
            file = pending.pop()
            if file in seen:
                continue
            seen.add(file)
            bound = bounds.get(file)
            if bound is None or roots is not None and (
                    bound.directories is None or not bound.directories.issubset(roots)):
                checked[key] = version, False
                return False
            # A generic object.path can be sys.path if any provider in
            # this closure forwards sys. Consider the whole graph, not
            # just the file containing the attribute read.
            passes_sys |= bound.passes_sys
            reads_path |= bound.reads_path
            if roots is not None and passes_sys and reads_path:
                checked[key] = version, False
                return False
            for word in bound.names:
                for target in by_name.get(word, ()):
                    # Keep package children even when their parent directory
                    # is not itself a top-level search root.
                    parent = parents[target]
                    if (roots is not None and parent not in roots
                            and parent.name.casefold() not in bound.names):
                        continue
                    if target not in referenced:
                        checked[key] = version, False
                        return False
                    if target not in seen:
                        pending.append(target)
        closure = frozenset(seen)
        checked[key] = version, closure
        return closure

    return covered


def python_references(root, files, sources, *, discover=False, candidates=None):
    """Discover eligible .agents helpers or follow only files in a reviewed index."""
    parsed, helpers, referenced = {}, {}, set()
    bounds, call_owner = {}, {}
    covered = None
    if not discover or candidates is not None:
        covered = _covered_imports(chain(files, candidates or ()), bounds, referenced)
    exports = {}
    callers, relevant = {}, set()
    module_names, waiting = set(), {}
    public_calls, registered_names = {}, set()
    constructors, class_aliases, waiting_classes = set(), {}, {}
    parameterized, specialized, callable_names, path_inputs = set(), {}, set(), set()

    @lru_cache(maxsize=2048)
    def directory(path):
        # Validate each search directory for this index only. Individual
        # files still go through the normal checks when opened.
        if path is not None and path.parts:
            try:
                local(root, path.as_posix())
            except (ValueError, OSError):
                return None
        return path

    def activate(source, site, expr, obj):
        source.arguments[expr] = obj
        source.sites.add(site)

    def propagate(queue, effects):
        while queue:
            key = queue.pop()
            if key not in effects:
                effects.add(key)
                queue.update(callers.get(key, ()))
                owner, name = key
                if owner and owner.endswith(".py") and ".<locals>." not in name:
                    # Public calls need the exporting module. Only a method
                    # or unknown receiver needs a project-wide name lookup.
                    if "." not in name:
                        module = owner.removesuffix("/__init__.py").removesuffix(".py").rpartition("/")[2]
                        queue.add((module, name))
                    queue.add((None, name.rpartition(".")[2]))

    # An ordinary list field is not a search path. Follow its readers
    # only once a constructor or class body stores an actual path reference.
    field_readers, live_fields = {}, set()

    def register(owner, source):
        # Propagate import effects back to direct callers. Delay a name
        # imported from another module until a matching project module
        # exists, including helpers found while following other imports.
        pending, paths = set(), set()

        def connect(key, target):
            # An already processed provider must propagate both effects
            # when a later module adds an edge to its function.
            callers.setdefault(target, set()).add(key)
            if target in relevant:
                pending.add(key)
            if target in path_inputs:
                paths.add(key)

        def link(key, event):
            if isinstance(event, _Transfer):
                if isinstance(event.source, _Call):
                    event = event.source
                    if event.module and "." in event.function:
                        # Reading a factory result (e.g. subprocess.run(...).stdout)
                        # depends on that module's factory, not every local run().
                        link(key, event._replace(function=event.function.partition(".")[0], instance=False))
                elif isinstance(event.source, _Field):
                    member = event.source.name
                    if member in live_fields:
                        pending.add(key)
                    else:
                        field_readers.setdefault(member, set()).add(key)
                    return
                else:
                    return
            if isinstance(event, _Input):
                # A setter may store an imported reference that is later
                # consumed through a container, outside the original call.
                if isinstance(event.target, _Lookup) or event.expr in source.aliases.setter_values:
                    pending.add(key)
                return  # Other arguments are linked with the call below.
            if isinstance(event, _Call):
                event = _qualified(event)
                if event.module == "sys" and event.function in ("", "path"):
                    pending.add(key)
                    return
                if not event.function:
                    return
                if (forwarded_loader(event.module + "." + event.function)
                        or event.module == "sys" and event.function.startswith("path.")):
                    pending.add(key)
                    return
                module = event.module.rpartition(".")[2]
                if module and module not in module_names:
                    waiting.setdefault(module, set()).add((key, event))
                    return
                if module and "." not in event.function:
                    public_calls.setdefault(module, set()).add(event.function)
                    target = module, event.function
                    if module in registered_names:
                        connect(target, (None, event.function))
                elif event.module:
                    target = None, event.function.rpartition(".")[2]
                else:
                    target = event.origin or key[0], event.function
                connect(key, target)
                if not event.module and event.function.rpartition(".")[0].removesuffix(".<super>") in source.bases:
                    connect(key, (None, event.function.rpartition(".")[2]))
                return
            pending.add(key)

        # A registered package can have a public name unrelated to its
        # directory. Keep callers of those names eligible for resolution.
        parts = owner.removesuffix(".py").split("/")
        for group in source.groups:
            for item, _ in _effects(group):
                if isinstance(item, (_Registration, _FileSource)) and item.name:
                    parts.extend(item.name.split("."))
                    module = item.name.rpartition(".")[2]
                    if module not in registered_names:
                        registered_names.add(module)
                        for member in public_calls.get(module, ()):
                            connect((module, member), (None, member))
        for module in parts:
            if module not in module_names:
                module_names.add(module)
                for key, event in waiting.pop(module, ()):
                    link(key, event)
        # Imported class names can be published under a second name.
        # Discover candidates in either scan order. Actual method lookup
        # still requires the correct loaded module and its definition.
        classes = {name.rpartition(".")[2] for name in source.constructors}
        for name, ref in source.forwarded.items():
            if ref.function and not ref.instance and not ref.created:
                member = ref.function.rpartition(".")[2]
                key = name.rpartition(".")[2]
                if member != key:
                    class_aliases.setdefault(member, set()).add(key)
                    if member in constructors:
                        classes.add(key)
        while classes:
            key = classes.pop()
            if key in constructors:
                continue
            constructors.add(key)
            classes.update(class_aliases.get(key, ()))
            for candidate in waiting_classes.pop(key, ()):
                activate(*candidate)
        callable_names.update(name.rpartition(".")[2] for name in source.functions)
        for name, refs in source.bases.items():
            if name not in source.functions:
                for ref in refs:
                    link((owner, name), ref)
        for name, (node, _) in source.signatures.items():
            if node.args not in source.sites:
                continue
            parameterized.add(name.rpartition(".")[2])
            for value in python_arguments(node.args, source.aliases):
                if value in source.arguments:
                    link((owner, name), source.arguments[value])
        for name, events in source.functions.items():
            if name in source.decorators:
                link((owner, name), _Call("", source.decorators[name]))
            for event, _ in _effects(events):
                link((owner, name), event)
                if isinstance(event, _Call) and event.site in source.sites:
                    for value in python_arguments(event.site, source.aliases):
                        if value in source.arguments:
                            link((owner, name), source.arguments[value])
        for name, ref in source.forwarded.items():
            link((owner, name), ref)
        paths.update((owner, name) for name, body in source.functions.items() if id(body) in source.path_args)
        propagate(pending | paths, relevant)
        propagate(paths, path_inputs)

    def available(name):
        if name in files:
            return True
        if not discover or ".agents" not in name.lower():
            return False
        if name not in helpers:
            helpers[name] = _support_module(root, name)
        return bool(helpers[name])

    versions, latest_view, directory_calls = {}, {}, set()

    def parse_source(name):
        if name not in parsed:
            try:
                tree = helpers[name]["tree"] if name in helpers else ast.parse(local(root, name).read_text("utf-8-sig"))
            except (OSError, SyntaxError, UnicodeError, ValueError):
                parsed[name] = None
                return None
            if name.endswith("/__init__.py"):
                exports[name] = set(_exports(tree))

            def compile_source(earlier=None, bound=None):
                values, assignments, arguments = {}, {}, {}
                paths = {"__file__": _Rooted(str(Path(name)))}
                if bound:
                    for node, params in bound.items():
                        bindings = arguments[node] = _pack_arguments(params)
                        for key, ref in params.items():
                            arg = _symbol(key)
                            if isinstance(ref, ast.Constant):
                                bindings[arg] = ref
                                if isinstance(ref.value, (str, _PathObject, _Rooted)):
                                    paths[arg] = ref.value
                            elif ref.module == "sys" or forwarded_loader(ref.module + "." + ref.function):
                                if ref.module == "sys" and ref.function.startswith("path."):
                                    bindings[arg] = ref.receiver or "sys.path", ref.function[5:]
                                elif ref.receiver is not None:
                                    bindings[arg] = ref.receiver
                                else:
                                    bindings[arg] = ".".join(filter(None, (ref.module, ref.function)))
                aliases = python_aliases(tree, values, assignments, earlier=earlier, arguments=arguments)
                _path_variables(paths, values, aliases)
                events = _events(tree, aliases, values, assignments, bound or {}, directory_calls, paths)
                source = _Source(name, aliases, paths, *events, compile_source, earlier, bound or {})
                for site, expr, obj in source.factories:
                    cls = obj.function if obj.instance else obj.function.rpartition(".")[0]
                    key = cls.rpartition(".")[2]
                    if key in constructors or cls in source.constructors:
                        activate(source, site, expr, obj)
                    elif not bound:
                        waiting_classes.setdefault(key, []).append((source, site, expr, obj))
                if not bound:
                    register(name, source)
                return source

            parsed[name] = compile_source()
            if covered:
                bounds[name] = _import_names(tree, parsed[name])
                call_owner.update((node, name) for node in ast.walk(tree) if isinstance(node, ast.Call))
            for key, bindings in parsed[name].aliases.variants.items():
                versions[name, key] = compile_source(bindings)
        return parsed[name]

    references, resolve, bound_paths = _resolver(available, exports)

    @lru_cache(maxsize=4096)
    def entry_modules(source):
        # Match the module name that executor.stage passes to the driver.
        # A helper loaded by filename need not be importable by that name.
        name = source[:-3]
        if name.startswith("src/") and "src/__init__.py" not in files:
            name = name[4:]
        name = name.replace("/", ".").removesuffix(".__init__")
        chain = resolve(_DEFAULT_PATHS, name)
        if chain and chain[-1] == (source, name):
            return chain
        return (_ModuleFile(source, None),)

    def start(source):
        # A parent may itself import the requested child. Share module
        # state and execute that child exactly once, including in cycles.
        paths = _DEFAULT_PATHS
        loaded, seen, saved, inputs = {}, {}, {}, {}
        for file, label in entry_modules(source):
            if label:
                bound_paths(label, loaded, paths)
                if label in seen.get(file, ()):
                    continue
                seen[file] = (*seen.get(file, ()), label)
            else:
                seen[file] = ()
            paths = yield file, paths, loaded, seen, saved, inputs, label

    def imported_file(module, loaded, seen, owner, binding=None):
        labels = seen.get(owner, ())
        if module.startswith(".") and len(labels) == 1:
            module = _import_name(owner, labels[0], module)
        if binding is not None and (binding, module) in loaded:
            return loaded[binding, module]
        if (None, module) in loaded:
            return loaded[None, module]
        key = module
        if registered := _registered_package(module, loaded):
            parent, root = registered
            key = module[len(parent) + 1:]
            candidates = resolve((root,), key)
        elif module.startswith("."):
            # A relative reference belongs to the file that contains it,
            # including when a different module calls the function.
            level = len(module) - len(module.lstrip("."))
            path = Path(owner)
            if level > len(path.parent.parts):
                return
            base = path.parents[level - 1]
            key = module[level:]
            roots = loaded.get((owner, module), (base,))
            candidates = resolve(roots, key) if key else (_ModuleFile((base / "__init__.py").as_posix(), ""),)
        else:
            roots = bound_paths(module, loaded)
            candidates = resolve(roots, module) if roots else ()
        # resolve() also emits initializers of intermediate packages.
        # Seeing pkg/__init__.py does not establish a module pkg.Setup.
        if candidates and candidates[-1].name == key and candidates[-1].file in seen:
            return candidates[-1].file

    def lineage(owner, cls, loaded, seen, namespace):
        def parents(cls):
            path, key, label = cls
            found = []
            for base in parsed[path].bases.get(key, ()):
                parent = definition(path, base, loaded, seen, class_only=True, namespace=label)
                if parent:
                    found.append(parent)
            return found

        return _class_order((owner, cls, namespace), parents)

    def inherited(owner, name, loaded, seen, implicit, namespace):
        source = parsed[owner]
        if name in source.bases:
            cls, member = name, ""
        else:
            cls, _, member = name.rpartition(".")
            cls = cls.removesuffix(".<super>")
        if cls not in source.bases:
            return
        for path, base, label in lineage(owner, cls, loaded, seen, namespace)[1:]:
            key = base + "." + member if member else base
            if key in parsed[path].functions:
                return _Method(path, key, implicit, label, (owner, cls, namespace))

    def definition(owner, event, loaded, seen, *, attribute=False, class_only=False, namespace=None):
        # Resolve a qualified call against the same module instances as
        # imports. In "from . import x", x can be a submodule or an object
        # published on the package. Only a loaded submodule can own a call.
        visited = set()
        module, name, created = event.module, event.function, event.created
        binding = event.binding
        implicit = event.implicit
        while True:
            if module:
                first, dot, rest = name.partition(".")
                loader = forwarded_loader(module + "." + first)
                if loader and not attribute:
                    if not dot:
                        return _STDLIB, loader, module
                    ref = (_loaded_module(created, parsed[owner].aliases, loader)
                           if created and parsed.get(owner) else None)
                    if not ref:
                        return
                    module, name, binding = ref.module, rest, ref.binding
                    created = None
                    continue
                if attribute and module == "sys" and name == "path":
                    return _STDLIB, name
                head, dot, tail = name.partition(".")
                child = None
                if dot and not module.strip("."):
                    label = _import_name(owner, namespace, module + head)
                    child = imported_file(label, loaded, seen, owner, binding)
                if child:
                    owner, name, namespace = child, tail, label
                else:
                    module = _import_name(owner, namespace, module)
                    target = imported_file(module, loaded, seen, owner, binding)
                    # Namespace parents have no initializer file. A member
                    # can still be a loaded submodule with its own exports.
                    while target is None and "." in name:
                        head, _, name = name.partition(".")
                        module += ("" if module.endswith(".") else ".") + head
                        target = imported_file(module, loaded, seen, owner, binding)
                    owner = target
                    namespace = None if module.startswith(".") else module
            source = parsed.get(owner)
            if not source:
                return
            if class_only and name in source.constructors:
                return owner, name, namespace
            if attribute and "." not in name:
                return owner, name
            if not (attribute or class_only) and name in source.members:
                expr = source.members[name]
                obj, method = source.aliases.method(expr)
                if method and python_name(obj, source.aliases) == "sys.path":
                    return owner, expr, False
            if name in source.functions:
                return None if attribute or class_only else _Method(owner, name, implicit, namespace)
            if source.bases and not (attribute or class_only) and (
                    name in source.bases or name not in source.forwarded):
                parent = inherited(owner, name, loaded, seen, implicit, namespace)
                if parent:
                    return parent
            head, dot, tail = name.partition(".")
            # A class can itself expose an assigned method or module.
            key = name
            while key and key != head:
                if key in source.forwarded:
                    head, tail = key, name[len(key) + 1:]
                    break
                key = key.rpartition(".")[0]
            if (owner, head) in visited:
                return
            visited.add((owner, head))
            ref = source.forwarded.get(head)
            if ref:
                if isinstance(ref.receiver, _FileSource):
                    if ref.receiver.module and tail:
                        owner, module, name = ref.receiver.file, "", tail
                        namespace = ref.receiver.name
                        created = None
                        continue
                    if ref.receiver.method and not (tail or attribute or class_only):
                        return _STDLIB, ref.receiver, False
                    return
                module, binding = ref.module, ref.binding
                created = created or ref.created
                qualified = _qualified(ref, tail)
                name = qualified.function
                implicit = implicit or qualified.implicit
            elif dot and owner.endswith("/__init__.py"):
                module, name = "." + head, tail
            else:
                return

    def imported_argument(owner, event, loaded, seen, saved):
        # Follow explicit re-exports, keeping the object behind a saved
        # list separate from the current attribute on its provider.
        ref = event.target
        module, name = ref.module, ref.function
        visited = set()
        suffix = ""
        while module and (owner, module, name) not in visited:
            visited.add((owner, module, name))
            if module == "sys" and (name in ("", "path") or name.startswith("path.")):
                return _Call("sys", name + suffix)
            if forwarded_loader(module + "." + name):
                return _Call(module, name)
            if name.rpartition(".")[2] in PATH_METHODS and "." in name:
                name, _, method = name.rpartition(".")
                suffix = "." + method
            target = definition(owner, _Call(module, name, binding=ref.binding), loaded, seen, attribute=True)
            if not target:
                return
            owner, member = target
            if owner is _STDLIB:
                return _Call("sys", member + suffix)
            source = parsed[owner]
            expr = source.members.get(member)
            public = source.aliases.public.get(member, "")
            obj, method = source.aliases.method(expr)
            if method in PATH_METHODS and public.endswith("." + method):
                suffix = "." + method
                expr = obj
            key = (owner, member)
            if key in saved or expr in saved:
                return _Call("sys", "path" + suffix, receiver=key if key in saved else expr)
            ref = source.forwarded.get(member)
            if ref and isinstance(ref.receiver, _FileSource):
                return ref
            if ref and ref.instance and ref.function.rpartition(".")[2] in constructors:
                return event.target._replace(instance=True)
            if ref is None or not ref.module:
                return
            module, name = ref.module, ref.function
            if suffix and name.endswith(suffix):
                name = name[:-len(suffix)]

    def specialization(source, method, site, caller, saved, implicit, inputs, derived, stack):
        # Only specialize explicit import inputs. Ordinary data calls must
        # not require another walk over a potentially large module.
        if site is None or method not in source.signatures:
            return source
        node, kind = source.signatures[method]
        # C.method(obj, value) receives the object explicitly. Selecting
        # the same method on obj supplies that first argument automatically.
        receiver = kind in ("class", "constructor") or kind == "instance" and implicit
        uses_path = (source.name, method) in path_inputs
        if (site not in caller.sites and node.args not in source.sites and not uses_path and not derived
                and not any(expr in inputs for expr in python_arguments(site, caller.aliases))):
            return source
        known, constants = {}, {}
        explicit = caller.aliases.expanded.get(site, site)
        # The class defining a method need not be the one on which it was
        # called. Further method calls must honor overrides on the receiver.
        positional = node.args.posonlyargs or node.args.args
        if receiver and (positional and derived or not positional and node.args.vararg):
            base = method if kind == "constructor" else method.rpartition(".")[0]
            path, cls, namespace = derived or (source.name, base, None)
            key = (positional[0].arg if positional else
                   _Slot(node.args.vararg.arg, ((0, len(explicit.args) + 1),)))
            known[key] = _Call("", cls, instance=kind != "class",
                               origin=path if path != source.name else None, namespace=namespace)
        for key, expr, default in _arguments(node, receiver, explicit, caller.aliases.containers,
                                             source.aliases, stack):
            where = source if default else caller
            ref = inputs.get(expr, where.arguments.get(expr))
            if ref:
                qualified = ref.module + "." + ref.function
                if (ref.module == "sys" and (not ref.function or ref.function.startswith("path"))
                        or forwarded_loader(qualified) or ref.instance
                        or not ref.module and (
                            (ref.origin or where.name, ref.function) in relevant
                            or ref.function.rpartition(".")[0] in where.bases
                            or ref.function in where.signatures and (source.name, method) in relevant)
                        or ref.module.rpartition(".")[2] in module_names and (
                            not ref.function or ref.function.rpartition(".")[2] in callable_names
                            or (None, ref.function.rpartition(".")[2]) in relevant)):
                    if not ref.module and not ref.origin and where.name != source.name:
                        ref = ref._replace(origin=where.name)
                    known[key] = ref
            else:
                value = where.aliases.constants.get(expr, expr)
                part = where.lists.get(expr, expr)
                if isinstance(part, ast.Subscript) and part in saved:
                    contents = saved[part]
                    if len(contents) == 1 and isinstance(contents[0], str):
                        value = ast.Constant(contents[0])
                if isinstance(value, ast.Constant) and isinstance(value.value, (str, int, _PathObject, _Rooted)):
                    constants[key] = value
                elif uses_path:
                    path = _path_value(value, where.variables, where.aliases)
                    if path is not None:
                        constants[key] = ast.Constant(path)
        if not known and not (uses_path and constants):
            return source
        # A forwarding function only needs literal values at its argument
        # reads. At the actual edit, recompute aliases of those values too.
        if constants and (
                id(source.functions[method]) in source.path_args
                or any(isinstance(arg, _Slot) for arg in constants)
                or any(ref.module == "sys" or forwarded_loader(ref.module + "." + ref.function)
                       for ref in known.values())):
            known.update(constants)
            constants = {}
        bound = source
        if known:
            # Keep one set of inputs per body. Avoid compiling a fresh
            # module for each data argument passed alongside a callback.
            key = source.name, method
            cached = specialized.get(key)
            if cached and cached[0] is source:
                previous = cached[1].bound[node]
                if known.keys() == previous.keys() and all(
                        _same_argument(previous[k], v, saved) for k, v in known.items()):
                    bound = cached[1]
            if bound is source:
                bindings = {**source.bound, node: known}
                bound = source.compile(source.earlier, bindings)
                specialized[key] = source, bound
        if not constants:
            return bound
        aliases = bound.aliases.with_constants(node.args, constants)
        paths = bound.variables.copy()
        for name, value in constants.items():
            if isinstance(value.value, (str, _PathObject, _Rooted)):
                paths[name] = value.value
        return bound._replace(aliases=aliases, variables=paths,
                              bound={**source.bound, node: {**known, **constants}})

    def invoked(name, events, loaded, seen, saved, inputs, entry):
        def iterate(step):
            # A recursive generator can encounter its own call site while
            # its frame is active. Only a new yield may start another pass.
            previous = 0
            while True:
                position, _ = inputs.get((_SUSPEND, step.advance.site), (None, None))
                if position is not None and position <= previous:
                    return
                yield from step.body
                if position is None or step.stop:
                    return
                previous = position
                yield step.advance, None

        def resume_body(calls, invocation):
            """Track yields separately from the instruction offset for yield from."""
            expr = invocation.site
            key = _SUSPEND, expr
            position, offset = inputs.get(key, (0, 0))
            if position == -1:
                return
            single = invocation.phase in ("enter", "next")
            if isinstance(expr, ast.GeneratorExp):
                if any(isinstance(test, ast.Constant) and not test.value
                       for item in expr.generators for test in item.ifs):
                    inputs[key] = -1, 0
                    return
                outer = expr.generators[0].iter
                if len(expr.generators) == 1 and isinstance(outer, (ast.List, ast.Tuple)):
                    remaining = len(outer.elts) - position
                    if single and remaining > 0:
                        inputs[key] = position + 1, 0
                        yield from calls
                    else:
                        inputs[key] = -1, 0
                        yield from chain.from_iterable(repeat(calls, remaining))
                    return
            for index in range(offset, len(calls)):
                operation, change = calls[index]
                if isinstance(operation, _Delegate):
                    child = _SUSPEND, operation.advance.site
                    before = inputs.get(child)
                    yield operation.advance, None
                    if not single:
                        yield from iterate(_Iteration(operation.advance, operation.body, False))
                        continue
                    after = inputs.get(child)
                    if after is not None and (after[0] == -1 or after == before):
                        continue
                    yield from operation.body
                    # Unknown iterables get one conservative pass. A known
                    # child stays at this instruction until it is exhausted.
                    inputs[key] = position + 1, index if after is not None else index + 1
                    return
                if operation is _SUSPEND:
                    if single:
                        inputs[key] = position + 1, index + 1
                        return
                else:
                    yield operation, change
            inputs[key] = -1, 0

        def lookup(value):
            if not isinstance(value, _Lookup):
                return value
            ref = bound.get((owner, value.name))
            if not ref:
                return value.default
            if value.constructed:
                ref = ref._replace(instance=True, created=value.constructed)
            return _qualified(ref, value.member)._replace(site=value.default.site)

        # Only calls still on the stack are cyclic. Two calls of a wrapper
        # must both apply any list edits made inside its nested functions.
        # The same file can define functions in different packages. Carry
        # the actual module name with the invocation, including nested calls.
        script = isinstance(entry, _Script)
        namespace = entry.module if script else entry
        stack, active = [(name, None, iter(events), parsed[name], None, None, namespace)], {None}
        bound, frames = {}, {}
        while stack:
            owner, body, pending, original, site, instance, namespace = stack[-1]
            item = next(pending, None)
            if item is None:
                frames[owner] = original
                active.remove(body)
                stack.pop()
                continue
            event, change = item
            if event is _SUSPEND:
                continue
            if isinstance(event, _Delegate):
                # A deferred entry starts outside an explicit next() call.
                step = _Iteration(event.advance, event.body, False)
                stack[-1] = (owner, body, chain(((event.advance, None),), iterate(step), pending),
                             original, site, instance, namespace)
                continue
            if isinstance(event, ast.GeneratorExp):
                # Each evaluation constructs a fresh iterator, even at
                # a previously exhausted site in a repeated function call.
                inputs.pop((_SUSPEND, event), None)
                continue
            if isinstance(event, _MainBranch):
                selected = event.script if script and owner == name else event.normal
                stack[-1] = owner, body, chain(selected, pending), original, site, instance, namespace
                continue
            if isinstance(event, _Iteration):
                stack[-1] = owner, body, chain(iterate(event), pending), original, site, instance, namespace
                continue
            # Transfer events retain only the object observed at this
            # particular call. Distinct instances have distinct field keys.
            if isinstance(event, _Transfer):
                def resolve(ref):
                    if ref is _RETURN:
                        return site
                    if isinstance(ref, _Field) and ref.instance is _SELF:
                        return ref._replace(instance=instance)
                    return ref

                dest = resolve(event.key)
                if event.key is not _RETURN or dest is not None:
                    yield frames.get(owner, parsed[owner]), _Transfer(dest, resolve(event.source)), change, namespace
                continue
            if not isinstance(event, _Call):
                if isinstance(event, _At):
                    version = versions.get((owner, event.bindings), parsed[owner])
                    current = frames.get(owner)
                    if current and current.bound:
                        version = version.compile(version.earlier, current.bound)
                    frames[owner] = version
                    continue
                if isinstance(event, _Bind):
                    bound[owner, event.name] = event.target
                    continue
                if isinstance(event, _Lookup):
                    event = lookup(event)
                elif isinstance(event, _Input):
                    if not fixed:
                        context = frames.get(owner, parsed[owner])
                        if isinstance(event.target, _Lookup):
                            event = event._replace(target=lookup(event.target))
                        yield context, event, None, namespace
                    continue
                else:
                    yield frames.get(owner, parsed[owner]), event, change, namespace
                    continue
            if fixed:
                continue
            if event.instance:
                event = _qualified(event)
            if event.created is not None:
                # A call may return a file-backed module or construct an
                # object holding one. Resolve that particular receiver.
                head, dot, member = event.function.rpartition(".")
                field = head.rpartition(".")[2]
                ref = inputs.get((event.created, field)) if "." in head else inputs.get(event.created)
                if dot and ref and isinstance(ref.receiver, _FileSource) and ref.receiver.module:
                    event = _Call("", member, site=event.site, origin=ref.receiver.file,
                                  namespace=ref.receiver.name)
            caller = frames.get(owner, parsed[owner])
            directory_call = event.site in directory_calls
            # Even an empty input map must observe a missing argument.
            # A later invocation may provide a loader at that exact site.
            supplied = event.site in caller.sites or (
                event.site is not None and any(expr in inputs for expr in python_arguments(event.site, caller.aliases)))
            if event.origin:
                namespace = event.namespace
                owner = event.origin
            if not parsed.get(owner):
                continue
            implicit = event.implicit
            derived = None
            if not event.module and event.function in parsed[owner].functions:
                target = owner, event.function
            else:
                module = event.module.rpartition(".")[2]
                if module and module not in module_names:
                    continue
                key = event.function.rpartition(".")[2]
                if (not event.phase and (None, key) not in relevant and key not in parameterized and not supplied
                        and key not in constructors and not directory_call):
                    continue
                target = definition(owner, event, loaded, seen, namespace=namespace)
                if event.phase and not isinstance(target, _Method):
                    continue
                if target and target[0] is _STDLIB and event.site:
                    if isinstance(target[1], _FileSource):
                        yield caller, target[1], None, namespace
                        continue
                    if target[1] in _FILE_LOADERS:
                        location = _file_location(event.site, target[1], caller.variables, caller.aliases)
                        if location:
                            inputs[event.site] = _file_ref(location)
                        continue
                    # Keep the arguments and their location in the caller.
                    func = ast.Attribute(value=ast.Name(id=target[2]), attr=target[1])
                    call = caller.aliases.redirect(event.site, func)
                    yield caller, call, None, namespace
                    continue
                if target and isinstance(target[1], ast.AST) and event.site:
                    source = parsed[target[0]]
                    call = caller.aliases.redirect(event.site, target[1])
                    edit = python_path_change(call, source.aliases)
                    if edit:
                        yield source, call, edit, namespace
                    continue
                if target:
                    owner, method, implicit, namespace, derived = target
                    target = owner, method
            if not target or target in active:
                continue
            owner, method = target
            original = frames.get(owner, parsed[owner])
            if event.phase == "decorate":
                if method not in original.decorators:
                    continue
            elif method in original.suspensions:
                if not event.phase:
                    inputs.pop((_SUSPEND, event.site), None)
                    continue
            elif event.phase:
                continue
            # A nested body can read a parameter supplied to its outer
            # function even when its own call has no arguments.
            lexical = original
            if original.bound and not original.earlier and ".<locals>." not in method and "<lambda:" not in method:
                # A top-level callee cannot see its caller's local data.
                # Explicit arguments still come from the caller below.
                lexical = parsed[owner]
            affected = event.phase or directory_call or target in relevant or lexical.bound and ".<locals>." in method
            data = parsed[owner].aliases
            if (owner == caller.name and event.site in data.call_views
                    and (affected or supplied or data.earlier_inputs or derived)):
                state = data.call_views[event.site]
                # Compile only when an observed initialization actually
                # enters the body. Keep one prior view per source file.
                cached = latest_view.get(owner)
                if not cached or cached[0] is not lexical or cached[1] is not state:
                    earlier = {**(lexical.earlier or {}), **state}
                    view = lexical.compile(earlier, lexical.bound)
                    cached = latest_view[owner] = lexical, state, view
                lexical = cached[2]
                affected = affected or target in relevant
            if not affected and not supplied and not derived and method.rpartition(".")[2] not in parameterized:
                continue
            context = specialization(lexical, method, event.site, caller, saved, implicit, inputs, derived, stack)
            if not affected and context is lexical:
                continue
            if event.phase == "decorate":
                method = context.decorators[method]
                target = owner, method
                if target in active:
                    continue
            calls = context.functions.get(method)
            if calls:
                if directory_call:
                    # Forward the demand through helpers returning another call.
                    directory_calls.update(e.source for e, _ in calls if isinstance(e, _Transfer)
                                           and e.key is _RETURN and isinstance(e.source, ast.Call))
                if event.phase and event.phase != "decorate":
                    calls = resume_body(calls, event)
                active.add(target)
                frames[owner] = context
                receiver = (event.site if method in context.constructors
                            else event.created or (instance if implicit else None))
                stack.append((owner, target, iter(calls), original, event.site, receiver, namespace))

    # Keep one snapshot per module. Unrelated ancestors should not force
    # another traversal of every path through a graph of deferred calls.
    deferred = {}

    def saved_state(paths, saved):
        # Distinguish equal copies from aliases of each other or sys.path.
        aliases = {id(paths): 0}
        return {key: (value, aliases.setdefault(id(value), len(aliases)))
                for key, value in saved.items()}

    def visit(name, initial, imported, initialized, active, module_lists, module_inputs, entry=None):
        def imported_list(reference, replacement=None, *, existing=False):
            visited, requester = set(), owner
            while (requester, reference) not in visited:
                visited.add((requester, reference))
                module, _, member = reference.rpartition(".")
                if reference.startswith(".") and not module.strip("."):
                    module += "."
                # A module can be obtained from another module just as
                # a callable can, e.g. "from api import cfg; cfg.old".
                if "." in module.lstrip("."):
                    first, _, rest = module.lstrip(".").partition(".")
                    package = module[:len(module) - len(module.lstrip("."))] + first
                    target = definition(requester, _Call(package, rest + "." + member),
                                        loaded, seen, attribute=True)
                    if not target:
                        return
                    file, member = target
                    if file is _STDLIB:
                        return replacement if replacement is not None else paths
                else:
                    file = imported_file(module, loaded, seen, requester)
                origin = parsed.get(file)
                if not origin:
                    return
                # Rebinding the attribute leaves earlier imports and
                # other aliases pointing to the previous list.
                if replacement is not None:
                    saved[file, member] = replacement
                    return
                if (file, member) in saved:
                    return saved[file, member]
                expr = origin.members.get(member)
                if expr in saved:
                    return saved[expr]
                if not existing and isinstance(expr, (ast.Tuple, ast.List)) and all(
                        isinstance(t, ast.Constant) and isinstance(t.value, str) for t in expr.elts):
                    _search_paths(directory, paths, ("save", None, expr, None), origin, saved, imported_list)
                    return saved[expr]
                reference = python_name(expr, origin.aliases)
                if not reference:
                    return
                if reference.startswith("."):
                    requester = file
                elif "." not in reference:
                    reference = module + ("" if module.endswith(".") else ".") + reference

        def transfer(event, change):
            nonlocal paths
            dest, ref = event
            if isinstance(ref, _Directory):
                if dest not in directory_calls:
                    return
                _search_paths(directory, paths, ("save", None, ref.expr, None), context, saved, imported_list)
                if ref.expr not in saved:
                    return
                ref = _Call("sys", "path.item", receiver=ref.expr)
            if isinstance(ref, _Field):
                base = inputs.get(ref.instance)
                if base and base.module == "sys" and not base.function and ref.name == "path":
                    ref = _Call("sys", "path")
                else:
                    key = (ref.instance, ref.name)
                    if key not in inputs:
                        key = (owner, ref.cls, ref.name)
                        if key not in inputs and ref.cls in context.bases:
                            for path, cls, _ in lineage(owner, ref.cls, loaded, seen, origin)[1:]:
                                if (path, cls, ref.name) in inputs:
                                    key = (path, cls, ref.name)
                                    break
                    ref = inputs.get(key)
            elif isinstance(ref, _Call):
                if ref.binding is not None and not ref.function and isinstance(dest, ast.Call):
                    inputs[dest] = ref
                    return
                if ref.module != "sys" and not isinstance(ref.receiver, _FileSource):
                    ref = imported_argument(owner, _Input(None, ref, None), loaded, seen, saved)
            elif ref is not None:
                ref = inputs.get(ref)
            if isinstance(dest, _Field):
                if ref and ref.module == "sys" and dest.name not in live_fields:
                    live_fields.add(dest.name)
                    propagate(field_readers.pop(dest.name, set()), relevant)
                dest = ((dest.instance, dest.name) if dest.instance is not None
                        else (owner, dest.cls, dest.name))
                if not ref:
                    inputs[dest] = None
                    saved.pop(dest, None)
                    return
            if ref and isinstance(ref.receiver, _FileSource):
                if isinstance(dest, _FileUse):
                    if not ref.receiver.module or dest.via_loader:
                        return _FileSource(ref.receiver.file, dest.method, name=ref.receiver.name)
                    return
                if isinstance(dest, _Invoke):
                    return ref.receiver if ref.receiver.method else None
                if dest is not None:
                    inputs[dest] = ref
                return
            if not ref or ref.module != "sys" or isinstance(dest, _FileUse):
                return
            if change:
                if ref.function == "path":
                    key = ref.receiver
                    if key is None:
                        key = change[-1]
                        saved[key] = paths
                    paths = _search_paths(directory, paths, (*change[:-1], key), context, saved, imported_list)
                return
            if isinstance(dest, _Invoke):
                if not ref.function.startswith("path."):
                    return
                dest = dest.site
                method = ref.function.rpartition(".")[2]
                key = ref.receiver
                if key is not None:
                    func = ast.Attribute(value=key, attr=method, ctx=ast.Load())
                    call = context.aliases.redirect(dest, func)
                    edit = python_path_change(call, context.aliases, {key})
                    if edit:
                        paths = _search_paths(directory, paths, edit, context, saved, imported_list)
                return
            if ref.function.startswith("path"):
                saved[dest] = saved.get(ref.receiver, paths)
                ref = ref._replace(receiver=dest)
            inputs[dest] = ref

        source = parse_source(name)
        if source is None:
            return initial

        def observed(reads):
            return (_observed(imported, reads.bindings), _observed(initialized, reads.files),
                    _observed(module_inputs, reads.inputs),
                    active.copy() if _ALL_KEYS in reads.files else active.intersection(reads.files))

        def publication(value):
            if isinstance(value, ast.Call):
                value = inputs.get(value, _ABSENT)
            if not isinstance(value, _Call):
                return value
            label = value.module
            if value.function:
                label += ("" if label.endswith(".") else ".") + value.function
            label = _import_name(owner, origin, label)
            file = imported_file(label, loaded, seen, owner, value.binding)
            if (file or (value.binding, label) in loaded
                    or label.partition(".")[0] in sys.stdlib_module_names):
                return file
            return _ABSENT

        roots = None

        def complete():
            # Initializers must propagate their edits. Isolated deferred
            # bodies only contribute files. Once every possible search
            # root is covered, another import order adds nothing.
            nonlocal roots
            if not covered:
                return False
            closure = covered(name)
            if not closure:
                # An earlier caller can publish sys.path as an ordinary
                # attribute, with no visible reference to sys in this file.
                for key, value in module_lists.items():
                    # A store like sys.path[:0] = roots also records the
                    # empty slice it replaced. That AST target cannot be
                    # read as a published list by a different function.
                    if (not value and value is not initial and isinstance(key, ast.Subscript)
                            and isinstance(key.ctx, ast.Store) and isinstance(key.slice, ast.Slice)):
                        continue
                    return False
                if roots is None:
                    roots = _prior_roots(imported).union(_roots(initial))
                closure = covered(name, roots)
                if not closure:
                    return False
            # An unexported file-spec result keyed by an unrelated call
            # site cannot be read from this closure. Retain all published
            # bindings, field aliases and inputs of unknown origin.
            return not _redirects(imported) and all(
                key in call_owner and call_owner[key] not in closure and isinstance(ref.receiver, _FileSource)
                for key, ref in _redirects(module_inputs).items()
            )

        # The fixed-path walker already visits each file at most once.
        track = not fixed and len(source.groups) > 1
        for index, events in enumerate(source.groups):
            if track and index == 1:
                if complete():
                    return initial
                state = (initial, entry, saved_state(initial, module_lists),
                         len(parsed), len(live_fields), len(directory_calls), len(relevant), len(path_inputs))
                cached = deferred.get(name)
                if cached and cached[0] == state and cached[2] == observed(cached[1]):
                    return initial
                reads = _Reads(set(), set(), set())
            if not events:
                continue
            # Direct calls and imports share edits. Deferred entry points
            # inherit module bindings but cannot mutate their siblings.
            paths = initial
            saved = module_lists.copy() if index else module_lists
            if index and track:
                loaded = _ImportView(imported, reads.bindings)
                seen = _ImportView(initialized, reads.files)
                inputs = _ImportView(module_inputs, reads.inputs)
            elif index:
                loaded, seen, inputs = imported.copy(), initialized.copy(), module_inputs.copy()
            else:
                loaded, seen, inputs = imported, initialized, module_inputs
            for context, node, change, origin in invoked(name, events, loaded, seen, saved, inputs, entry):
                owner = context.name
                if isinstance(node, _RegistryRead):
                    file = imported_file(node.name, loaded, seen, owner)
                    if (not file and node.fallback and (None, node.name) not in loaded
                            and (node.name not in _DRIVER_IMPORTS or (_EVICTED, node.name) in loaded)
                            and node.name not in sys.builtin_module_names):
                        file = publication(node.fallback.file)
                    if file is not _ABSENT:
                        loaded[node.binding, node.name] = file
                    continue
                if isinstance(node, _Registration):
                    if node.preserve and ((None, node.name) in loaded
                                          or any(node.name in labels for labels in seen.values())
                                          or node.name in sys.builtin_module_names
                                          or node.name in _DRIVER_IMPORTS and (_EVICTED, node.name) not in loaded):
                        continue
                    published = publication(node.file)
                    if published is _ABSENT:
                        continue
                    # Invalidate just this name. Existing variables still
                    # refer to the object captured by their import statement.
                    loaded.pop(node.name, None)
                    for file, labels in seen.items():
                        if node.name in labels:
                            seen[file] = tuple(label for label in labels if label != node.name)
                    if published is _EVICTED:
                        loaded.pop((None, node.name), None)
                        loaded[_EVICTED, node.name] = True
                    else:
                        # Both an external module and an explicit None block
                        # filesystem lookup until the key is removed.
                        loaded[None, node.name] = published
                    continue
                if isinstance(node, _Transfer):
                    node = transfer(node, change)
                    if node is None:
                        continue
                if isinstance(node, _Input):
                    # Capture each list at the read, including defaults that
                    # outlive a reassignment on the exporting module.
                    ref = node.target
                    if ref.module and (ref.module.startswith(".") or ref.module.rpartition(".")[2] in module_names):
                        resolved = imported_argument(owner, node, loaded, seen, saved)
                        if resolved:
                            ref = resolved
                    if ref.module == "sys" and ref.function.startswith("path"):
                        key = node.original if node.original in saved else ref.receiver
                        saved[node.expr] = saved.get(key, paths)
                        ref = ref._replace(receiver=node.expr)
                    if ref != context.arguments.get(node.expr):
                        inputs[node.expr] = ref
                    else:
                        inputs.pop(node.expr, None)
                    continue
                if change:
                    if change[0] == "save" and change[2] in inputs and change[2] in saved:
                        continue
                    expr = change[2] if change[0] == "save" else context.lists.get(change[-1])
                    relays = context.relays.get(expr)
                    if relays and not any(imported_list(ref) is not None for ref in relays):
                        continue
                    paths = _search_paths(directory, paths, change, context, saved, imported_list)
                    continue
                if isinstance(node, _FileSource):
                    refs = ((node.file, None, node.name),)
                else:
                    if not origin and len(seen.get(owner, ())) == 1:
                        origin = seen[owner][0]
                    refs = references(node, paths, owner, context.variables, context.aliases, loaded, origin)
                for file, temporary, module in refs:
                    if not file.endswith(".py") or not available(file):
                        continue
                    if file not in files:
                        files[file] = helpers[file]["info"]
                    referenced.add(file)
                    if isinstance(node, _FileSource):
                        if node.method in ("get_code", "get_source"):
                            continue
                        if node.method == "load_module" and module:
                            loaded[None, module] = file
                    elif ((loader := python_loader(node, context.aliases)) in (None, "__import__", "import_module")
                          or loader == "run_module" and file.endswith("/__init__.py")):
                        # Retain an import's object even if the same public
                        # name is evicted and then resolves to another file.
                        binding = node.names[0] if isinstance(node, ast.Import) else node
                        loaded[binding, module] = file
                        names = seen.get(file, ())
                        if module in names:
                            continue
                        seen[file] = (*names, module)
                    if temporary is not None:
                        paths = _edit_list(paths, (temporary, *paths), saved)
                    target = module
                    if (not isinstance(node, _FileSource) and loader in ("run_path", "run_module")
                            and (loader == "run_path" or not file.endswith("/__init__.py"))):
                        run_name = context.aliases.argument(node, 2, "run_name")
                        if isinstance(run_name, ast.Constant) and run_name.value == "__main__":
                            target = _Script(module)
                    # The import walker checks this file against the active
                    # stack even for loaders that bypass the module cache.
                    if isinstance(seen, _ImportView):
                        seen.reads.add(file)
                    paths = yield file, paths, loaded, seen, saved, inputs, target
                    if track and index and complete():
                        return initial
                    if temporary is not None and temporary in paths:
                        # run_path removes its first matching entry, keeping
                        # other edits made by __main__ or its imports.
                        at = paths.index(temporary)
                        paths = _edit_list(paths, paths[:at] + paths[at+1:], saved)
                # A passive re-export binds the original object as soon
                # as the import returns, before the next statement runs.
                if saved and isinstance(node, ast.ImportFrom):
                    for item in node.names:
                        ref = context.aliases.get(item)
                        if ref and item not in saved:
                            obj = imported_list(ref, existing=True)
                            if obj is not None:
                                saved[item] = obj
            if index == 0:
                initial = paths
        if track:
            deferred[name] = state, reads, observed(reads)
        return initial

    def static_imports(source):
        # A call within a closed graph of ordinary imports cannot change
        # their resolution. Still inspect the imports in every deferred body.
        if (source.aliases.epochs or source.aliases.earlier_inputs or source.sites or source.path_args
                or any(ref.partition(".")[0] in ("sys", "builtins", "importlib", "runpy")
                       for ref in source.aliases.public.values())):
            return
        imports = []
        for group in source.groups:
            for node, change in group:
                if change:
                    return
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    imports.append(node)
                elif isinstance(node, _Call):
                    if (node.phase or node.instance or node.origin or node.created or not node.function.isidentifier()
                            or node.module in ("sys", "builtins", "importlib", "runpy")):
                        return
                elif not (isinstance(node, _Transfer) and node.key is _RETURN and isinstance(node.source, ast.Call)):
                    return
        return imports

    def static_entries():
        # An unrelated path edit must not turn every static chain into a
        # separate DFS per entry point. Keep only closed sets of plain imports.
        static, parents = set(), {}
        for name, source in parsed.items():
            if not source:
                continue
            imports = static_imports(source)
            if imports is None:
                continue
            chain = entry_modules(name)
            if not chain[-1].name:
                continue
            static.add(name)
            for parent in chain[:-1]:
                parents.setdefault(parent.file, set()).add(name)
            for node in imports:
                for file, _, _ in references(node, _DEFAULT_PATHS, name, source.variables,
                                             source.aliases, {}, chain[-1].name):
                    parents.setdefault(file, set()).add(name)
        pending = list(parents.keys() - static)
        while pending:
            for caller in parents.get(pending.pop(), ()):
                if caller in static:
                    static.remove(caller)
                    pending.append(caller)
        return static

    fixed = True
    for name in files:
        if not name.endswith(".py"):
            continue
        source = parse_source(name)
        if fixed and source:
            if (source.aliases.epochs or source.aliases.earlier_inputs or source.path_args
                    or any(ref.module == "sys" and (not ref.function or ref.function.startswith("path"))
                           or forwarded_loader(ref.module + "." + ref.function) for ref in source.arguments.values())
                    or any(forwarded_loader(ref) for ref in source.aliases.public.values())
                    or any(change or isinstance(node, (_FileSource, _Registration, _RegistryRead))
                           or python_loader(node, source.aliases)
                           for group in chain(source.groups, (body for key, body in source.functions.items()
                                                              if key.startswith("<genexpr:")))
                           for node, change in _effects(group))):
                fixed = False
    if fixed:
        fixed = not exported_inputs((s.name, s.aliases, s.arguments.values()) for s in parsed.values() if s)
    if fixed:
        _walk_imports(sources, visit, fixed=True, start=start)
    else:
        static = static_entries()
        fixed = True
        _walk_imports([s for s in sources if s in static], visit, fixed=True, start=start)
        fixed = False
        _walk_imports([s for s in sources if s not in static], visit, fixed=False, start=start)
    return referenced


def _helper_candidates(root, roots):
    """Return possible .agents Python file names, or None for an incomplete listing."""
    # A Git listing can omit an entire ignored parent of .agents. Check
    # directory entries only, never open or stage unreferenced helpers.
    # Fall back to the resolver on incomplete or expensive directory walks.
    pending = [(folder, folder.name.lower() == ".agents") for folder in roots]
    candidates = set()
    budget = 8192
    try:
        while pending:
            folder, inside = pending.pop()
            if folder.resolve() != folder:
                continue
            with os.scandir(folder) as listing:
                for entry in listing:
                    budget -= 1
                    if budget < 0:
                        return None
                    name = entry.name.lower()
                    if inside and name.endswith(".py"):
                        candidates.add(Path(entry.path).relative_to(root).as_posix())
                    if name in IGNORE and name != ".agents":
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        pending.append((Path(entry.path), inside or name == ".agents"))
    except (OSError, RuntimeError):
        return None
    return candidates


def _import_support(root, files, candidates):
    sources = [name for name, info in files.items()
               if info["role"] in ("product", "test") and name.endswith(".py")]
    python_references(root, files, sources, discover=True, candidates=candidates)
    return files


def inspect_tree(root):
    require(root.is_dir(), "專案目錄不存在")
    files, skipped = {}, {}
    support_roots = set()
    for name in paths(root, support_roots=support_roots):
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
    # This pass can only add files beneath .agents. Ordinary imports
    # and test helpers are resolved separately against the finished index.
    if support_roots:
        candidates = _helper_candidates(root, support_roots)
        if candidates is None or candidates:
            _import_support(root, files, candidates)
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
