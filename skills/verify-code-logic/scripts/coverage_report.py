"""Version-bound evidence. Incomplete enumeration never produces a final denominator."""

from __future__ import annotations

from pathlib import Path
from changes import delta, overview
from assessments import summarize_checks

from catalog import read, save, signature
from contracts import follow_up
from measure import results
from paths import get, pack, tasks
from report import LABELS

METRICS = {
    "functions": "函式",
    "branches": "分支",
    "paths": "函式路徑",
    "flows": "跨函式／跨層流程",
    "rules": "核定規則實測",
    "basis": "已核對商業預期的函式路徑",
    "mutation": "指定測試辨識變異",
}


def summarize(db, complete, reused):
    funcs = tasks(db)
    info = get(db, "contracts")
    evidence = results(db, funcs)
    from supplements import integrate

    supplemental = (
        get(db, "supplements") if db.execute("select 1 from meta where key='supplements'").fetchone() else {}
    )
    integrate(supplemental, evidence, funcs)
    warnings = get(db, "gaps") + info["gaps"]
    metric = {k: dict(hit=0, total=0) for k in METRICS}

    def count(k, hit, total):
        metric[k]["hit"] += int(hit)
        metric[k]["total"] += total

    catalog = []
    counterexamples = []
    for k, f in funcs.items():
        row = evidence[k]
        states = row["states"]
        hit = set(f.get("observed", []))
        count("functions", "entry" in hit, 1)
        count("rules", len(row["rule_hits"]), len(f["rules"]))
        edges = set(row["feasible_edges"])
        if not c_complete(f, row):
            edges.update(f["edges"])
        count("branches", len(hit.intersection(edges)), len(edges))
        for group in ("path", "flow"):
            obs = row["counts"].get(group, {})
            count(
                group + "s",
                obs.get("HIT", 0),
                obs.get("HIT", 0) + obs.get("OPEN", 0) + obs.get("PROVEN", 0),
            )
            if group == "path":
                count(
                    "basis",
                    row["basis_hits"],
                    obs.get("HIT", 0) + obs.get("OPEN", 0) + obs.get("PROVEN", 0),
                )
        mutation = f.get("mutation", {}).get("state")
        if mutation in ("GAP", "DETECTED"):
            count("mutation", mutation == "DETECTED", 1)
        for s in row["confirmed"]:
            counterexamples.append(dict(id=k, name=f["name"], source=f["path"], **s))
        catalog.append(
            dict(
                id=k,
                target_key=f.get("target_key", k),
                path=f["path"],
                name=f["name"],
                line=f["line"],
                states=states,
                classification=row.get("classification", "executable"),
                mutation=f.get("mutation"),
                question_id=f.get("question"),
                decision_stamp=signature(f["rules"]),
                rule_evidence=f["rules"],
                paths=row["counts"],
                candidates=f.get("candidates", {}),
                compressed=f.get("compressed", []),
                probes=f.get("frontier", 0),
                refinements=f.get("refined", 0),
                observed=sum("actual" in s and "source" not in s for s in row["samples"]),
                nested=sum("source" in s for s in row["samples"]),
                entry="entry" in hit,
                direct=f["direct"],
                module=f.get("module", False),
                bounds=f.get("bounds", []),
                fixture=f.get("fixture"),
                constructor=f.get("constructor"),
                implementations=f.get("implementations", []),
                proofs=row["proofs"],
                certificate=row["certificate"],
                proved_rules=row["proved_rules"],
                basis_hits=row["basis_hits"],
                missing_basis=row["missing_basis"],
                gaps=f["gaps"] + row["diagnostics"],
                uncovered=sorted(edges - hit),
                missing_rules=[
                    i for i in range(len(f["rules"])) if i not in row["rule_hits"] + row["proved_rules"]
                ],
            )
        )
    pending = db.execute("select count(*) from task where done=0").fetchone()[0]
    waiting = db.execute("select count(*) from sample where record is null").fetchone()[0]
    assessments, blockers, counter, state = summarize_checks(
        funcs, evidence, warnings, complete and not (pending or waiting)
    )
    questions = follow_up(funcs, info, evidence)
    for group in ("path", "flow"):
        if any(f.get("candidates", {}).get(group, 0) is None for f in funcs.values()):
            metric[group + "s"]["total"] = None
            if group == "path":
                metric["basis"]["total"] = None
    if pending or any(f.get("incomplete") for f in funcs.values()):
        for row in metric.values():
            row["total"] = None
    coverage = dict(
        state=state,
        counts=dict(counter),
        assessments=assessments,
        blockers=blockers,
        evidence_index=dict(
            samples="results.json",
            procedures="functions.json",
            proofs="proofs.json",
            paths="paths.sqlite3",
            environment="environment.json",
        ),
        complete=complete,
        metrics=metric,
        unresolved=warnings,
        functions=catalog,
        pending=pending,
        waiting=waiting,
        reused=reused,
        options=get(db, "options"),
        revision=get(db, "revision"),
        classifications=[
            dict(
                path=p,
                sha256=x["sha256"],
                role=x["role"],
                classification="entry"
                if p in {f["path"] for f in funcs.values()}
                else "unresolved"
                if any(s == p for s, _ in warnings)
                else "declaration"
                if x["role"] == "product"
                else x["role"],
            )
            for p, x in get(db, "inventory").items()
        ]
        if db.execute("select 1 from meta where key='inventory'").fetchone()
        else [],
        supplements=supplemental.get("records", []),
        scope="bounded",
        questions=len(questions),
    )
    return coverage, evidence, questions, counterexamples


