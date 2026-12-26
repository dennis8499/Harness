"""Export conservative C# source probes for a separate, trusted project build."""

import argparse
from collections import defaultdict
from pathlib import Path
import shutil
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from catalog import digest, inspect_tree, local, read, require, save
from dotnet_bundle import TRACE_RUNTIME, WINDOWS_DESKTOP, assembly_for, checked_bytes, load_bundle
from flow import parse_files


PROBE = "global::VerifyCodeLogic.CSharpTrace"
LOOP_BODY = {"WhileStatement", "ForStatement", "ForEachStatement", "ForEachVariableStatement"}


def instrument(source, functions):
    edits = defaultdict(list)
    removed = {}
    observed = {}

    def before(start, end, text):
        edits[start].append((1, -end, 0, text))

    def after(start, end, text):
        edits[end].append((0, -start, 0, text))

    def around(span, first, last):
        start, end = span
        if start == end:
            edits[start].append((0, -start, 0, first + last))
            return
        before(start, end, first)
        edits[end].append((0, -start, 1, last))

    for function in functions:
        if function["name"] in ("<main>", "ConstructorDeclaration", "DestructorDeclaration") or any(
            step.get("syntax")
            in (
                "GotoStatement",
                "GotoCaseStatement",
                "GotoDefaultStatement",
                "YieldReturnStatement",
                "YieldBreakStatement",
            )
            for step in function["steps"]
        ):
            continue
        start, end = function["body"]
        key = function["id"]
        opening = f'{PROBE}.Enter("{key}");try{{'
        closing = f'}}finally{{{PROBE}.Leave("{key}");}}'
        if function["block"] and source[start] == "{":
            around((start + 1, end - 1), opening, closing)
        elif function.get("arrow") and function.get("semicolon"):
            arrow_start, arrow_end = function["arrow"]
            removed[arrow_start] = arrow_end
            statement = "" if function["statement"] else "return "
            before(arrow_start, function["semicolon"][1], "{" + opening + statement)
            after(*function["semicolon"], closing + "}")
        else:
            continue

        edges = observed[key] = []
        for step in function["steps"]:
            syntax = step.get("syntax")
            kind, tag = step["k"], step["id"]
            if syntax == "IfStatement":
                yes, no = f"{tag}.1", f"{tag}.0"
                around(step["yes"], f'{{{PROBE}.Hit("{yes}");', "}")
                if step.get("no"):
                    around(step["no"], f'{{{PROBE}.Hit("{no}");', "}")
                else:
                    after(*step["r"], f'else{{{PROBE}.Hit("{no}");}}')
                edges.extend((yes, no))
            elif step.get("boolean_probe") and kind in ("if", "and", "or", "loop", "do"):
                around(step["test"], f'{PROBE}.Test("{tag}",(', "))")
                edges.extend((f"{tag}.0", f"{tag}.1"))
            elif syntax in LOOP_BODY:
                edge = f"{tag}.1"
                around(step["yes"], f'{{{PROBE}.Hit("{edge}");', "}")
                edges.append(edge)
            elif step.get("labels"):
                for choice, span in enumerate(step["labels"]):
                    edge = f"{tag}.{choice}"
                    after(*span, f'{PROBE}.Hit("{edge}");')
                    edges.append(edge)

    parts = []
    last = 0
    for offset in sorted(edits):
        parts.append(source[last:offset])
        parts.extend(edit[3] for edit in sorted(edits[offset]))
        last = removed.get(offset, offset)
    parts.append(source[last:])
    return "".join(parts), observed


def export(root, manifest, output):
    root = root.resolve(strict=True)
    index = inspect_tree(root)
    bundle = load_bundle(root, index, manifest)
    output = output.absolute()
    require(output.resolve() == output and not output.is_relative_to(root), "追蹤原始碼須匯出至專案外")
    output.mkdir(parents=True)
    functions, gaps = parse_files(index, root, include_modules=True)
    by_file = defaultdict(list)
    for f in functions.values():
        if f["lang"] == "cs":
            by_file[f["path"]].append(f)
    observed = {}
    for path, info in index["files"].items():
        if not path.endswith(".cs") or info["role"] != "product":
            continue
        if assembly_for(bundle, path) in (None, WINDOWS_DESKTOP):
            continue
        raw = local(root, path).read_bytes()
        require(digest(raw) == info["sha256"], f"產品來源已變動 {path}")
        source, edges = instrument(raw.decode("utf-8-sig"), by_file[path])
        save(local(output, "sources/" + path), source)
        observed.update(edges)
    shutil.copyfile(Path(__file__).with_name("native") / "CSharpTrace.cs", output / "CSharpTrace.cs")
    save(output / "trace-plan.json", dict(revision=index["revision"], functions=observed, parser_gaps=gaps))
    return len(observed)


def package(root, manifest, plan_path, binaries, output):
    root = root.resolve(strict=True)
    index = inspect_tree(root)
    base = load_bundle(root, index, manifest)
    plan = read(plan_path)
    require(plan["revision"] == index["revision"], "C# 插樁計畫與現行來源版本不符")
    output = output.absolute()
    require(output.resolve() == output and not output.is_relative_to(root), "C# 組件包須放在專案外")
    binaries = binaries.resolve(strict=True)
    original = {
        name: checked_bytes(Path(base["directory"]), name, sha256) for name, sha256 in base["files"].items()
    }
    names = (set(base["projects"].values()) - {WINDOWS_DESKTOP}) | {TRACE_RUNTIME}
    traced = {name: local(binaries, name).read_bytes() for name in names}
    output.mkdir(parents=True)
    for directory, files in (("assemblies", original), ("traced", traced)):
        local(output, directory).mkdir()
        for name, data in files.items():
            local(output, directory + "/" + name).write_bytes(data)
    config = dict(
        revision=base["revision"],
        projects=base["projects"],
        files=base["files"],
        trace=dict(files={name: digest(data) for name, data in traced.items()}, functions=plan["functions"]),
    )
    path = output / "manifest.json"
    save(path, config)
    load_bundle(root, index, path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--dotnet-bundle", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--built-assemblies", type=Path)
    arguments = parser.parse_args()
    if bool(arguments.plan) != bool(arguments.built_assemblies):
        parser.error("--plan and --built-assemblies must be used together")
    if arguments.plan:
        print(
            package(
                arguments.root,
                arguments.dotnet_bundle,
                arguments.plan,
                arguments.built_assemblies,
                arguments.output,
            )
        )
    else:
        print(
            f"Exported {export(arguments.root, arguments.dotnet_bundle, arguments.output)} traced C# functions"
        )
