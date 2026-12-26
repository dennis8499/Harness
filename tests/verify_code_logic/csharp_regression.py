"""Offline instrumented .NET assembly acceptance including negative controls."""

from pathlib import Path
import sqlite3
import subprocess
import sys

import tempfile

workspace = tempfile.TemporaryDirectory(prefix="vcl-csharp-")
work = Path(workspace.name).resolve()
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/verify-code-logic/scripts"))

from catalog import digest, inspect_tree, read, save, signature
from complete import init_db
from csharp_trace import export, package
from dotnet_bundle import load_bundle
from environment import plan
from executor import ENVIRONMENT, run_cases
from measure import run_batch
from paths import SCHEMA, tasks, traces

fixture = work / "trace-regression-after-path"
fixture.mkdir()
root = fixture / "source"
root.mkdir()
code = """
public static class BranchFixture
{
    public static int Nested(string value)
    {
        if (int.TryParse(value, out var number))
            if (number > 0) return number;
            else return -number;
        return -1;
    }

    public static int Grouped(int value)
    {
        switch (value)
        {
            case 1:
            case 2: return 9;
            default: return 0;
        }
    }

    public static int Simple(int value)
    {
        if (value > 0) return 1;
        return 0;
    }

    public static int Loop(int value)
    {
        foreach (var n in new[] { value })
            if (n > 0) return n;
        return 0;
    }

    public static bool TypeGuard(string? value) => value is null ? false : true;

    public static async Task<int> AsyncMethod(int n)
    {
        await Task.Yield();
        if (n > 0) return Simple(n);
        return 0;
    }

    public static bool Cancel(System.Threading.CancellationToken token) => token.IsCancellationRequested;

    public static object Shape() => new();

    public static void Empty() {}

    public static int Divergent(int n)
    {
        if (n > 0) return 15;
        return 0;
    }
}
"""
base_project = """<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
<TargetFramework>net10.0</TargetFramework>
<ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable>
</PropertyGroup>PROJECT_REFERENCE</Project>"""
project = "BranchFixture.csproj"
save(root / "BranchFixture.cs", code)
save(root / project, base_project.replace("PROJECT_REFERENCE", ""))
index = inspect_tree(root)
empty = fixture / "offline"
empty.mkdir()


def build(directory, name, log):
    result = subprocess.run(
        [
            "dotnet",
            "build",
            name,
            "--disable-build-servers",
            "-c",
            "Release",
            "-p:NuGetAudit=false",
            "-p:RestoreSources=" + str(empty),
            "--nologo",
        ],
        cwd=directory,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    log.write_bytes(result.stdout)
    result.check_returncode()


build(root, project, fixture / "original.log")
base = fixture / "base"
artifact = root / "bin/Release/net10.0/BranchFixture.dll"
original = artifact.read_bytes()
(base / "assemblies").mkdir(parents=True)
(base / "assemblies" / artifact.name).write_bytes(original)
save(
    base / "manifest.json",
    dict(revision=index["revision"], projects={".": artifact.name}, files={artifact.name: digest(original)}),
)
assert inspect_tree(root)["revision"] == index["revision"]

overlay = fixture / "overlay"
assert export(root, base / "manifest.json", overlay) == 10
traced = fixture / "project"
traced.mkdir()
probe = fixture / "probe"
save(probe / "CSharpTrace.cs", (overlay / "CSharpTrace.cs").read_text("utf8"))
save(probe / "VerifyCodeLogic.CSharpTrace.csproj", base_project.replace("PROJECT_REFERENCE", ""))
save(
    traced / "BranchFixture.cs",
    (overlay / "sources" / "BranchFixture.cs").read_text("utf8").replace("return 15;", "return 16;"),
)
save(
    traced / project,
    base_project.replace(
        "PROJECT_REFERENCE",
        '<ItemGroup><ProjectReference Include="../probe/VerifyCodeLogic.CSharpTrace.csproj"/></ItemGroup>',
    ),
)
build(traced, project, fixture / "traced.log")
manifest = package(
    root,
    base / "manifest.json",
    overlay / "trace-plan.json",
    traced / "bin/Release/net10.0",
    fixture / "bundle",
)
bad = manifest.with_name("bad-hash.json")
corrupt = read(manifest)
corrupt["trace"]["files"]["BranchFixture.dll"] = "0" * 64
save(bad, corrupt)
try:
    load_bundle(root, index, bad)
except ValueError as e:
    assert "BranchFixture.dll" in str(e)
else:
    raise AssertionError("An invalid instrumented DLL hash was accepted")

ENVIRONMENT.set(plan(root, index, dotnet_bundle=manifest))
opts = dict(executor="docker", timeout=90, loop_bound=3, recursion_bound=3)
with sqlite3.connect(":memory:") as db:
    db.executescript(SCHEMA)
    init_db(root, index, db, opts, {}, None, {})
    funcs = tasks(db)
by_name = {f["name"]: f for f in funcs.values()}
checks = [
    ("Nested", ["2"], 2, [1, 1]),
    ("Nested", ["-2"], 2, [1, 0]),
    ("Nested", ["x"], -1, [0]),
    ("Grouped", [1], 9, [0]),
    ("Grouped", [2], 9, [0]),
    ("Grouped", [3], 0, [1]),
    ("Simple", [0], 0, [0]),
    ("Simple", [1], 1, [1]),
    ("Loop", [2], 2, [1, 1]),
    ("Loop", [0], 0, [1, 0]),
    ("TypeGuard", [None], False, [1]),
    ("TypeGuard", ["value"], True, [0]),
    ("AsyncMethod", [1], 1, [1]),
    ("Cancel", [True], True, []),
    ("Cancel", [False], False, []),
    ("Shape", [], {}, []),
    ("Empty", [], None, []),
    ("Divergent", [1], 15, []),
]
keys = [by_name[name]["id"] + "/" + signature(args)[:20] for name, args, _, _ in checks]
cases = {key: c[1] for key, c in zip(keys, checks)}
rows = run_batch((root, index, funcs, opts), cases, "cs")
save(fixture / "results.json", rows)
for key, (name, _, actual, edges) in zip(keys, checks):
    row = rows[key]
    assert {"actual": actual}.items() <= row.items(), (key, row)
    if name == "Divergent":
        assert row.get("unverified") and row["trace"] == [] and row["instrumented"]["actual"] == 16, row
        continue
    assert not row.get("unverified"), (key, row)
    frames = traces(row["trace"], funcs)
    _, path, _ = frames[-1]
    assert [int(edge.rsplit(".", 1)[1]) for edge in path] == edges, (key, row, path)
    assert ("path" not in row) == (name == "Loop"), (key, row)
    if name == "AsyncMethod":
        assert frames[0][0] == by_name["Simple"]["id"], row
orig = run_cases(root, index, funcs, {keys[-1]: [1]}, "cs", "docker", 90, False)
assert orig[keys[-1]] == dict(actual=15, args=[1], trace=[]), orig
print(
    f"{len(checks)} C# cases passed, including nested guards, grouped switch cases, async frames, and blocked divergent traces. Tampered DLL hash was rejected."
)
