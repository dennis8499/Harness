def grant(direct: bool, hold: bool, document: bool, qualified: bool) -> bool:
    """post: __return__ == (not (not direct or hold or document))"""
    return direct and not hold and not document


def old_grant(direct: bool, hold: bool, document: bool, qualified: bool) -> bool:
    return direct and not qualified


def resolved(same_target: bool, sampled: bool, matches: bool) -> bool:
    """post: __return__ == (not (not same_target or not sampled or not matches))"""
    return same_target and sampled and matches


def old_resolved(same_target: bool, sampled: bool, matches: bool) -> bool:
    return matches


def pristine(primary_clean: bool, removed_changed: bool) -> bool:
    """post: __return__ == (not (not primary_clean or removed_changed))"""
    return primary_clean and not removed_changed


def old_pristine(primary_clean: bool, removed_changed: bool) -> bool:
    return primary_clean


def comparable(observed: bool, dependency: bool, encodable: bool) -> bool:
    """post: __return__ == (not (not observed or not dependency or not encodable))"""
    return observed and dependency and encodable


def old_comparable(observed: bool, dependency: bool, encodable: bool) -> bool:
    return True


def asserted(called: bool, consumed: bool, nearby: bool) -> bool:
    """post: __return__ == (not (not called or not consumed))"""
    return called and consumed


def old_asserted(called: bool, consumed: bool, nearby: bool) -> bool:
    return called and nearby


def available(recoverable: bool, historical: bool, global_config: bool) -> bool:
    """post: __return__ == (not (not recoverable))"""
    return recoverable


def old_available(recoverable: bool, historical: bool, global_config: bool) -> bool:
    return recoverable and historical and global_config


def explicit(direct: bool, hold: bool, document: bool) -> bool:
    """post: __return__ == (not (not direct or hold or document))"""
    return direct and not hold and not document


def old_explicit(direct: bool, hold: bool, document: bool) -> bool:
    return direct and not hold and not document
