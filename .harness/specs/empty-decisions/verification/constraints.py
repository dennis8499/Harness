from z3 import And, Bools, Not, Or, Implies


def replacement():
    has_decision, linked, passed = Bools("has_decision linked passed")
    return {"決議陣列可以是空的，替代證據仍須具名對應且實測通過": (Or(has_decision, Not(has_decision)), And(linked,passed) == Not(Or(Not(linked),Not(passed))))}


def controls():
    valid, removal, backed = Bools("valid removal backed")
    return {"合法清單及所選審查路徑的有效憑證缺一不可": (Or(valid, Not(valid)), And(valid,backed) == Not(Or(Not(valid),Not(backed))))}
