def authorize(direct: bool, planning: bool, veto: bool) -> bool:
    """post: __return__ == (direct and not planning and not veto)"""
    return direct and not planning and not veto


def old_authorize(direct: bool, planning: bool, veto: bool) -> bool:
    return direct and not veto


def clear(unresolved: bool, replayed: bool, matched: bool) -> bool:
    """post: __return__ == (not unresolved or (replayed and matched))"""
    return not unresolved or (replayed and matched)


def old_clear(unresolved: bool, replayed: bool, matched: bool) -> bool:
    return not replayed or matched


def reuse(source: bool, imports: bool, limits: bool) -> bool:
    """post: __return__ == (source and imports and limits)"""
    return source and imports and limits


def old_reuse(source: bool, imports: bool, limits: bool) -> bool:
    return source


def credit(called: bool, used: bool, same_line: bool) -> bool:
    """post: __return__ == (called and used)"""
    return called and used


def old_credit(called: bool, used: bool, same_line: bool) -> bool:
    return called and same_line


def equivalent(effective: bool, nominal: bool, changed: bool) -> bool:
    """post: __return__ == (effective and not changed)"""
    return effective and not changed


def old_equivalent(effective: bool, nominal: bool, changed: bool) -> bool:
    return nominal and not changed


def explicit(direct: bool, planning: bool, veto: bool) -> bool:
    """post: __return__ == (direct and not planning and not veto)"""
    return direct and not planning and not veto


def old_explicit(direct: bool, planning: bool, veto: bool) -> bool:
    return direct and not planning and not veto
