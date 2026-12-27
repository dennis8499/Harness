from hypothesis import strategies as st


def inputs_replacement():
    return st.tuples(st.booleans(), st.booleans(), st.booleans())


def expected_replacement(has_decision, linked, passed):
    return not (not linked or not passed)


def inputs_controls():
    return st.tuples(st.booleans(), st.booleans(), st.booleans())


def expected_controls(valid, removal, backed):
    return not (not valid or not backed)
