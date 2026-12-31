"""Only execute generated drivers and products in disposable trees. No project build hooks."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import tarfile
from contextlib import contextmanager
from itertools import islice
import uuid
from contextvars import ContextVar

RUNTIME = ContextVar("vlc_runtime", default={})
ENVIRONMENT = ContextVar("vlc_environment", default={})
from collections import defaultdict
from pathlib import Path

from catalog import signature, digest, local, require, save, strict
from dotnet_bundle import WINDOWS_DESKTOP, assembly_for, checked_bytes
from docker_mount import readable_source
from frontends import EXT, native, tool
from instrument import CS_TRACE, JAVA_TRACE, JS_TRACE, PY_TRACE, trace_source
from ledger import same
from loopback import linked

IMAGES = {
    "py": "python@sha256:f184ac0582d6fbb935f7398493e0e2dc0a378afb0ee0ce9fe9cf42529e419f76",
    "cs": "mcr.microsoft.com/dotnet/sdk@sha256:cf3f65c82e25016f002204a1940137934f5a368b4fa7084b6b744b08a4832eff",
    "java": "eclipse-temurin@sha256:a23dfdaf46f0fed2a5332565fe504fc02cfe0149ca68f6a58722ab96020cf68d",
    "js": "node@sha256:d6aa754f16b3197301076f047b5def2f02ea1dbbc2ca920407d46d7ec7f87b20",
}
CS_BUILD = "dotnet build vlc.csproj --disable-build-servers --nologo -v:q"
CS_COMPARISON = (("vlc_original_run", "original"), ("vlc_trace_run", "traced"))
CS_CASE_DIRECTORY = "vlc_case_run"
SHELL = {
    "py": "python -I -B -X utf8 vlc_driver.py",
    "js": "node vlc_driver.cjs",
    "java": "javac -proc:none -encoding UTF-8 -d out @vlc_sources && java -cp out vlctrace.VLogic",
    "cs": CS_BUILD + " && dotnet out/vlc.dll",
}
CSPROJ = """<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
<TargetFramework>net10.0</TargetFramework><StartupObject>VLogic</StartupObject>
<OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings>
<UseAppHost>false</UseAppHost><NuGetAudit>false</NuGetAudit>
<OutputPath>out/</OutputPath><AppendTargetFrameworkToOutputPath>false</AppendTargetFrameworkToOutputPath>
</PropertyGroup></Project>"""
CS_TYPES = {
    "int": "Int32",
    "bool": "Boolean",
    "string": "String",
    "long": "Int64",
    "double": "Double",
    "decimal": "Decimal",
}


def docker_prefix(folder, network=None):
    name = "vlc-" + uuid.uuid4().hex
    args = [
        tool("docker"),
        "run",
        "--rm",
        "--pull=never",
        "--name",
        name,
        "--read-only",
        "--network=" + ("none" if network is None else "container:" + network),
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--pids-limit=256",
        "--memory=1536m",
        "--user=65534:65534",
        "--cpus=2",
        "--tmpfs",
        "/tmp:rw,exec,size=512m,mode=1777",
        "--mount",
        f"type=bind,src={folder},dst=/src,readonly",
    ]
    return args, name


@contextmanager
def docker_input(folder, lang):
    """Batch large Windows-to-Linux Python copies without sharing a writable tree."""
    start = "mkdir /tmp/work && cd /tmp/work && "
    if os.name == "posix":
        with readable_source(folder) as source:
            yield source, start + "cp -R /src/. . && "
        return
    if lang != "py" or next(islice(folder.rglob("*"), 127, 128), None) is None:
        yield folder, start + "cp -R /src/. . && "
        return

    # Only the already staged replica is eligible. Do not walk the checkout
    # or persist an archive across cases. JSON input remains on stdin.
    def regular(info):
        require(info.isfile() or info.isdir(), "執行副本只允許一般檔案與目錄")
        return info

    with tempfile.TemporaryDirectory(prefix="vlc-input-") as temp:
        transfer = Path(temp).resolve()
        with tarfile.open(transfer / "input.tar.gz", "w:gz", compresslevel=1) as stream:
            for entry in sorted(folder.iterdir()):
                stream.add(entry, arcname=entry.name, filter=regular)
        yield transfer, start + "tar -xzf /src/input.tar.gz && "


def invoke(lang, folder, mode, timeout, test=False, network=None):
    replicas = []
    if lang == "cs" and not test and (folder / CS_COMPARISON[0][0]).is_dir():
        versions = CS_COMPARISON if (folder / "vlc_dotnet_trace").is_dir() else ((CS_COMPARISON[0][0], ""),)
        replicas = [(name, f"dotnet ../out/vlc.dll {variant}".rstrip()) for name, variant in versions]
    command = (
        {
            "py": "python -I -B -X utf8 vlc_tests.py",
            "js": "node --test --test-reporter=tap",
            "java": SHELL["java"].replace("java -cp", "java -ea -cp"),
            "cs": SHELL["cs"],
        }[lang]
        if test
        else SHELL[lang]
    )
    envextra = {
        "DOTNET_NOLOGO": "1",
        "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
        "DOTNET_SKIP_FIRST_TIME_EXPERIENCE": "1",
        "DOTNET_CLI_HOME": "/tmp",
        "HOME": "/tmp",
        "DOTNET_GENERATE_ASPNET_CERTIFICATE": "false",
    }
    if mode == "docker":
        if replicas:
            # Run separate copies at the same path so product-resolved absolute paths compare.
            command = " && ".join(
                [
                    CS_BUILD,
                    *(
                        f"mv {name} {CS_CASE_DIRECTORY} && (cd {CS_CASE_DIRECTORY} && {cmd})"
                        f" && mv {CS_CASE_DIRECTORY} {name}"
                        for name, cmd in replicas
                    ),
                ]
            )
        with docker_input(folder, lang) as (source, setup):
            prefix, name = docker_prefix(source, network)
            for k, v in envextra.items():
                prefix += ["-e", k + "=" + v]
            try:
                proc = subprocess.run(
                    [
                        *prefix,
                        "--entrypoint",
                        "/bin/sh",
                        (RUNTIME.get().get("image") or ENVIRONMENT.get().get("image", IMAGES["py"]))
                        if lang == "py"
                        else IMAGES[lang],
                        "-ec",
                        setup + command,
                    ],
                    capture_output=True,
                    encoding="utf8",
                    errors="replace",
                    timeout=timeout,
                    cwd=folder,
                )
            except subprocess.TimeoutExpired:
                subprocess.run([prefix[0], "rm", "-f", name], capture_output=True, timeout=15, cwd=folder)
                raise
    else:
        require(mode == "local", "本機執行須明確指定 local")
        env = {
            k: v
            for k, v in os.environ.items()
            if k.upper()
            in (
                "PATH",
                "SYSTEMROOT",
                "PATHEXT",
                "WINDIR",
                "COMSPEC",
                "PROGRAMFILES",
                "PROGRAMFILES(X86)",
                "TEMP",
                "TMP",
                "DOTNET_ROOT",
                "LOCALAPPDATA",
                "USERPROFILE",
                "APPDATA",
            )
        }
        env.update(envextra, HOME=str(folder), DOTNET_CLI_HOME=str(folder))
        steps = [(None, CS_BUILD), *replicas] if replicas else [(None, cmd) for cmd in command.split(" && ")]
        combined = []
        for name, cmd in steps:
            app, *args = cmd.split()
            origin = local(folder, name) if name else None
            cwd = local(folder, CS_CASE_DIRECTORY) if origin else folder
            if origin:
                require(not cwd.exists(), "C# 執行目錄已存在")
                origin.rename(cwd)
            try:
                proc = subprocess.run(
                    [sys.executable if app == "python" else tool(app), *args],
                    cwd=cwd,
                    env=env,
                    timeout=timeout,
                    capture_output=True,
                    encoding="utf8",
                    errors="replace",
                )
            finally:
                if origin:
                    cwd.rename(origin)
            combined.append(proc.stdout)
            if proc.returncode:
                break
        if replicas and not proc.returncode:
            proc.stdout = "\n".join(combined)
    if test:
        return proc.returncode, proc.stdout, proc.stderr
    if proc.returncode:
        compiler_error = ""
        if lang == "cs":
            compiler_error = next((line for line in proc.stdout.splitlines() if ": error " in line), "")
        raise ValueError((compiler_error or proc.stderr or proc.stdout or "執行失敗")[:420])
    return proc.stdout


def driver_java(fn, key, args):
    classes = []
    values = []
    for (_, typ), value in zip(fn["p"], args):
        require(
            typ in ("int", "long", "String", "Integer", "boolean", "Boolean", "double", "Double", "Long"),
            "Java 參數型別",
        )
        classes.append(typ + ".class")
        values.append(
            json.dumps(value, ensure_ascii=False)
            + ("L" if typ in ("long", "Long") and type(value) == int else "")
        )
    name = (fn["package"] + "." if fn["package"] else "") + fn["owner"]
    return (
        "run("
        + ",".join(map(json.dumps, (name, fn["name"], key)))
        + ",new Class<?>[]{"
        + ",".join(classes)
        + "},new Object[]{"
        + ",".join(values)
        + "});"
    )


_sources = {}


def python_config(f, variant=None):
    config = {
        field: f[field]
        for field in ("constructor", "constructor_kwargs", "module", "main", "kwargs")
        if field in f
    }
    if variant:
        overrides = [
            item for item in f.get("fixture", {}).get("inputs", [])
            if isinstance(item, dict) and signature(item)[:20] == variant
        ]
        require(overrides, "原替身已改變")
        # Like a top-level keyword fixture, a case can replace inferred
        # positional defaults. Explicit positional arguments still compose.
        if overrides[0].get("constructor_kwargs") and "constructor" not in f["fixture"]:
            config.pop("constructor", None)
        for field in ("constructor", "constructor_kwargs", "kwargs"):
            if field in overrides[0]:
                config[field] = overrides[0][field]
    config["varargs"] = f.get("varargs", False)
    return config


def emitted_js(text):
    # Native .mjs modules keep their original paths in the execution copy.
    return re.sub(
        r"""require\((['"])(\.[^'"]+)\.(?:ts|mts|cts|cjs|tsx|jsx)\1\)""",
        r"require(\1\2.js\1)",
        text,
    )


def stage(folder, root, index, funcs, cases, lang, trace, mutation=None, case_timeout=0):
    bundle = ENVIRONMENT.get().get("dotnet_bundle") if lang == "cs" else None
    profile = bundle.get("trace") if bundle and trace else None
    replicas = CS_COMPARISON if profile else CS_COMPARISON[:1] if bundle and "trace" in bundle else ()
    require(not bundle or mutation is None, "原生 .NET 組件的變異需要獨立重建")
    files = defaultdict(list)
    for f in funcs.values():
        if f["lang"] == lang:
            files[f["path"]].append(f)
    js = {}
    names = {}
    for path, info in index["files"].items():
        ext = Path(path).suffix.lower()
        if info["role"] != "product" or (EXT.get(ext) != lang and ext not in (".sql", ".html")):
            continue
        if bundle and ext == ".cs":
            continue
        raw = local(root, path).read_bytes()
        require(digest(raw) == info["sha256"], "產品來源已變動")
        src = (
            raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
            if ext == ".py"
            else raw.decode("utf-8-sig")
        )
        if mutation and path == mutation[0]:
            _, a, b, replacement = mutation
            src = src[:a] + replacement + src[b:]
        if trace and files.get(path):
            change = mutation if mutation and path == mutation[0] else None
            cache_key = (lang, info["sha256"], tuple(f["id"] for f in files[path]), change)
            if cache_key in _sources:
                src = _sources.pop(cache_key)
            else:
                src = trace_source(src, files[path], lang)
                # A file-count flush made every batch re-instrument every
                # file on large projects. Evict the least recently used text.
                size = sum(map(sys.getsizeof, _sources.values())) + sys.getsizeof(src)
                while _sources and (len(_sources) >= 2048 or size > 64 * 1024 * 1024):
                    size -= sys.getsizeof(_sources.pop(next(iter(_sources))))
            if sys.getsizeof(src) <= 64 * 1024 * 1024:
                _sources[cache_key] = src
        if lang == "js" and ext in EXT:
            entries = []
            for f in files[path]:
                if not f["direct"] or not re.fullmatch(r"[$\w]+", f["name"]):
                    continue
                owner = f["owner"]
                expr = "new " + owner + "()" if f.get("instance") else owner
                entries.append(
                    '"' + f["id"] + '":(...a)=>' + (expr + "." if owner else "") + f["name"] + "(...a)"
                )
            if ext == ".mjs":
                names[path] = path
                save(
                    local(folder, path),
                    src + "\nexport const __vlc_dispatch__={" + ",".join(entries) + "};\n",
                )
                continue
            js[path] = src + "\n;module.exports.__vlc_dispatch__={" + ",".join(entries) + "};\n"
            names[path] = str(Path(path).with_suffix(".js").as_posix())
        else:
            save(local(folder, path), src)
            for cwd, _ in replicas:
                save(local(folder, cwd + "/" + path), src)

    def write(name, data):
        dest = local(folder, name)
        require(not dest.exists(), f"轉接程式路徑衝突 {name}")
        save(dest, data)

    rows = []
    for key, args in cases.items():
        f = funcs[key.split("/")[0]]
        if lang == "py":
            name = f["path"][:-3]
            if name.startswith("src/") and "src/__init__.py" not in index["files"]:
                name = name[4:]
            config = python_config(f, key.partition("~")[2])
            observations = [r["observe"] for r in f["rules"] if "observe" in r]
            config["observe"] = bool(observations)
            config["observe_values"] = any("before" in obs or "after" in obs for obs in observations)
            rows.append([name.replace("/", "."), f["owner"], f["name"], key, args, config])
        if lang == "js":
            rows.append([names[f["path"]], key, args])
        if lang == "cs":
            row = [f["owner"], f["name"], key, args, [CS_TYPES.get(t, t) for _, t in f["p"]]]
            if bundle:
                row.append(assembly_for(bundle, f["path"]))
            rows.append(row)
        if lang == "java":
            rows.append(driver_java(f, key, args))
    if lang != "java":
        write("vlc_cases.json", rows)
    if lang == "py":
        for path in ENVIRONMENT.get().get("support", []):
            raw = local(root, path).read_bytes()
            require(digest(raw) == index["files"][path]["sha256"], "支援檔已變更")
            write(path, raw.decode("utf-8-sig"))
        write(
            "vlc_driver.py",
            re.sub(r"(?m)^CASE_SECONDS\s*=\s*0$", "CASE_SECONDS=" + str(case_timeout), PY_TRACE),
        )
    if lang == "cs":
        write("vlc.csproj", CSPROJ)
        write("vlc_driver.cs", CS_TRACE)
        for cwd, _ in replicas:
            local(folder, cwd).mkdir(exist_ok=True)
        if replicas:
            require(not local(folder, CS_CASE_DIRECTORY).exists(), "C# 執行目錄與支援檔路徑衝突")
        for destination, source in (("vlc_dotnet", bundle), ("vlc_dotnet_trace", profile)):
            if source:
                directory = local(folder, destination)
                directory.mkdir()
                for name, sha256 in source["files"].items():
                    local(directory, name).write_bytes(checked_bytes(Path(source["directory"]), name, sha256))
    if lang == "js":
        for name, text in (native("js", js, emit=True) if js else {}).items():
            write(names[name], emitted_js(text))
        write("vlc_driver.cjs", JS_TRACE)
    if lang == "java":
        write(
            "vlctrace/VLogic.java",
            "package vlctrace;\n" + JAVA_TRACE.replace("/*CASES*/", "\n".join(rows)),
        )
        files = [p.relative_to(folder).as_posix() for p in folder.rglob("*.java")]
        require(all(not any(c in path for c in '"\r\n') for path in files), "Java 檔名無效")
        write("vlc_sources", "\n".join('"./' + path + '"' for path in files))
        (folder / "out").mkdir()


def run_cases(root, index, funcs, cases, lang, mode, timeout, trace=True, mutation=None, case_timeout=0):
    blocked = {}
    bundle = ENVIRONMENT.get().get("dotnet_bundle") if lang == "cs" else None
    if bundle:
        require(mutation is None, "原生 .NET 組件的變異需要獨立重建")
        runnable = {}
        for key, args in cases.items():
            assembly = assembly_for(bundle, funcs[key.split("/")[0]]["path"])
            if not assembly:
                blocked[key] = dict(args=args, trace=[], error="MissingProjectAssembly", stage="binding")
            elif assembly == WINDOWS_DESKTOP:
                blocked[key] = dict(args=args, trace=[], error="WindowsDesktopRequired", stage="platform")
            else:
                runnable[key] = args
        cases = runnable
        if not cases:
            return blocked
    with tempfile.TemporaryDirectory(prefix="vlc-full-") as tmp:
        folder = Path(tmp).resolve()
        stage(folder, root, index, funcs, cases, lang, trace, mutation, case_timeout)
        if lang == "js":
            with linked(
                (root, index, funcs),
                folder,
                trace,
                mode,
                timeout,
                stage,
                docker_prefix,
                RUNTIME.get().get("image") or ENVIRONMENT.get().get("image", IMAGES["py"]),
            ) as network:
                output = invoke(lang, folder, mode, timeout, network=network)
        else:
            output = invoke(lang, folder, mode, timeout)
        rows = parse_output(output, cases, "__VLC__")
        if bundle and trace and bundle.get("trace"):
            originals = parse_output(output, cases, "__VLCBASE__")
            for key, candidate in rows.items():
                original = originals[key]
                if not same({**candidate, "trace": []}, original):
                    instrumented = {
                        name: value for name, value in candidate.items() if name not in ("args", "trace")
                    }
                    rows[key] = dict(
                        original, instrumented=instrumented, unverified="C# 插樁版與原版觀測不同"
                    )
        return {**rows, **blocked}


def parse_output(output, cases, prefix):
    rows = {}
    for line in output.splitlines():
        if line.startswith(prefix):
            key, events, result = strict(line[len(prefix) :])
            require(
                key in cases
                and key not in rows
                and isinstance(events, list)
                and all(isinstance(e, str) for e in events)
                and isinstance(result, dict)
                and (("error" in result) != ("actual" in result))
                and set(result)
                <= {"actual", "error", "stage", "calls", "effects", "observation_error", "code"}
                and isinstance(result.get("calls", []), list),
                "產品回報格式有誤",
            )
            rows[key] = dict(args=cases[key], trace=events, **result)
    require(set(rows) == set(cases), "產品未回報完整案例")
    return rows
