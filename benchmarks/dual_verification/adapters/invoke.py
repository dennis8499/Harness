"""VCL receives only identifiers and inputs. The product runs without the scoring directory."""
import json
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
if not Path("/.dockerenv").is_file():
    cmd = ["docker", "run", "--pull=never", "--rm", "-i", "--network=none", "--read-only",
           "--user=65534:65534", "--cap-drop=ALL", "--security-opt=no-new-privileges",
           "--pids-limit=96", "--memory=512m", "--tmpfs", "/tmp:rw,size=64m,mode=1777",
           "--mount", f"type=bind,src={HERE},dst=/input,readonly", "-w", "/tmp",
           "python@sha256:f184ac0582d6fbb935f7398493e0e2dc0a378afb0ee0ce9fe9cf42529e419f76",
           "python", "-I", "-B", "-X", "utf8", "/input/invoke.py"]
    raise SystemExit(subprocess.run(cmd, input=sys.stdin.buffer.read(), timeout=110).returncode)

body = json.load(sys.stdin)
route = json.loads((HERE/"routes.json").read_bytes())[body["check"]]
source, symbol = route
sys.path.insert(0, str(HERE))
target = runpy.run_path(str(HERE/source))[symbol]


def call(args):
    if symbol == "case_result":
        a, b, x, y = args
        return target({"t1": a, "t2": b}, {"t1": [{"result": x}], "t2": [{"result": y}]})
    return target(*args)


print(json.dumps([{"id": row["id"], "actual": call(row["args"])} for row in body["cases"]], allow_nan=False))
