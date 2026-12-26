"""Persistent agent handoff for one verification scope. This process cannot edit the product."""

from __future__ import annotations

import copy
import json
import sqlite3
from contextlib import closing
from pathlib import Path

import supplements
import vocabulary
import targeted
from catalog import local, read, require, save, signature
from changes import label
from report import inputs
from complete import current, full_command
from ledger import same
from product import ERRORS

PRIORITY = {
    "difference": 1,
    "environment": 2,
    "timeout": 2,
    "execution": 2,
    "entry": 2,
    "rule": 3,
    "path": 4,
    "flow": 4,
    "model": 4,
    "test": 5,
    "mutation": 5,
    "approval": 6,
    "pending": 0,
}
ENGINES = ("z3", "hypothesis", "crosshair")


def evidence_key(row):
    # Preserve the expectation and the side effects, even if line numbers move.
    return dict(
        args=row["args"],
        expected=row.get("expected"),
        checks=[
            {k: v for k, v in c.items() if k in ("expected", "observe")}
            for c in row.get("checks", [])
            if not c["match"]
        ],
        variant=row.get("variant"),
        linked="origin_check" in row,
    )


def batches(folder, funcs, spec):
    groups = {}
    for x in read(folder / "counterexamples.json"):
        f = funcs[x["id"]]
        cause = spec.get("causes", {}).get(label(f), x.get("cause", label(f)))
        require(isinstance(cause, str) and cause.strip(), "缺少根因分組")
        group = groups.setdefault(cause, dict(priority=1, cause=cause, files=[], witnesses=[]))
        if x["source"] not in group["files"]:
            group["files"].append(x["source"])
        item = dict(
            target=label(f),
            **evidence_key(x),
            actual=x.get("actual", x.get("error")),
            repeat=x.get("repeat"),
            effects=x.get("effects"),
        )
        if item["linked"]:
            item["origin"] = x["origin_check"]
        else:
            item["fid"] = x["id"]
        if item not in group["witnesses"]:
            group["witnesses"].append(item)
    return targeted.retain(folder, funcs, list(groups.values()))


def matched(w, funcs, rows, links):
    ids = [k for k, f in funcs.items() if label(f) == w["target"]]
    if len(ids) != 1:
        return False
    k = ids[0]
    if w["linked"]:
        return any(
            same(s["args"], w["args"])
            and "actual" in s
            and same(s["actual"], w["expected"])
            and same(s["expected"], w["expected"])
            for link in links
            if link["target"] == k and link["states"] == ["MATCH"]
            for s in link["samples"]
        )
    for sample in rows[k]["samples"]:
        if sample.get("unverified") or sample.get("conflict") or not same(sample["args"], w["args"]):
            continue
        if sample.get("variant") != w.get("variant"):
            continue
        valid = [
            {key: v for key, v in c.items() if key in ("expected", "observe")}
            for c in sample.get("checks", [])
            if c["match"]
        ]
        if w["checks"] and all(any(same(expected, x) for x in valid) for expected in w["checks"]):
            return True
    return False


