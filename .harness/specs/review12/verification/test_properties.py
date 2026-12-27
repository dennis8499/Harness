from hypothesis import strategies as st


def inputs_authorize():
    return st.tuples(st.booleans(), st.booleans(), st.booleans())


def expected_authorize(direct, planning, veto):
    return not (planning or veto or not direct)


def inputs_clear():
    return st.tuples(st.booleans(), st.booleans(), st.booleans())


def expected_clear(unresolved, replayed, matched):
    return not (unresolved and (not replayed or not matched))


def inputs_reuse():
    return st.tuples(st.booleans(), st.booleans(), st.booleans())


def expected_reuse(source, imports, limits):
    return all((source,imports,limits))


def inputs_credit():
    return st.tuples(st.booleans(), st.booleans(), st.booleans())


def expected_credit(called, used, same_line):
    return not (not called or not used)


def inputs_equivalent():
    return st.tuples(st.booleans(), st.booleans(), st.booleans())


def expected_equivalent(effective, nominal, changed):
    return not (changed or not effective)


def inputs_explicit():
    return st.tuples(st.booleans(), st.booleans(), st.booleans())


def expected_explicit(direct, planning, veto):
    return not (planning or veto or not direct)
