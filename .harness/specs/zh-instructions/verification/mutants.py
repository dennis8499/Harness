def miss_request(known, request, reply, clear):
    return clear and (known or reply)


def miss_reply(known, request, reply, clear):
    return clear and (known or request)


def ignore_veto(source, directive, veto):
    return source and directive


def ignore_source(source, directive, veto):
    return directive and not veto


def refuse_all(source, directive, veto):
    return False


def allow_planning(match, planning, quoted):
    return match and not quoted


def allow_quotes(match, planning, quoted):
    return match and not planning
