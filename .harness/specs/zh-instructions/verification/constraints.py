from z3 import And, Bools, Not, Or


def recognize():
    known, request, reply, clear = Bools("known request reply clear")
    accepted = And(clear, Or(known, request, reply))
    return {
        "兩種直接輸入具有相同效力": (And(Not(known), request != reply, clear), accepted),
        "拒絕意圖優先": (Not(clear), Not(accepted)),
        "沒有直接要求時不得開工": (Not(Or(known, request, reply)), Not(accepted)),
    }


def authorize():
    source, directive, veto = Bools("source directive veto")
    accepted = And(source, directive, Not(veto))
    return {
        "缺少合法來源或存在限制一律拒絕": (Or(Not(source), veto), Not(accepted)),
        "保留既有明確指令": (And(source, directive, Not(veto)), accepted),
        "只有來源不能開工": (And(source, Not(directive)), Not(accepted)),
    }


def shortcut():
    match, planning, quoted = Bools("match planning quoted")
    accepted = And(match, Not(Or(planning, quoted)))
    return {
        "拒絕文件與引文": (Or(planning, quoted), Not(accepted)),
        "保留明確的舊修正句": (And(match, Not(planning), Not(quoted)), accepted),
    }
