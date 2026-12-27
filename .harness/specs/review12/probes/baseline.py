"""Run draft regression tests against the unchanged checkout, in separate interpreters."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import unittest

base = Path(__file__).resolve().parent
groups = {"gate": ("test_evidence_gate.py", "skills/harness/scripts", 4),
          "flow": ("test_evidence_flow.py", "tests/verify_code_logic", 9)}
if len(sys.argv) == 1:
    for group in groups:
        subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", __file__, group], check=True)
    print("Measured 13 cases with 12 expected regressions")
else:
    file, path, n = groups[sys.argv[1]]
    sys.path.insert(0, str(Path(path).resolve()))
    spec = importlib.util.spec_from_file_location("draft", base / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    tests = unittest.defaultTestLoader.loadTestsFromModule(module)
    result = unittest.TextTestRunner(verbosity=2).run(tests)
    expected = {name for case in (getattr(module, "GateEvidence", None),getattr(module,"EvidenceFlow",None))
                if case for name in unittest.defaultTestLoader.getTestCaseNames(case) if name != "test_direct"}
    if (result.errors or result.skipped or result.testsRun != n or
        {case._testMethodName for case,_ in result.failures} != expected):
        raise SystemExit("unexpected baseline")
