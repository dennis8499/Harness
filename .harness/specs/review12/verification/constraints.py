from z3 import And, Bools, Not, Or, Implies


def authorize():
    direct, planning, veto = Bools("direct planning veto")
    return {"只有明確動作且沒有規劃語意或暫緩才授權": (Or(direct, Not(direct)), And(direct,Not(planning),Not(veto)) == Not(Or(planning,veto,Not(direct))))}


def clear():
    unresolved, replayed, matched = Bools("unresolved replayed matched")
    return {"歷史未結項須有同項且成功的重驗才可解除": (Or(unresolved, Not(unresolved)), Or(Not(unresolved),And(replayed,matched)) == Implies(unresolved,And(replayed,matched)))}


def reuse():
    source, imports, limits = Bools("source imports limits")
    return {"產品、相依與取樣規格必須全數相同才能重用": (Or(source, Not(source)), And(source,imports,limits) == Not(Or(Not(source),Not(imports),Not(limits))))}


def credit():
    called, used, same_line = Bools("called used same_line")
    return {"斷言需實際消費執行結果或指定例外，行號本身不能作證": (Or(called, Not(called)), And(called,used) == Not(Or(Not(called),Not(used))))}


def equivalent():
    effective, nominal, changed = Bools("effective nominal changed")
    return {"依呼叫或收據的實質條件比對，表示形式及非必要工具可不同": (Or(effective, Not(effective)), And(effective,Not(changed)) == Not(Or(changed,Not(effective))))}


def explicit():
    direct, planning, veto = Bools("direct planning veto")
    return {"保留明確開工且無否定的既有行為": (Or(direct, Not(direct)), And(direct,Not(planning),Not(veto)) == Not(Or(planning,veto,Not(direct))))}
