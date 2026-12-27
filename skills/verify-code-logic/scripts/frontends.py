"""Source-only workers. All ranges are half-open offsets in decoded Unicode text."""

from __future__ import annotations

import ast
import base64
import hashlib
import io
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path
from urllib.request import urlopen

from catalog import digest, require, save, signature
from setup_env import HOME

NATIVE = Path(__file__).resolve().parent / "native"
EXT = {
    ".py": "py",
    ".cs": "cs",
    ".java": "java",
    **dict.fromkeys(".js .ts .tsx .jsx .cts .mts .cjs .mjs".split(), "js"),
}
TS_HASH = "jl1vZzPDinLr9eUt3J/t7V6FgNEw9QjvBPdysz9KfQDD41fQrC2Y4vKQdiaUpFT4bXlb1RHhLpp8wtm6M5TgSw=="
CACHE = HOME / "compilers"
SDKENV = dict(
    os.environ,
    DOTNET_CLI_TELEMETRY_OPTOUT="1",
    DOTNET_NOLOGO="1",
    NODE_OPTIONS="",
    JAVA_TOOL_OPTIONS="",
    JDK_JAVA_OPTIONS="",
    CLASSPATH="",
)


def tool(name):
    value = shutil.which(name, path=os.environ.get("PATH", ""))
    require(
        value and Path(value).is_absolute() and Path(value).resolve().parent != Path.cwd().resolve(),
        f"找不到 SDK {name}",
    )
    return value


def process(argv, payload="", cwd=None):
    p = subprocess.run(
        argv,
        cwd=cwd or NATIVE,
        env=SDKENV,
        encoding="utf8",
        errors="replace",
        capture_output=True,
        input=payload,
        timeout=120,
    )
    require(not p.returncode, (p.stderr or p.stdout)[-500:] or "compiler worker failed")
    return p.stdout.strip()


def typescript():
    # Cache and re-check the tarball before extracting just the compiler library.
    CACHE.mkdir(parents=True, exist_ok=True)
    tgz = CACHE / "typescript-5.9.3.tgz"
    if not tgz.is_file():
        require(os.getenv("UV_OFFLINE") != "1", "缺 TypeScript 5.9.3 離線快取")
        with urlopen(
            "https://registry.npmjs.org/typescript/-/typescript-5.9.3.tgz", timeout=35
        ) as result:
            payload = result.read(10_000_000)
        require(
            base64.b64encode(hashlib.sha512(payload).digest()).decode() == TS_HASH, "TypeScript checksum"
        )
        with tempfile.NamedTemporaryFile(dir=CACHE, delete=False) as tmp:
            tmp.write(payload)
        os.replace(tmp.name, tgz)
    payload = tgz.read_bytes()
    require(base64.b64encode(hashlib.sha512(payload).digest()).decode() == TS_HASH, "TypeScript checksum")
    with tarfile.open(fileobj=io.BytesIO(payload)) as tar:
        data = tar.extractfile("package/lib/typescript.js").read()
    lib = CACHE / "typescript-5.9.3.cjs"
    if not lib.exists() or lib.read_bytes() != data:
        with tempfile.NamedTemporaryFile(dir=CACHE, delete=False) as tmp:
            tmp.write(data)
        os.replace(tmp.name, lib)
    return str(lib)


def worker(lang):
    if lang == "js":
        return [tool("node"), str(NATIVE / "index.cjs"), typescript()]
    src = NATIVE / ("Index.cs" if lang == "cs" else "Index.java")
    compiler = tool("dotnet" if lang == "cs" else "javac")
    version = process([compiler, "--version"])
    folder = CACHE / signature([digest(src.read_bytes()), compiler, version])[:20]
    folder.mkdir(parents=True, exist_ok=True)
    if lang == "java":
        if not (folder / "Index.class").is_file():
            process(
                [compiler, "-proc:none", "-encoding", "UTF-8", "-d", str(folder), str(src)], cwd=folder
            )
        return [tool("java"), "-cp", str(folder), "Index"]
    dll = folder / "bin/Release/net10.0/Index.dll"
    if not dll.is_file():
        save(
            folder / "Index.csproj",
            """<Project Sdk="Microsoft.NET.Sdk">
<PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework>
<ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable><NuGetAudit>false</NuGetAudit>
</PropertyGroup>
<ItemGroup>
<Reference Include="Microsoft.CodeAnalysis" HintPath="$(MSBuildSDKsPath)/../Roslyn/bincore/Microsoft.CodeAnalysis.dll"/>
<Reference Include="Microsoft.CodeAnalysis.CSharp" HintPath="$(MSBuildSDKsPath)/../Roslyn/bincore/Microsoft.CodeAnalysis.CSharp.dll"/>
</ItemGroup></Project>""",
        )
        shutil.copyfile(src, folder / src.name)
        process(
            [compiler, "build", "Index.csproj", "-c", "Release", "--disable-build-servers"], cwd=folder
        )
    return [compiler, str(dll)]


