from hypothesis import strategies as st


def inputs_update():
    return st.tuples(st.integers(0, 2), st.integers(min_value=-3, max_value=300))


def expected_update(member, length):
    if member in (1, 2) and length in range(1, 101):
        return [200, 1, member, length]
    return [422 if member else 403, 0, 0, 0]


def inputs_rollback():
    return st.tuples(st.integers(1, 100), st.integers(1, 100), st.booleans())


def expected_rollback(original, proposed, failed):
    return (proposed, original)[int(failed)]
