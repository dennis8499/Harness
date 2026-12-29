"""Exercise the two public installers and Harness CLI in fresh roots, then run the independent path."""

import argparse
import json
import shutil
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from experiment import PY, command, tree, validate
from fixtures import HERE, HV, ROOT, build_subject, names, save
from oracle import SPEC, expected, require, tag, wire


def probe(root):
    stamp = validate()
    root.mkdir(parents=True, exist_ok=False)
    results = {"pin": stamp}
    proof = root / "logs"

    def invoke(label, args, cwd):
        return command(proof, label, [*PY, *args], cwd=cwd, timeout=420)

    old = root / "old"
    with zipfile.ZipFile(ROOT / "dist/harness-skill-8.0.0.zip") as z:
        require(
            all(
                n.startswith("skills/harness/") and "\\" not in n and ".." not in n.split("/")
                for n in z.namelist()
            ),
            "nonlocal path",
        )
        z.extractall(old)
    old_skill = old / "skills/harness"
    installer = HV / "scripts/install.py"
    project = root / "scratch"
    project.mkdir()
    dest = project / ".agents/skills/harness"

    def install(label, src, check=False):
        cmd = [src, "--target", project]
        if check:
            cmd.append("--check")
        p = invoke(label, cmd, project)
        return [p.returncode, json.loads(p.stdout)["action"] if p.returncode == 0 else "refused"]

    def installed(folder):
        return {k: v for k, v in tree(folder).items() if k != ".harness-install.json"}

    install_check = {}
    install_check["plan"] = install("preview", installer, True)
    install_check["preview_clean"] = not any(project.iterdir())
    install_check["install"] = install("install", old_skill / "scripts/install.py")
    install_check["old_bytes"] = installed(dest) == tree(old_skill)
    install_check["upgrade"] = install("upgrade", installer)
    backup = json.loads((proof / "upgrade.log").read_bytes()).get("backup")
    install_check["backup"] = bool(backup) and installed(Path(backup)) == tree(old_skill)
    install_check["new_bytes"] = installed(dest) == tree(HV)
    before = tree(project)
    install_check["repeat"] = install("current", installer)
    install_check["repeat_clean"] = before == tree(project)
    (dest / "notes.txt").write_bytes(b"preserve local change")
    before = tree(project)
    install_check["modified"] = install("modified", installer)
    install_check["untouched"] = before == tree(project)
    results["installation"] = install_check

    workflow = HV / "scripts/workflow.py"
    job = root / "job"
    job.mkdir()
    events = {}

    def call(label, *args):
        before = tree(job)
        p = invoke(label, [workflow, *args], job)
        doc = json.loads(p.stdout) if p.stdout.strip().startswith(b"{") else {}
        events[label] = dict(
            exit=p.returncode,
            unchanged=before == tree(job),
            **{
                k: doc[k]
                for k in ("state", "intent", "next", "verdict", "exit_code", "target", "can_begin")
                if k in doc
            },
        )

    call("init", "init", "order", "--title", "請修正退款金額", "--kind", "bugfix")
    for name in ("plan", "verify", "status", "apply", "explore", "continue"):
        call("route-" + name, "guide", "order", "--message", "$harness " + name + " order")
    call("pause", "revoke", "order", "--quote", "先停下來")
    call("summary", "status", "order", "--compact")
    call("view", "audit", "order")
    for target in ("plan", "verify", "accept", "complete"):
        call("gate-" + target, "gate", "order", "--target", target)
    call("stale", "authorize", "order", "--revision", "old", "--source", "request")
    call("begin", "begin", "order", "--revision", "old")
    call("after", "status", "order", "--compact")
    results["events"] = events
    save(root / "workflow.json", results)

    # The direct path has no ledger, expected values or reference program inside the mount.
    sandbox = root / "direct"
    routes = build_subject(sandbox)
    shutil.copyfile(HERE / "adapters/direct.py", sandbox / "direct.py")
    truths = expected()
    batch = {
        name: [*routes[name], [item["args"] for item in truths[group]]] for name, group in names().items()
    }
    docker = [
        "docker",
        "run",
        "--rm",
        "--pull=never",
        "-i",
        "--network=none",
        "--read-only",
        "--user=65534:65534",
        "--security-opt=no-new-privileges",
        "--cap-drop=ALL",
        "--tmpfs",
        "/tmp:rw,size=64m,mode=1777",
        "--memory=512m",
        "--pids-limit=96",
        "--mount",
        f"type=bind,src={sandbox},dst=/input,readonly",
        "-w",
        "/tmp",
        SPEC["image"],
        "python",
        "-I",
        "-B",
        "-X",
        "utf8",
        "/input/direct.py",
    ]
    p = command(proof, "direct", docker, data=wire(batch).encode())
    require(p.returncode == 0, "direct container failed")
    results["direct"] = json.loads(p.stdout)
    results["input_hash"] = tag(batch)
    results["source"] = tree(sandbox)
    save(root / "direct.json", results)
    # Independent releases ship the same frozen entry criteria. Exercise the old counterexample too.
    for name, flags in (("previous", ["--baseline"]), ("entry", ["--mutations"])):
        p = invoke(name, [ROOT / "tests/v8/recheck_entry.py", *flags], root)
        require(p.returncode == (1 if flags == ["--baseline"] else 0), name + " command")
        results[name] = json.loads(p.stdout)
    require(stamp == validate(), "version drift")
    save(root / "harness.json", results)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    probe(parser.parse_args().out.resolve())
