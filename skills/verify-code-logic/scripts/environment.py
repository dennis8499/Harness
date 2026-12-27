"""Resolve Python inputs without running project hooks. Only prepare --fetch uses a network."""

from __future__ import annotations

import ast
import json
import re
import subprocess
import tomllib
import uuid
from pathlib import Path

from catalog import local, read, require, save, signature
from executor import IMAGES
from frontends import EXT, tool
from setup_env import HOME


def public_package(package):
    """Only default-index wheels can be reproduced with a bare name and version."""
    source = package.get("source", {})
    if not isinstance(source, dict) or set(source) - {"registry"}:
        return False
    if any(field in package for field in ("vcs", "directory", "archive", "url", "path")):
        return False
    # pylock and uv may specify the actual distribution separately from the index.
    wheels = package.get("wheels", [])
    if not isinstance(wheels, list):
        return False
    artifacts = wheels + ([package["sdist"]] if "sdist" in package else [])
    for item in artifacts:
        if not isinstance(item, dict) or "path" in item:
            return False
        url = item.get("url")
        if not isinstance(url, str) or not url.startswith("https://files.pythonhosted.org/"):
            return False
    return all(
        url in ("https://pypi.org/simple", "https://pypi.org/simple/")
        for url in (source.get("registry", "https://pypi.org/simple"), package.get("index", "https://pypi.org/simple"))
    )


def requirements(root, index):
    found = []
    issues = []
    names = (
        "requirements.lock",
        "requirements.txt",
        "pyproject.toml",
        "pylock.toml",
        "uv.lock",
        "poetry.lock",
    )
    files = {name: index["files"][name]["sha256"] for name in names if name in index["files"]}

    def body(name):
        return local(root, name).read_text("utf-8-sig")

    def append(raw):
        # Never send project paths, credentials, pip options or direct URLs to the installer.
        if not isinstance(raw, str) or not re.fullmatch(
            r"[a-zA-Z0-9][\w.-]*(?:\[[\w., -]+\])?(?:\s*(?:[<>=!~]=?|===)\s*[\w.*+-]+\s*,?)*"
            r"(?:\s+--hash=sha256:[0-9a-fA-F]{64})*",
            raw.strip(),
        ):
            issues.append("不支援的套件來源、條件或格式")
        else:
            found.append(raw.strip())

    try:
        if "requirements.lock" in files or "requirements.txt" in files:
            path = "requirements.lock" if "requirements.lock" in files else "requirements.txt"
            for line in body(path).replace("\\\n", " ").splitlines():
                line = line.partition("#")[0].strip()
                if line:
                    append(line)
        elif "pyproject.toml" in files:
            config = tomllib.loads(body("pyproject.toml"))
            project = config.get("project", {})
            uv = config.get("tool", {}).get("uv", {})
            if uv.get("sources") or uv.get("index") or uv.get("index-url") or uv.get("extra-index-url"):
                issues.append("不支援自訂 uv 套件來源")
            for spec in project.get("dependencies", []):
                append(spec)
            if "dependencies" in project.get("dynamic", []):
                issues.append("動態依賴需要靜態清單")
        if "requirements.lock" not in files:
            lock = next((x for x in ("pylock.toml", "uv.lock", "poetry.lock") if x in files), None)
            if lock:
                entries = tomllib.loads(body(lock))
                packages = entries.get("packages", entries.get("package", []))
                if not packages:
                    issues.append("未辨識鎖定格式")
                for p in packages:
                    if p.get("source") in ({"virtual": "."}, {"editable": "."}):
                        continue
                    if not public_package(p):
                        issues.append("鎖定檔包含無法從預設索引重現的套件來源")
                        continue
                    append(p["name"] + "==" + p["version"])
    except (ValueError, TypeError, KeyError, AttributeError) as err:
        issues.append("依賴清單無法靜態解析 " + type(err).__name__)
    return files, sorted(set(found)), sorted(set(issues))


