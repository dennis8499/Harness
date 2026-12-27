"""Confirm all four affected inputs fail at the expected assertions before editing."""
import importlib.util
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path("skills/harness/scripts").resolve()))
spec = importlib.util.spec_from_file_location("initial", Path(__file__).with_name("test_chinese_instruction.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(module))
expected = {"test_request": "object-first request lost", "test_reply": "repair reply lost",
            "test_planning_target": "planning target authorized", "test_quoted_target": "quoted target authorized"}
observed = {case._testMethodName: details for case, details in result.failures}
if (result.errors or result.skipped or result.testsRun != 7 or expected.keys() != observed.keys() or
        any(message not in observed[name] for name, message in expected.items())):
    raise SystemExit("unexpected baseline")
print("Measured 7 cases with four instruction regressions")
