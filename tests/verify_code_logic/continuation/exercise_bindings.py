"""Exercise real callable shapes on separate inputs; do not overwrite failed generated probes."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

BMAD = "Reference/BMAD/skills/core-tools/bmad/scripts"
REQUIREMENTS = "legacy/verify-requirements/scripts"
GROUPS = {
    BMAD: r'''
import knowledge as mod, validate_manifests as rules
folder = Path("/tmp/fixture")
folder.mkdir()
(folder / "topic.md").write_text("fixture")
owner = mod.Module("abc", folder, {}, ["demo"])
for flag in [True, False]:
    docs, errors = {}, []
    mod.record_document(docs, errors, {}, owner, {"path": "topic.md"}, include_content=flag)
    value = docs["abc", "topic.md"]
    assert not errors and ("content" in value) == flag
    if flag:
        assert value["content"] == "fixture"
    mod.record_document(docs, errors, {}, owner, {"path": "topic.md"}, include_content=flag)
    assert len(docs) == 1 and len(errors) == 1
    print("record_document", flag, len(errors))
for root in (None, folder):
    errors = []
    value = mod._resolve_index_templates(mod.Scan({}, [], [], []), errors, project_root=root)
    assert value == ([], []) and not errors
    print("_resolve_index_templates", root is None, value)
for strict in (True, False):
    issues = rules.topic_problems("demo", folder, owner="fixture", all_topic_ids=set(),
                                  require_frontmatter=strict)
    assert issues == []
    print("topic_problems", strict, issues)
''',
    "skills/verify-code-logic/scripts": r'''
import catalog

def node(item):
    return (item, (), {}, set(), {}, {}, None)

def start(name):
    yield node(name)

for fixed in [True, False]:
    visits = []
    def visit(file, paths, loaded, seen, active, saved, inputs, module):
        visits.append(file)
        yield node("b" if file == "a" else "a")
        return paths
    catalog._walk_imports(["a", "b"], visit, fixed=fixed, start=start)
    assert visits == (list("ab") if fixed else list("abba"))
    print("_walk_imports", fixed, visits)
''',
    REQUIREMENTS: r'''
import bootstrap
value = bootstrap.run("fixture", sys.executable, "-I", "-B", "-c", "print(7)")
assert value.strip() == b"7"
try:
    bootstrap.run("fixture", sys.executable, "-I", "-B", "-c", "raise SystemExit(6)")
except bootstrap.SetupError:
    print("run", 7, "SetupError")
else:
    raise AssertionError("error suppressed")
''',
}

GIT = r'''
repo = Path("/tmp/repo")
repo.mkdir()
subprocess.run(["git", "init", "-q", str(repo)], check=True)
p = git(repo, "rev-parse", "--is-inside-work-tree")
assert p.returncode == 0 and p.stdout.strip() in ("true", b"true")
q = git(repo, "rev-parse", "--verify", "HEAD")
assert q.returncode != 0
print("git", p.returncode, q.returncode)
'''
GROUPS["skills/harness/scripts"] = "from changes import git\n" + GIT
GROUPS["Reference/BMAD/skills/core-tools/bmad-deep-recon/scripts"] = "from recon_kit import git\n" + GIT


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(args):
    index = json.loads((args.report / "inventory.json").read_bytes())
    image = json.loads(args.profile.read_bytes())["image"]
    require(re.fullmatch("sha256:[0-9a-f]{64}", image), "unpinned image")
    receipts = {}
    for folder, program in GROUPS.items():
        # Replay pre-move snapshots under the paths in their original inventory.
        if folder == REQUIREMENTS and f"{folder}/bootstrap.py" not in index["files"]:
            folder = "verify-requirements/scripts"
        with tempfile.TemporaryDirectory(prefix="formal-arguments-") as tmp:
            root = Path(tmp).resolve()
            for name, doc in index["files"].items():
                if Path(name).parent.as_posix() != folder or not name.endswith(".py"):
                    continue
                source = (args.root / name).resolve(strict=True)
                require(source.is_relative_to(args.root.resolve()) and sha(source) == doc["sha256"], name)
                (root / source.name).write_bytes(source.read_bytes())
            intro = "import sys, subprocess\nfrom pathlib import Path\nsys.path.insert(0, '/input')\n"
            observations = []
            for _ in range(2):
                cmd = ["docker", "run", "--rm", "-i", "--network=none", "--pull=never", "--read-only",
                       "--cap-drop=ALL", "--security-opt=no-new-privileges", "--user=65534:65534",
                       "--tmpfs", "/tmp:rw,size=128m,mode=1777", "--pids-limit=96", "--memory=768m",
                       "--mount", f"type=bind,src={root},dst=/input,readonly", "-w", "/tmp", "-e", "HOME=/tmp",
                       image, "python", "-I", "-B", "-X", "utf8", "-"]
                proc = subprocess.run(cmd, input=(intro + program).encode(), capture_output=True, timeout=120)
                require(proc.returncode == 0 and proc.stdout.strip(), proc.stderr[-800:])
                observations.append(proc.stdout.decode().splitlines())
            require(observations[0] == observations[1], "repeat mismatch " + folder)
            receipts[folder] = observations
            print(folder, observations[0], flush=True)

    # Use the installed verifier's own image check only if its implementation matches the snapshot.
    impl = "skills/verify-code-logic/scripts/environment.py"
    require(sha(args.verifier / "environment.py") == index["files"][impl]["sha256"], "verifier drift")
    sys.path.insert(0, str(args.verifier.resolve()))
    import environment
    observed = [environment.docker("image", "inspect", image, "--format", "{{.Id}}") for _ in range(2)]
    require(observed == [image, image], "wrong image")
    with args.calls.open(encoding="utf-8-sig") as stream:
        csharp = sorted(r["測試"] for r in csv.DictReader(stream) if r["函式"] == "csharp_nodes"
                        and r["來源"] == "skills/harness/scripts/static_checks.py")
    require(csharp, "C# bridge not seen in native suite")
    report = dict(revision=index["revision"], image_checks=observed, native_csharp=csharp, probes=receipts)
    with args.out.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "report", "verifier", "profile", "calls", "out"):
        parser.add_argument("--" + name, required=True, type=Path)
    check(parser.parse_args())
