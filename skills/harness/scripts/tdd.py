"""Per-case test-first evidence, derived from the ordered journal, never from file dates."""
from reconcile import require, scenarios, text
from workspace import hash_object, strings
from product_results import confirm, detected, failure_exit


def targets(ledger, check):
    previous = set(strings(check.get("existing_cases", []), check["id"], empty=True))
    roles = {case["id"]:ac.get("role","target") for ac in ledger["acceptance"] for case in scenarios(ac)}
    require(previous <= set(check["cases"]) and not any(roles[k]=="reproduce" for k in previous),
            f"{check['id']} 既有案例範圍錯誤，修錯重現須先失敗")
    return {k for k in check["cases"] if k not in previous and roles[k] != "preserve"}


def validate_plan(plan, ledger):
    from claims import evidence_links
    import re
    designs = {(d["repo"],d["path"]) for layer in ledger["development"].values()
               for d in layer if d["mode"] == "new"}
    for row in plan.get("red_scaffolds", []):
        require(isinstance(row, dict) and (row.get("repo"),row.get("path")) in designs
                and re.fullmatch("[a-f0-9]{64}",row.get("sha256","")), "紅燈骨架須預先指定新設計檔與 SHA-256")
    modeled = {case["id"] for ac in ledger["acceptance"] if "check" in ac for case in scenarios(ac)}
    tested = set()
    for check in plan["checks"]:
        if check["kind"] != "auto":
            continue
        needed = targets(ledger, check)
        repo = next(r for r in plan["repos"] if r["id"] == check["repo"])
        require(repo["baseline"].get("kind") != "new" or needed == set(check["cases"]),
                f"{check['id']} 全新產品不能宣告已有行為")
        tracked = set()
        for claim, case, _, anchor in evidence_links(check):
            tested.add((check["repo"], claim, case))
            if text(anchor.get("failure")) and len(anchor["failure"].strip()) >= 4:
                tracked.add(case)
        require(needed <= tracked, f"{check['id']} 紅燈缺少可辨認的 failure 訊息 {sorted(needed-tracked)}")
    for check in plan["checks"]:
        for claim, case, _, _ in evidence_links(check):
            require(case not in modeled or (check["repo"], claim, case) in tested,
                    f"{check['id']} {case} {claim} 模型案例須有同庫具名自動測試")


def context(work, frozen, check):
    # A task path expansion may keep a pre-change result. Rules, tools, tests and bases must match.
    plan = frozen["plan"]
    repos = {r["id"]:r["path"] for r in plan["repos"]}
    ledger = frozen["ledger"]
    # The initial snapshot binds product inputs. Replanning reads their current
    # bytes, which may include the fix. The actual tests must still match the
    # assertion file digests from the first run, including across revisions.
    paths = {(d["repo"],d["path"]) for layer in ledger["development"].values() for d in layer
             if d.get("mode") in ("new","change")}
    paths.update((check["repo"],a["path"]) for a in check["assertions"])
    files = {(work.parents[2]/repos[r]/p).resolve(): p not in frozen["origin"][r] for r,p in paths}
    mutable = {name for name in ledger["sources"] if (work/name).resolve() in files}
    created = {name for name in mutable if files[(work/name).resolve()]}
    skip = {"plan.json", "ledger.json", *("source/"+name for name in mutable)}
    inputs = {k:v for k,v in frozen["report"]["inputs"].items() if k not in skip}
    rules = dict(ledger, sources=[p for p in ledger["sources"] if p not in created])
    return hash_object([frozen["origin"], rules, inputs, check, plan["repos"], plan["source_map"],
                        plan.get("red_scaffolds", []), frozen["guards"]])


def failures(check, directory, output, info):
    """Only count the named failure, with the planned assertion's diagnostic."""
    failed = {}
    for case, outcomes in info.get("case_results", {}).items():
        for name, outcome in outcomes.items():
            if outcome != "Failed":
                continue
            for a in check["assertions"]:
                if name not in a["tests"] or not text(a.get("failure")) or len(a["failure"].strip()) < 4:
                    continue
                fault = dict(test=name, message=a["failure"], claim=a["claims"][0])
                if detected(check, directory, output, info, fault):
                    failed.setdefault(case, {})[name] = hash_object(a)
                    break
    return failed


