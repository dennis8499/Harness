from hypothesis import strategies as st


def inputs_recognize():
    return st.tuples(st.booleans(), st.booleans(), st.booleans(), st.booleans())


def expected_recognize(known, request, reply, clear):
    if not clear:
        return False
    return any((known, request, reply))


def inputs_authorize():
    return st.tuples(st.booleans(), st.booleans(), st.booleans())


def expected_authorize(source, directive, veto):
    return (source, directive, veto) == (True, True, False)


def inputs_shortcut():
    return st.tuples(st.booleans(), st.booleans(), st.booleans())


def expected_shortcut(match, planning, quoted):
    return (match, planning, quoted) == (True, False, False)
