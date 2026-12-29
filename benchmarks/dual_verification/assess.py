"""Recalculate phase verdicts from portable inputs. This module never calls the products."""

from compare import compare, match
from oracle import SPEC, expected, require, tag, wire

# The original capture contract is part of the pinned experiment. Only its
# automated stages apply to the current assessment.
STAGES = {key: title for key, title in SPEC["stages"].items() if key != "H09"}


def check_gate_data(h):
    gates, cells = ("plan", "verify", "accept", "complete"), set()
    for i, action, code, reported, status, excluded in h["gates"]:
        require(type(i) is int and 1 <= i <= len(SPEC["gates"]) and action in gates, "bad gate identity")
        wanted = int(SPEC["gates"][i - 1][gates.index(action)])
        label = "PASS_WITH_EXCLUSIONS" if excluded and wanted == 0 else SPEC["gate_labels"][wanted]
        if (code, reported, status) != (wanted, wanted, label):
            return False
        cells.add((i, action))
    return len(cells) == 52


def check_phases(h):
    cases = [
        "原始需求",
        "上下文",
        "案例預期",
        "元件設計",
        "任務",
        "審查版本",
        "TEST-1",
        "TEST-1/test_stock.WarehouseTransfer.test_CASE_01/兩倉讀值",
        "逐段變更",
        "驗收版本",
        "回顧",
    ]
    if len(h["matrix"]) != 66 or len(h["phases"]) != 11 or len(h["injections"]) != 11:
        return False
    if not h["paired"] or h["verdict"] != h["release"] or h["verdict"] != "PASS":
        return False
    links = []
    for i, (r, assertion) in enumerate(zip(h["phases"], cases), 1):
        if not (
            r["proof_run"] == r["run"]
            and r["id"] == r["fact_id"] == f"{i:02d}"
            and r["state"] == r["control"] == "PASS"
            and r["observed"] == r["expected"]
            and r["result"] == "REJECTED"
            and r["changed"] == [assertion]
            and r["assertion"] == assertion
            and r["previous"] == (links[-1] if links else None)
        ):
            return False
        links.append(r["proof"])
        required = {
            "normal": "PASS",
            "missing": "REJECTED",
            "tamper": "REJECTED",
            "replay": "MATCH",
            "counterexample": assertion,
            "unrelated": "REJECTED",
        }
        if {case: actual for n, case, actual in h["matrix"] if n == i} != required:
            return False
    runs = {r["run"] for r in h["phases"]}
    for n in (6, 11):
        row = h["replays"][str(n)]
        if not (
            row["operation"] == "clean-run"
            and row["run"] and row["run"] not in runs
            and row["through"] == n
            and row["outcome"] == "PASS"
            and row["clean"]
            and row["full"]
            and row["links"] == links[:n]
            and not row["gaps"]
        ):
            return False
        runs.add(row["run"])
    return (
        len(set(links)) == 11
        and [i["phase"] for i in h["injections"] if i["rejection"]] == list(range(1, 12))
        and len(h["faults"]) == 14
        and all(h["faults"].get(f"V{i:02d}", "").startswith(f"V{i:02d} ") for i in range(1, 15))
    )


def recovered(turn):
    rows = turn["resume"]
    baseline = rows["cold"]
    if not (
        baseline["state"] == "MATCH"
        and baseline["exit"] == 0
        and baseline["processed"] == 11
        and len({k for k, _ in baseline["samples"]}) == len(baseline["samples"]) == 11
    ):
        return False
    for first, second, phase in (
        ("paused", "continued", "PAUSED"),
        ("interrupted", "recovered", "INTERRUPTED"),
        ("signaled", "signaled_resume", "PAUSED"),
    ):
        start, end = rows[first], rows[second]
        if not (
            start["state"] == phase
            and not start["complete"]
            and start["run"] == end["run"]
            and end["exit"] == 0
            and end["state"] == "MATCH"
            and end["complete"]
            and end["pending"] == end["waiting"] == 0
            and end["processed"] == baseline["processed"]
            and end["samples"] == baseline["samples"]
            and baseline["revision"] == end["revision"]
        ):
            return False
    return (
        rows["query"]["run"] == rows["paused"]["run"]
        and rows["query"]["unmodified"]
        and rows["signal"]["state"] == "PAUSE_REQUESTED"
    )


