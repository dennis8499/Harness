"""Materialize fixed tests and disposable single edits. Never import either product into the judge."""
from pathlib import Path
import shutil
import json

from oracle import HERE, SPEC, expected, require, wire

ROOT = HERE.parents[1]
HV = ROOT/"skills/harness"
VV = ROOT/"skills/verify-code-logic"
BOX = "def cartons(n):\n    return (n + 6) // 7\n"
# These are source edits only. Detection criteria are computed independently by oracle.py.
SUBJECTS = {
    "crate": ("crate.py", "cartons", None),
    "receive": ("stock.py", "receive", "assets/retry/stock.py"),
    "move": ("movement.py", "transfer", "assets/model-template.py"),
    "decision": ("runtime_evidence.py", "case_result", "scripts/runtime_evidence.py"),
}
CHANGES = {
    "floor_box": ("(n + 6) // 7", "n // 7"),
    "over_box": ("(n + 6) // 7", "1 + n // 7"),
    "spike_box": ("(n + 6) // 7", "(n + 6) // 7 - int(n == 97)"),
    "repeat_receipt": ("if tx in seen:", "if False:"),
    "merge_receipt": ("if tx in seen:", "if seen:"),
    "strict_balance": ("if n > a:", "if n >= a:"),
    "lost_credit": ("return [a - n, b + n]", "return [a - n, b]"),
    "allow_missing": ('("FAILED", "UNVERIFIED")', '("FAILED",)'),
}
EXTRA = {"no_rule": "spike_box", "no_product": "crate"}


def write(p, s):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding="utf8", newline="\n")


def save(path, data):
    write(path, wire(data)+"\n")


def names():
    return {v: g for g, vs in SPEC["variants"].items() for v in vs}


def build_subject(folder):
    folder.mkdir(parents=True, exist_ok=False)
    routes = {}
    for name, group in names().items():
        filename, symbol, source = SUBJECTS[group]
        data = (HV/source).read_bytes() if source else BOX.encode()
        if name != group:
            old, new = (s.encode() for s in CHANGES[name])
            require(data.count(old) == 1, "mutation site drift "+name)
            data = data.replace(old,new)
            filename = name+".py"
        (folder/filename).write_bytes(data)
        routes[name] = [filename,symbol]
    for file in ("reconcile.py",):
        shutil.copyfile(HV/"scripts"/file,folder/file)
    return routes


def model(name, group):
    head, contract, body = {
        "crate": ("n: int) -> int", "pre: 0 <= n <= 127\n    post: 0 <= __return__ and 7*__return__ >= n and 7*(__return__-1) < n",
                  "return (n + 6) // 7"),
        "receive": ("s: int, n: int, u: int, v: int) -> list[int]",
                    "pre: s >= 0 and n > 0\n    post: __return__[0] == s + n * __return__[1]\n    post: __return__[1] == (1 if u == v else 2)",
                    "return [s+n, 1] if u == v else [s+n+n, 2]"),
        "move": ("a: int, b: int, n: int) -> list[int]",
                 "pre: a >= 0 and b >= 0 and n > 0\n    post: sum(__return__) == a + b\n    post: __return__ == ([a,b] if n > a else [a-n,b+n])",
                 "q = 0 if n > a else n\n    return [a-q, b+q]"),
        "decision": ("a: str, b: str, x: str, y: str) -> str",
                     'pre: a in ("Passed","Failed") and b in ("Passed","Failed")\n    pre: x in ("PASS","FAILED","UNVERIFIED") and y in ("PASS","FAILED","UNVERIFIED")\n    post: (__return__ == "PASS") == (a == b == "Passed" and x == y == "PASS")\n    post: (__return__ == "FAILED") == (a != "Passed" or b != "Passed" or x == "FAILED" or y == "FAILED")',
                     'if a != "Passed" or b != "Passed" or x == "FAILED" or y == "FAILED":\n        return "FAILED"\n    return "PASS" if x == y == "PASS" else "UNVERIFIED"')
    }[group]
    return f'def {name}({head}:\n    """\n    {contract}\n    """\n    {body}\n\n'


def build(folder):
    product, checks = folder/"product", folder/"checks"
    routes = build_subject(product)
    for name,target in EXTRA.items():
        routes[name] = routes[target]
    save(product/"routes.json",routes)
    write(product/"criteria.md", "\n".join(v[0] for v in SPEC["criteria"].values()))
    write(product/"test_cartons.py","from crate import cartons\n\ndef test_count():\n    assert cartons(7) == 1\n")
    shutil.copyfile(HV/"assets/retry/test_stock.py",product/"test_stock.py")
    shutil.copyfile(HV/"tests/test_feature_map.py",product/"test_feature_map.py")
    tests = {
        "crate":[dict(path="test_cartons.py",quote="assert cartons(7) == 1")],
        "receive":[dict(path="test_stock.py",quote="self.assertEqual(self.submit(1, "+n) for n in ("1)", "2)")],
        "move":[],
        "decision":[dict(path="test_feature_map.py",quote='self.assertEqual(runtime_evidence.case_result(result["case_results"]["CASE-01"]')],
    }
    ledger = dict(version=1, rules=[], checks=[], adapters={"invoke":dict(argv=["{python}","-I","-B","-X","utf8","invoke.py"])})
    inputs = expected()
    props = (HERE/"models.py.txt").read_text("utf8")
    pure = ""
    for name,(file,symbol) in routes.items():
        group = names()[EXTRA.get(name,name)]
        rule = dict(id="rule_"+name,kind="business",text=SPEC["criteria"][group][0])
        if name != "no_rule":
            rule["basis"] = dict(path="criteria.md", quote=rule["text"])
        ledger["rules"].append(rule)
        item = dict(id=name,rule=rule["id"], sources=[dict(path=file,quote="def "+symbol+"(")],
                    tests=tests[group] if name == group else [],
                    cases=[dict(args=c["args"],expect=c["expect"]) for c in inputs[group]])
        if name != "no_product":
            item["adapter"] = "invoke"
        ledger["checks"].append(item)
        pure += model(name,group)
        for key in ("inputs", "constraints","expected"):
            props += f"\n{key}_{name} = {key}_ref_{group}\n"
    save(checks/"ledger.json",ledger)
    write(checks/"model.py",pure)
    write(checks/"properties.py",props)
    (checks/"support").mkdir()
    shutil.copyfile(HERE/"adapters/invoke.py", checks/"support/invoke.py")
    return product,checks
