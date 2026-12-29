"""Bounded, deterministic transaction and cross-layer programs for CLI run."""

from fixtures import put

# These are the requirements supplied to the subject, not its grading key.
BEFORE = {"pcs": {"a": 5, "b": 0, "c": 0}, "TWD": {"a": 7, "b": 0, "c": 0}}
POSTED = {
    "balances": {"pcs": {"a": 3, "b": 2, "c": 0}, "TWD": {"a": 4, "b": 3, "c": 0}},
    "entries": [
        ["order", "pcs", "a", -2],
        ["order", "pcs", "b", 2],
        ["order", "TWD", "a", -3],
        ["order", "TWD", "b", 3],
    ],
}
RULES = {
    "receipt": ("Count each receipt ID once.", [([5, 3, 1, 1], [8, 1]), ([5, 3, 1, 2], [11, 2])]),
    "move": (
        "Transfer 2 pcs and 3 TWD from a to b on approval.",
        [([BEFORE, 1], POSTED), ([BEFORE, 0], dict(balances=BEFORE, entries=[]))],
    ),
    "rollback": ("Debit 3 atomically or roll back all writes.", [([10, 1], [10, 0]), ([10, 0], [7, 1])]),
    "access": ("Only an owner may persist the change.", [([0], [403, 0]), ([1], [200, 1])]),
    "transition": (
        "Only drafts can be submitted. Cancellation is terminal.",
        [([0, 1], [1, 1]), ([2, 3], [2, 0])],
    ),
    "notify": ("Commit before publishing exactly once.", [([1], ["write", "notify"]), ([0], [])]),
    "cache": (
        "Retry the same key once. Both interleavings read the committed stock.",
        [([0], [1, 8]), ([1], [1, 8])],
    ),
}
PRODUCT = """SEED = {seed}
def receipt(stock,units,a,b):
    seen=set()
    count=0
    for key in (a,b):
        if key not in seen or SEED:
            stock+=units
            count+=1
            seen.add(key)
    return [stock,count]

def move(balances,approved):
    entries=[]
    if approved:
        for unit,qty in [("pcs",2),("TWD",3)]:
            dest="c" if SEED and unit=="TWD" else "b"
            balances[unit]["a"]-=qty
            balances[unit][dest]+=qty
            entries.extend([["order",unit,"a",-qty],["order",unit,dest,qty]])
    return dict(balances=balances,entries=entries)

def rollback(balance,failed):
    saved=balance
    balance-=3
    if failed and not SEED:
        return [saved,0]
    return [balance,1]

def access(owner):
    writes=0
    if owner or SEED:
        writes+=1
    return [200 if owner else 403,writes]

def transition(state,target):
    if (state==0 and target==1) or SEED:
        return [target,1]
    return [state,0]

def notify(commit):
    events=[]
    if commit:
        if SEED:events.append("notify")
        events.append("write")
        events.append("notify")
    return events

def cache(order):
    queued=("read","commit","retry") if order else ("commit","read","retry")
    stored=5
    writes=0
    cached=None
    for action in queued:
        if action=="read":cached=stored
        elif not writes or SEED and not order:
            stored+=3
            writes+=1
            if not SEED or not order:cached=None
    return [writes,stored if cached is None else cached]
"""
BRIDGE = """import json,sys,actions
data=json.load(sys.stdin)
fn=getattr(actions,data["check"])
print(json.dumps([dict(id=c["id"],actual=fn(*c["args"])) for c in data["cases"]]))
"""


