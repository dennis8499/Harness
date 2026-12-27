"""Explicit, separate post-build observations. Never discount an automatic check."""
from reconcile import require, text


def validate(ac):
    if "exclusion" not in ac:
        return
    item = ac["exclusion"]
    require("manual" in ac and ac.get("after_implementation") is True
            and isinstance(item, dict) and set(item) == {"category", "reason"}
            and item["category"] in ("human", "ui", "external") and text(item["reason"]),
            f"{ac['id']} 只能明列須真人、實機畫面或外部服務的獨立人工觀測與原因")


def eligible(plan, ledger, pending):
    items = {}
    for ac in ledger["acceptance"]:
        if "exclusion" not in ac:
            continue
        validate(ac)
        case = ac["case_id"]
        checks = [c for c in plan["checks"] if case in c["cases"] and c["kind"] == "human"]
        require(len(checks) == 1 and checks[0]["cases"] == [case] and checks[0]["ac"] == [ac["id"]],
                f"{case} 須拆為單獨人工檢查，保留所有自動驗證")
        if ac["id"] in pending:
            key = checks[0]["id"]
            items[key] = dict(check=key, ac=ac["id"], case=case, observation=ac["manual"], **ac["exclusion"])
    if items:
        require(any(c["kind"] == "auto" for c in plan["checks"]), "未驗證項不能代替可執行的本機檢查")
        for edge in plan["architecture"]["relationships"]:
            require(any(c["id"] not in items and any(set(a["claims"]).intersection(edge["claims"])
                        for a in c["assertions"]) for c in plan["checks"]),
                    f"{edge['id']} C4 仍需要可實測的直接相依，請拆出本機案例")
    return items


def remaining(work, items, events):
    # Even a stale failure/invalidated observation must be resolved with fresh evidence.
    from delivery import archived
    if not items:
        return []
    cases, checks, claims, acceptance = set(), set(), set(), set()
    frozen = None
    mappings = {}

    def claim_map(version):
        if version is None:
            return {}
        if version not in mappings:
            ledger = archived(work, version)["ledger"]
            mappings[version] = {r["id"]: r["ac"] for r in ledger["claims"]}
        return mappings[version]

    for event in events:
        if event["event"] == "plan":
            frozen = event["frozen"]
        elif event["event"] == "check" and "stage" not in event:
            checks.add(event["check"])
            for row in archived(work, event["proof"])["observations"]:
                cases.add(row["case"])
                claims.add(row["claim"])
                acceptance.add(claim_map(frozen).get(row["claim"]))
    # Either the original acceptance ID or a retained claim can survive a replan.
    if claims:
        acceptance.update(ac for key, ac in claim_map(frozen).items() if key in claims)
    return [item for item in items.values() if item["case"] not in cases
            and item["check"] not in checks and item["ac"] not in acceptance]


def describe(items):
    if not items:
        return {}
    return dict(exclusions=items, verdict="PASS_WITH_EXCLUSIONS",
                message=f"可驗證範圍通過，另有 {len(items)} 項未驗證")
