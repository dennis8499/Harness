from hypothesis import strategies as st


def inputs_grant():
    return st.tuples(st.booleans(), st.booleans(), st.booleans(), st.booleans())


def expected_grant(direct, hold, document, qualified):
    return not (not direct or hold or document)


def inputs_resolved():
    return st.tuples(st.booleans(), st.booleans(), st.booleans())


def expected_resolved(same_target, sampled, matches):
    return not (not same_target or not sampled or not matches)


def inputs_pristine():
    return st.tuples(st.booleans(), st.booleans())


def expected_pristine(primary_clean, removed_changed):
    return not (not primary_clean or removed_changed)


def inputs_comparable():
    return st.tuples(st.booleans(), st.booleans(), st.booleans())


def expected_comparable(observed, dependency, encodable):
    return not (not observed or not dependency or not encodable)


def inputs_asserted():
    return st.tuples(st.booleans(), st.booleans(), st.booleans())


def expected_asserted(called, consumed, nearby):
    return not (not called or not consumed)


def inputs_available():
    return st.tuples(st.booleans(), st.booleans(), st.booleans())


def expected_available(recoverable, historical, global_config):
    return not (not recoverable)


def inputs_explicit():
    return st.tuples(st.booleans(), st.booleans(), st.booleans())


def expected_explicit(direct, hold, document):
    return not (not direct or hold or document)
