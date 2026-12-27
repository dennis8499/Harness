def wrong_authorize(direct, planning, veto):
    return direct and not veto


def wrong_clear(unresolved, replayed, matched):
    return not replayed or matched


def wrong_reuse(source, imports, limits):
    return source


def wrong_credit(called, used, same_line):
    return called and same_line


def wrong_equivalent(effective, nominal, changed):
    return nominal and not changed


def wrong_explicit(direct, planning, veto):
    return direct and planning and not veto
