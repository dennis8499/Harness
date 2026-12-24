"""Decision predicates for the offline pilot."""


def _counts(*values: int) -> bool:
    return all(type(n) is int and n >= 0 for n in values)


def _screen(added: int, retained: int, unresolved: int, controls: bool) -> bool:
    return (_counts(added, retained, unresolved) and controls is True
            and added == 0 and unresolved == 0)


def _proof(current: bool, count: int, differences: int, checks: bool) -> bool:
    if type(current) is not bool or checks is not True or not _counts(count, differences):
        return False
    return current and count == 16 and differences == 0


def _recommend(screened: bool, proven: bool, paired: bool, misses: int, alarms: int) -> bool:
    if not _counts(misses, alarms) or any(type(v) is not bool for v in (screened, proven, paired)):
        return False
    return screened and proven and paired and misses == 0 and alarms == 0
