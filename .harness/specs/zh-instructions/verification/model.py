def recognize(known: bool, request: bool, reply: bool, clear: bool) -> bool:
    """post: __return__ == (clear and (known or request or reply))"""
    return (known or request or reply) and clear


def old_recognize(known: bool, request: bool, reply: bool, clear: bool) -> bool:
    return known and clear


def authorize(source: bool, directive: bool, veto: bool) -> bool:
    """post: __return__ == (source and directive and not veto)"""
    return not veto and source and directive


def old_authorize(source: bool, directive: bool, veto: bool) -> bool:
    return source and directive and not veto


def shortcut(match: bool, planning: bool, quoted: bool) -> bool:
    """post: __return__ == (match and not planning and not quoted)"""
    return match and not (planning or quoted)


def old_shortcut(match: bool, planning: bool, quoted: bool) -> bool:
    return match
