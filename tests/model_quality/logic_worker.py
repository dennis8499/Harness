"""Run verify-code-logic in a separate interpreter (both skills have a module named engines)."""
from __future__ import annotations

import json
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
V = ROOT/"skills/verify-code-logic"
sys.path.insert(0, str(V/"scripts"))
from catalog import inspect_tree, read
from executor import IMAGES
from logic import diagnose
from product import ISOLATION, observe

FEE_MODEL = '''def fee(n: int) -> int:
    """
    pre: 0 <= n <= 1000
    post: __return__ == (n - 10 if n >= 100 else n)
    """
    import subject
    return subject.fee(n)
'''
FEE_PROPERTIES = '''from hypothesis import strategies as st
from z3 import Int, If, And

def expected_fee(n):
    return n - 10 * int(n >= 100)

def inputs_fee():
    return st.tuples(st.integers(0, 1000))

def constraints_fee():
    n = Int("n")
    return {"discount": (And(n >= 100, n <= 1000), n-If(n>99,10,0) == n-10, [n])}
'''
FEE_BRIDGE = '''import json, sys, price
print(json.dumps([dict(id=c["id"],actual=price.fee(*c["args"])) for c in json.load(sys.stdin)["cases"]]))
'''


def adapt_model(folder, name):
    # The shipped demo starts warehouse c at zero. The blind test permits c=0..100.
    # Adapt the *copy of the formal model* for both variants, never the C# product.
    path = folder/"model.py"
    code = path.read_text("utf8")
    edits = {
        "transfer": [
            ('opening["pcs"]["b"], units', 'opening["pcs"]["b"], opening["pcs"]["c"], units'),
            ("def transfer(a: int, b: int, n: int)", "def transfer(a: int, b: int, c: int, n: int)"),
            ("pre: a >= 0 and b >= 0 and n > 0",
             'pre: a >= 0 and b >= 0 and c >= 0 and n > 0\n    post: __return__["balances"]["pcs"]["c"] == c'),
            ('"b": b, "c": 0', '"b": b, "c": c'),
        ],
        "profile": [("0 <= size <= 101", "0 <= size <= 110")],
    }
    for old, new in edits.get(name, []):
        if code.count(old) != 1:
            raise ValueError(f"演練模型已變更 {name}")
        code = code.replace(old, new)
    if name in edits:
        path.write_bytes(code.encode())


def prepare(folder, name):
    if name == "fee":
        (folder/"model.py").write_text(FEE_MODEL, encoding="utf8")
        (folder/"properties.py").write_text(FEE_PROPERTIES, encoding="utf8")
        (folder/"support/bridge.py").write_text(FEE_BRIDGE, encoding="utf8")
        check = dict(id="fee", adapter="python", python_source="price.py", tests=[],
                     cases=[dict(args=[99], expect=99), dict(args=[100], expect=90)])
        rule = dict(kind="business", basis={"quote": "滿 100 元扣 10 元"})
    else:
        adapt_model(folder, name)
        demo = read(folder/"ledger.json")
        check = next(c for c in demo["checks"] if c["id"] == name)
        rule = next(r for r in demo["rules"] if r["id"] == check["rule"])
    return check, rule, read(folder/"ledger.json")["adapters"]


def run(root, folder, name, probes):
    # The corresponding byte-identical demo function is supplied in stock.py along
    # with its sibling: the original test module explicitly imports both functions.
    check, rule, adapters = prepare(folder, name)
    adapter = adapters[check["adapter"]]
    image = IMAGES[{"dotnet": "cs", "node": "js", "python": "py"}[check["adapter"]]]
    index = inspect_tree(root)
    for test in check.get("tests", []):
        body = (root/test["path"]).read_text("utf8").splitlines()
        test["line"], = [n for n, s in enumerate(body, 1) if test["quote"] in s]
    ISOLATION.set("docker")
    rows = [dict(args=p) for p in probes]
    outputs = [observe(root, index, folder, adapter, check, rows, 120) for _ in range(2)]
    check["probes"] = probes
    result = diagnose(root, index, folder, rule, check, adapters, dict(python=sys.executable),
                      SimpleNamespace(timeout=120, examples=24))
    if any(v.get("status") == "UNVERIFIED" for v in result["engines"].values()):
        raise ValueError(result["engines"])
    if not result["samples"] or not all("actual" in s for s in result["samples"]):
        raise ValueError(result["notes"])
    return dict(image=image, runs=outputs, states=result["states"], engines=result["engines"],
                examples=len(result["samples"]), notes=result["notes"])


if __name__ == "__main__":
    request = json.load(sys.stdin)
    result = run(Path.cwd()/"project", Path.cwd()/"checks", request["name"], request["probes"])
    print(json.dumps(result, ensure_ascii=False))
