"""Witnesses and denial conditions for the 6.2 decision tables."""
from z3 import And, Bools, If, Implies, Ints, Not, Or


def notification():
    old, fixed, control, faulty = counts = Ints("old fixed control faulty")
    domain = And(*(And(n >= 0, n <= 2) for n in counts))
    ok = And(old == 1, fixed == 0, control == 1, faulty == 1)
    return {
        "四組具有區辨力": (And(domain, ok), And(fixed < control, old == faulty, faulty > fixed)),
        "記錄器失效不可通過": (And(domain, control == 0), Not(ok)),
        "修正後再犯不可通過": (And(domain, fixed > 0), Not(ok)),
    }


def proof():
    checks = Bools("current linked clean detected")
    admitted = And(*checks)
    return {
        "四項證據可同時成立": (admitted, sum(If(v, 1, 0) for v in checks) == 4),
        "缺任一證據拒絕": (Or(*(Not(v) for v in checks)), Not(admitted)),
    }


def publish():
    eligible, consent, fresh, sample, replay = Bools("eligible consent fresh sample replay")
    writes = If(And(eligible, consent, fresh, Not(sample), Not(replay)), 1, 0)
    return {
        "獨立核定可發布": (writes > 0, And(eligible, consent, fresh)),
        "未同意或過期不寫": (Or(Not(consent), Not(fresh)), writes == 0),
        "練習與重送不寫": (Or(sample, replay), writes == 0),
        "未具資格不寫": (Not(eligible), writes == 0),
    }


def binding():
    frozen, live, count = Ints("frozen live count")
    affected, = Bools("affected")
    domain = And(frozen >= 1, frozen <= 3, live >= 0, live <= 3, count >= 0, count <= 2)
    use = If(affected, If(count == 1, frozen, -1), 0)
    return {
        "版本改變仍只用工作快照": (And(domain, live != frozen, affected, count == 1),
                                 And(use == frozen, use != live)),
        "適用但無唯一對應": (And(domain, affected, count != 1), use < 0),
        "不相交不要求重驗": (And(domain, Not(affected)), use == 0),
    }


def scan():
    complete, violation, unresolved = Bools("complete violation unresolved")
    kind = If(Not(complete), 2, If(violation, 1, If(unresolved, 3, 0)))
    return {
        "明確通過": (kind == 0, And(complete, Not(violation), Not(unresolved))),
        "輸入不完整優先": (Not(complete), kind == 2),
        "已知違規優先於待查": (And(complete, violation, unresolved), kind == 1),
        "動態宣告需核對": (And(complete, Not(violation), unresolved), kind == 3),
    }


def launch():
    kind, = Ints("kind")
    red, = Bools("red")
    domain = And(kind >= 0, kind <= 3)
    run = And(kind != 2, Or(kind != 1, red))
    return {
        "不完整禁止啟動": (kind == 2, Not(run)),
        "非 red 只允許通過或待查": (And(domain, Not(red)), run == Or(kind == 0, kind == 3)),
        "可重現已知違規": (And(kind == 1, red), run),
    }


def verified():
    kind, = Ints("kind")
    reviewed, evidence = Bools("reviewed evidence")
    domain = And(kind >= 0, kind <= 3)
    ok = And(evidence, Or(kind == 0, And(kind == 3, reviewed)))
    return {
        "人工不能覆寫違規或無法解析": (And(Or(kind == 1, kind == 2), reviewed), Not(ok)),
        "證據不足停止": (And(domain, Not(evidence)), Not(ok)),
        "待查僅於核對後成立": (And(kind == 3, evidence), ok == reviewed),
        "明確通過可先完成產品驗證": (And(kind == 0, evidence, Not(reviewed)), ok),
    }


def milestone():
    plan, verify, accept, retro = Bools("plan verify accept retro")
    level = If(plan, If(verify, If(accept, If(retro, 4, 3), 2), 1), 0)
    return {
        "無法跳過計畫": (Not(plan), level == 0),
        "產品驗證以前置條件為限": (level >= 2, And(plan, verify)),
        "未驗收不可完成": (Not(accept), level < 3),
        "只缺回顧時保留驗收": (And(plan, verify, accept, Not(retro)), level == 3),
        "完整交付可達": (And(plan, verify, accept, retro), level == 4),
    }


def gate():
    target, reached = Ints("target reached")
    valid, failed, waiting = Bools("valid failed waiting")
    domain = And(target >= 1, target <= 4, reached >= 0, reached <= 4)
    code = If(valid, If(failed, 1, If(waiting, 3, If(reached >= target, 0, 2))), 2)
    return {
        "只有目標成立才放行": (domain, (code == 0) ==
                            And(valid, Not(failed), Not(waiting), target <= reached)),
        "不可靠時不接受其他結果": (And(domain, Not(valid)), code == 2),
        "失敗優先於待決": (And(domain, valid, failed, waiting), code == 1),
        "需要使用者決定": (And(domain, valid, Not(failed), waiting), code == 3),
        "未到達及回顧邊界": (And(domain, valid, Not(failed), Not(waiting)),
                              Implies(reached < target, code == 2)),
    }