def c_complete(f, row):
    return bool(row["counts"].get("path")) and not f["gaps"]


def markdown(c):
    opt = c["options"]
    lines = [
        "# 全案商業邏輯驗證",
        "",
        f"**{c['state']}**　版本 {c['revision'][:16]}　執行環境 {opt['executor']}",
        f"迴圈界限 {opt['loop_bound']} 次，遞迴界限 {opt['recursion_bound']} 層。"
        "符合僅適用於列明版本、規則、模型域與已觀測案例。",
        "",
        f"待列舉函式 {c['pending']}，待處理輸入 {c['waiting']}，沿用函式 {c['reused']}。",
        "",
        f"已取得回傳值 {c['progress']['observed']} 筆。逐筆證據僅限本輪，路徑候選另見 coverage.json。",
        "",
        "| 項目 | 已觀測／範圍 |",
        "|---|---|",
    ]
    for item in c["assessments"].values():
        lines.append(f"| {item['label']} | {item['met']} / {item['total']} |")
    for k, label in METRICS.items():
        m = c["metrics"][k]
        value = (
            f"{m['hit']} / 分母未定"
            if m["total"] is None
            else f"{m['hit']} / {m['total']}"
            if m["total"]
            else "無可計算項目"
        )
        lines.append(f"| {label} | {value} |")
    lines.extend(["", "## 優先補驗項目", ""])
    for b in c["blockers"][:12]:
        lines.append(
            f"- {b['reason']}（{len(b['targets'])} 項），{b['action']}。首項 {b['targets'][0]['source']}"
        )
    lines.extend(
        [
            "",
            f"生成 {c['generated']['count']} 筆案例，未納入專案測試計分。詳見 generated_tests.py 與 proofs.json。",
            "",
            "[全部缺口](blockers.json) · [執行環境與範圍](coverage.json)",
        ]
    )
    lines.extend(
        [
            "",
            "大集合保留可重建圖，僅針對選定路徑求解。用 paths 查詢候選及逐筆觀測。未知分母不計百分比。",
            "分母排除精確約束下不可達的路徑。求解未知、未觀測、無法解析及界限外的情形另列缺口。",
            "商業預期按路徑計數，每條至少有一筆可與核定規則對照的實測結果。規則有衝突的函式不計入分子。",
            "證明數為模型中的路徑與規則配對數。僅實跑過的案例不含完整輸入域的保證。",
            "",
            "## 函式與待補證據",
            "",
        ]
    )
    for row in c["functions"]:
        status = "、".join(LABELS[s] for s in row["states"])
        lines.append(f"- {row['path']} L{row['line']}  {row['name']}　{status}　模型證明 {row['proofs']}")
        lines.extend(f"  - {g}" for g in row["gaps"][:6])
    if c["unresolved"]:
        lines += ["", "## 全案未驗證項目", ""]
        lines.extend(f"- {path}　{why}" for path, why in c["unresolved"][:100])
    return "\n".join(lines) + "\n"


