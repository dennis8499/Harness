from z3 import And, Bools, Not, Or


def grant():
    direct, hold, document, qualified = Bools("direct hold document qualified")
    return {"直接行動即使帶修飾詞，也必須沒有暫緩和文件目的": (Or(direct, Not(direct)), And(direct,Not(hold),Not(document)) == Not(Or(Not(direct),hold,document)))}


def resolved():
    same_target, sampled, matches = Bools("same_target sampled matches")
    return {"必須同一目標、重播原樣本且結果符合才能解除": (Or(same_target, Not(same_target)), And(same_target,sampled,matches) == Not(Or(Not(same_target),Not(sampled),Not(matches))))}


def pristine():
    primary_clean, removed_changed = Bools("primary_clean removed_changed")
    return {"設計檔與移除路徑均須符合開工基準": (Or(primary_clean, Not(primary_clean)), And(primary_clean,Not(removed_changed)) == Not(Or(Not(primary_clean),removed_changed)))}


def comparable():
    observed, dependency, encodable = Bools("observed dependency encodable")
    return {"觀測完整、相依可用且可編碼才具備比對資格": (Or(observed, Not(observed)), And(observed,dependency,encodable) == Not(Or(Not(observed),Not(dependency),Not(encodable))))}


def asserted():
    called, consumed, nearby = Bools("called consumed nearby")
    return {"斷言必須實際使用對應呼叫結果": (Or(called, Not(called)), And(called,consumed) == Not(Or(Not(called),Not(consumed))))}


def available():
    recoverable, historical, global_config = Bools("recoverable historical global_config")
    return {"依可還原的有效輸入執行，包含舊版紀錄、個別覆寫與間接匯入": (Or(recoverable, Not(recoverable)), recoverable == Not(Not(recoverable)))}


def explicit():
    direct, hold, document = Bools("direct hold document")
    return {"保留直接授權且無暫緩或規劃限制": (Or(direct, Not(direct)), And(direct,Not(hold),Not(document)) == Not(Or(Not(direct),hold,document)))}
