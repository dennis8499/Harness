"""Recheck CASE-03/09 using a reconstructed original direct fee(1)."""
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

scripts = Path(__file__).resolve().parents[4] / "skills/verify-code-logic/scripts"
# Both tools have a report module. Isolate their imports in a combined discovery run.
with patch.dict(sys.modules), patch.object(sys, "path", [str(scripts), *sys.path]):
    import targeted
    import workflow_cycle


class DirectWitness(unittest.TestCase):
    def test_requires_direct_observation(self):
        rules = [dict(text="fee", expect="n")]
        funcs = dict(f=dict(lang="py", name="fee", path="app.py", owner="", inputs=["n"],
                            rules=rules, target_key="fee-v1"))
        witness = dict(target="app.py::fee", linked=False, args=[1], actual=3, expected=1,
                       rules=rules, checks=[dict(expected=1)])
        old = dict(args=[1], actual=3, checks=[dict(expected=1, match=False)], confirmed=True)
        targeted.restore_sample(funcs, {"f": dict(samples=[old])}, witness, False)
        direct = dict(args=[1], actual=1, checks=[dict(expected=1, match=True)])

        def matched(samples):
            return workflow_cycle.matched(witness, funcs, {"f": dict(samples=samples)}, [])

        for extra in (dict(source="app.py::total/0"), dict(stage="encode"),
                      dict(unverified="missing dependency"), dict(conflict=True)):
            with self.subTest(extra=extra):
                other = dict(direct, **extra)
                self.assertFalse(matched([other]))
                self.assertTrue(matched([other, direct]))
        self.assertFalse(matched([]))
        self.assertTrue(matched([direct]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
