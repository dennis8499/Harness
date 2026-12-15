"""Structural checks for the two ledgers and per-transfer conservation."""
from __future__ import annotations

from collections import defaultdict
import json
import keyword
import re


def read_json(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"重複的 JSON 欄位 {key}")
            result[key] = value
        return result

    def invalid_constant(value):
        raise ValueError(f"不支援的 JSON 數值 {value}")

    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
                      parse_constant=invalid_constant)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def _items(ledger, key):
    items = ledger.get(key)
    require(isinstance(items, list) and items, f"{key} 必須是非空清單")
    seen = set()
    for row in items:
        require(isinstance(row, dict), f"{key} 項目必須是物件")
        name = row.get("id")
        require(text(name) and name == name.strip() and name not in seen,
                f"{key} 編號缺漏或重複 {name}")
        seen.add(name)
        yield row


def reconcile(ledger):
    """Fail on broken links. Technical evidence is evaluated separately."""
    require(isinstance(ledger, dict), "需求帳必須是 JSON 物件")
    kind = ledger.get("kind")
    require(kind in ("feature", "refactor", "bugfix"), "kind 應為 feature、refactor 或 bugfix")
    for key in ("title", "goal", "current", "scope", "design", "limits"):
        require(text(ledger.get(key)), f"缺少文件欄位 {key}")
    for key in ("sources", "questions", "decisions"):
        rows = ledger.get(key)
        require(isinstance(rows, list) and all(map(text, rows)), f"{key} 必須是文字清單")
    required = set()
    for req in _items(ledger, "requirements"):
        require(text(req.get("text")) and text(req.get("source")), f"{req['id']} 缺少內容或來源")
        required.add(req["id"])

    covered, checks, roles = set(), set(), set()
    allowed = {"feature": ("target",), "refactor": ("preserve",),
               "bugfix": ("reproduce", "preserve", "target")}
    for ac in _items(ledger, "acceptance"):
        name = ac["id"]
        links = ac.get("req")
        require(isinstance(links, list) and links and all(map(text, links)), f"{name} 缺少需求編號")
        unknown = set(links) - required
        require(not unknown, f"{name} 指向不存在的需求 {sorted(unknown)}")
        covered.update(links)
        for key in ("given", "when", "then", "basis"):
            require(text(ac.get(key)), f"{name} 缺少 {key}")
        require(type(ac.get("transfer")) is bool, f"{name} 須明示是否涉及移轉")
        require(("manual" in ac) != ("check" in ac), f"{name} 須指定 check 或 manual 其中一項")
        if "manual" in ac:
            require(text(ac["manual"]) and not ac["transfer"], f"{name} 須說明補證方式，移轉須核算分錄")
            if "role" in ac:
                role = ac["role"]
                require(role in allowed[kind], f"{name} 的 role 和 {kind} 不符")
                if role in ("reproduce", "preserve"):
                    require(text(ac.get("baseline")) and ac["baseline"] in ledger["sources"]
                            and text(ac.get("before")), f"{name} 須有舊版觀測與可查證的來源")
                    require((ac["before"].strip() != ac["then"].strip()) == (role == "reproduce"),
                            f"{name} 舊觀測與預期值不符合 {role}")
                roles.add(role)
            continue
        check = ac["check"]
        require(text(check) and re.fullmatch("[a-z][a-z0-9_]*", check)
                and not keyword.iskeyword(check) and check not in checks,
                f"{name} 函式名稱無效或重複 {check}")
        checks.add(check)
        role = ac.get("role")
        require(role in allowed[kind], f"{name} 的 role 和 {kind} 不符")
        roles.add(role)
        examples = ac.get("examples")
        require(isinstance(examples, list) and examples, f"{name} 缺少獨立算例")
        for case in examples:
            require(isinstance(case, dict) and isinstance(case.get("args"), list)
                    and "expect" in case, f"{name} 算例缺少 args 或 expect")
            if role == "reproduce":
                require("before" in case and not equal(case["before"], case["expect"]),
                        f"{name} 重現算例須分別記錄錯誤值與修正期望值")
    require(required == covered, f"沒有驗收的需求 {sorted(required - covered)}")
    if kind == "bugfix":
        require({"reproduce", "preserve"} <= roles, "Bug 修正需要錯誤重現與回歸案例")


def equal(left, right):
    """Keep boolean, integer and other JSON types distinct, including nested results."""
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(equal(left[k], right[k]) for k in left)
    if isinstance(left, (tuple, list)):
        return len(left) == len(right) and all(equal(x, y) for x, y in zip(left, right))
    return left == right


def balance(entries):
    """Positive amounts are debits. Negative amounts are credits, in minor units."""
    totals = defaultdict(int)
    accounts = defaultdict(set)
    for transaction, unit, account, delta in entries:
        require(all(map(text, (transaction, unit, account))) and type(delta) is int and delta != 0,
                "分錄須有交易、單位、帳戶及非零整數金額")
        key = transaction, unit
        totals[key] += delta
        accounts[key].add(account)
    for key, total in totals.items():
        if total or len(accounts[key]) < 2:
            raise AssertionError(f"交易與單位 {key} 借貸不平衡，差額 {total}，帳戶 {sorted(accounts[key])}")
    return bool(totals)