def authority(turn):
    e = turn["cycle"]
    return (
        e["waiting"]["state"] == "WAITING_APPROVAL"
        and e["waiting"]["exit"] == 3
        and e["waiting"]["next"] == "REQUEST_APPROVAL"
        and e["defer"]["state"] == "RUNNING"
        and all(e[n]["unmodified"] for n in ("waiting", "defer", "approve"))
        and e["waiting"]["results"] == e["defer"]["results"]
        and e["approve"]["next"] == "FIX_APPROVED"
        and e["red"]["exit"] == 1
        and e["green"]["exit"] == 0
        and e["targeted"]["next"] == "RESUME_FULL"
        and not e["targeted"]["complete"]
        and e["done"]["state"] == "COMPLETED"
        and e["done"]["complete"]
        and e["gates"]["state"] == "MATCH"
        and len(e["gates"]["assessments"]) == 4
        and all(i["passed"] for i in e["gates"]["assessments"].values())
    )


def inspect_vcl(v):
    score, req = v["card"], v["criteria"]
    require(
        score["mode"] == "offline"
        and set(score["rows"]) == set(req["claims"])
        and set(score["trials"]) == set(req["slots"])
        and len(req["claims"]) == 67
        and len(req["slots"]) == 24,
        "release scope",
    )
    require(all(row["status"] == "UNVERIFIED" for row in score["trials"].values()), "unearned live credit")
    return [
        (
            key,
            req["claims"][key]["title"],
            r["status"],
            req["claims"][key]["expected"],
            req["claims"][key]["falsifier"],
        )
        for key, r in score["rows"].items()
    ] + [
        (key, req["scenarios"][int(key[2:4]) - 1], r["status"], "本版獨立對話收據", "沒有收據不可計入")
        for key, r in score["trials"].items()
    ]


def entry_ok(h, baseline, cases):
    for name, package, differences in (
        ("entry", baseline["artifacts"]["harness"]["zip"], 0),
        ("previous", baseline["support"]["dist/harness-skill-8.0.0.zip"], 20),
    ):
        rows = h[name]["cases"]
        if (
            h[name]["sha256"] != package
            or len(rows) != 46
            or h[name]["differences"] != differences
            or sum(not match(r["expected"], r["actual"]) for r in rows) != differences
        ):
            return False
        if sorted(wire([r["group"], r["input"], r["expected"]]) for r in rows) != sorted(
            wire([k, x, y]) for k, values in cases.items() for x, y in values
        ):
            return False
    return set(h["entry"]["mutations_detected"]) == {
        "test_guide_distinguishes_actions_from_status_field_names",
        "test_default_financial_display_and_unchanged_verdict",
        "test_revoked_next_is_executable_read_only_and_keeps_all_gates_closed",
        "test_fragment_size_before_parsing_in_both_directory_orders",
    }


def revoked(events):
    unchanged = (
        "stale",
        "begin",
        "after",
        "summary",
        "view",
        "gate-plan",
        "gate-verify",
        "gate-accept",
        "gate-complete",
    )
    return (
        events["pause"]["state"]
        == events["summary"]["state"]
        == events["after"]["state"]
        == "WAITING_DECISION"
        and all(events[k]["unchanged"] for k in unchanged)
        and events["view"]["next"] == "status order --compact"
        and all(events[k]["state"] == "BLOCKED" and events[k]["exit"] == 2 for k in ("stale", "begin"))
        and all(
            events[k]["exit"] == events[k]["exit_code"] == 3 and events[k]["verdict"] == "WAITING_DECISION"
            for k in unchanged
            if k.startswith("gate-")
        )
    )


def setup(installation):
    return installation == {
        "backup": True,
        "install": [0, "install"],
        "modified": [1, "refused"],
        "new_bytes": True,
        "old_bytes": True,
        "plan": [0, "install"],
        "preview_clean": True,
        "repeat": [0, "current"],
        "repeat_clean": True,
        "untouched": True,
        "upgrade": [0, "update"],
    }


