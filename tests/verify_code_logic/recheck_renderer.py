"""Replay reviewed offline renderer probes on two immutable source snapshots."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/verify-code-logic/scripts"))
from catalog import inspect_tree, read, save
from product import product_results
from ledger import same


def main(base, out):
    earlier = base / "20261226-renderer-seven-gaps-fixes/snapshot/shared/renderer"
    latest = base / "20261226-renderer-six-gaps-fixes"
    checks = latest / "checks"
    data = read(checks / "ledger.json")
    rules = {r["id"]: r for r in data["rules"]}
    for name, root in [("before", earlier), ("after", latest / "snapshot/shared/renderer")]:
        index = inspect_tree(root)
        diff = {}
        for check in data["checks"]:
            adapter = data["adapters"][check["adapter"]]
            assert adapter["argv"] == ["{python}", "launch_offline.py", "observe_six.py"]
            samples = [dict(args=s["args"], expected=s["expect"]) for s in check["cases"]]
            changes = product_results(root, index, checks, adapter, check, rules[check["rule"]], samples, 300)
            assert all(d["reproduced"] and same(d["actual"], d["repeat"]) for d in changes)
            diff[check["id"]] = len(changes)
            print(name, check["id"], len(changes), "/", len(samples), flush=True)
            save(out / name / (check["id"] + ".json"), dict(revision=index["revision"], samples=samples))
        assert inspect_tree(root) == index
        assert len(diff) == 6 and (all(diff.values()) if name == "before" else not any(diff.values())), diff


if __name__ == "__main__":
    main(*(Path(a).resolve() for a in sys.argv[1:]))
