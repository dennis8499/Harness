def verdict(declared: int, printed: int, footer: int, different: int, wrong_footer: int) -> int:
    """
    pre: declared >= 0 and printed >= 0 and footer >= 0 and different >= 0 and wrong_footer >= 0
    post: (__return__ == 0) == (declared == printed == footer and different == 0 and wrong_footer == 0)
    post: __return__ == 0 or __return__ == 2
    """
    if different or wrong_footer or declared != printed or printed != footer:
        return 2
    return 0


def old_verdict(declared: int, printed: int, footer: int, different: int, wrong_footer: int) -> int:
    """
    post: __return__ == 0
    """
    return 0


def counts(total: int, omitted: int) -> list[int]:
    """
    pre: total > 0 and 0 <= omitted <= total
    post: __return__[0] >= 0 and __return__[1] == omitted
    post: __return__[0] + __return__[1] == total
    """
    return [total - omitted, omitted]


def old_counts(total: int, omitted: int) -> list[int]:
    """
    pre: total > 0 and 0 <= omitted <= total
    post: __return__ == [total - omitted, omitted]
    """
    return [total - omitted, omitted]
