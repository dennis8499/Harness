"""Supplementary control against the pinned TypeScript and SQLite demo. No business decision."""

import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from experiment import command, tree, validate
from fixtures import VV, save
from oracle import require

IMAGE = "node@sha256:d6aa754f16b3197301076f047b5def2f02ea1dbbc2ca920407d46d7ec7f87b20"
SCRIPT = """
import { saveName } from './profile.ts'
console.log(JSON.stringify(Array.from({length:102}, (_,n) => saveName('A'.repeat(n)))))
"""


def probe(path):
    pin = validate()
    path.mkdir(parents=True, exist_ok=False)
    for file in ("form.html", "profile.ts", "schema.sql"):
        shutil.copyfile(VV / "assets/demo/project" / file, path / file)
    snap = tree(path)
    (mx,) = re.findall(r'maxlength="(\d+)"', (path / "form.html").read_text("utf8"))
    args = [
        "docker",
        "run",
        "--rm",
        "--pull=never",
        "--read-only",
        "--network=none",
        "--cap-drop=ALL",
        "--user=65534:65534",
        "--security-opt=no-new-privileges",
        "--memory=256m",
        "--pids-limit=64",
        "--mount",
        f"type=bind,src={path},dst=/input,readonly",
        "-w",
        "/input",
        IMAGE,
        "node",
        "--input-type=module",
        "-e",
        SCRIPT,
    ]
    p = command(path.parent / "logs", path.name, args, timeout=90)
    require(p.returncode == 0 and tree(path) == snap, "profile controls")
    save(
        path / "observations.json",
        {"pin": pin, "source": snap, "image": IMAGE, "form_max": int(mx), "rows": json.loads(p.stdout)},
    )


if __name__ == "__main__":
    probe(Path(sys.argv[1]).resolve())
