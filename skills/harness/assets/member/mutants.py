from model import update


def old_column(member, length):
    return [422, 0, 0, 0] if member and length > 50 else update(member, length)


def reject_exact(member, length):
    return [422, 0, 0, 0] if member and length == 100 else update(member, length)


def write_denied(member, length):
    return [403, 1, 1, length] if not member and 1 <= length <= 100 else update(member, length)


def accept_empty(member, length):
    return [200, 1, member, 0] if member and not length else update(member, length)


def truncate(member, length):
    return update(member, min(100, length))


def coerce(member, length):
    return update(member, {-1: 4, -2: 4, -3: 2}.get(length, length))


def wrong_member(member, length):
    return update(1 if member else 0, length)


def validate_first(member, length):
    return [422, 0, 0, 0] if not 1 <= length <= 100 else update(member, length)


def truncate_valid(member, length):
    return update(member, 50 if 50 < length <= 100 else length)


def commit_on_failure(original, proposed, failed):
    return proposed