def publish(db, target, complete, reused, metadata):
    c, rows, questions, examples = summarize(db, complete, reused)
    c.update(metadata)
    if c.get("snapshot"):
        # Pauses have their own reports but share the run's database and environment.
        base = Path(*(".." for _ in Path(c["snapshot"]).parts))
        for key in ("paths", "environment"):
            c["evidence_index"][key] = (base / c["evidence_index"][key]).as_posix()
    supplement = get(db, "supplements")
    save(target / "supplements.json", supplement)
    if supplement:
        from vocabulary import markdown as vocabulary_md

        save(target / "GLOSSARY.md", vocabulary_md(supplement["language"]))
        c["evidence_index"]["supplements"] = "supplements.json"
    old = get(db, "prior_run")
    prior = read(Path(c["progress"]["database"]).parent.parent / old / "coverage.json") if old else {}
    c["delta"] = delta(c, prior)
    save(target / "delta.json", c["delta"])
    generated = [
        dict(
            id=k,
            sample_key=s.get("sample_key"),
            args=s["args"],
            rules=[v["rule"] for v in s["checks"]],
            counterexample=bool(s.get("confirmed")),
        )
        for k, r in rows.items()
        for s in r["samples"]
        if "source" not in s and s.get("checks") and not s.get("unverified") and not s.get("conflict")
    ]
    c["generated"] = dict(count=len(generated), included_in_project=False, runner="generated_tests.py")
    save(target / "generated.json", dict(cases=generated, case_timeout=c["options"]["case_timeout"]))
    save(
        target / "generated_tests.py",
        (Path(__file__).parent / "native" / "generated.py").read_text("utf8"),
    )
    save(target / "coverage.json", c)
    save(target / "blockers.json", c["blockers"])
    save(target / "COVERAGE.md", markdown(c))
    funcs = tasks(db)
    save(target / "functions.json", funcs)
    save(target / "proofs.json", {k: f["certificate"] for k, f in funcs.items() if f.get("certificate")})
    save(target / "contracts.json", get(db, "contracts"))
    save(target / "results.json", rows)
    save(target / "counterexamples.json", examples)
    save(target / "questions.json", questions)
    groups = {}
    for q in questions:
        groups.setdefault((q["priority"], q["group"]), []).append(q["id"])
    summary = [
        dict(priority=p, group=group, count=len(ids), questions=ids) for (p, group), ids in groups.items()
    ]
    save(target / "question-groups.json", summary)
    doc = [
        "# 商業規則待確認",
        "",
        "依序檢視已觀測差異與衝突、副作用與候選規則、其餘行為。核定仍以個別編號為準。",
        "",
        "## 優先核對的群組",
        "",
    ]
    doc.extend(
        f"- P{p} {group}　{len(ids)} 題，首題 {ids[0]}" for (p, group), ids in list(groups.items())[:10]
    )
    doc += ["", "[完整分組](question-groups.json)", ""]
    for q in questions:
        doc += [
            f"## {q['id']}　{q['target']} L{q['line']}",
            "",
            "需核對的行為　" + ("、".join(q["templates"]) or "回傳值與副作用"),
            "",
            "請指定適用條件與預期回傳值，或提供核定的驗收算例。",
            "",
        ]
        for s in q["observations"]:
            doc.append("- " + pack(s))
        for p in q["proposals"]:
            doc.append("- " + p["question"])
        for p in q["suggestions"]:
            doc.append("- 候選規則　" + pack(p))
        for p in q["contracts"]:
            doc.append("- 分層上限不同　" + pack(p))
        doc.append("")
    save(target / "QUESTIONS.md", "\n".join(doc))
    report = markdown(c).replace("| 項目 |", overview(c, examples) + "| 項目 |", 1) + "\n## 已確認反例\n\n"
    for item in examples[:40]:
        bad = [r["expected"] for r in item["checks"] if not r["match"]]
        report += f"- {item['source']} {item['name']}　輸入 {pack(item['args'])}，預期 {pack(bad[0] if len(bad) == 1 else bad)}，實測 {pack(item.get('actual', item.get('error')))}，重跑 {pack(item['repeat'])}，副作用 {pack(item.get('effects', {}))}。\n"
    report += "\n## 待確認的差異\n\n"
    for q in questions:
        for sample in q["observations"]:
            for h in sample.get("hypotheses", []):
                if not h["match"]:
                    report += f"- {q['target']}　預期待確認。採用 {pack(h['reference'])} 時，輸入 {pack(sample['args'])} 應為 {pack(h['expected'])}，實測 {pack(sample['actual'])}。\n"
        for layer in q["contracts"]:
            report += f"- {q['target']}　欄位限制不一致　{pack(layer)}\n"
    report += "\n[規則確認](QUESTIONS.md) · [完整觀測](results.json) · [全部反例](counterexamples.json) · [覆蓋率](coverage.json)\n"
    save(target / "REPORT.md", report)
    return c
