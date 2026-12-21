"""Replay the packaged, synthetic product examples without installing a Skill."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sqlite3
import tempfile
from zipfile import ZipFile

DIST = Path(__file__).resolve().parents[1] / "dist"
VERSION = json.loads((DIST.parent/"vscode-extension/package.json").read_bytes())["version"]


def member(update, schema, name):
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(schema)
        original = db.total_changes
        status, body = update(db, 1, {"displayName": name})
        changes = db.total_changes - original
        records = dict(db.execute("SELECT id, display_name FROM members"))
        assert not db.in_transaction and records[2] == "小美"
        return dict(status=status, body=body, writes=changes, stored=records[1])


def replay():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    archive = DIST/f"harness-example-{VERSION}.zip"
    digest = sha256(archive.read_bytes()).hexdigest()
    assert f"{digest}  {archive.name}" in (DIST / "SHA256SUMS.txt").read_text("ascii").splitlines()
    rows = []
    with tempfile.TemporaryDirectory(prefix="harness-replay-") as folder, ZipFile(archive) as z:
        # Execute only the three reviewed example modules. Use fresh databases per observation.
        def module(path):
            return runpy.run_path(z.extract(path, folder))

        before = "member/.harness/specs/member-demo/sample/"
        after = "solutions/member/"
        samples = {
            key: (module(prefix+"member.py")["update_profile"], z.read(prefix+"schema.sql").decode("utf-8"))
            for key, prefix in (("original", before), ("solution", after))
        }
        for key, name in (("CASE-01", "林"), ("CASE-06", ""), ("CASE-14", " "),
                          ("CASE-15", "　"), ("CASE-16", " 林 "), ("CASE-19", " 　")):
            row = dict(case=key, value=name, codepoints=[f"U+{ord(c):04X}" for c in name])
            for label, (update, schema) in samples.items():
                actual = member(update, schema, name)
                valid = key in (("CASE-01", "CASE-14", "CASE-15", "CASE-16", "CASE-19")
                                if label == "original" else ("CASE-01", "CASE-16"))
                expected = (dict(status=200, body=name, writes=1, stored=name) if valid else
                            dict(status=422, body="INVALID_NAME", writes=0, stored="小明"))
                assert actual == expected, (key, label, actual, expected)
                row[label] = actual
            rows.append(row)
        receive = module("solutions/retry/stock.py")["receive"]
        retry = [dict(input=[5, 3, 1, second], actual=receive(5, 3, 1, second)) for second in (1, 2)]
        assert [row["actual"] for row in retry] == [[8, 1], [11, 2]]
    return dict(archive=archive.name, member=rows, retry=retry)


if __name__ == "__main__":
    print(json.dumps(replay(), ensure_ascii=False, indent=2))
