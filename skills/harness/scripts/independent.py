"""Validate host-reported delegation and bind the review to the exact work it covers."""
from reconcile import read_json, require, text
from reviewing import _reason
from workspace import hash_object, strings

REVIEW_EFFORTS = ("low", "medium", "high", "xhigh", "max")


def policy(stage, plan, ledger):
    risks = sorted({c["risk"] for c in ledger["claims"]} - {"standard"})
    complex_work = bool(risks or len(plan["repos"]) > 1 or ledger["kind"] == "bugfix"
                        or any(e.get("dynamic") for e in plan["architecture"]["relationships"]))
    visual = any(a.get("exclusion", {}).get("category") == "ui" for a in ledger["acceptance"])
    implementation = stage == "implementation-review"
    return dict(stage=stage, risks=risks, visual=visual, read_only=True,
                capability="code-review" if implementation else "requirements-and-architecture",
                effort="xhigh" if complex_work else "high" if implementation else "medium",
                selection="依宿主可用模型和風險選擇，無法指定時揭露沿用設定與限制")


def template(stage, subject, plan, ledger):
    return dict(policy=policy(stage, plan, ledger), delegation=dict(stage=stage, subject=subject,
                agent_id="", dispatch_id="", selection="", model="", effort="", rationale="", limitation=""))


def validate(data, stage, subject, plan, work=None):
    require(data.get("mode") == "independent", "須由獨立 Review Agent 審查，自審只能交草稿")
    d = data.get("delegation")
    strict = plan.get("evidence_version") == 8
    human = strict and isinstance(d,dict) and d.get("selection") == "human"
    keys = ("dispatch_id","agent_id","selection","rationale") + (() if human else ("model","effort"))
    require(isinstance(d, dict) and d.get("stage") == stage and d.get("subject") == subject == data.get("subject")
            and all(text(d.get(k)) for k in keys),
            "缺少同階段同版本的獨立派工紀錄")
    authors = strings(plan.get("authors"), "authors")
    reviewer = d["agent_id"].strip().casefold()
    require(reviewer == data["by"].strip().casefold() and reviewer not in
            {"self", "author", "implementer", "main", "root", "/root", *(a.strip().casefold() for a in authors)},
            "獨立審查者不能是作者或實作者")
    for k in ("dispatch_id", "agent_id", "rationale") + (() if human else ("model",)):
        _reason(d[k], "派工 " + k)
    if strict:
        import review_trust
        require(work is not None and not reviewer.endswith("fixture") and not d["dispatch_id"].startswith("fixture-"),
                "缺少真實工作或使用合成審查")
        review_trust.confirm(work, data, stage)
    if human:
        return
    if d["selection"] == "host_default":
        _reason(d.get("limitation"), "宿主無法指定模型或思考強度的限制")
        require(d["effort"] in (*REVIEW_EFFORTS, "host_default", "unknown"), "未揭露思考強度")
    else:
        require(d["selection"] == "selected" and d["model"].casefold() not in ("host_default","unknown","default")
                and d["effort"] in REVIEW_EFFORTS, "請記錄實際選擇的模型和思考強度")


def confirm(work, data, stage, subject, plan):
    from delivery import archived
    validate(data, stage, subject, plan, work)
    require(data["verdict"] == "PASS", "審查結論不符")
    for key, item in data.get("group_reviews", {}).items():
        batch = archived(work, item["proof"])
        validate(batch, stage, item["subject"], plan, work)
        require((item["subject"] == subject or stage == "plan-review" and item.get("reused_from"))
                and batch["groups"].get(key) == item["note"] and batch["by"] == item["by"]
                and item["mode"] == "independent", f"{key} 分批審查來源不符")


def comparisons(work, plan, ledger, proofs, excluded):
    from delivery import archived
    from tracing import feature_map
    current = {k:archived(work, v) for k,v in proofs.items()}
    actual = feature_map(ledger, plan, current, proofs)
    scenarios = read_json(work/"scenarios.json")["scenarios"]
    return {s["id"]:dict(digest=hash_object([s,actual[s["id"]]]),
                         result="UNVERIFIED" if any(e["case"] == s["id"] for e in excluded) else "PASS",
                         judgment="") for s in scenarios}


def compare(record, expected):
    notes = record.get("case_review")
    require(isinstance(notes, dict) and notes.keys() == expected.keys(), "實作審查須逐例比較 Gherkin 與結果")
    seen = set()
    for key, row in expected.items():
        entry = notes[key]
        require(isinstance(entry, dict) and entry.get("digest") == row["digest"]
                and entry.get("result") == row["result"], f"{key} 案例結果、範圍或版本不符")
        _reason(entry.get("judgment"), key)
        note = entry["judgment"].replace(key, "").replace(row["result"], "").strip(" ·：:。-").casefold()
        _reason(note, key)
        require(note not in seen, f"{key} 缺少逐例判斷")
        seen.add(note)