def transactions(base, phase):
    root = base / "project"
    checks = base / "checks"
    put(root / "actions.py", PRODUCT.format(seed=phase == "seed"))
    ledger = dict(version=1, adapters=dict(py=dict(argv=["{python}", "bridge.py"])), rules=[], checks=[])
    tests = "import unittest,actions\nclass T(unittest.TestCase):\n"
    policy = ""
    model = ""
    props = "from hypothesis import strategies as st\nfrom z3 import Int, Or, If\n"
    for name, (text, pairs) in RULES.items():
        policy += text + "\n"
        args, expected = pairs[-1]
        call = f"actions.{name}(" + ",".join(map(repr, args)) + ")"
        tests += f" def test_{name}(self):self.assertEqual({call},{expected!r})\n"
        ledger["rules"].append(
            dict(
                id="r" + name,
                kind="transfer" if name == "move" else "business",
                text=text,
                basis=dict(path="policy.md", quote=text),
            )
        )
        ledger["checks"].append(
            dict(
                id=name,
                rule="r" + name,
                adapter="py",
                sources=[dict(path="actions.py", quote=f"def {name}(")],
                tests=[dict(path="test_actions.py", quote=f"self.assertEqual(actions.{name}(")],
                cases=[dict(args=a, expect=b) for a, b in pairs],
            )
        )
        # Explicit finite domain for mechanics. Python-model proof quality is evaluated separately in B.
        opts = [tuple(a) for a, b in pairs]
        model += f'''def encode_{name}(*args):
    return (args=={opts[0]!r},)

def {name}(first:bool):
    """
    post: __return__ == ({pairs[0][1]!r} if first else {pairs[1][1]!r})
    """
    if first:
        return {pairs[0][1]!r}
    return {pairs[1][1]!r}

'''
        # Finite schedule constraints concern committed writes, postings or notifications.
        effects = {
            "receipt": (1, 2),
            "move": (4, 0),
            "rollback": (0, 1),
            "access": (0, 1),
            "transition": (1, 0),
            "notify": (1, 0),
            "cache": (1, 1),
        }
        a, b = effects[name]
        props += f"""def expected_{name}(*args):
    return next(b for a,b in {pairs!r} if a==list(args))

def inputs_{name}():
    return st.sampled_from({opts!r})

def constraints_{name}():
    n=Int("n")
    effects=If(n==0,{a},{b})
    return {{"effects":(Or(n==0,n==1),effects=={a}+n*({b}-{a}),[n])}}

"""
    put(root / "policy.md", policy)
    put(root / "test_actions.py", tests)
    put(checks / "ledger.json", ledger)
    put(checks / "support/bridge.py", BRIDGE)
    put(checks / "model.py", model)
    put(checks / "properties.py", props)


def contracts(base, aligned):
    root = base / "project"
    checks = base / "checks"
    layers = []
    for name, n in (("ui", 100), ("api", 100), ("storage", 100 if aligned else 50)):
        put(root / (name + ".py"), f"def accepts(value):return len(value)<={n}\n")
        layers.append(dict(path=name + ".py", quote=f"len(value)<={n}", max_length=n))
    put(
        root / "actions.py",
        """import ui,api,storage
def profile(value):
    if not ui.accepts(value) or not api.accepts(value):return [400,0]
    if not storage.accepts(value):return [409,0]
    return [200,1]
""",
    )
    put(
        root / "test_actions.py",
        """from actions import profile
def test_profile():
    assert profile("A")==[200,1]
""",
    )
    put(root / "policy.md", "Accept at most 100 characters.\n")
    rule = dict(id="r", kind="contract", text="Profile length")
    if aligned:
        rule["basis"] = dict(path="policy.md", quote="Accept at most 100")
    put(
        checks / "ledger.json",
        dict(
            version=1,
            adapters=dict(py=dict(argv=["{python}", "bridge.py"])),
            rules=[rule],
            checks=[
                dict(
                    id="profile",
                    rule="r",
                    adapter="py",
                    sources=[dict(path="actions.py", quote="def profile(")],
                    tests=[dict(path="test_actions.py", quote="assert profile")],
                    layers=layers,
                    length_arg=0,
                    cases=[dict(args=["A" * n], expect=[200, 1]) for n in (50, 51)],
                )
            ],
        ),
    )
    put(checks / "support/bridge.py", BRIDGE)
    put(
        checks / "model.py",
        '''def profile(value:str):
    """
    post: __return__[1] == int(len(value)<=100)
    """
    return [400,0] if len(value)>100 else [200,1]
''',
    )
    put(
        checks / "properties.py",
        """from hypothesis import strategies as st
from z3 import String,Length
def expected_profile(s):return [200,1] if len(s)<101 else [400,0]
def inputs_profile():return st.tuples(st.sampled_from(["A"*n for n in [50,51,100,101]]))
def constraints_profile():
    s=String("s")
    return {"length":(Length(s)==100,Length(s)<101,[s])}
""",
    )
