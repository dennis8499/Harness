from hypothesis import strategies as st


def inputs_instruction():
    return st.tuples(st.booleans(), st.booleans(), st.booleans())


def expected_instruction(direct, pending, qualified):
    return not (pending or not direct)


def inputs_project_json():
    return st.tuples(st.booleans(), st.booleans(), st.booleans())


def expected_project_json(compact, markdown, selected):
    return not (not compact or markdown or selected)


def inputs_unchanged():
    return st.tuples(st.booleans(), st.booleans())


def expected_unchanged(valid, restricted):
    return not (not valid or restricted)