def valid_red(check, info, needed):
    results = info.get("case_results", {})
    failed = info.get("failed_assertions", {})
    count = sum(len(row) for row in failed.values())
    if (not needed or set(failed) != needed or info.get("exit") != failure_exit(check)
            or not info.get("report_sha256") or not info.get("output_sha256")
            or info["result"] != "FAILED" or not count or not all(failed.values())
            or info.get("passed", -1) + count != info["count"]
            or set(results) != set(check["cases"])):
        return False
    for case, tests in check["case_tests"].items():
        if set(results[case]) != set(tests):
            return False
        for test in tests:
            token = failed.get(case, {}).get(test)
            if results[case][test] != ("Failed" if token else "Passed"):
                return False
            if token and not any(test in a["tests"] and a.get("failure") and hash_object(a)==token
                                 for a in check["assertions"]):
                return False
    return True


def validate_before(check, info, stage, needed):
    if stage == "red":
        require(valid_red(check, info, needed), "紅燈須逐例命中預先指定的失敗斷言，既有案例須通過")
    else:
        require(not needed and info["result"] == "PASS", "只有已符合行為或純重構可使用通過的基準")
        confirm(check, info)


def history(work, events, checks, ledger, subject, frozen, prior=()):
    from delivery import archived
    evidence, gaps = {}, []
    for key, check in checks.items():
        if check["kind"] != "auto":
            continue
        needed = targets(ledger, check)
        first = "red" if needed else "baseline"
        stages = [first, "green", "final"] if needed else [first, "final"]
        ordered = [(i,e) for i,e in enumerate(events) if e["event"] == "check" and e["check"] == key]
        latest = {e["stage"]:(i,e) for i,e in ordered}
        prior_revision = events[0]["revision"]
        if first not in latest and frozen.get("replan"):
            previous = next((e for e in reversed(prior) if e["event"]=="check" and e["check"]==key
                             and e.get("stage") in ("red","baseline")), None)
            if previous and previous["stage"] == first:
                old = archived(work, previous["proof"])
                if old.get("context") == context(work, frozen, check):
                    prior_revision = old["lint"]["revision"]
                    latest[first] = (-1, previous)
        try:
            require(first in latest, f"缺少 {first} 開工基準")
            pos, before = latest[first]
            require(not any(i > pos and e["stage"] in ("red","baseline") for i,e in ordered),
                    "初始測試順序不符")
            original = archived(work, before["proof"])
            require(original["stage"] == first and original["id"] == key and original["subject"] == before["subject"]
                    and original["argv"] == check["argv"] and original["lint"]["revision"] == prior_revision
                    and original.get("context") == context(work, frozen, check)
                    and original["origin"] == hash_object(frozen["origin"]), "開工基準版本不符")
            validate_before(check, original, first, needed)
            for stage in stages[1:]:
                require(stage in latest and latest[stage][0] > pos, f"須在 {first} 之後執行 {stage}")
                pos, event = latest[stage]
                item = archived(work, event["proof"])
                require(event["subject"] == item["subject"] == subject and item["stage"] == stage
                        and item["id"] == key and item["result"] == "PASS" and item["exit"] == 0
                        and item["argv"] == check["argv"] and item["assertions"] == original["assertions"],
                        f"{stage} 版本、測試檔或結果已改變")
                confirm(check, item)
            evidence[key] = dict(initial_revision=prior_revision, stages={k:latest[k][1]["proof"] for k in stages},
                                 red=sorted(needed), baseline=sorted(set(check["cases"])-needed))
        except (ValueError, KeyError, TypeError) as error:
            gaps.append(f"{key} {error}")
    return dict(checks=evidence, gaps=gaps)