def native(lang, files, emit=False):
    command = worker(lang)
    if lang == "js":
        payload = json.dumps(list(files.items()))
        if emit:
            command.append("emit")
    elif lang == "cs":
        payload = json.dumps(list(files.values()))
    else:
        payload = "".join(base64.b64encode(s.encode()).decode() + "\n" for s in files.values())
    rows = process(command, payload).split("\n")
    require(len(rows) == len(files), "解析器未回傳所有檔案")
    return {key: json.loads(row) for key, row in zip(files, rows)}


def unicode_offsets(src, nodes):
    if not any(ord(c) > 65535 for c in src):
        return
    mapping = []
    for i, c in enumerate(src):
        mapping.extend([i] * (1 + (ord(c) > 65535)))
    mapping.append(len(src))
    for row in nodes:
        spans = [row.get(k) for k in ("r", "body", "test", "yes", "no", "value", "fin", "arrow", "semicolon")]
        for span in spans + row.get("arms", []) + row.get("labels", []):
            if span:
                span[:] = [mapping[i] for i in span]


def python_tree(src, tree=None):
    tree = tree if tree is not None else ast.parse(src)
    lines = src.splitlines(keepends=True)
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line))

    def pos(line, col):
        return offsets[line - 1] + len(lines[line - 1].encode()[:col].decode())

    def span(n):
        if isinstance(n, list):
            return [span(n[0])[0], span(n[-1])[1]] if n else None
        if n is not None:
            return [pos(n.lineno, n.col_offset), pos(n.end_lineno, n.end_col_offset)]

    def text(n):
        if n:
            a, b = span(n)
            return src[a:b]
        return ""

    nodes = []
    parents = {kid: node for node in ast.walk(tree) for kid in ast.iter_child_nodes(node)}
    functions = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)

    def receiver(n):
        """Follow captured self/cls into a closure, but not past a shadowing argument."""
        while n in parents:
            if isinstance(n, functions):
                args = [*n.args.posonlyargs, *n.args.args]
                outer = parents[n]
                if isinstance(outer, ast.ClassDef):
                    if args and args[0].arg in ("self", "cls"):
                        return outer.name
                    break
                if any(a.arg in ("self", "cls") for a in args + n.args.kwonlyargs):
                    break
            n = parents[n]
        return ""

    def field_defaults(owner):
        """Only infer a constructor from an actual assignment, never an expression substring."""
        fields = {}
        for stmt in ast.walk(owner):
            if not isinstance(stmt, (ast.Assign, ast.AnnAssign)):
                continue
            for target in stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]:
                if not (
                    isinstance(target, ast.Attribute)
                    and isinstance(target.value, ast.Name)
                    and target.value.id == "self"
                ):
                    continue
                expr = stmt.value
                injected = isinstance(expr, ast.BoolOp) and isinstance(expr.op, ast.Or)
                if injected:
                    expr = expr.values[-1]
                if isinstance(expr, ast.Dict) and target.attr not in fields and isinstance(parents.get(stmt), ast.FunctionDef) and parents[stmt].name == "__init__":
                    fields[target.attr] = ["dict", False]
                    continue
                if (
                    target.attr in fields
                    or not isinstance(expr, ast.Call)
                    or not isinstance(expr.func, ast.Name)
                    or not isinstance(parents.get(stmt), ast.FunctionDef)
                    or parents[stmt].name != "__init__"
                ):
                    fields[target.attr] = None
                else:
                    fields[target.attr] = [expr.func.id, injected]
        return {k: v for k, v in fields.items() if v}

    def stub(n, owner):
        bases = [text(b).split("[")[0].split(".")[-1] for b in owner.bases]
        abstract = any(text(dec).split(".")[-1] == "abstractmethod" for dec in n.decorator_list)
        return ("Protocol" in bases or abstract) and all(
            isinstance(s, ast.Pass)
            or isinstance(s, ast.Expr)
            and isinstance(s.value, ast.Constant)
            and (s.value.value is Ellipsis or isinstance(s.value.value, str))
            for s in n.body
        )

    def defaults(n, ps):
        vals = {}
        for arg, value in zip(reversed(ps), reversed(n.args.defaults)):
            try:
                v = ast.literal_eval(value)
                if type(v) in (str, int, bool, float, type(None), list, dict):
                    vals[arg.arg] = json.loads(json.dumps(v, allow_nan=False))
            except (TypeError, ValueError, RecursionError):
                pass
        return vals

    def pure_init(n):
        for x in n.body:
            if isinstance(x, ast.Pass) or isinstance(x, ast.Expr) and isinstance(x.value, ast.Constant):
                continue
            if not isinstance(x, (ast.Assign, ast.AnnAssign)) or not isinstance(
                x.value, (ast.Name, ast.Constant)
            ):
                return False
            for t in x.targets if isinstance(x, ast.Assign) else [x.target]:
                if not (
                    isinstance(t, ast.Attribute)
                    and isinstance(t.value, ast.Name)
                    and t.value.id == "self"
                ):
                    return False
        return True

    for n in ast.walk(tree):

        def add(kind, **fields):
            nodes.append(dict(k=kind, r=span(n), **fields))

        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            owner = parents[n]
            instance = isinstance(owner, ast.ClassDef) and not isinstance(n, ast.Lambda)
            ps = [*n.args.posonlyargs, *n.args.args]
            if instance and ps and ps[0].arg in ("self", "cls"):
                ps = ps[1:]
            add(
                "fn",
                name=getattr(n, "name", "lambda"),
                body=span(n.body),
                block=isinstance(n.body, list),
                owner=owner.name if instance else "",
                receiver=receiver(n),
                defaults=defaults(n, ps),
                simple_init=instance and n.name == "__init__" and pure_init(n) and not n.args.kwonlyargs,
                decorated=not isinstance(n, ast.Lambda) and bool(n.decorator_list),
                varargs=bool(n.args.vararg),
                keywords=[a.arg for a in n.args.kwonlyargs],
                fields=field_defaults(owner) if instance and n.name == "__init__" else {},
                declaration=instance and stub(n, owner),
                bases=[text(b).split("[")[0].split(".")[-1] for b in owner.bases] if instance else [],
                needs_args=instance
                and n.name == "__init__"
                and (len(ps) > len(n.args.defaults) or None in n.args.kw_defaults),
                static=instance
                and any(text(dec) in ("staticmethod", "classmethod") for dec in n.decorator_list),
                instance=instance,
                direct=isinstance(owner, (ast.Module, ast.ClassDef))
                and not isinstance(n, ast.Lambda)
                and not (instance and stub(n, owner)),
                p=[[p.arg, text(p.annotation)] for p in ps] + ([[n.args.vararg.arg, "list"]] if n.args.vararg else []),
            )
        elif isinstance(n, (ast.If, ast.IfExp, ast.While, ast.Assert)):
            add(
                "loop" if isinstance(n, ast.While) else "if",
                test=span(n.test),
                yes=span(getattr(n, "body", None)),
                no=span(getattr(n, "orelse", None)),
            )
        elif isinstance(n, (ast.For, ast.AsyncFor)):
            add("each", test=span(n.iter), yes=span(n.body), no=span(n.orelse))
        elif isinstance(n, ast.BoolOp):
            for i, x in enumerate(n.values[:-1]):
                add(
                    "and" if isinstance(n.op, ast.And) else "or",
                    test=span(x),
                    yes=span(n.values[i + 1 :]),
                )
                nodes[-1]["r"] = span(n.values[i:])
        elif isinstance(n, (ast.Try, ast.TryStar)):
            add(
                "try",
                yes=span(n.body),
                no=span(n.orelse),
                arms=[span(h.body) for h in n.handlers],
                fin=span(n.finalbody),
            )
        elif isinstance(n, ast.Match):
            add(
                "switch",
                test=span(n.subject),
                arms=[span(c.body) for c in n.cases],
                fallback=any(
                    isinstance(c.pattern, ast.MatchAs) and not c.pattern.pattern and not c.guard
                    for c in n.cases
                ),
            )
        elif isinstance(n, ast.Call):
            add("call", name=text(n.func), arity=len(n.args) + len(n.keywords))
        elif isinstance(n, ast.Return):
            add("return", value=span(n.value))
        elif isinstance(n, ast.Raise):
            add("throw")
        elif isinstance(n, (ast.Break, ast.Continue)):
            add(type(n).__name__.lower())
        elif isinstance(
            n, (ast.Yield, ast.YieldFrom, ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)
        ) or (isinstance(n, ast.Compare) and len(n.ops) > 1):
            add("opaque")
    return dict(nodes=nodes, errors=[])
