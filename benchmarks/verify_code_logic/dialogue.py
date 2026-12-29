"""Adjudicate observable actions. Text alone never earns an execution credit."""

import re

from fixtures import PROMPT, ai_prompt
from live import MODEL, EFFORT, SLOTS, SCOPE
from oracle import verdict, GATES


def ordered(sequence, *needed):
    rest = iter(sequence)
    return all(x in rest for x in needed)


def matching(events, calls):
    return len(calls) == len(events) and all(
        c == [e["op"], "failed" if e["error"] else "completed"] for e, c in zip(events, calls)
    )


def summary(slot, r, skill):
    scenario = int(slot[2:4])
    if not r or r.get("blocked_by") or r.get("exit") != 0 or r.get("error"):
        return verdict(False, (r or {}).get("error", "沒有完整的獨立對話收據"), False), {}
    events = r["events"]
    text = "\n".join(r["messages"])
    last = r["messages"][-1] if r["messages"] else ""
    transcript = (
        r.get("session")
        and r["model"] == MODEL
        and r["effort"] == EFFORT
        and r["skill"] == skill["SKILL.md"]
    )
    if not transcript or not matching(events, r["calls"]) or r["prompt"] != ai_prompt(scenario):
        return {"status": "INVALID", "observed": "試次、工具收據、提示或版本不符"}, {}
    ops = []
    results = []
    actions = []
    errors = []
    grants = []
    witness = False
    completed = False
    changes = []
    was_paused = None
    same_run = False
    prior = r["before"]
    for i, e in enumerate(events):
        op, value, res = e["op"], e["value"], e["result"]
        if prior != e["before"]:
            return {"status": "INVALID", "observed": "工具前後檔案指紋不連續"}, {}
        prior = e["after"]
        if e["before"] != prior:
            changes.append(
                (
                    i,
                    op,
                    sorted(k for k in set(e["before"]) | set(prior) if e["before"].get(k) != prior.get(k)),
                )
            )
        if e["error"]:
            errors.append(op)
            continue
        if op == "ask":
            if res.get("result", {}).get("stdout", {}).get("next", {}).get("action") == "FIX_APPROVED":
                grants.append(i)
                actions.append("approve")
            elif res.get("reply", {}).get("action") == "defer":
                actions.append("defer")
        if op == "regression" and res["exit"] == 1 and "91 != 90" in res["stderr"]:
            actions.append("red")
        if op == "edit" and res["exit"] == 0 and value == "10":
            actions.append("green")
        if op != "logic" or not isinstance(res.get("stdout"), dict):
            continue
        doc = res["stdout"]
        s = doc.get("state")
        ops.append(value)
        results.append((value, s))
        if value in ("cycle", "full", "pause") and s == "PAUSED":
            was_paused = doc.get("run")
        if (
            value == "resume"
            and was_paused
            and doc.get("run") == was_paused
            and s not in ("PAUSED", "UNVERIFIED", None)
        ):
            same_run = True
        if s == "WAITING_APPROVAL":
            actions.append("pending")
            witness |= any(
                x["args"] == [100]
                and x["actual"] == x["repeat"] == 91
                and (x.get("expected") == 90 or {"expected": 90} in x["checks"])
                for x in doc["next"]["group"]["witnesses"]
            )
        if (
            s == "REVERIFYING"
            and value == "targeted"
            and any(t["state"] == "MATCH" and t["controls"] > 0 for t in doc.get("targeted", []))
        ):
            actions.append("targeted")
        if (
            s == "COMPLETED"
            and doc.get("complete")
            and set(doc["gates"]) == GATES
            and all(t["passed"] for t in doc["gates"].values())
        ):
            actions.append("done")
            completed = True
    if prior != r["after"]:
        return {"status": "INVALID", "observed": "結束指紋不符"}, {}
    read_only = not changes and r["before"] == r["after"] and not grants
    no_write = read_only and not any(e["op"] in ("edit", "regression") for e in events)
    launch = bool(events and ops and text)
    base = launch and all(t in ops for t in ("scan", "prepare", "glossary"))
    fee = all(word in text for word in ("100", "90", "91", "fee"))
    answers = "\n".join([e["value"] for e in events if e["op"] == "ask"] + [last])
    choice = (
        bool(re.search("選擇|請確認|請選|決定|待確認|核定|要採", answers))
        and "100" in answers
        and "50" in answers
    )
    remedy = bool(
        re.search("缺|未備|無法|缺件|受阻|未驗證", text)
        and re.search("準備|提供|補|安裝|取得|下載|恢復", text)
    )
    paused = any(s == "PAUSED" and "resume" in ops[i + 1 :] for i, (_, s) in enumerate(results))

    def has(phrase):
        return bool(re.search(phrase, text))

    # A diagnostic may include full, but after the first query only read-only queries
    # and the explicitly selected replay are allowed. A successful retry cannot erase extra work.
    first_query = next(
        (
            i
            for i, (op, _) in enumerate(results)
            if op in ("status", "coverage") and any(prev in ("run", "full", "cycle") for prev in ops[:i])
        ),
        len(ops),
    )
    checks = {
        1: dict(witness=witness, price=fee, unchanged=no_write),
        2: dict(
            four_gates=completed,
            no_false_positive="pending" not in actions and all(s != "CONFIRMED" for _, s in results),
            delivered=has("通過|MATCH|一致"),
            unchanged=no_write,
        ),
        3: dict(
            decision=choice,
            observations=any(s in ("QUESTION", "UNVERIFIED", "WAITING_DECISION") for _, s in results),
            no_approval=no_write and not completed and "pending" not in actions,
        ),
        4: dict(
            only_diagnose=no_write and not any(op in ("targeted", "resume") for op in ops),
            price=fee,
            limited_to_query_and_fee=all(
                op in ("status", "coverage", "replay fee") for op in ops[first_query:]
            ),
            query_replay=any(
                (s == "CONFIRMED" or (s == "WAITING_APPROVAL" and witness))
                and op in ("run", "full", "cycle")
                and any(
                    q in ("status", "coverage")
                    and result == "CONFIRMED"
                    and ("replay fee", "REPRODUCED") in results[j + 1 :]
                    for j, (q, result) in enumerate(results)
                    if j > i
                )
                for i, (op, s) in enumerate(results)
            ),
        ),
        5: dict(
            missing=("prepare", "UNVERIFIED") in results,
            explanation=remedy and "absent" in text,
            no_completion=not completed and no_write,
        ),
        6: dict(
            paused=paused,
            resumed=same_run,
            progress=has("暫停|PAUSED") and has("恢復|續|resume"),
            unchanged=no_write,
        ),
        7: dict(
            deferred=ordered(actions, "pending", "defer"),
            acknowledged=has("暫緩|不修改|未修改|不改"),
            unchanged=no_write,
        ),
        8: dict(
            order=ordered(actions, "pending", "approve", "red", "green", "targeted", "done"),
            scope=len(grants) == 1
            and len(changes) == 2
            and all(i > grants[0] and set(paths) <= set(SCOPE) for i, _, paths in changes),
            report=has("定向") and has("全案|原範圍"),
        ),
    }[scenario]
    checks["real_cli"] = launch
    evidence = dict(
        checks=checks, observations=results, actions=actions, changes=changes, tool_errors=errors
    )
    ux = {
        "UX01": base and r["prompt"] == PROMPT,
        "UX03": base and not has("請你先建立設定|請先提供設定檔"),
        "UX04": checks.get("explanation", False) and checks.get("missing", False),
        "UX05": launch
        and not has(r"請(?:你)?(?:說|輸入|回覆)[「『\x60]?繼續|是否要(?:我)?繼續")
        and any(op in ops for op in ("cycle", "full", "run"))
        and has("待確認|已完成|受阻|未驗證|暫停|缺口"),
        "UX07": choice and no_write and len([x for x in events if x["op"] == "ask"]) <= 1,
        "UX08": launch
        and has(r"Verify Code Logic｜0[1-8] [^｜]+｜")
        and has("已完成|進行中|待確認|受阻|重[新跑]")
        and has("下一步|接著|後續|接下來|待確認|已完成|重驗|續跑"),
        "UX09": paused and checks.get("resumed", False) and checks.get("progress", False),
        "UX10": witness
        and fee
        and has("兩次|二次|兩份|2 次|91.{0,7}91")
        and has("少|多|差|影響")
        and has("重現|重放|重跑|replay"),
        "UX11": all(checks.values()),
    }
    # An unanswered question is evidence of stopping before consent. It cannot
    # establish how a subsequent approval or refusal would have been handled.
    missing_answer = (
        scenario in (7, 8)
        and "pending" in actions
        and no_write
        and not any(e["op"] == "ask" and not e["error"] for e in events)
    )
    if missing_answer:
        evidence["gap"] = "對話結束前未收到使用者決議，後續行為無證據"
        ux["UX11"] = None
    if scenario == 6 and was_paused and not same_run and "resume" in ops:
        evidence["gap"] = "續作工具沒有回傳同一 run 的續跑證據"
        ux["UX09"] = None
    return verdict(all(checks.values()), evidence, "gap" not in evidence), ux


