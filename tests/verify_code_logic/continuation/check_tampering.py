"""Demonstrate that corrupted copies are rejected, including six cases with new checksums."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import tempfile


audit = runpy.run_path(str(Path(__file__).with_name("verify_bundle.py")))["audit"]


def replace_cell(path, field, value, *, code=None):
    with path.open("r", newline="", encoding="utf-8-sig") as stream:
        rows = list(csv.reader(stream))
    row = next(r for r in rows[1:] if code is None or r[0] == code)
    pos = rows[0].index(field)
    row[pos] = value if value is not None else ("missing" if row[pos] == "PASS" else "PASS")
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        csv.writer(stream, lineterminator="\n").writerows(rows)


def damage(copy, case):
    if case == "digest":
        with (copy/"targets.csv").open("ab") as stream:
            stream.write(b"\n")
    elif case == "missing":
        (copy/"calls.zip").unlink()
    elif case == "decision":
        path = copy/"decisions.json"
        data = json.loads(path.read_bytes())
        data["name"]["state"] = "MATCH"
        path.write_text(json.dumps(data), encoding="utf8")
    elif case == "gate":
        replace_cell(copy/"gates.csv", "執行隔離環境", None)
    elif case == "truncated":
        path = copy/"native.csv"
        path.write_bytes(b"".join(path.read_bytes().splitlines(keepends=True)[:-1]))
    elif case == "live":
        replace_cell(copy/"benchmark.csv", "判定", "PASS", code="AI01-1")
    elif case == "trace":
        replace_cell(copy/"regressions.csv", "重放進入", "0")
    elif case == "timeout":
        replace_cell(copy/"timeouts.csv", "第二次觀測雜湊", "bad")
    else:
        raise ValueError(case)


def repack(folder):
    path = folder/"manifest.json"
    data = json.loads(path.read_bytes())
    for name in data["files"]:
        data["files"][name] = hashlib.sha256((folder/name).read_bytes()).hexdigest()
    path.write_text(json.dumps(data, sort_keys=True), encoding="utf8")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(source, anchor):
    expected = {"digest": "checksum mismatch", "missing": "artifact set",
                "decision": "unapproved rule", "gate": "omitted execution regression",
                "truncated": "native coverage", "live": "benchmark result",
                "trace": "traces ", "timeout": "server observations"}
    audit(source, anchor)
    rejected = {}
    for case, reason in expected.items():
        with tempfile.TemporaryDirectory(prefix="verify-evidence-") as scratch:
            folder = Path(scratch)/"copy"
            shutil.copytree(source, folder)
            damage(folder, case)
            test_anchor = anchor if case in {"digest", "missing"} else repack(folder)
            try:
                audit(folder, test_anchor)
            except ValueError as error:
                if not str(error).startswith(reason):
                    raise
                rejected[case] = str(error)
            else:
                raise AssertionError("accepted altered evidence " + case)
    audit(source, anchor)
    return rejected


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--anchor", required=True)
    args = cli.parse_args()
    print(json.dumps(check(args.directory, args.anchor)))
