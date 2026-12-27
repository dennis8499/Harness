"""Verify a complete baseline with the exact set of named regression failures."""
from pathlib import Path
import subprocess
import sys
import unittest

groups = {
    "test_grant_history": ("skills/harness/tests", ["hold", "plan", "removed", "qualifiers"]),
    "test_verification_history": ("tests/verify_code_logic", [
        "pending", "lazy", "encode", "ignored", "mapping", "legacy",
        "nested", "keywords", "support", "same_line"]),
}
if len(sys.argv) == 1:
    for name in groups:
        subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", __file__, name], check=True)
    print("Measured 15 cases with 14 expected regressions")
else:
    name = sys.argv[1]
    path, failures = groups[name]
    sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(path).resolve())]
    suite = unittest.defaultTestLoader.loadTestsFromName(name)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if (result.errors or result.skipped or result.testsRun != len(failures) + (name == "test_grant_history")
            or {t._testMethodName for t, _ in result.failures} != {"test_" + s for s in failures}):
        raise SystemExit("Unexpected baseline")