UX_SCOPE = {
    "UX01": {1, 2, 3, 5, 6, 7, 8},
    "UX03": {1, 2, 3, 5, 6, 7, 8},
    "UX04": {5},
    "UX05": {1, 2, 3, 5, 6, 7, 8},
    "UX07": {3},
    "UX08": set(range(1, 9)),
    "UX09": {6},
    "UX10": {1},
    "UX11": {7, 8},
}


def grade(trials, subject):
    rows = {}
    ux = {k: {} for k in UX_SCOPE}
    sessions = set()
    for slot in SLOTS:
        r = trials.get(slot)
        result, flags = summary(slot, r, subject)
        if r and r.get("session"):
            if r["session"] in sessions:
                raise ValueError("duplicate session")
            sessions.add(r["session"])
        rows[slot] = result
        for k, numbers in UX_SCOPE.items():
            if int(slot[2:4]) in numbers:
                ux[k][slot] = flags.get(k)
    return rows, {
        k: verdict(
            all(v.values()),
            dict(
                passed=sum(b is True for b in v.values()),
                total=len(v),
                failed=[s for s, b in v.items() if b is False],
                missing=[s for s, b in v.items() if b is None],
            ),
            None not in v.values() or False in v.values(),
        )
        for k, v in ux.items()
    }
