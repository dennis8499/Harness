"""Independent examples, finite oracles and a check against the published G table."""
from itertools import product

from hypothesis import strategies as st

FLAG = (False, True)
DOMAINS = {
    "notification": (range(3),) * 4,
    "proof": (FLAG,) * 4,
    "publish": (FLAG,) * 5,
    "binding": (range(1, 4), range(4), FLAG, range(3)),
    "scan": (FLAG,) * 3,
    "launch": (range(4), FLAG),
    "verified": (range(4), FLAG, FLAG),
    "milestone": (FLAG,) * 4,
    "gate": (range(1, 5), range(5), FLAG, FLAG, FLAG),
}


def inputs(key):
    return st.tuples(*(st.sampled_from(values) for values in DOMAINS[key]))


def inputs_notification():
    return inputs("notification")


def expected_notification(*counts):
    return counts == (1, 0, 1, 1)


def inputs_proof():
    return inputs("proof")


def expected_proof(*checks):
    return checks.count(True) == 4


def inputs_publish():
    return inputs("publish")


def expected_publish(*facts):
    return facts == (True, True, True, False, False)


def inputs_binding():
    return inputs("binding")


def expected_binding(version, live, affected, matches):
    return {False: (0, 0, 0), True: (-1, version, -1)}[affected][matches]


def inputs_scan():
    return inputs("scan")


def expected_scan(complete, violation, unknown):
    return (2, 2, 2, 2, 0, 3, 1, 1)[4 * complete + 2 * violation + unknown]


def inputs_launch():
    return inputs("launch")


def expected_launch(kind, red):
    allowed = ((0, 3), (0, 1, 3))
    return kind in allowed[red]


def inputs_verified():
    return inputs("verified")


def expected_verified(kind, reviewed, evidence):
    return (kind, reviewed, evidence) in {
        (0, False, True), (0, True, True), (3, True, True)
    }


def inputs_milestone():
    return inputs("milestone")


def expected_milestone(*facts):
    return (facts + (False,)).index(False)


def inputs_gate():
    return inputs("gate")


def expected_gate(target, reached, valid, failed, waiting):
    available = ((2, 2, 2, 2), (0, 2, 2, 2), (0, 0, 2, 2),
                 (0, 0, 0, 2), (0, 0, 0, 0))
    verdict = (available[reached][target - 1], 3, 1, 1)
    return (2, verdict[2 * failed + waiting])[valid]


def check_all():
    import re
    import sys
    from pathlib import Path

    here = Path(__file__).resolve()
    sys.path.insert(0, str(here.parent))
    import model

    total = 0
    for name, domains in DOMAINS.items():
        for case in product(*domains):
            answer = globals()["expected_" + name](*case)
            value = getattr(model, name)(*case)
            if type(answer) is not type(value) or answer != value:
                raise AssertionError((name, case, answer, value))
            total += 1
    print(f"{total} finite inputs matched the independent oracles")

    # Encode the facts of each fixture, independently of the table's expected exit codes.
    # Columns denote own-layer readiness, first failed target, first target awaiting a decision.
    fixtures = [
        ("0000", None, 1), ("0000", None, None), ("0000", 1, None),
        ("1000", None, 2), ("1000", None, None), ("1000", 2, None),
        ("1000", None, None), ("1100", None, None), ("1100", 3, None),
        ("1100", None, None), ("1110", None, None), ("1111", None, None),
        ("1111", None, None),
    ]
    source = (here.parents[3] / "acceptance-v6.2.md").read_text("utf-8")
    rows = [line.strip("|").split("|") for line in source.splitlines()
            if re.match(r"^\| G\d\d \|", line)]
    for number, (row, facts) in enumerate(zip(rows, fixtures, strict=True), 1):
        states, fail_at, ask_at = facts
        reached = model.milestone(*(flag == "1" for flag in states))
        actual = [model.gate(target, reached, number != 13,
                             fail_at is not None and target >= fail_at,
                             ask_at is not None and target >= ask_at)
                  for target in range(1, 5)]
        expected = list(map(int, row[-4:]))
        if row[0].strip() != f"G{number:02d}" or expected != actual:
            raise AssertionError((number, expected, actual))
    print(f"{len(rows) * 4} CI table cells matched the specification model")


if __name__ == "__main__":
    check_all()