def support_files(root, index):
    used = {p for p, i in index["files"].items() if i["role"] == "support" and p.endswith(".py")}
    tests = {p for p, i in index["files"].items() if i["role"] == "test" and p.endswith(".py")}
    if not tests:
        return sorted(used)
    pending = [p for p, i in index["files"].items() if i["role"] == "product" and p.endswith(".py")]
    pending.extend(used)

    def include(name):
        # Loading a package also executes its initializers. Only stage files
        # in the reviewed index, and follow each imported helper once.
        path = name.replace(".", "/")
        if path + ".py" not in tests and path + "/__init__.py" not in tests:
            return
        parts = name.split(".")
        files = [path + ".py"]
        files.extend("/".join(parts[:i]) + "/__init__.py" for i in range(1, len(parts) + 1))
        for file in files:
            if file in tests and file not in used:
                used.add(file)
                pending.append(file)

    while pending:
        path = pending.pop()
        src = local(root, path).read_text("utf-8-sig")
        if "tests" not in src and path not in used and "/" not in path:
            continue
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        via_path = "tests" in src or path.startswith("tests/")
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom):
                package = path.split("/")[:-1]
                if n.level > len(package):
                    continue
                base = package[:len(package) + 1 - n.level] if n.level else []
                prefix = ".".join(filter(None, (*base, n.module)))
                modules = [prefix, *(prefix + "." + x.name for x in n.names if x.name != "*")]
            elif isinstance(n, ast.Import):
                modules = [x.name for x in n.names]
            else:
                continue
            for mod in modules:
                include(mod)
                if path.startswith("src/") and not mod.startswith("src."):
                    include("src." + mod)
                if via_path and not mod.startswith("tests.") and mod != "tests":
                    include("tests." + mod)
    return sorted(used)


# The disposable setup container sees only the validated package specifiers. No product mount.
INSTALL = r"""
import json,sys,subprocess,pathlib
specs=json.loads(sys.argv[1])
report=pathlib.Path('/tmp/packages.json')
request=pathlib.Path('/tmp/specs.txt')
packages={}
failures=[]
def install(lines):
    request.write_text('\n'.join(lines)+'\n')
    p=subprocess.run([sys.executable,'-m','pip','--isolated','install','--disable-pip-version-check',
        '--no-cache-dir','--only-binary=:all:','--no-compile','--retries','2','--report',str(report),
        '-r',str(request)],capture_output=True,text=True,timeout=360)
    if p.returncode:
        return [s[:220] for s in p.stderr.splitlines() if s.startswith("ERROR:")][:2] or ['install failed']
    for x in json.loads(report.read_text())['install']:
        m=x['metadata']
        packages[m['name']]=[m['version'],x['download_info']['archive_info']['hashes']['sha256']]
    return []
errors=install(specs)
if errors:
    failures.extend(errors)
    if not any('--hash=' in s for s in specs):
        for line in specs:
            for error in install([line]):failures.append(line+' '+error)
check=subprocess.run([sys.executable,'-m','pip','check'],capture_output=True,text=True)
if check.returncode:failures.append(check.stdout[:300])
print(json.dumps(dict(packages=packages,failures=failures)))
"""


def docker(*args, timeout=45):
    p = subprocess.run(
        [tool("docker"), *args], capture_output=True, encoding="utf8", errors="replace", timeout=timeout
    )
    require(p.returncode == 0, (p.stderr or p.stdout or "無法準備 Docker")[-550:])
    return p.stdout.strip()


def build(specs):
    name = "vlc-prepare-" + uuid.uuid4().hex
    docker(
        "create",
        "--pull=never",
        "--name",
        name,
        IMAGES["py"],
        "python",
        "-I",
        "-c",
        INSTALL,
        json.dumps(specs),
    )
    try:
        info = json.loads(docker("start", "-a", name, timeout=900).splitlines()[-1])
        if info["packages"]:
            info["image"] = docker("commit", "--change", 'CMD ["python"]', name, timeout=120)
        return info
    finally:
        docker("rm", "-f", name)


