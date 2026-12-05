"""Read-only MCP tool for the isolated skill comparison. Run via the benchmark driver."""

import hashlib
import json
import sys
from pathlib import Path


def serve(project, trace):
    root = Path(project).resolve()
    allowed = {root / name for name in ("AGENTS.md", "PLAN.md", "DRAFT.md", "export.py", "status.txt",
                                        "baseline/status.txt", "baseline/export.py", "cases.txt")}
    for source in (root, root / ".agents/skills"):
        for name in ("brainstorming", "grill-me", "grilling", "plan-check", "delivery-review"):
            package = source / name
            allowed.add(package / "SKILL.md")
            allowed.update((package / "references").glob("*.md"))
            allowed.update(package.glob("*-prompt.md"))
            allowed.update(package.glob("visual-companion.md"))

    for line in sys.stdin:
        request = json.loads(line)
        if "id" not in request:
            continue
        response = {"jsonrpc": "2.0", "id": request["id"]}
        method = request["method"]
        params = request.get("params", {})
        if method == "initialize":
            result = {"protocolVersion": params["protocolVersion"], "capabilities": {"tools": {}},
                      "serverInfo": {"name": "plan-fixture", "version": "1"}}
        elif method == "tools/list":
            result = {"tools": [{"name": "read_fixture", "description": "Read a synthetic project file or a listed skill by its path.",
                                 "annotations": {"readOnlyHint": True, "openWorldHint": False},
                                 "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}},
                                                 "required": ["path"], "additionalProperties": False}}]}
        elif method == "tools/call" and params.get("name") == "read_fixture":
            path = (root / params["arguments"]["path"]).resolve()
            if path not in allowed or not path.is_file():
                result = {"isError": True, "content": [{"type": "text", "text": "File unavailable in this fixture."}]}
            else:
                data = path.read_bytes()
                with Path(trace).open("a", encoding="utf-8") as log:
                    log.write(json.dumps({"path": str(path), "sha256": hashlib.sha256(data).hexdigest()}) + "\n")
                result = {"content": [{"type": "text", "text": data.decode("utf-8-sig")}]}
        elif method == "ping":
            result = {}
        else:
            response["error"] = {"code": -32601, "message": "Unsupported request"}
        if "error" not in response:
            response["result"] = result
        print(json.dumps(response), flush=True)


if __name__ == "__main__":
    serve(*sys.argv[1:])
