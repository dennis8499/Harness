"""Accept only the known initial failure, with every control passing."""
import importlib.util
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path("skills/harness/scripts").resolve()))
spec = importlib.util.spec_from_file_location("initial", Path(__file__).with_name("test_empty_decisions.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(module))
if (result.errors or result.skipped or result.testsRun != 4 or
        [test._testMethodName for test, _ in result.failures] != ["test_replacement"] or
        "decisions 不可空白" not in result.failures[0][1]):
    raise SystemExit("unexpected baseline")
print("Measured 4 cases with one empty-list regression")