TK_SETUP = r"""
import hashlib,json,os,subprocess
from pathlib import Path
source=Path("/etc/apt/sources.list.d/debian.sources")
source.write_text(source.read_text().replace("http://deb.debian.org","https://deb.debian.org"))
cache=Path("/tmp/archives")
(cache/"partial").mkdir(parents=True)
def apt(*args):
    subprocess.run(["apt-get","-o","Dir::Cache::archives="+str(cache),"-o","Acquire::Retries=2",
        "-q","-y",*args],check=True,stdout=subprocess.DEVNULL,timeout=240)
os.environ["DEBIAN_FRONTEND"]="noninteractive"
apt("update")
apt("install","--download-only","--no-install-recommends","libtk8.6")
packages={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in cache.glob("*.deb")}
apt("install","--no-download","--no-install-recommends","libtk8.6")
import tkinter
print(json.dumps(packages))
"""


def with_tk(entry):
    name = "vlc-prepare-" + uuid.uuid4().hex
    docker(
        "create",
        "--pull=never",
        "--name",
        name,
        entry.get("image", IMAGES["py"]),
        "python",
        "-I",
        "-c",
        TK_SETUP,
    )
    try:
        output = docker("start", "-a", name, timeout=760)
        require(output, "Tk 套件準備失敗")
        packages = json.loads(output.splitlines()[-1])
        return dict(
            entry,
            system_packages=packages,
            image=docker("commit", "--change", 'CMD ["python"]', name, timeout=120),
        )
    finally:
        docker("rm", "-f", name)


def runtime(env, mode):
    """Availability is checked only for execution. Read-only reports never start the SDK."""
    if mode != "docker":
        return {}
    image = env.get("image")
    if not image or image == IMAGES["py"]:
        return {}
    try:
        require(docker("image", "inspect", image, "--format", "{{.Id}}") == image, "映像識別碼不符")
        return {"image": image}
    except (ValueError, OSError, subprocess.SubprocessError):
        return {
            "image": IMAGES["py"],
            "problem": "映像快取失效，請重新準備。未受影響的入口使用原始固定映像",
        }


def plan(root, index, fetch=False, check=False, tk=False, dotnet_bundle=None):
    files, specs, issues = requirements(root, index)
    key = signature([files, specs, IMAGES["py"], INSTALL])
    lock = local(HOME, "prepared/" + key + ".json")
    out = dict(
        base=IMAGES["py"],
        inputs=files,
        requirements=specs,
        support=support_files(root, index),
        problems=issues,
        system=[],
        lock_id=key,
    )
    if dotnet_bundle is not None:
        from dotnet_bundle import load_bundle

        out["dotnet_bundle"] = load_bundle(root, index, dotnet_bundle)
    require(not tk or fetch, "--with-tk 需明列 --fetch")
    if specs or lock.is_file() or tk:
        if fetch and not issues:
            entry = read(lock) if lock.is_file() else {}
            if entry and entry.get("image"):
                try:
                    docker("image", "inspect", entry["image"], "--format", "{{.Id}}")
                except (OSError, ValueError, subprocess.SubprocessError):
                    entry = {}
            if not entry or entry.get("failures"):
                built = build(specs) if specs else dict(packages={}, failures=[])
                entry = dict(key=key, **built)
                save(lock, entry)
            if tk and not entry.get("system_packages"):
                require(
                    re.fullmatch(r"sha256:[0-9a-f]{64}", entry.get("image", "sha256:" + "0" * 64)),
                    "映像格式不符",
                )
                save(lock, with_tk(entry))
        if lock.is_file():
            entry = read(lock)
            require(entry.get("key") == key, "套件鎖與清單不符")
            out.update(
                packages=entry["packages"],
                system_packages=entry.get("system_packages", {}),
                image=entry.get("image", IMAGES["py"]),
            )
            require(
                out["image"] == IMAGES["py"] or re.fullmatch(r"sha256:[0-9a-f]{64}", out["image"]),
                "非法映像識別碼",
            )
            issues.extend(entry["failures"])
        else:
            issues.append("尚未備妥離線套件，使用 prepare --fetch")
    if check:
        out["requirements_by_runtime"] = inspect_runtimes(root, index, out)
        extensions = {**EXT, ".csproj": "cs"}
        languages = {extensions.get(Path(p).suffix.lower()) for p in index["files"]}
        for lang in sorted(languages - {None}):
            image = out.get("image", IMAGES["py"]) if lang == "py" else IMAGES[lang]
            try:
                docker("image", "inspect", image, "--format", "{{.Id}}")
            except (OSError, ValueError, subprocess.SubprocessError):
                issues.append(f"{lang} 映像快取失效，請重新準備")
    if check and any(p.endswith(".py") for p in index["files"]):
        image = out.get("image", IMAGES["py"])
        if any(
            i["role"] == "product"
            and p.endswith(".py")
            and "tkinter" in local(root, p).read_text("utf-8-sig")
            for p, i in index["files"].items()
        ):
            try:
                docker(
                    "run",
                    "--rm",
                    "--network=none",
                    "--pull=never",
                    image,
                    "python",
                    "-I",
                    "-c",
                    "import tkinter",
                )
            except (OSError, ValueError, subprocess.SubprocessError):
                out["system"].append("Tk / _tkinter")
    return out


