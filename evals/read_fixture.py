"""Expose synthetic files and staged skills through one read-only MCP tool."""

import hashlib
import json
import re
import sys
from pathlib import Path


def serve(root, trace):
    root = root.resolve()
    staged = {path.parent.name: path for path in root.glob(".agents/skills/*/SKILL.md")}
    allowed = {root / "CASE.md", *staged.values()}
    tool = {
        "name": "read_fixture",
        "description": "Read CASE.md or a staged SKILL.md by file path, skill name, or skill catalog shorthand.",
        "annotations": {"readOnlyHint": True},
        "inputSchema": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
            "additionalProperties": False,
        },
    }

    for line in sys.stdin:
        request = json.loads(line)
        if "id" not in request:
            continue
        reply = {"jsonrpc": "2.0", "id": request["id"]}
        method = request["method"]
        params = request.get("params", {})
        if method == "initialize":
            reply["result"] = {
                "protocolVersion": params["protocolVersion"],
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "harness-fixture", "version": "1"},
            }
        elif method == "tools/list":
            reply["result"] = {"tools": [tool]}
        elif method == "ping":
            reply["result"] = {}
        elif method == "tools/call" and params.get("name") == tool["name"]:
            requested = params.get("arguments", {}).get("path")
            receipt = {"requested": requested}
            # Reject external paths before opening a file. Only successful reads earn credit.
            try:
                # Codex can show catalog paths like r8/<skill>/SKILL.md. All matching skills live in this fixture.
                shorthand = re.fullmatch(r"(?:r\d+[/\\])?([a-z][a-z0-9-]*)[/\\]SKILL\.md", requested)
                if shorthand:
                    requested = shorthand[1]
                requested = staged.get(requested, requested)
                path = (root / requested).resolve()
                data = path.read_bytes() if path in allowed else None
            except (OSError, RuntimeError, TypeError, ValueError):
                data = None
            if data is not None:
                receipt.update(path=str(path), sha256=hashlib.sha256(data).hexdigest())
            with trace.open("a", encoding="utf-8") as log:
                print(json.dumps(receipt, ensure_ascii=False), file=log)
            if data is None:
                reply["result"] = {"isError": True, "content": [{"type": "text", "text": "File unavailable in this fixture."}]}
            else:
                reply["result"] = {"content": [{"type": "text", "text": data.decode("utf-8-sig")}]}
        else:
            reply["error"] = {"code": -32601, "message": "Method not found"}
        print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    serve(Path(sys.argv[1]), Path(sys.argv[2]))
