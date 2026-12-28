from z3 import And, If, Ints, Or


def verdict():
    d, p, f, m, w = Ints("declared printed footer different wrong_footer")
    domain = And(d >= 0, p >= 0, f >= 0, m >= 0, w >= 0)
    code = If(Or(d != p, p != f, m > 0, w > 0), 2, 0)
    return {"一致才通過": (domain, (code == 0) == And(w == 0, m == 0, f == d, f == p)),
            "同數不同項": (And(domain, d == p, p == f, m > 0), code == 2),
            "兩批結尾抵銷": (And(domain, d == p, p == f, m == 0, w > 0), code == 2),
            "結尾漏列": (And(domain, p > f), code == 2)}


def counts():
    n, skip = Ints("total omitted")
    domain = And(n > 0, skip >= 0, skip <= n)
    passed = n - skip
    return {"合計": (domain, And(passed >= 0, skip + passed == n)),
            "零跳過": (And(domain, skip == 0), passed == n)}
