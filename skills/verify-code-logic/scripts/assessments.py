"""Derive function states and the project verdict from the same obligations."""

from collections import Counter, defaultdict

ORDER = ("CONFIRMED", "UNVERIFIED", "QUESTION", "GAP", "MATCH")
LABELS = {
    "execution": "執行完整性",
    "structure": "結構完整性",
    "business": "商業邏輯",
    "tests": "測試防護",
}
ACTIONS = {
    "difference": "重放反例，修正後以同版規則重驗",
    "approval": "核對適用範圍和獨立依據，預覽決議",
    "rule": "補齊預期、例外與副作用的獨立觀測",
    "entry": "補入口、必要建構參數或可歸屬的呼叫端",
    "environment": "用 prepare 核對相依與支援檔",
    "timeout": "隔離逾時案例並核對執行時間",
    "execution": "檢查輸入、追蹤和回傳編碼後重放",
    "model": "補解析或核對實際派送及界限",
    "path": "以 paths 查看函式內未解路徑並補測或證明",
    "flow": "補跨函式觀測或可重驗的完整契約證明",
    "test": "加入能核對必要行為的專案測試並重跑",
    "mutation": "核對綠燈基準、有效變異與預期斷言",
    "pending": "檢查同版工作與進度並續跑",
}


def decide(f, row):
    issues = []

    def issue(area, code, reason, state="UNVERIFIED", samples=None):
        issues.append(dict(area=area, code=code, reason=reason, state=state, samples=samples or []))

    if f.get("declaration") and f.get("implementations"):
        row.update(states=[], issues=[], classification="declaration")
        return
    if not f.get("observed"):
        issue("execution", "entry", "沒有有效的入口追蹤")
    elif not any(("actual" in s or "exception" in s) and not s.get("unverified") for s in row["samples"]):
        issue("execution", "entry", "僅入口命中，缺少可歸屬的回傳或例外")
    if f.get("incomplete") or not row["counts"].get("path"):
        issue("structure", "model", "尚未完成函式路徑分析")
    for gap in f["gaps"]:
        issue("structure", "model", gap)
    for group, counts in row["counts"].items():
        if counts.get("OPEN") or counts.get("UNKNOWN") and not counts.get("PROVEN_ALL"):
            issue("structure", group, "未知集合" if counts.get("UNKNOWN") else "仍有未解候選")
    faults = defaultdict(list)
    differences = []
    for i, s in enumerate(row["samples"]):
        if s.get("unverified"):
            faults[s["unverified"]].append(i)
        if s.get("confirmed"):
            differences.append(i)
    for reason, samples in faults.items():
        code = (
            "environment"
            if reason.startswith(("platform ", "environment ", "import "))
            or "ImportError" in reason
            or "ModuleNotFoundError" in reason
            else "timeout"
            if "逾時" in reason
            else "execution"
        )
        issue("execution", code, reason, samples=samples)
    if differences:
        issue("business", "difference", "兩份原版副本重現差異", "CONFIRMED", differences)
    if (
        not f["rules"]
        or row["conflict"]
        or row["missing_basis"]
        or f.get("contracts")
        and not any(r.get("template") == "length" for r in f["rules"])
    ):
        issue("business", "approval", "規則衝突" if row["conflict"] else "缺少適用的核定預期", "QUESTION")
    if set(range(len(f["rules"]))) - set(row["rule_hits"]) - set(row.get("proved_rules", [])):
        issue("business", "rule", "部分核定規則尚無實測或證明")
    for err in row["diagnostics"]:
        if err not in faults:
            issue("business", "rule", err)
    mutation = f.get("mutation", {})
    status = mutation.get("state")
    if status in ("GAP", "NO_TEST"):
        issue("tests", "test", "有效變異未被抓到" if status == "GAP" else "缺少相關測試與斷言", "GAP")
    elif status in ("UNVERIFIED", None):
        issue("tests", "mutation", mutation.get("reason", "尚未檢查變異"))
    elif status == "NO_OPERATOR" and not mutation.get("assertions"):
        issue("tests", "test", "沒有可驗證的相關斷言", "GAP")
    row.update(states=[x for x in ORDER if any(i["state"] == x for i in issues)] or ["MATCH"], issues=issues)


def summarize_checks(funcs, rows, warnings, finished):
    items = {a: set() for a in LABELS}
    grouped = {}

    def add(k, source, area, code, reason, state, samples):
        items[area].add(k)
        g = grouped.setdefault(
            (area, code, reason),
            dict(
                area=area,
                code=code,
                reason=reason,
                state=state,
                action=ACTIONS[code],
                targets=[],
                inputs=0,
            ),
        )
        g["targets"].append(dict(id=k, source=source, samples=samples))
        g["inputs"] += len(samples)

    active = 0
    for k, f in funcs.items():
        if rows[k].get("classification") == "declaration":
            continue
        active += 1
        for issue in rows[k]["issues"]:
            add(k, f"{f['path']} L{f['line']}", **issue)
    for i, (path, detail) in enumerate(warnings):
        add("module/" + str(i), path, "execution", "model", detail, "UNVERIFIED", [])
    if not finished or not active:
        add("project", "project", "execution", "pending", "執行尚未完成或無可驗證入口", "UNVERIFIED", [])
    result = {}
    for a, label in LABELS.items():
        extra = sum(k not in funcs for k in items[a])
        result[a] = dict(
            label=label,
            total=active + extra,
            met=active + extra - len(items[a]),
            passed=bool(active and not items[a]),
            blocked=len(items[a]),
        )
    blockers = sorted(
        grouped.values(),
        key=lambda g: (
            g["state"] != "CONFIRMED",
            -len(g["targets"]),
            -g["inputs"],
            g["code"],
            g["reason"],
        ),
    )
    counts = Counter(s for row in rows.values() for s in row["states"])
    if warnings or not finished or not active:
        counts["UNVERIFIED"] = max(1, counts["UNVERIFIED"])
    state = next(s for s in ORDER if counts[s]) if finished else "PAUSED"
    assert (state == "MATCH") == all(a["passed"] for a in result.values())
    return result, blockers, counts, state
