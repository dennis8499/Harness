"""Reclassify archived synthetic Git inputs on the current Wiki checkout, in an offline container."""

from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/verify-code-logic/scripts"))
from catalog import inspect_tree, read, save, signature
from contracts import discover
from flow import parse_files
from measure import run_batch


def main(root, archive, out):
    source = archive / "full" / read(archive / "latest-full.json")["id"]
    historical = read(source / "counterexamples.json")
    assert len(historical) == 5
    index = inspect_tree(root)
    funcs, _ = parse_files(index, root, include_modules=True)
    discover(root, index, funcs, {})
    batch = {}
    for sample in historical:
        [key] = [k for k, f in funcs.items() if f["name"] == sample["name"] and f["path"] == sample["source"]]
        assert funcs[key]["name"] in {
            "git_blob",
            "identity",
            "_repository_from_git",
            "_release_target_commit",
        }
        args = sample["args"]
        assert args and "tree" in args[0] and len(args) == len(funcs[key]["p"])
        batch[key + "/" + signature(args)[:20]] = args
    rows = run_batch((root, index, funcs, dict(executor="docker", timeout=120)), batch, "py")
    reasons = Counter(x.get("unverified") for x in rows.values())
    print(dict(reasons))
    save(out, dict(revision=index["revision"], functions=len({s["name"] for s in historical}), samples=rows))
    assert index == inspect_tree(root)
    assert len(rows) == 5 and all(
        "missing executable git" in (r.get("unverified") or "") and not r.get("confirmed")
        for r in rows.values()
    )


if __name__ == "__main__":
    main(*(Path(p).resolve() for p in sys.argv[1:]))
