"""Accept a reviewed project snapshot and archived native artifacts, never the previous verdict."""

from pathlib import Path
import sys
import sqlite3
from contextlib import closing

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/verify-code-logic/scripts"))
from catalog import digest, inspect_tree, read, save, signature
from complete import init_db
from environment import plan
from executor import ENVIRONMENT
from ledger import same
from paths import SCHEMA, tasks
from measure import outcome, run_batch
from supplements import native


def main(root, archive, out):
    index = inspect_tree(root)
    bundle = archive / "bundle/manifest.json"
    original = Path(read(archive / "replay-toml.json")["report"]).parent
    prior = read(original / "inventory.json")
    assert prior["revision"] == index["revision"] and prior["files"] == index["files"]
    print("Excluded files (historical, current)", prior["skipped"], index["skipped"], flush=True)
    previous = read(original / "results.json")
    old = read(original / "functions.json")
    ENVIRONMENT.set(plan(root, index, dotnet_bundle=bundle))
    opts = dict(executor="docker", timeout=150, loop_bound=3, recursion_bound=3)
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(SCHEMA)
        init_db(root, index, db, opts, {}, None, {})
        funcs = tasks(db)
    selected = {
        ("RunSettings.cs", "Parse"): 2,
        ("Store.cs", "Open"): 13,
        ("GitLabClient.cs", "Normalize"): 19,
    }
    inputs, expected = {}, {}
    for (file, name), count in selected.items():
        [key] = [k for k, f in funcs.items() if f["path"].endswith("/" + file) and f["name"] == name]
        assert old[key]["path"] == funcs[key]["path"]
        samples = [
            s
            for s in previous[key]["samples"]
            if ("actual" in s or "exception" in s) and "unverified" not in s and "source" not in s
        ]
        assert len(samples) == count, (file, len(samples))
        for s in samples:
            k = key + "/" + signature(s["args"])[:20]
            inputs[k] = s["args"]
            expected[k] = s
    assert len(inputs) == 34
    actual = run_batch((root, index, funcs, opts), inputs, "cs")
    save(out / "observations.json", actual)
    for key, s in expected.items():
        r = actual[key]
        assert not r.get("unverified") and same(outcome(r), outcome(s)) and same(r["trace"], s["trace"]), (
            key,
            r,
        )
    print("Replayed", len(actual), "original/trace pairs", flush=True)
    wpf = archive / "wpf-branches"
    merged = wpf / read(wpf / "latest-report.json")["run"] / "merged.cobertura.xml"
    summary = read(merged.parent / "branch-summary.json")
    assert summary["revision"] == index["revision"]
    files = [merged]
    paths = {}
    from xml.etree import ElementTree

    for group in summary["targeted"]:
        path = wpf / group["cobertura"]
        run = path.relative_to(wpf).parts[0]
        assert read(wpf / run / "sources.json") == read(merged.parent / "sources.json")
        files.extend([path, wpf / run / group["group"] / "results/windows-wpf.trx"])
    for xml in files:
        if xml.suffix != ".xml":
            continue
        for c in ElementTree.parse(xml).findall(".//class"):
            f = Path(c.attrib["filename"])
            if f.name == "LibraryImports.g.cs":
                paths[f.as_posix()] = f.name
            else:
                [name] = [k for k in index["files"] if f.as_posix().endswith("/" + k)]
                assert (
                    f.resolve().is_relative_to(wpf)
                    and digest(f.read_bytes()) == index["files"][name]["sha256"]
                )
    raw = native(
        dict(
            name="WPF",
            paths=paths,
            files={p.relative_to(wpf).as_posix(): digest(p.read_bytes()) for p in files},
            revision=index["revision"],
        ),
        wpf,
        index,
    )
    assert inspect_tree(root) == index
    print(raw["summary"])
    save(out / "recheck.json", dict(revision=index["revision"], pairs=len(actual), native=raw))


if __name__ == "__main__":
    main(*(Path(p).resolve() for p in sys.argv[1:]))
