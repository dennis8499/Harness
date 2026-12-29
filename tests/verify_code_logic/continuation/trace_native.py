"""Run named unittest modules and record in-process calls for the exact supplied source copy."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import unittest
from collections import defaultdict
from functools import lru_cache


def collect(directory, out, names):
    directory = directory.resolve(strict=True)
    if out.exists() or out.resolve().is_relative_to(directory):
        raise ValueError("write to a fresh file outside the source")
    sys.path.insert(0, str(directory / "tests"))
    monitor = sys.monitoring
    tool = monitor.PROFILER_ID
    calls = defaultdict(lambda: [0, 0])
    outcomes = {}
    active = None
    sources = {p.resolve(): hashlib.sha256(p.read_bytes()).hexdigest()
               for p in directory.rglob("*.py") if p.is_file()}

    @lru_cache(None)
    def key(filename):
        if not os.path.isabs(filename):
            return None
        path = Path(filename)
        return path.relative_to(directory).as_posix() if path in sources else None

    def record(code, index):
        path = key(code.co_filename)
        if path is None:
            return monitor.DISABLE
        if active is not None:
            calls[(active, path, code.co_firstlineno, code.co_name)][index] += 1

    class Results(unittest.TextTestResult):
        def startTest(self, test):
            nonlocal active
            active = test.id()
            super().startTest(test)

        def stopTest(self, test):
            nonlocal active
            outcomes[test.id()] = self.getDescription(test)
            active = None
            super().stopTest(test)

    suite = unittest.defaultTestLoader.loadTestsFromNames(names)
    monitor.use_tool_id(tool, "case-observer")
    monitor.register_callback(tool, monitor.events.PY_START, lambda code, offset: record(code, 0))
    monitor.register_callback(tool, monitor.events.PY_RETURN, lambda code, offset, value: record(code, 1))
    monitor.set_events(tool, monitor.events.PY_START | monitor.events.PY_RETURN)
    try:
        result = unittest.TextTestRunner(resultclass=Results, verbosity=2).run(suite)
    finally:
        monitor.set_events(tool, 0)
        monitor.free_tool_id(tool)
    if any(not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != digest
           for p, digest in sources.items()):
        raise RuntimeError("source drift")
    failures = {t.id() for t, _ in result.errors + result.failures + result.expectedFailures + result.skipped}
    failures.update(t.id() for t in result.unexpectedSuccesses)
    data = dict(modules=names, tested=result.testsRun, success=result.wasSuccessful(),
                excluded=sorted(failures), passed=sorted(set(outcomes) - failures),
                sources={p.relative_to(directory).as_posix(): h for p, h in sources.items()},
                records=[[*k, *v] for k, v in sorted(calls.items())])
    with out.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(data, stream, ensure_ascii=False, separators=(",", ":"))
        stream.write("\n")
    return 0 if result.wasSuccessful() and result.testsRun else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("names", nargs="+")
    args = parser.parse_args()
    raise SystemExit(collect(args.directory, args.out, args.names))
