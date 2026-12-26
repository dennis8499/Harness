"""The requirements boundary has no dependency on product tasks, tests or C1–C3."""
import handoff
from reconcile import read_json, require, equal
import architecture


def compile_cases(work, ledger, report, *, parse=False):
    from verify import valid_mutations
    from reconcile import required_checks
    from workspace import validate_sources
    import intake
    import inquiry
    import source_units

    rows = [r for r in report["checks"] if r["engine"] not in ("architecture", "contract", "semantics")]
    semantic = inquiry.check(work, ledger, rows, requirements_only=True)
    rows.append(semantic)
    if semantic["questions"] or semantic.get("pending") or any(source_units.conflicts(ledger)):
        return None
    bare = dict(ledger, development=dict(frontend=[], backend=[], database=[]))
    keys = required_checks(bare) - {(k, "architecture") for k in architecture.SECTIONS}
    if {(r["id"], r["engine"]) for r in rows} != keys or len(rows) != len(keys) or not valid_mutations(rows, ledger):
        return None
    deferred = {a["id"] for a in ledger["acceptance"] if a.get("after_implementation") is True}
    pending = set()
    for r in rows:
        if r["status"] == "PASS" and r.get("detail"):
            continue
        if (r["engine"] == "manual" and r["id"] in deferred and r["status"] == "UNVERIFIED"
                and r["detail"].startswith("尚待實證")):
            pending.add(r["id"])
        else:
            return None
    plan = read_json(work/"plan.json")
    require(plan["version"] == ledger["version"], "計畫與需求帳版本不同")
    intake.validate(read_json(work/"request.json"), plan, work.parents[2])
    validate_sources(plan, ledger)
    subject = report["subject"]
    data = handoff.manifest(dict(plan, tasks=[], checks=[]), bare, report, subject, pending)
    fixed = {row["id"]:row.get("fixed", {}) for row in rows if row["engine"] == "hypothesis"}
    for case in data["scenarios"]:
        if "args" not in case:
            continue
        actual = fixed[case["ac"]].get(case["id"], {})
        require(equal(case["args"], actual.get("source_args")) and "actual" in actual
                and equal(case["expect"], actual["actual"]), f"{case['id']} 固定算例未取得同版模型結果")
        case["model"] = actual
    if parse:
        handoff.check_feature(work, handoff.gherkin(ledger["title"], data), data)
    return data


def outputs(ledger, report):
    cases = report.get("verified_cases")
    return handoff.artifacts(ledger, cases) if cases else {}


def confirm_plan(ledger, report, data, documents):
    """Only plan bindings and the revision header may differ from the checked feature."""
    cases = report.get("verified_cases")
    require(cases and cases["subject"] == data["subject"] == report["subject"], "缺少同版需求驗證情境")
    expected = handoff.gherkin(ledger["title"], cases)
    require(documents["scenarios.feature"].partition(b"\n")[2] == expected.partition(b"\n")[2],
            "計畫 Gherkin 與驗證情境不同")
    for recorded, planned in zip(cases["scenarios"], data["scenarios"], strict=True):
        keys = ("tasks", "checks", "development", "tests", "model")
        def core(item):
            return {k:v for k,v in item.items() if k not in keys}
        require(equal(core(recorded), core(planned)), f"{recorded['id']} 與已驗證案例不同")