def inspect_runtimes(root, index, out):
    """Report deployment needs without importing build targets or executing repository commands."""
    from xml.etree import ElementTree

    requirements = {}
    projects = {}
    python_git = False
    for name, item in index["files"].items():
        suffix = Path(name).suffix.lower()
        if suffix == ".csproj":
            data = local(root, name).read_bytes()
            if b"<!DOCTYPE" in data.upper():
                projects[name] = {"problem": "不支援含 DTD 的專案檔"}
                continue
            try:
                tree = ElementTree.fromstring(data)
            except ElementTree.ParseError:
                projects[name] = {"problem": "無法讀取專案檔"}
                continue
            targets = [
                (x.text or "").strip()
                for x in tree.iter()
                if x.tag.split("}")[-1] in ("TargetFramework", "TargetFrameworks")
            ]
            desktop = any(
                x.tag.split("}")[-1] in ("UseWPF", "UseWindowsForms")
                and (x.text or "").strip().lower() == "true"
                for x in tree.iter()
            )
            references = [
                dict(package=x.get("Include"), version=x.get("Version") or x.findtext("Version"))
                for x in tree.iter()
                if x.tag.split("}")[-1] == "PackageReference"
            ]
            projects[name] = dict(frameworks=targets, desktop=desktop, packages=references)
        if item["role"] == "product" and suffix == ".py":
            python_git = python_git or bool(
                re.search(r"""[\x22']git(?:\.exe)?[\x22']""", local(root, name).read_text("utf-8-sig"))
            )
        if item["role"] == "product" and suffix in (
            ".mjs",
            ".js",
            ".cjs",
            ".ts",
            ".tsx",
            ".jsx",
            ".mts",
            ".cts",
        ):
            requirements["node"] = IMAGES["js"]
    if projects:
        requirements["dotnet"] = projects
        if any(x.get("desktop") for x in projects.values()):
            out["system"].append("Windows Desktop，需另附原生測試與覆蓋報告")
        if any(x.get("packages") for x in projects.values()) and not out.get("dotnet_bundle"):
            out["system"].append("NuGet，請以同版離線組件搭配 --dotnet-bundle")
    if python_git:
        try:
            docker(
                "run",
                "--rm",
                "--network=none",
                "--pull=never",
                out.get("image", IMAGES["py"]),
                "python",
                "-I",
                "-c",
                "import shutil,sys;sys.exit(not shutil.which('git'))",
            )
            requirements["git"] = "available"
        except (OSError, ValueError, subprocess.SubprocessError):
            requirements["git"] = "unavailable"
            out["system"].append("Git，請準備含 git 的離線映像")
    return requirements
