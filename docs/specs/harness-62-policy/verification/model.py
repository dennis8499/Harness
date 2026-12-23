"""Finite decisions for the 6.2 proposal. No product code, filesystem or CLI."""


def notification(old: int, fixed: int, control: int, fault: int) -> bool:
    """
    pre: 0 <= old <= 2 and 0 <= fixed <= 2 and 0 <= control <= 2 and 0 <= fault <= 2
    post: _ == (old == 1 and fixed == 0 and control == 1 and fault == 1)
    """
    return old == control == fault == 1 and fixed == 0


def proof(current: bool, linked: bool, clean: bool, detected: bool) -> bool:
    """
    post: _ == (current and linked and clean and detected)
    """
    return current and linked and clean and detected


def publish(eligible: bool, consent: bool, fresh: bool, sample: bool, replay: bool) -> bool:
    """
    post: _ == (eligible and consent and fresh and not sample and not replay)
    """
    if replay or sample:
        return False
    return fresh and consent and eligible


def binding(frozen: int, live: int, affected: bool, matches: int) -> int:
    """
    pre: 1 <= frozen <= 3 and 0 <= live <= 3 and 0 <= matches <= 2
    post: _ == (0 if not affected else frozen if matches == 1 else -1)
    """
    if not affected:
        return 0
    return frozen if matches == 1 else -1


def scan(complete: bool, violation: bool, unknown: bool) -> int:
    """
    post: (_ == 0) == (complete and not violation and not unknown)
    post: (_ == 1) == (complete and violation)
    post: (_ == 2) == (not complete)
    post: (_ == 3) == (complete and not violation and unknown)
    """
    if not complete:
        return 2
    if violation:
        return 1
    return 3 if unknown else 0


def launch(kind: int, red: bool) -> bool:
    """
    pre: 0 <= kind <= 3
    post: _ == (kind == 0 or kind == 3 or (kind == 1 and red))
    """
    if kind == 2:
        return False
    return kind != 1 or red


def verified(kind: int, reviewed: bool, evidence: bool) -> bool:
    """
    pre: 0 <= kind <= 3
    post: _ == (evidence and (kind == 0 or (kind == 3 and reviewed)))
    """
    if not evidence or kind == 1 or kind == 2:
        return False
    return kind == 0 or reviewed


def milestone(plan: bool, verify: bool, accept: bool, retro: bool) -> int:
    """
    post: 0 <= _ <= 4
    post: (_ >= 1) == plan
    post: (_ >= 2) == (plan and verify)
    post: (_ >= 3) == (plan and verify and accept)
    post: (_ == 4) == (plan and verify and accept and retro)
    """
    if not plan:
        return 0
    if not verify:
        return 1
    if not accept:
        return 2
    return 4 if retro else 3


def gate(target: int, reached: int, valid: bool, failed: bool, waiting: bool) -> int:
    """
    pre: 1 <= target <= 4 and 0 <= reached <= 4
    post: (_ == 0) == (valid and not failed and not waiting and reached >= target)
    post: (_ == 1) == (valid and failed)
    post: (_ == 3) == (valid and not failed and waiting)
    post: (_ == 2) == (not valid or (not failed and not waiting and reached < target))
    """
    if not valid:
        return 2
    if failed:
        return 1
    if waiting:
        return 3
    return 0 if reached >= target else 2
