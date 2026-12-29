"""Offline controls for the initial high-priority examples and missing Python entry probes."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys


CHILD = r'''
import importlib.util
from pathlib import Path
from collections import Counter
from itertools import product
import json
import sys
import tempfile


def load(path):
    spec = importlib.util.spec_from_file_location("reference_" + path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


seen = Counter()
def observe(frame, event, arg):
    if event == "call":
        name = frame.f_code.co_filename
        if name.endswith(("/config_utils.py", "/bmod_utils.py")):
            seen[Path(name).name + ":" + str(frame.f_code.co_firstlineno)] += 1


files = Path("/input")
retry = files / "skills/harness/assets/retry"
stock, model, mutants = [load(retry / (n + ".py")) for n in ("stock", "model", "mutants")]
merge, repeat = 0, 0
for n, q, a, b in product((0, 5, 10000), (1, 3, 500), range(1, 6), range(1, 6)):
    args = n, q, a, b
    count = len({a, b})
    expect = [n + q * count, count]
    assert stock.receive(*args) == model.receive(*args) == expect
    assert (mutants.merge(*args) != expect) == (a != b)
    assert (mutants.repeat(*args) != expect) == (a == b)
    merge += int(a != b)
    repeat += int(a == b)

demo = files / "skills/verify-code-logic/assets/demo/checks/model.py"
projection = load(demo).encode_transfer({"pcs": {"a": 0, "b": 0, "c": 0, "hosting": 1, "weaving": 5}}, 2)
assert projection == (0, 0, 2)

folder = files / "Reference/BMAD/skills/core-tools/bmad/scripts"
sys.path.insert(0, str(folder))
import bmod_utils as meta
import config_utils as cfg
sys.setprofile(observe)
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for name in ["z-group/z", "z-group/a", "single"]:
        (root / name).mkdir(parents=True)
        (root / name / "SKILL.md").write_text("example", encoding="utf8")
    order = [item.relative_to(root).as_posix() for item in cfg._iter_skill_entries(root)]
    assert order == ["single", "z-group/a", "z-group/z"]
    parsed = meta.parse_skill_table({}, root / "bmod.toml", standalone=False)
    assert parsed.bmod is None and parsed.source is None
    try:
        meta.parse_skill_table({}, root / "bmod.toml", standalone=True)
    except Exception as error:
        assert "bmod" in str(error)
    else:
        raise AssertionError("accepted missing module name")
    tags = cfg._normalize_tag_list(["Alpha", " ALPHA ", "Beta", "a|b"], label="tags")
    assert tags == ["alpha", "beta", "a|b"]
    anchored = cfg._anchor_customization_file_refs({"nest":["file:{project-root}/a.md", 1]}, root)
    assert anchored == {"nest":["file:" + (root.resolve() / "a.md").as_posix(), 1]}
sys.setprofile(None)
entries = {k: seen[k] for k in ["bmod_utils.py:184", "config_utils.py:959", "config_utils.py:969",
                                "config_utils.py:2512", "config_utils.py:1130"]}
assert all(entries.values()), entries
print(json.dumps(dict(inputs=225, merge=merge, repeat=repeat, projection=projection,
                      trace_calls=entries, order=order, tags=tags)))
'''


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, required=True)
    cli.add_argument("--inventory", type=Path, required=True)
    args = cli.parse_args()
    root = args.root.resolve(strict=True)
    data = json.loads(args.inventory.read_text(encoding="utf-8-sig"))
    for name in ("skills/harness/assets/retry/stock.py", "skills/harness/assets/retry/model.py",
                 "skills/harness/assets/retry/mutants.py", "skills/verify-code-logic/assets/demo/checks/model.py",
                 "Reference/BMAD/skills/core-tools/bmad/scripts/bmod_utils.py",
                 "Reference/BMAD/skills/core-tools/bmad/scripts/config_utils.py"):
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != data["files"][name]["sha256"]:
            raise ValueError("input drift " + name)
    command = ["docker", "run", "--pull=never", "--rm", "-i", "--network", "none", "--read-only",
               "--user", "65534:65534", "--tmpfs", "/tmp:rw,size=64m,mode=1777", "--cap-drop=ALL",
               "--security-opt=no-new-privileges", "--memory=512m", "--pids-limit=64",
               "--mount", f"type=bind,source={root},target=/input,readonly", "-w", "/tmp",
               "python@sha256:f184ac0582d6fbb935f7398493e0e2dc0a378afb0ee0ce9fe9cf42529e419f76",
               "python", "-I", "-B", "-X", "utf8", "-"]
    observations = []
    for _ in range(2):
        result = subprocess.run(command, input=CHILD, text=True, capture_output=True, timeout=150)
        if result.returncode:
            sys.exit(result.stderr[-650:] or "container failed")
        observations.append(json.loads(result.stdout))
    if observations[0] != observations[1]:
        raise ValueError("different observations")
    print(json.dumps(dict(revision=data["revision"], observations=observations), indent=2))


if __name__ == "__main__":
    main()
