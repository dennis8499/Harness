"""Stage a version-bound set of already built .NET assemblies."""

from pathlib import PurePosixPath
import re

from catalog import digest, local, read, require


WINDOWS_DESKTOP = "windows-desktop"
ASSEMBLY_FILE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*\.(?:dll|so)")
TRACE_RUNTIME = "VerifyCodeLogic.CSharpTrace.dll"


def load_bundle(root, index, manifest):
    path = manifest.absolute()
    require(
        path.resolve() == path and not path.is_relative_to(root), ".NET 組件清單須位於專案外且不可經過連結"
    )
    config = read(path)
    require(
        isinstance(config, dict)
        and {"revision", "projects", "files"} <= set(config) <= {"revision", "projects", "files", "trace"},
        ".NET 組件清單須提供 revision、projects 與 files",
    )
    require(config["revision"] == index["revision"], ".NET 組件來源版本與盤點不符，請重建組件")

    projects, files = config["projects"], config["files"]
    require(
        isinstance(projects, dict) and projects and isinstance(files, dict) and files, ".NET 組件清單內容無效"
    )
    directory = local(path.parent, "assemblies")
    for project, artifact in projects.items():
        require(project == "." or local(root, project).is_dir(), f"找不到 .NET 專案目錄 {project}")
        require(
            isinstance(artifact, str)
            and (artifact == WINDOWS_DESKTOP or artifact.endswith(".dll") and artifact in files),
            f".NET 專案缺少組件 {project}",
        )
    check_files(directory, files)
    if "trace" in config:
        trace = config["trace"]
        require(isinstance(trace, dict) and set(trace) == {"files", "functions"}, "C# 追蹤清單格式無效")
        traced_files, functions = trace["files"], trace["functions"]
        expected = (set(projects.values()) - {WINDOWS_DESKTOP}) | {TRACE_RUNTIME}
        require(isinstance(traced_files, dict) and set(traced_files) == expected, "C# 追蹤組件與專案清單不符")
        require(isinstance(functions, dict) and functions, "C# 追蹤清單需要函式與分支識別碼")
        for key, edges in functions.items():
            require(
                re.fullmatch(r"[0-9a-f]{16}", key)
                and isinstance(edges, list)
                and all(isinstance(e, str) and re.fullmatch(r"[0-9a-f]{16}\.[0-9]+", e) for e in edges)
                and len(edges) == len(set(edges)),
                f"C# 追蹤識別碼無效 {key}",
            )
        traced = local(path.parent, "traced")
        check_files(traced, traced_files)
        config["trace"] = dict(trace, directory=str(traced))
    return dict(config, directory=str(directory), manifest=str(path))


def check_files(directory, files):
    for name, sha256 in files.items():
        require(ASSEMBLY_FILE.fullmatch(name), f".NET 組件檔名無效 {name}")
        require(
            isinstance(sha256, str) and re.fullmatch(r"[0-9a-f]{64}", sha256), f".NET 組件雜湊無效 {name}"
        )
        checked_bytes(directory, name, sha256)


def checked_bytes(directory, name, sha256):
    data = local(directory, name).read_bytes()
    require(digest(data) == sha256, f".NET 組件內容與清單不符 {name}")
    return data


def assembly_for(bundle, source):
    projects = bundle["projects"]
    for parent in PurePosixPath(source).parents:
        if parent.as_posix() in projects:
            return projects[parent.as_posix()]
    return None
