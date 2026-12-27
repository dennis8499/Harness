def replacement(has_decision: bool, linked: bool, passed: bool) -> bool:
    """post: __return__ == (linked and passed)"""
    return linked and passed


def old_replacement(has_decision: bool, linked: bool, passed: bool) -> bool:
    return has_decision and linked and passed


def controls(valid: bool, removal: bool, backed: bool) -> bool:
    """post: __return__ == (valid and backed)"""
    return valid and backed


def old_controls(valid: bool, removal: bool, backed: bool) -> bool:
    return valid and backed