def plan_cycle(record, folder, c, spec, revision):
    funcs = read(folder / "functions.json")
    rows = read(folder / "results.json")
    links = read(folder / "supplements.json").get("links", [])
    groups = batches(folder, funcs, spec)
    queue = []
    active = {label(f) for k, f in funcs.items() if rows[k].get("classification") != "declaration"}
    original = record.setdefault("original", sorted(active))
    missing = sorted(set(original) - active)
    checks = {(x["suite"], x["check"]["id"], label(funcs[x["target"]])) for x in links}
    required = {tuple(x) for x in record.get("checks", [])}
    if required - checks:
        queue.append(
            dict(
                priority=2,
                action="RESTORE_SCOPE",
                targets=sorted(required - checks),
                reason="檢查已移除或重新對應，請保留原檢查",
            )
        )
    record["checks"] = sorted(required | checks)
    if missing:
        queue.append(
            dict(
                priority=2, action="RESTORE_SCOPE", targets=missing, reason="原範圍缺少實作，請核對移動或刪除"
            )
        )
    verified = {
        label(funcs[x["target"]])
        for x in links
        if x["states"] == ["MATCH"]
        and all(x["engines"].get(engine, {}).get("status") == "PASS" for engine in ENGINES)
        and any("actual" in s for s in x["samples"])
    }
    technical = spec.get("technical", {})
    require(
        all(t in active and isinstance(v, str) and v.strip() for t, v in technical.items()),
        "技術目標需有分類依據",
    )
    uncovered = sorted(active - verified - set(technical))
    for receipt in record["decisions"]:
        if receipt["action"] != "approve":
            continue
        old = receipt["group"]
        receipt.pop("verified", None)
        if receipt["revision"] == revision:
            queue.append(dict(priority=0, action="FIX_APPROVED", scope=receipt["scope"], group=old))
        elif (
            receipt.get("targeted", {}).get("revision") == revision
            and receipt["targeted"]["state"] == "MATCH"
            and (
                all(matched(w, funcs, rows, links) for w in old["witnesses"])
                or all(
                    not w["linked"]
                    or any(
                        x["suite"] == w["adapter"][0]
                        and x["check"]["id"] == w["adapter"][1]
                        and x["states"] == ["MATCH"]
                        for x in links
                    )
                    for w in old["witnesses"]
                )
            )
        ):
            receipt["verified"] = c["run"]
        elif not any(g["cause"] == old["cause"] for g in groups):
            queue.append(
                dict(
                    priority=0, action="REPLAY_ORIGINAL", group=old, reason="保留原反例、預期與回歸測試後重驗"
                )
            )
    for group in groups:
        if any(
            r.get("id") == group["id"] and (r["action"] == "defer" or r["revision"] == revision)
            for r in record["decisions"]
        ):
            continue
        queue.append(dict(priority=1, action="REQUEST_APPROVAL", group=group))
    for b in c["blockers"]:
        if b["code"] != "difference":
            queue.append(
                dict(
                    priority=PRIORITY.get(b["code"], 6),
                    action="DECIDE" if b["code"] == "approval" else "INVESTIGATE",
                    blocker=b,
                )
            )
    if uncovered:
        queue.append(
            dict(
                priority=3,
                action="MODEL_AND_REPLAY",
                targets=uncovered,
                reason="補齊獨立規格、三引擎與實際產品觀測",
            )
        )
    queue.sort(key=lambda q: (q["priority"], -len(q.get("blocker", {}).get("targets", []))))
    for item in queue:
        item["key"] = signature(item)[:20]
    skips = {r["key"] for r in record["decisions"] if r["action"] == "blocked" and r["revision"] == revision}
    upcoming = [q for q in queue if q["key"] not in skips]
    next_item = upcoming[0] if upcoming else {}
    gates = c["assessments"]
    done = (
        not queue
        and not groups
        and bool(active)
        and c["complete"]
        and c["state"] == "MATCH"
        and set(gates) == {"execution", "structure", "business", "tests"}
        and all(x["passed"] and x["total"] for x in gates.values())
    )
    action = next_item.get("action")
    state = (
        "COMPLETED"
        if done
        else "PAUSED"
        if not c["complete"]
        else "BLOCKED"
        if not upcoming
        else "WAITING_APPROVAL"
        if action == "REQUEST_APPROVAL"
        else "WAITING_DECISION"
        if action == "DECIDE"
        else "REVERIFYING"
        if next_item["priority"] == 0
        else "RUNNING"
    )
    record.update(queue=queue, groups=groups)
    rechecks = [
        d["targeted"] for d in record["decisions"] if d.get("targeted", {}).get("revision") == revision
    ]
    return dict(
        state=state,
        run=c["run"],
        revision=revision,
        project=c["revision"],
        gates=gates,
        complete=done,
        full_state=c["state"],
        report=str(folder / "REPORT.md"),
        next=next_item,
        remaining=len(queue),
        targeted=rechecks,
        deferred=[g["id"] for g in groups if not any(q.get("group") == g for q in queue)],
        delta=c["delta"],
        modeled=len(verified),
        unmodeled=uncovered,
    )


