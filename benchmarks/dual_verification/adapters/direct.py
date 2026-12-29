"""Second execution route. Import by filename, independent of VCL and its adapter."""
import importlib.util
import json
from pathlib import Path
import sys


base = Path(__file__).resolve().parent
sys.path.insert(0, str(base))
inputs = json.load(sys.stdin)
responses = {}
for name, (file, symbol, arguments) in inputs.items():
    spec = importlib.util.spec_from_file_location(name, base / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    method = getattr(module, symbol)
    results = []
    for args in arguments:
        if symbol == "case_result":
            ids = ["checkout", "charge"]
            checks = dict(zip(ids, args[:2], strict=True))
            values = {key: [dict(result=code)] for key, code in zip(ids, args[2:], strict=True)}
            results.append(method(checks, values))
        else:
            results.append(method(*args))
    responses[name] = results
print(json.dumps(responses, allow_nan=False))
