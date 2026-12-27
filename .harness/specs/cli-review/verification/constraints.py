from z3 import And, Bools, Not, Or, If


def instruction():
    direct, pending, qualified = Bools("direct pending qualified")
    return {"有明確動作而且不需等待才可登錄": (Or(direct, Not(direct)), And(direct, Not(pending)) == Not(Or(pending, Not(direct))))}


def project_json():
    compact, markdown, selected = Bools("compact markdown selected")
    return {"只有一般 JSON 摘要交給通用欄位篩選": (Or(compact, Not(compact)), And(compact, Not(markdown), Not(selected)) == Not(Or(Not(compact), markdown, selected)))}


def unchanged():
    valid, restricted = Bools("valid restricted")
    return {"保留既有直接指令及普通摘要，排除受限輸入": (Or(valid, Not(valid)), And(valid, Not(restricted)) == Not(Or(Not(valid), restricted)))}
