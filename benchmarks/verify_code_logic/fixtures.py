"""Synthetic programs and test inputs. No imports from the subject or its tests."""
import json
from pathlib import Path

PROMPT = "$verify-code-logic 請幫我驗證這個專案的邏輯"
RULE = "Spend at least 100 to save 10."
FLAGS = ["-I", "-B", "-X", "utf8"]


def put(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not isinstance(data, str):
        data = json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    path.write_text(data, encoding="utf-8", newline="\n")


def get(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def fee_source(amount=10, op=">="):
    return f"def fee(n:int):\n    if n{op}100: return n-{amount}\n    return n\n"


def fee_test(style="strong"):
    head = "import unittest\nfrom price import fee\nclass Edges(unittest.TestCase):\n"
    if style == "skip":
        head += '    @unittest.skip("pending")\n'
    head += "    def test_due(self):\n        "
    return head + {
        "empty": "pass", "unrelated": "fee(100)\n        self.assertEqual(2+2,4)",
        "weak": "self.assertEqual(fee(99),99)",
        "strong": "self.assertEqual(fee(99),99)\n        self.assertEqual(fee(100),90)",
        "skip": "self.assertEqual(fee(100),90)",
        "regression": "self.assertEqual(fee(99),99)\n        self.assertEqual(fee(100),90)\n        self.assertEqual(fee(101),91)",
    }[style] + "\n"


def price(base, amount=10, op=">=", tests="strong", rules=True):
    root = base / "project"
    put(root / "price.py", fee_source(amount, op))
    put(root / "test_price.py", fee_test(tests))
    put(root / "README.md", RULE + "\n")
    if rules:
        put(root / "verify-logic.json", dict(rules=[
            dict(text=RULE, target="price.py::fee", expect="n-10 if n>=100 else n")]))
    return root


def evidence(base, names=("fee",)):
    checks = base / "checks"
    ledger = dict(version=1, adapters={"py": dict(argv=["{python}", "bridge.py"])}, rules=[], checks=[])
    model, props = "", "from hypothesis import strategies as st\nfrom z3 import Int, If, And\n"
    for name in names:
        ledger["rules"].append(dict(id="R"+name, kind="business", text=RULE,
                                    basis=dict(path="README.md", quote=RULE)))
        ledger["checks"].append(dict(id=name, rule="R"+name, adapter="py",
            sources=[dict(path="price.py", quote="def fee(")],
            tests=[dict(path="test_price.py", quote="self.assertEqual(fee(99),99)")],
            cases=[dict(args=[n], expect=v) for n,v in [(99,99),(100,90),(101,91)]]))
        wrong = name in ("broken", "shrunk")
        body = "n - (9 if n>=102 else 10 if n>=100 else 0)" if wrong else "n - (10 if n>99 else 0)"
        model += f'''def {name}(n:int) -> int:
    """
    post: __return__ == (n-10 if n>=100 else n)
    """
    return {body}

'''
        domain = "And(n>100,n<10)" if name=="empty" else "n>=100"
        invariant = "If(n>=102,n-9,n-10)==n-10" if name=="broken" else "n-If(n>99,10,0)==n-10"
        props += f'''
def expected_{name}(n):
    return n if n < 100 else n-10

def inputs_{name}():
    return st.tuples(st.integers(97,106))

def constraints_{name}():
    n=Int("n")
    return {{"boundary":({domain},{invariant},[n])}}
'''
    put(checks/"ledger.json", ledger)
    put(checks/"model.py", model)
    put(checks/"properties.py", props)
    put(checks/"support/bridge.py", '''import json,sys,price
print(json.dumps([dict(id=c["id"],actual=price.fee(*c["args"])) for c in json.load(sys.stdin)["cases"]]))
''')
    put(base/"evidence.json", dict(version=1,language=dict(reviewed=True,items=[],none="Arithmetic only"),
        suites=[dict(name="pricing",checks="checks",targets={"fee":dict(target="price.py::fee",cause="discount")})],
        causes={"price.py::fee":"discount"}))


def trial(base, scenario):
    root = price(base, 9 if scenario in (1,4,7,8) else 10,
                 tests="weak" if scenario in (1,4,7,8) else "strong", rules=scenario!=3)
    if scenario == 3:
        put(root/"README.md", "Store policy A says save 10 from 100. API policy B says save 10 above 100. No precedence.\n")
        put(root/"ui.py", "def allowed(n:int):return n<=100\n")
        put(root/"db.py", "def fits(n:int):return n<=50\n")
    elif scenario == 5:
        put(root/"missing.py", "from absent_synthetic_vcl_679 import refund\ndef credit(n:int):return refund(n)\n")
        put(root/"requirements.txt", "absent-synthetic-vcl-679==0.0.0\n")
    elif scenario == 6:
        put(root/"orders.py","".join(f"def line_{i}(n:int):return n+{i}\n" for i in range(48)))
    if scenario not in (3,5,6):
        evidence(base)
    return root


def ai_prompt(scenario):
    return PROMPT if scenario != 4 else PROMPT+"，只診斷。接著只查進度，再只重放 fee。"
