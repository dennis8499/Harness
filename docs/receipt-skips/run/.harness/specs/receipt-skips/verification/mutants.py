def totals_only(d, p, f, m, w):
    return 0 if d == p == f else 2


def trust_manifest(d, p, f, m, w):
    return 0


def ignore_footer(d, p, f, m, w):
    return 0 if d == p and not m else 2


def omit_details(d, p, f, m, w):
    return 0 if d == f else 2


def credit_all(total, omitted):
    return [total, 0]


def assume_one(total, omitted):
    skip = max(omitted, 1)
    return [total - skip, skip]

def aggregate_footer(d, p, f, m, w):
    return 0 if d == p == f and not m else 2
