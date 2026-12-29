"""Two finite reference calculations. Standard library only. No product or runner imports."""
from itertools import product
from pathlib import Path
import hashlib
import json

HERE = Path(__file__).resolve().parent
SPEC = json.loads((HERE / "contract.json").read_bytes())


def require(ok, why):
    if not ok:
        raise ValueError(why)


def wire(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def tag(obj):
    return hashlib.sha256(wire(obj).encode()).hexdigest()


def args_for(group):
    axes = SPEC["axes"][group]
    if group == "crate":
        yield from product(range(axes[0], axes[1]+1))
    elif group == "receive":
        yield from product(*axes, axes[2])
    elif group == "move":
        yield from product(*axes)
    elif group == "decision":
        yield from product(axes[0], axes[0], axes[1], axes[1])
    else:
        raise ValueError(group)


def reference(group, args):
    if group == "crate":
        n, = args
        return next(c for c in range(20) if 7*c >= n)
    if group == "receive":
        initial, delta, u, v = args
        receipts = {u: delta, v: delta}
        return [initial + sum(receipts.values()), len(receipts)]
    if group == "move":
        left, right, qty = args
        allowed = qty in range(1, left+1)
        return [left-qty, right+qty] if allowed else [left, right]
    if group == "decision":
        a, b, x, y = args
        weights = {"Passed": 0, "PASS": 0, "UNVERIFIED": 1, "Failed": 2, "FAILED": 2}
        return ["PASS", "UNVERIFIED", "FAILED"][max(map(weights.__getitem__, (a,b,x,y)))]
    raise ValueError(group)


def alternate(group, args):
    if group == "crate":
        return -(-args[0] // 7)
    if group == "receive":
        initial, delta, u, v = args
        count = 1 if u == v else 2
        return [initial + count*delta, count]
    if group == "move":
        left, right, qty = args
        final = left-qty if left >= qty else left
        return [final, left + right - final]
    if group == "decision":
        if "Failed" in args or "FAILED" in args:
            return "FAILED"
        return "UNVERIFIED" if "UNVERIFIED" in args else "PASS"
    raise ValueError(group)


def fault_set(group, args):
    if group == "crate":
        n, = args
        return ["over_box" if n % 7 == 0 else "floor_box"] + (["spike_box"] if n == 97 else [])
    if group == "receive":
        return ["repeat_receipt" if args[2] == args[3] else "merge_receipt"]
    if group == "move":
        a, _, n = args
        return (["strict_balance"] if n == a else []) + (["lost_credit"] if n <= a else [])
    if group == "decision":
        return ["allow_missing"] if reference(group, args) == "UNVERIFIED" else []
    raise ValueError(group)


def expected():
    data, errors = {}, {}
    for group, count in SPEC["samples"].items():
        data[group] = items = []
        for args in args_for(group):
            value = reference(group, args)
            require(wire(value) == wire(alternate(group, args)), "reference disagreement")
            bad = fault_set(group, args)
            for k in bad:
                errors[k] = errors.get(k, 0)+1
            items.append(dict(args=list(args), expect=value, faults=bad,
                              reserved=(group == "crate" and args[0] >= 36)))
        require(len({wire(t["args"]) for t in items}) == len(items) == count, "domain "+group)
    require(errors == SPEC["expected_faults"], "mutation count "+wire(errors))
    require(reference("receive", [5,3,1,1]) == [8,1] and
            reference("receive", [5,3,1,2]) == [11,2], "user examples")
    require([reference("crate", [n]) for n in (0,7,8,97)] == [0,1,2,14], "box boundaries")
    return data


if __name__ == "__main__":
    data = expected()
    print(wire({"oracle":tag(data), "counts":SPEC["samples"], "faults":SPEC["expected_faults"]}))
