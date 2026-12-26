"""Test-only adapter for the archived, reviewed Task Tracker fixtures."""

import json
import sys
import tempfile
import subprocess
from datetime import datetime, timedelta
from uuid import UUID
from pathlib import Path
from types import SimpleNamespace


def fixtures(base):
    sys.path[:0] = [str(base), str(base / "sample/src")]
    from tracker_fixture_runtime import execute
    from task_tracker import InMemoryTaskRepository

    specs = json.loads((base / "sample/verify-logic.json").read_bytes())["fixtures"]
    want = json.loads((base / "expected-fixtures.json").read_bytes())
    records = {}
    for entry in specs:
        owner, name = (
            entry["target"].split("::")[-1].split(".") if "::" in entry["target"] else ("", "lambda")
        )
        for case in entry["tracker_cases"]:
            key = case["name"]
            events = []

            def watch(frame, event, arg):
                if event == "call" and isinstance(frame.f_locals.get("self"), InMemoryTaskRepository):
                    events.append(">" + frame.f_code.co_name)

            with tempfile.TemporaryDirectory() as tmp:
                sys.setprofile(watch)
                try:
                    r = execute(
                        owner,
                        name,
                        case["args"],
                        dict(tracker_case=case, tracker_save_id="save"),
                        Path(tmp),
                        events.clear,
                        SimpleNamespace(events=events),
                    )
                finally:
                    sys.setprofile(None)
            s = r["fixture_observation"]
            assert key not in records
            w = want[key]
            assert r.get("error") == w.get("error"), (key, r)
            if "value" in w:
                assert r.get("constructed", r.get("actual")) == w["value"], key
            if w.get("unchanged"):
                assert s["before"] == s["after"], key
            if "after" in w:
                assert w["after"] == s["after"], key
            if "writes" in w:
                assert s["save_calls"] == len(w["writes"]) and all(t in s["after"] for t in w["writes"]), key
            for method, count in w.get("counts", {}).items():
                assert events.count(">" + method) == count, (key, method, events)
            if w.get("value_matches_before"):
                assert r["actual"] in s["before"], key
            if w.get("value_matches_snapshot"):
                assert r["actual"] == s["before"], key
            if "save_count" in w:
                assert (
                    s["save_calls"] == w["save_count"]
                    and len(s["after"]) == 1
                    and s["after"][0]["task_id"] == w["stored"]
                ), key
            if "returned" in w:
                assert [item["task_id"] for item in r["actual"]] == w["returned"], key
            if w.get("shape") == "clock":
                assert datetime.fromisoformat(r["actual"]).utcoffset() == timedelta(0)
            if w.get("shape") == "id":
                assert UUID(r["actual"]).version == 4
            records[key] = r
    assert records.keys() == want.keys() and len(records) == 64
    print(json.dumps(dict(python=sys.version.split()[0], fixtures=len(records), observations=records)))


def run(source, contracts, out):
    out.mkdir(exist_ok=True, parents=True)
    for version in ("3.11", "3.14"):
        image = subprocess.check_output(
            ["docker", "image", "inspect", "--format", "{{.Id}}", "python:" + version + "-slim"], text=True
        ).strip()
        cmd = [
            "docker",
            "run",
            "--rm",
            "--network=none",
            "--pull=never",
            "--read-only",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--tmpfs",
            "/tmp:size=64m,mode=1777",
            "--user=65534:65534",
        ]
        for path, dest in [
            (source / "sample", "/samples/task-tracker"),
            (source, "/review"),
            (contracts, "/approved"),
            (Path(__file__).resolve(), "/verify.py"),
        ]:
            cmd.extend(["--mount", f"type=bind,src={path},dst={dest},readonly"])
        for key, script in [
            ("fixtures", "/verify.py"),
            ("approved", "/approved/replay-approved.py"),
            ("parallel", "/approved/concurrent-paths.py"),
        ]:
            raw = subprocess.check_output([*cmd, image, "python", "-I", "-B", script], timeout=90)
            result = json.loads(raw)
            (out / f"{version}-{key}.json").write_bytes(raw)
            print(
                version,
                key,
                result.get("fixtures", result.get("scenarios", len(result.get("cases", {})))),
                result.get("operations", ""),
                flush=True,
            )


if __name__ == "__main__":
    if len(sys.argv) == 1:
        fixtures(Path("/review"))
    else:
        run(*(Path(p).resolve() for p in sys.argv[1:]))