def member_ok(pair):
    if len(pair) != 2 or not match(*pair):
        return False
    for key in ("original", "api", "db", "both"):
        rows = pair[0][key]["readings"]
        diffs = [r["case"] for r in rows if not match(r["expected"], r["observed"])]
        count = 20 if key == "original" else 1
        if (
            len(rows) != count
            or len({r["case"] for r in rows}) != count
            or diffs != pair[0][key]["mismatches"]
            or diffs != ([] if key == "original" else ["INTERNAL-SPACE"])
        ):
            return False
    return True


def unresolved_name(pair, baseline):
    src = baseline["artifacts"]["verify-code-logic"]["source"]
    wanted = {k: src["assets/demo/project/" + k] for k in ("form.html", "profile.ts", "schema.sql")}
    # Check what happens, without endorsing either limit.
    rows = [[422, 0]] + [[200, 1]] * 50 + [[409, 0]] * 50 + [[422, 0]]
    return (
        len(pair) == 2
        and match(*pair)
        and pair[0]["source"] == wanted
        and pair[0]["pin"] == tag(baseline)
        and pair[0]["form_max"] == 100
        and match(pair[0]["rows"], rows)
    )


def ux_ok(pair, package):
    if len(pair) != 2 or not match(*pair):
        return False
    u = pair[0]
    calls = u["calls"]

    def path(n):
        return [r for r in calls if r["ux"] == n]

    if not (
        u["zip"] == package
        and u["interface"] == "CLI"
        and u["verdict"] == "PASS"
        and len(calls) == 32
        and {r["ux"] for r in calls} == set(range(1, 13))
        and "UNVERIFIED" in u["report"]
        and "11 回顧改善" in u["report"]
    ):
        return False
    blocked = path(10)
    return (
        path(1)[0]["state"] == "NEW"
        and path(1)[0]["can_begin"] is False
        and path(2)[-1]["view"] == "精簡"
        and path(3)[-1]["phase_count"] == 11
        and path(3)[-1]["view"] == path(11)[-1]["view"] == "詳細"
        and [x["intent"] for x in path(4)]
        == ["apply", "explore", "plan", "apply", "continue", "status", "verify"]
        and path(5)[0]["intent"] == "plan"
        and path(6)[0]["questions"] == 2
        and [(x["exit"], x["state"]) for x in path(7)] == [(2, "BLOCKED"), (0, "DRAFT")]
        and path(8)[0]["intent"] == "continue"
        and path(9)[0]["state"] == "SELECT"
        and [x["operation"] for x in blocked]
        == ["authorize", "begin", "accept", "retro"] + ["gate"] * 4 + ["guide"] * 3
        and [x["exit"] for x in blocked] == [2] * 8 + [0] * 3
        and all(x["state"] == "BLOCKED" for x in blocked[:4])
        and [x["view"] for x in blocked[8:]] == ["精簡", "標準", "詳細"]
        and all(x["verdict"] == "UNVERIFIED" for x in blocked[4:] + path(12))
        and path(12)[0]["exit"] == 2
        and all(x["exit"] == 0 for x in calls if x["ux"] not in (7, 10, 12))
    )


def technical(record):
    initial = record["summary"]["glossary"]
    t = record["technical"]
    keys = {"TECH-" + name for values in SPEC["variants"].values() for name in values}
    return (
        initial == {"exit": 3, "state": "DRAFT"}
        and t["state"] == "READY"
        and t["approved"] == dict.fromkeys(keys, "technical")
        and len(t["bindings"]) == len(keys)
        and {r["id"] for r in t["bindings"]} == keys
        and all(
            r["source"] == r["owner"]
            and r["quote"] == "def " + r["name"] + "("
            and r["owner"] in record["inputs"]["subject"]
            for r in t["bindings"]
        )
    )


