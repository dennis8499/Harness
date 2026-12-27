def wrong_grant(direct, hold, document, qualified):
    return direct and not qualified


def wrong_resolved(same_target, sampled, matches):
    return matches


def wrong_pristine(primary_clean, removed_changed):
    return primary_clean


def wrong_comparable(observed, dependency, encodable):
    return True


def wrong_asserted(called, consumed, nearby):
    return called and nearby


def wrong_available(recoverable, historical, global_config):
    return recoverable and historical and global_config


def wrong_explicit(direct, hold, document):
    return not direct
