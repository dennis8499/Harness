"""Expand a finite, explicitly approved target list. Preview never touches receipts."""

import ast
from itertools import combinations
from catalog import read, require, signature
from contracts import validate
from measure import compare


def expand(group, item, fn):
    source, unit, mapping = group["source"], group["unit"], item["map"]
    require(
        isinstance(source, str)
        and source.strip()
        and isinstance(unit, str)
        and unit.strip()
        and unit == item["unit"],
        "來源或單位不一致",
    )
    require(
        isinstance(mapping, dict)
        and len(mapping) == len(fn["inputs"])
        and set(mapping.values()) == set(fn["inputs"])
        and all(s.isidentifier() and s not in ("len", "decimal", "actual") for s in mapping),
        "參數映射不符",
    )
    require(group["rules"] and isinstance(group["rules"], list), "共用規則不可為空")
    for rule in group["rules"]:
        require(rule.get("unit", unit) == unit and "target" not in rule, "單位或目標不符")
        require("when" in rule, "共用規則須明列適用條件，無限制請填 True")
        require(
            not set(rule).intersection({"cases", "probes", "template", "observe"})
            or list(mapping.values()) == fn["inputs"],
            "位置規則須依目標參數順序映射",
        )
        copy = dict(rule, source=source, unit=unit, mapping=mapping, group=signature(group))
        for field in ("when", "expect", "assert"):
            if field not in copy:
                continue
            tree = ast.parse(copy[field], mode="eval")
            for n in ast.walk(tree):
                if isinstance(n, ast.Name):
                    require(n.id in mapping or n.id in ("actual", "len", "decimal"), "未映射參數 " + n.id)
                    n.id = mapping.get(n.id, n.id)
            copy[field] = ast.unparse(tree)
        yield validate(copy, fn)


def conflict(f, rules, samples):
    for a, b in combinations(rules, 2):
        if a.get("when", "True") == b.get("when", "True"):
            if ("raises" in a) != ("raises" in b) or any(
                k in a and k in b and a[k] != b[k] for k in ("code", "raises", "expect")
            ):
                return "相同條件有不同預期"
    for s in samples:
        row = dict(args=s["args"])
        compare(dict(f, rules=rules), row)
        if row.get("conflict"):
            return "已觀測輸入的預期衝突"
    return None


def preview(path, target):
    data = read(path)
    questions = {q["id"]: q for q in read(target / "questions.json")}
    funcs = {f["question"]: f for f in read(target / "functions.json").values()}
    rows = read(target / "results.json")
    require(isinstance(data, dict) and data, "決議格式無效")
    revoke = set()
    changes = data.pop("changes", [])
    for item in changes:
        q = item["id"]
        require(q in funcs and item["operation"] in ("replace", "revoke"), "無效的修訂目標")
        fn = funcs[q]
        require(any(r.get("decision") == q for r in fn["rules"]), "非本版已核定決議")
        require(item["previous"] == signature(fn["rules"]), "被替換的決議已變更")
        require(q not in data.get("answers", {}), "重複修訂")
        questions[q] = {"target": fn["path"] + "::" + fn["name"]}
        if item["operation"] == "revoke":
            revoke.add(q)
        data.setdefault("answers", {})[q] = [] if q in revoke else item["rules"]
    if "groups" in data or "answers" in data:
        require(set(data) <= {"groups", "answers"}, "決議欄位無效")
        answers = dict(data.get("answers", {}))
        for group in data.get("groups", []):
            require(group["targets"], "須列出核定目標")
            for item in group["targets"]:
                q = item["id"]
                require(q in questions and q not in answers, "重覆或未知的目標 " + q)
                answers[q] = list(expand(group, item, funcs[q]))
    else:
        answers = data
    require(answers and set(answers) <= questions.keys(), "決議編號不符")
    conflicts = []
    targets = []
    for q, rules in answers.items():
        require(isinstance(rules, list) and (rules or q in revoke), "每個問題需提供核定規則陣列")
        f = funcs[q]
        for r in rules:
            validate(r, f)
        problem = conflict(f, rules, rows[f["id"]]["samples"])
        if problem:
            conflicts.append(dict(id=q, reason=problem))
        targets.append(
            dict(
                id=q,
                target=questions[q]["target"],
                line=f["line"],
                rules=rules,
                replaces=f["rules"],
                previous=signature(f["rules"]),
            )
        )
    return dict(state="PREVIEW", targets=targets, conflicts=conflicts, digest=signature(answers)), answers