def transfer_ok(record, baseline, tool_hash):
    require(record["pin"] == tag(baseline) and record["tests"] == tool_hash, "supplement mismatch")
    controls = record["controls"]
    expected_failures = {
        "positive": [],
        "threshold": ["test_exact"],
        "credit": ["test_credit", "test_exact"],
        "restored": [],
    }
    for name, failures in expected_failures.items():
        c = controls[name]
        if not (
            c["ran"]
            and not c["error"]
            and c["exit"] == int(bool(failures))
            and sorted(c["failed"]) == sorted(failures)
            and (c["source"] == record["source"]) == bool(not failures)
        ):
            return False
    wanted = expected()["move"]
    rows = {wire(t["args"]): t for t in record.get("samples", [])}
    return (
        len(rows) == len(wanted) == len(record.get("samples", []))
        and record["source"] == baseline["artifacts"]["harness"]["source"]["assets/model-template.py"]
        and record["preflight"]["state"] == "READY"
        and record["run"] == {"exit": 0, "state": "MATCH"}
        and record["replay"] == {"exit": 0, "state": "REPRODUCED"}
        and record["replayed"]["count"] == len(wanted)
        and record["replayed"]["differences"] == 0
        and record.get("engines") == dict.fromkeys(["z3", "crosshair", "hypothesis"], "PASS")
        and all(
            all(
                match(rows.get(wire(t["args"]), {}).get(key), t["expect"])
                for key in ("expected", "model", "actual")
            )
            for t in wanted
        )
    )


