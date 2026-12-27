"""Record the exact failures in the unmodified CLI, rejecting errors and skipped cases."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
suite = unittest.defaultTestLoader.loadTestsFromName("test_cli_review")
result = unittest.TextTestRunner(verbosity=2).run(suite)
expected = {"test_hold", "test_qualified", "test_review_and_fix", "test_markdown", "test_change"}
if (result.errors or result.skipped or result.testsRun != 7
        or {test._testMethodName for test, _ in result.failures} != expected):
    raise SystemExit("Unexpected CLI baseline")
print("Measured 7 cases with 5 expected regressions")
