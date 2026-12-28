"""Controlled copies of the actual Harness run. No edits to the source receipts."""
import json
import shutil
from tempfile import TemporaryDirectory
from pathlib import Path
from run_check import DATA, run


def probe(action):
    with TemporaryDirectory() as directory:
        root = Path(directory) / "copy"
        shutil.copytree(DATA, root)
        manifest = root / "run.json"
        data = json.loads(manifest.read_bytes())
        batches = data["suites"]
        first, second = batches[1:3]
        line = first["skipped"][0]
        path = root / first["log"]
        text = path.read_text("utf-8")
        if action == "erase":
            for suite in batches:
                suite["skipped"] = []
        elif action == "swap":
            first["skipped"], second["skipped"] = second["skipped"], first["skipped"]
        elif action == "footer":
            path.write_text(text.replace("OK (skipped=1)", "OK"), "utf-8")
        elif action == "offset":
            path.write_text(text.replace("OK (skipped=1)", "OK"), "utf-8")
            other = root / second["log"]
            other.write_text(other.read_text("utf-8").replace("OK (skipped=1)", "OK (skipped=2)"), "utf-8")
        elif action == "reason":
            first["skipped"][0] = line.replace("POSIX permissions", "changed reason")
        elif action in ("reverse", "multi"):
            ok = next(row for row in text.splitlines() if row.startswith("test_") and row.endswith(" ... ok"))
            added = ok[:-2] + "skipped 'controlled second omission'"
            text = text.replace(ok, added).replace("OK (skipped=1)", "OK (skipped=2)")
            path.write_text(text, "utf-8")
            first["skipped"] = sorted([line, added], key=text.index, reverse=action == "reverse")
        elif action == "line":
            path.write_text(text.replace(line, line.split(" ... ")[0] + " ... ok"), "utf-8")
        elif action == "original":
            return run(root)
        elif action == "zero":
            for suite in (first, second):
                path = root / suite["log"]
                row = suite["skipped"].pop()
                text = path.read_text("utf-8")
                path.write_text(text.replace(row, row.split(" ... ")[0] + " ... ok")
                                .replace("OK (skipped=1)", "OK"), "utf-8")
        else:
            raise ValueError(action)
        manifest.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8")
        return run(root)


if __name__ == "__main__":
    counts = dict(erase=0, swap=2, footer=2, line=2, offset=2, reason=2, reverse=3, multi=3, original=2, zero=0)
    for action, skipped in counts.items():
        result = probe(action)
        expected = f"PASS automated receipt consistency | {367-skipped} passed, {skipped} skipped |"
        if result.returncode != 0 or not result.stdout.startswith(expected):
            raise AssertionError((action, result.stdout, result.stderr))
        print(action, "exit", result.returncode, "counts (passed, omitted)", (367 - skipped, skipped))
    print("Verified 10 baseline observations")