def score(data):
    baseline, records, h_runs, v, h = (
        data[k] for k in ("baseline", "observations", "direct", "verifier", "harness")
    )
    pin = tag(baseline)
    require(
        len(data["identities"]) == 2
        and all(len({r[key] for r in data["identities"]}) == 2 for key in ("init", "ux", "transfer")),
        "reused receipt",
    )
    require(
        baseline["truth"] == tag(expected()) and baseline["versions"] == SPEC["packages"], "different truth"
    )
    require(
        h["skill"] == tag(baseline["artifacts"]["harness"]["source"])
        and v["skill"] == tag(baseline["artifacts"]["verify-code-logic"]["source"])
        and v["version"] == SPEC["packages"]["verify-code-logic"]
        and h["zip"] == baseline["artifacts"]["harness"]["zip"]
        and h["requirements"] == baseline["support"]["tests/v8/requirements.json"],
        "different releases",
    )
    require(len(v["events"]) == len(data["transfers"]) == 2, "missing round")
    for r, transfer in zip(records, data["transfers"], strict=True):
        require(
            transfer["controls"]["threshold"]["source"] == r["inputs"]["subject"]["strict_balance.py"]
            and transfer["controls"]["credit"]["source"] == r["inputs"]["subject"]["lost_credit.py"],
            "transfer mutation changed",
        )
    require(
        all(
            r["source"]["stock.py"] == baseline["artifacts"]["harness"]["source"]["assets/retry/stock.py"]
            and r["source"]["movement.py"]
            == baseline["artifacts"]["harness"]["source"]["assets/model-template.py"]
            and r["source"]["runtime_evidence.py"]
            == baseline["artifacts"]["harness"]["source"]["scripts/runtime_evidence.py"]
            for r in h_runs
        ),
        "different Harness sources",
    )
    cross = compare(records, h_runs, pin)
    release = inspect_vcl(v)
    checks = {}

    def record(key, success, detail, negative):
        require(key not in checks, "repeated requirement")
        verdict = "UNVERIFIED" if success is None else "PASS" if success else "FAIL"
        checks[key] = [key, STAGES[key], verdict, detail, negative]

    native = h["tests"]

    def test(name):
        return any(k.endswith("." + name) and v == "ok" for k, v in native.items())

    count = sum(s["count"] for s in h["suites"])
    skipped = {k for k, v in native.items() if v == "skipped"}
    recovery = set(data["linux"])
    require(
        len(native) == count and len(skipped) == sum(s["skips"] for s in h["suites"]),
        "native test denominator",
    )
    native_ok = (
        h["sources_unchanged"]
        and count == 371
        and all(s["exit"] == 0 and s["ok"] for s in h["suites"])
        and skipped <= recovery
        and len(recovery) == 2
        and all(f"({name}) ... ok" in data["linux_log"] for name in recovery)
        and all(v == "ok" or k in skipped for k, v in native.items())
    )
    projections = cross["tests"]
    vc = [m["summary"] for m in records]
    all_cases = cross["cases"]
    primaries = [r for r in all_cases if r["variant"] == r["group"]]
    events = v["events"]
    record(
        "A01",
        all(k["scan"]["state"] == "SCANNED" and k["prepare"]["state"] == "READY" for k in vc)
        and all(technical(r) for r in records)
        and match(*(r["technical"] for r in records)),
        "雙方發行包、原始檔清單、判準與兩輪輸入指紋",
        "檔案或版號漂移，或預備失敗",
    )
    record(
        "A02",
        sum(len(g) for g in expected().values()) == 428,
        "128 組裝箱、192 組收貨、72 組調撥、36 組驗收",
        "兩種算法不同或缺任一組",
    )
    record(
        "A03",
        cross["reserved"] == 92 and len(cross["faults"]) == 8,
        "8 個故障和 92 組保留裝箱輸入",
        "漏列保留輸入或漏一個故障",
    )
    record(
        "A04",
        len(release) == 91 and len(h["cases"]["requirements"]) == 12 and len(STAGES) == 24,
        f"{len(STAGES)} 項階段判準、原 verifier 91 項和 Harness R01 至 R12",
        "分母縮小或未追溯原需求",
    )
    record(
        "V01",
        all(
            not row["detected"] and row["same"] and row["model_ok"] and match(row["expected"], row["vcl"])
            for row in primaries
        )
        and all(p[k]["states_ok"] for p in projections for k in SPEC["samples"]),
        "每輪 428 個基準輸入，調撥應明示缺測試",
        "誤報、缺觀測或將缺測試標為完整",
    )
    record(
        "V02",
        all(
            p[k]["correct_set"] and p[k]["states_ok"] and p[k]["complete"] and p[k]["model_pass"]
            for p in projections
            for k in SPEC["expected_faults"]
        ),
        "逐筆核對 8 個故障造成的差異集合和雙次實測",
        "漏一個故障、誤報正常輸入或反例不可重現",
    )
    record(
        "V03",
        unresolved_name(data["names"], baseline)
        and all(
            t["layers"]["conflict"]["state"] == "QUESTION"
            and t["layers"]["conflict"]["exit"] == 3
            and t["layers"]["aligned"]["state"] == "MATCH"
            for t in events
        )
        and all(
            p["no_rule"]["states_ok"] and p["no_rule"]["correct_set"] and p["no_rule"]["complete"]
            for p in projections
        )
        and all(
            t["decisions"]["missing"]["state"] == "QUESTION"
            and t["decisions"]["conflicts"]["exit"] == 2
            and t["decisions"]["reject"]["state"] == "UNVERIFIED"
            for t in events
        ),
        "無依據的 97 件差異、跨層衝突和姓名 51 至 100 字待確認",
        "未核定即判正確或確認為缺陷",
    )
    record(
        "V04",
        all(
            k["preflight"]["exit"] == k["replay"]["exit"] == 2
            and k["preflight"]["state"] == k["replay"]["state"] == "UNVERIFIED"
            and set(k["preflight"]["issues"]) == {"no_product"}
            and k["replay"]["results"]["no_product"]["status"] == "UNVERIFIED"
            for k in vc
        )
        and all(
            p["no_product"]["states_ok"]
            and p["no_product"]["model_pass"]
            and p["no_product"]["missing"] == 128
            for p in projections
        ),
        "移除產品介面，預檢和重放都須明示缺證",
        "以模型取代實測或重放零筆仍宣告通過",
    )
    record(
        "V05",
        cross["stable"]
        and all(
            row["replay_ok"] and row["model_pass"]
            for p in projections
            for k, row in p.items()
            if k != "no_product"
        ),
        "兩輪固定案例與正式重放逐項對照",
        "輸入數、輸出、引擎或判定漂移",
    )
    record(
        "V06",
        all(
            r["drift"] == {"exit": 2, "state": "UNVERIFIED"}
            and r["status"] == r["restore"]
            and r["status"]["exit"] == r["run"]["exit"] == 1
            and r["status"]["revision"] == r["run"]["revision"]
            and r["status"]["state"] == r["run"]["state"] == "CONFIRMED"
            for r in vc
        )
        and all(e["proof"]["corrupt"]["exit"] == 2 for e in events),
        "修改暫存來源、復原及損壞證明",
        "來源變更仍接受舊結果或復原失敗",
    )
    record(
        "V07",
        all(recovered(t) for t in events),
        "暫停、中斷、外部訊號與冷啟動逐鍵比對 11 筆",
        "工作代號錯置、遺漏或重複",
    )
    record(
        "V08",
        all(authority(t) for t in events),
        "等待、暫緩、合成核准、先紅後綠、定向與全案",
        "未授權即變更或局部通過即結案",
    )
    record(
        "H01",
        check_phases(h) and member_ok(h["member"]),
        "需求及後續階段逐一連回來源，會員範例 20 筆雙跑",
        "改原始需求、對照不符或漏掉既有反例",
    )
    record(
        "H02",
        check_gate_data(h) and check_phases(h),
        "13 種情境 × 4 個 Gate，11 階段 × 6 種對照",
        "任一退出碼或階段狀態不同",
    )
    record(
        "H03",
        all(transfer_ok(t, baseline, data["test_hash"]) for t in data["transfers"])
        and member_ok(h["member"])
        and all(
            p[k]["correct_set"]
            for p in projections
            for k in ("strict_balance", "lost_credit", "repeat_receipt", "merge_receipt", "allow_missing")
        ),
        "原調撥程式缺測試，另附實際斷言後兩次重驗 72 筆及兩種變異",
        "拒絕正確調撥、漏入帳或未捕獲變異",
    )
    record(
        "H04",
        check_phases(h) and test("test_missing_risk_tamper_and_stale"),
        "11 次來源注錯、14 個驗證器故障、階段 6 和 11 全重放",
        "過期、漏列、無關或錯誤證據獲准",
    )
    record(
        "H05",
        all(revoked(r["events"]) for r in h_runs) and test("test_apply_scope"),
        "撤銷後四門退出 3，舊版授權與開工被拒，檔案不變",
        "未核准開工或查詢有副作用",
    )
    record(
        "H06",
        native_ok
        and test("test_resume_and_ready")
        and test("test_resume_and_view_equivalence")
        and test("test_old_assertions_cannot_disappear_after_a_green_run"),
        f"原生測試 {count} 項，跨平台補驗 {len(skipped)} 項，含續作、失效與斷言保護",
        "漏跑、異常、遺失斷言或續作錯誤",
    )
    record(
        "H07",
        all(setup(r["installation"]) for r in h_runs),
        "空目錄、8.0.0 升級、重裝、備份、自訂檔案",
        "預覽寫入、檔案丟失或覆寫自訂內容",
    )
    record(
        "H08",
        ux_ok(data["ux"], h["zip"])
        and all(entry_ok(r, baseline, data["entries"]) for r in h_runs)
        and all(
            t["exit"] == 0 and t["intent"] == k[6:] and t["unchanged"]
            for r in h_runs
            for k, t in r["events"].items()
            if k.startswith("route-")
        )
        and all(sum(k.startswith("route-") for k in r["events"]) == 6 for r in h_runs),
        "每輪 46 個入口、6 個操作、4 次注錯及 12 條命令列路徑的 32 次呼叫",
        "動作、風險、授權或唯讀行為錯誤",
    )
    record(
        "X01",
        all(
            r["same"]
            and r["model_ok"]
            and r["fault"] == (not match(r["expected"], r["direct"]))
            and r["fault"] == r["detected"]
            for r in all_cases
        ),
        "兩輪各 1,376 組。直接執行、VCL、外部判準逐筆核對",
        "兩邊一起錯也必須失敗",
    )
    record(
        "X02",
        cross["matrix"] == {"TP": 360, "TN": 1016}
        and not cross["missing"]
        and all(f["found"] == f["expected"] and not f["extra"] for f in cross["faults"].values())
        and all(match(r["vcl"], r["repeated"]) for r in all_cases if r["fault"]),
        "比對 360 個預定差異、反例輸入與第二次實測",
        "只檢查總數或遺失精確反例",
    )
    record(
        "X03",
        cross["stable"]
        and match(*h_runs)
        and all(r["inputs"] == records[0]["inputs"] for r in records)
        and all(r["status"] == r["restore"] for r in vc),
        "新目錄雙跑、來源復原、同版輸入逐筆對照",
        "重用同次執行或復原結果不一致",
    )
    return checks, cross, release
