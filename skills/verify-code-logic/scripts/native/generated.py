"""Run with python -I -B generated_tests.py --scripts <skill/scripts> --root <product>."""

import argparse
from pathlib import Path
import sys
import unittest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scripts", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--executor", choices=["docker", "local"], default="docker")
    args = parser.parse_args()
    sys.path.insert(0, str(args.scripts.resolve(strict=True)))
    from catalog import inspect_tree, read, require
    from executor import ENVIRONMENT, run_cases
    from environment import plan
    from measure import compare

    base = Path(__file__).resolve().parent
    data = read(base / "generated.json")
    root = args.root.resolve(strict=True)
    index = inspect_tree(root)
    ENVIRONMENT.set(plan(root, index))
    funcs = read(base / "functions.json")
    tests = data["cases"]
    require(tests, "沒有具獨立預期的直接案例")

    class Generated(unittest.TestCase):
        def runTest(self):
            for lang in sorted(set(funcs[r["id"]]["lang"] for r in tests)):
                group = {
                    (r.get("sample_key") or r["id"] + "/" + str(i)): r
                    for i, r in enumerate(tests)
                    if funcs[r["id"]]["lang"] == lang
                }
                keys = list(group)
                for at in range(0, len(keys), 125):
                    batch = {k: group[k]["args"] for k in keys[at : at + 125]}
                    rows = run_cases(
                        root,
                        index,
                        funcs,
                        batch,
                        lang,
                        args.executor,
                        90,
                        False,
                        case_timeout=data["case_timeout"] if args.executor == "docker" else 0,
                    )
                    for key, row in rows.items():
                        case = group[key]
                        with self.subTest(key=key, args=case["args"]):
                            self.assertNotIn(row.get("stage"), ("import", "constructor", "encode"))
                            self.assertNotEqual(row.get("error"), "VLC_CASE_TIMEOUT")
                            checks = compare(funcs[case["id"]], row)
                            self.assertEqual([r["rule"] for r in checks], case["rules"])
                            self.assertTrue(
                                all(r["match"] for r in checks)
                                and not row.get("unverified")
                                and not row.get("conflict"),
                                checks,
                            )

    return int(not unittest.TextTestRunner().run(Generated()).wasSuccessful())


if __name__ == "__main__":
    raise SystemExit(main())
