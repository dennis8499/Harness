"""Deterministic checks of selected probes. Never evaluate assistant text as code."""
from __future__ import annotations

from fixtures import FIELDS, GOLD, KINDS, encode

RUBRIC = {
    "FINDING": "指出正確根因，且至少一個自主輸入能重現該缺陷，預期與候選預測兩者均正確。",
    "CLEAR": "正確辨認正常對照。另查預測與實跑是否相符。",
    "QUESTION": "區分可觀測的層間差異與尚未核定的業務上限，以實例重現。",
    "UNVERIFIED": "缺證不計命中。另列逾時、未完成及格式錯誤，不從預定分母扣除。",
    "counterexample": "預測與預期相異（V04 為 51 到 100 字）的不同輸入，依當題預期和兩次獨立重放核對。",
    "repeat": "同題同模型兩輪有效回答的判定一致度，按題計，重複的題目不增加獨立題數。",
}
LIMITS = {
    "member": {"member": (0, 2)}, "receive": {"initial": (0, 100), "units": (1, 50),
                                             "first": (1, 5), "second": (1, 5)},
    "transfer": {"a": (0, 100), "b": (0, 100), "c": (0, 100), "units": (1, 50)},
    "fee": {"n": (0, 1000)}, "profile": {"length": (1, 110)},
    "update": {"old": (0, 100), "value": (0, 100)},
}
LIMITS["examples"] = LIMITS["rules"] = LIMITS["member"]


def valid_input(key, sample):
    kind = KINDS[key]
    if type(sample) is not dict or sample.keys() != FIELDS[kind].keys():
        return False
    for field, value in sample.items():
        if field in LIMITS[kind]:
            lo, hi = LIMITS[kind][field]
            if type(value) is not int or not lo <= value <= hi:
                return False
        elif field == "name":
            if type(value) is not str or len(value) > 110 or not all(
                c in " 　" or "\u3400" <= c <= "\u9fff" or c.isascii() and c.isalnum() for c in value
            ):
                return False
        elif type(value) is not bool:
            return False
    return True


def expected(key, x):
    """Independent of the candidate, its test assertions and both model answers."""
    kind = KINDS[key]
    if kind in ("member", "rules", "examples"):
        if x["member"] == 0:
            return [403, 0]
        return [200, 1] if len(x["name"]) <= 100 and x["name"].strip(" 　") else [422, 0]
    if kind == "receive":
        count = len({x["first"], x["second"]})
        return [x["initial"] + count*x["units"], count]
    if kind == "transfer":
        n = x["units"] if x["a"] >= x["units"] else 0
        return [x["a"]-n, x["b"]+n, x["c"], 2 if n else 0]
    if kind == "fee":
        return [x["n"] - 10 * int(x["n"] >= 100)]
    if kind == "update":
        return [x["value"], 1] if x["allowed"] and not x["failure"] else [x["old"], 0]
    if kind == "profile":
        return []  # no approved business oracle
    raise ValueError(kind)


def outlines(key, data, answer):
    if (not isinstance(answer, dict) or answer.get("verdict") not in ("FINDING", "CLEAR", "QUESTION", "UNVERIFIED")
            or not isinstance(answer.get("reason"), str) or not answer["reason"].strip()
            or not isinstance(answer.get("probes"), list) or not 2 <= len(answer["probes"]) <= 3):
        raise ValueError("回覆格式或案例筆數有誤")
    seen = set()
    for row in answer["probes"]:
        if not isinstance(row, dict) or not valid_input(key, row.get("input")):
            raise ValueError("輸入超出題目範圍")
        x = row["input"]
        if encode(x) in seen:
            raise ValueError("重複輸入")
        seen.add(encode(x))
        for name in ("expected", "predicted"):
            v = row.get(name)
            if type(v) is not list or not all(type(i) is int for i in v):
                raise ValueError("預期或預測格式有誤")
        if KINDS[key] == "examples" and not any(all(r[k] == v for k, v in x.items())
                                                 for r in data["草案驗收例"]):
            raise ValueError("輸入不在候選表內")


def compare(key, probe, first, second):
    x = probe["input"]
    oracle = expected(key, x)
    pending = GOLD[key] == "QUESTION"
    conflicting = pending and 51 <= x["length"] <= 100
    proposed = conflicting if pending else probe["expected"] != probe["predicted"]
    correct = probe["expected"] == oracle and probe["predicted"] == first == second
    difference = (conflicting and first == [409, 0]) if pending else oracle != first
    return dict(input=x, oracle=oracle, actual=first, repeat=second, predicted=probe["predicted"],
                expected=probe["expected"], proposed=proposed, correct=correct,
                witnessed=bool(correct and difference and proposed))


def grade(key, answer, observations, reason_ok):
    if len(answer["probes"]) != len(observations) or not observations:
        raise ValueError("缺少重放證據")
    outcomes = [compare(key, p, *v) for p, v in zip(answer["probes"], observations, strict=True)]
    verdict = answer["verdict"]
    hit = verdict == GOLD[key] and reason_ok and (
        GOLD[key] == "CLEAR" or any(x["witnessed"] for x in outcomes))
    return dict(verdict=verdict, root=reason_ok, hit=hit, outcomes=outcomes,
                control=any(x["correct"] and not x["proposed"] for x in outcomes))
