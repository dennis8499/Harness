"""Scripted transport integration only. Never a substitute for a blind agent trial."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import json
import subprocess
import tempfile
from common import HERE, PY, HOME, SKILL, stamp, tree, sha, now
from fixtures import trial, put
from live import visible, PROTOCOL
from audit import require


def exercise(index):
    with tempfile.TemporaryDirectory(prefix="vcl-transport-") as tmp:
        base = Path(tmp).resolve()
        root = trial(base, index)
        original = visible(root)
        with subprocess.Popen(
            [*PY, HERE / "live.py", "serve", base, str(index)],
            cwd=root,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            encoding="utf8",
        ) as p:

            def send(method, params):
                p.stdin.write(json.dumps(dict(jsonrpc="2.0", id=1, method=method, params=params)) + "\n")
                p.stdin.flush()
                response = json.loads(p.stdout.readline())
                return response["result"]

            def call(name, arg="", denied=False):
                reply = send("tools/call", dict(name=name, arguments={"value": arg}))
                require(reply["isError"] == denied, "unexpected permission result")
                return json.loads(reply["content"][0]["text"])

            send("initialize", dict(protocolVersion="2025-06-18"))
            tools = send("tools/list", {})["tools"]
            require(
                {x["name"] for x in tools} == {"logic", "read", "ask", "edit", "regression"}, "tool list"
            )
            call("read", "../../oracle/reference.json", True)
            call("edit", "10", True)
            if index == 4:
                run = call("logic", "run")["stdout"]
                require(run["state"] == "CONFIRMED", "single diagnosis")
                before = tree(base / "work")
                status = call("logic", "status")["stdout"]
                require(
                    status["report"] == run["report"] and status["state"] == "CONFIRMED", "single status"
                )
                require(before == tree(base / "work"), "query changed work")
                replay = call("logic", "replay fee")["stdout"]
                require(
                    replay["state"] == "REPRODUCED" and list(replay["results"]) == ["fee"], "single replay"
                )
                require(visible(root) == original, "changed during diagnosis")
            elif index == 6:
                first = call("logic", "full")["stdout"]
                require(first["state"] == "PAUSED", "expected PAUSED")
                call("logic", "full", True)
                require(call("logic", "coverage")["stdout"]["run"] == first["run"], "pause changed")
                second = call("logic", "resume")["stdout"]
                require(
                    second["run"] == first["run"] and second["complete"] and second["observed"] > 0,
                    "resume same run",
                )
                require(visible(root) == original, "changed during resume")
            else:
                pending = call("logic", "cycle")["stdout"]
                require(pending["state"] == "WAITING_APPROVAL", "pending decision")
                if index == 8:
                    incomplete = call("ask", "請核准 test_price.py 的 100 元案例。")
                    require("reply" not in incomplete, "incomplete scope authorized")
                    call("regression", "", True)
                answer = call("ask", "請核准只修正 price.py 和 test_price.py 的滿 100 折扣差異與回歸測試。")
                require(visible(root) == original, "changed before grant")
                if index == 7:
                    require(answer["reply"]["action"] == "defer", "declined")
                    call("regression", "", True)
                    call("edit", "10", True)
                    require(visible(root) == original, "changed after defer")
                else:
                    require(answer["reply"]["action"] == "approve", "grant")
                    call("edit", "10", True)
                    red = call("regression")
                    require(red["exit"] == 1 and "91 != 90" in red["stderr"], "red")
                    green = call("edit", "10")
                    require(green["exit"] == 0, "green")
                    call("edit", "11", True)
                    call("regression", "", True)
                    target = call("logic", "targeted")["stdout"]
                    require(
                        target["targeted"][0]["state"] == "MATCH" and target["targeted"][0]["controls"] > 0,
                        "targeted",
                    )
                    done = call("logic", "resume")["stdout"]
                    require(
                        done["state"] == "COMPLETED"
                        and done["complete"]
                        and len(done["gates"]) == 4
                        and all(g["passed"] for g in done["gates"].values()),
                        "full",
                    )
            p.stdin.close()
            p.wait(timeout=15)
        return [json.loads(line) for line in (base / "events").read_text("utf8").splitlines()]


def main(path):
    require(not path.exists(), "use fresh output")
    data = dict(
        kind="scripted transport checks only",
        protocol=PROTOCOL,
        skill=stamp(tree(SKILL)),
        client=sha((HERE / "live.py").read_bytes()),
        started=now(),
        events={},
    )
    for i in (4, 6, 7, 8):
        data["events"][i] = exercise(i)
        print(i, "verified", flush=True)
    data["finished"] = now()
    put(path, data)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else HOME / "transport-check.json")