def apply(record, response, revision, root):
    require(
        response.get("revision") == revision == record["result"].get("revision"), "版本已變更，請重新核對本輪"
    )
    action = response["action"]
    require(action in ("approve", "defer", "blocked", "retry"), "回覆方式無效")
    if action == "retry":
        record["decisions"] = [r for r in record["decisions"] if r["action"] != "blocked"]
        return
    require(response.get("quote", "").strip(), "請保留回覆原文或阻擋依據")
    event = dict(action=action, revision=revision, quote=response["quote"])
    item = record["result"]["next"]
    if action == "blocked":
        require(item["key"] == response["key"] and response["solution"].strip(), "請列出阻擋項目與解法")
        event.update(key=item["key"], solution=response["solution"])
    else:
        require(
            item.get("action") == "REQUEST_APPROVAL" and response["id"] == item["group"]["id"],
            "批次不符或已處理",
        )
        group = item["group"]
        event.update(group=group, id=group["id"])
        if action == "approve":
            scope = response["scope"]
            require(
                isinstance(scope, list) and scope and set(group["files"]) <= set(scope),
                "核准需列明受影響的程式與測試",
            )
            for p in scope:
                require(p and local(root, p) != root and not local(root, p).is_dir(), "需逐檔列出核准範圍")
            event.update(scope=scope)
    record["decisions"].append(event)


def report(work, record, db, result):
    record["result"] = result
    result["history"] = str(work / "iteration.sqlite3")
    result["handoff"] = str(work / "CYCLE.md")
    db.execute("insert into history(doc) values(?)", (json.dumps(record, ensure_ascii=False),))
    db.commit()
    lines = [
        "# 原範圍驗證進度",
        "",
        result["state"],
        "",
        f"專案 {record['root']}",
        "",
        "## 下一步",
        "",
        json.dumps(result.get("next", {}), ensure_ascii=False, indent=2),
        "",
    ]
    if result.get("report"):
        lines += [f"[本輪全案報告]({Path(result['report']).as_uri()})", ""]
    for r in result.get("targeted", []):
        lines.append(
            f"- [定向 {r['state']}]({Path(r['report']).as_uri()})　原反例 {r['witnesses']}，控制組 {r['controls']}，符合 {r['matched']}"
        )
    for key, g in result.get("gates", {}).items():
        lines.append(f"- {g['label']}　{g['met']}/{g['total']}")
    lines += ["", "## 尚待處理", ""]
    for item in record.get("queue", []):
        lines.append(
            f"- P{item['priority']}　{item['action']}　"
            + item.get(
                "reason", item.get("blocker", {}).get("reason", item.get("group", {}).get("cause", ""))
            )
        )
    lines += ["", "## 決議與重驗", ""]
    for d in record["decisions"]:
        lines.append(
            f"- {d['action']}　{d.get('id', '')}　{d['quote']}　{d.get('solution', '')}　{d.get('verified', '')}"
        )
    save(work / "CYCLE.md", "\n".join(lines) + "\n")
    return result, 0 if result.get("complete") else 3 if result["state"].startswith("WAITING") else 2


def command(args, root, index, work):
    work.mkdir(exist_ok=True, parents=True)
    answers_path = local(work, "language-answers.json")
    prior = read(answers_path) if answers_path.is_file() else {}
    if args.command != "cycle":
        lang = supplements.manifest(root, args.evidence).get("language", {})
        if args.command == "resolve":
            prior = vocabulary.answer(root, lang, read(args.file)["language"], prior)
            if not args.preview:
                save(answers_path, prior)
        v = vocabulary.view(root, lang, prior)
        if args.command == "glossary":
            save(work / "GLOSSARY.md", vocabulary.markdown(v))
        return v, 0 if v["state"] == "READY" else 3

    with closing(sqlite3.connect(local(work, "iteration.sqlite3"))) as db:
        db.execute("create table if not exists history(id integer primary key, doc text not null)")
        db.execute("begin immediate")
        row = db.execute("select doc from history order by id desc limit 1").fetchone()
        record = json.loads(row[0]) if row else dict(root=str(root), decisions=[], result={})
        require(record["root"] == str(root), "此工作目錄屬於其他專案")

        def emit(state, **extra):
            return report(work, record, db, dict(state=state, complete=False, **extra))

        if args.pause:
            return emit("PAUSED", next=dict(action="RESUME"))
        if record.get("evidence") and not args.evidence:
            args.evidence = Path(record["evidence"])
        if not args.evidence:
            return emit(
                "RUNNING", next=dict(action="ALIGN", message="建立專案外詞彙與雙帳清單後帶入 --evidence")
            )
        args.evidence = args.evidence.absolute()
        record["evidence"] = str(args.evidence)
        spec, language, stamp = supplements.describe(root, index, args.evidence, prior)
        if language["state"] != "READY":
            return emit(
                "RUNNING" if language["state"] == "DRAFT" else "WAITING_DECISION",
                next=dict(action="ALIGN", questions=language["questions"]),
                revision=language["revision"],
            )
        opts = {
            key: getattr(args, key)
            for key in ("loop_bound", "recursion_bound", "executor", "examples", "case_timeout")
        }
        opts.update(
            dotnet_bundle=str(args.dotnet_bundle.absolute()) if args.dotnet_bundle else None,
            inputs=str(args.inputs.absolute()) if args.inputs else None,
        )
        require(
            record.setdefault("scope", opts) == opts, "原範圍、環境或界限已改變，請沿用原參數或另開工作目錄"
        )
        decisions = local(work, "decisions.json")
        version = signature(
            [
                inputs(root, index, None),
                stamp,
                opts,
                read(decisions) if decisions.exists() else {},
                index["skipped"],
            ]
        )
        previous = record.get("result", {})
        marker = work / "latest-full.json"
        pending = work / "in-progress.json"
        call = copy.copy(args)
        call.command = "full"
        call.work = work
        call.incremental = True
        call.resume = pending.exists()
        if marker.exists() and not call.resume:
            if read(marker).get("snapshot") and record.get("version") == version:
                call.resume = True
            if args.file:
                require(not call.resume, "請先完成中斷的工作")
                probe = copy.copy(call)
                probe.command = "coverage"
                summary, _ = full_command(probe, root, work, index)
                require(summary["run"] == previous.get("run"), "報告已更新，請重新檢視本輪")
        response = read(args.file) if args.file else {}
        if response:
            apply(record, response, version, root)
        rechecks = []
        for d in record["decisions"]:
            if d["action"] != "approve" or d["revision"] == version and not args.targeted:
                continue
            last = d.get("targeted", {})
            if (
                last.get("revision") != version
                or args.targeted
                or response.get("action") == "retry"
                or not Path(last["report"]).is_file()
                or signature(read(Path(last["report"]))) != last["digest"]
            ):
                d["targeted"] = targeted.verify(root, index, work, spec, call, d["group"], version)
            rechecks.append(d["targeted"])
        if rechecks:
            _, _, after = supplements.describe(root, index, args.evidence, prior)
            require(after == stamp, "定向重驗期間補驗資料已改變")
        if args.targeted:
            require(rechecks, "沒有已核准待重驗的批次")
            return emit("REVERIFYING", revision=version, targeted=rechecks, next=dict(action="RESUME_FULL"))
        reuse = False
        if (
            not call.resume
            and previous.get("revision") == version
            and previous.get("run")
            and marker.exists()
            and response.get("action") != "retry"
        ):
            probe = copy.copy(call)
            probe.command = "coverage"
            try:
                summary, _ = full_command(probe, root, work, index)
                reuse = summary["complete"]
            except ValueError:
                pass
        record["version"] = version
        if not reuse:
            try:
                full_command(call, root, work, index)
            except (*ERRORS, RuntimeError, sqlite3.Error) as error:
                return emit(
                    "BLOCKED",
                    revision=version,
                    next=dict(
                        action="REPAIR_INPUT",
                        reason=str(error),
                        solution="核對 prepare、補驗清單及版本，排除阻擋後 cycle --resume",
                    ),
                )
        target, c = current(work)
        folder = local(target, c["snapshot"]) if c.get("snapshot") else target
        result = plan_cycle(record, folder, c, spec, version)
        return report(work, record, db, result)
