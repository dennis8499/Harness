"""Readable tables are derived from the same observations as the machine verdicts."""

import csv
import io
import json
from collections import Counter

from assess import STAGES
from challenge import evaluate
from oracle import SPEC, require, wire


def table(header, rows):
    stream = io.StringIO(newline="")
    out = csv.writer(stream, lineterminator="\n")
    out.writerow(header.split())
    for row in rows:
        cells = [v if isinstance(v, str) else wire(v) for v in row]
        require(len(cells) == len(header.split()), "table width " + header)
        out.writerow(cells)
    return stream.getvalue().encode("utf-8-sig")


def pretty(doc):
    return (json.dumps(doc, indent=2, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n").encode()


def harness_rows(h, checks):
    # Keep the captured requirements and their digests intact. These are the
    # project criteria for scoring the same observations under the new scope.
    titles = h["cases"]["requirements"] | {
        "R02": "同版隔離環境自動重跑",
        "R03": "可查證的獨立 AI 審查",
        "R05": "CLI、繁中報告與 VS Code 一致",
        "R07": "拒絕空泛審查及失效版本",
        "R10": "CLI、VS Code 與 Codex 實際操作",
    }
    # An offline capture has no live host or editor sessions. Check its
    # automated prerequisites even when full evidence is unavailable.
    gaps = {
        "R03": "缺同版獨立 AI 審查的宿主紀錄",
        "R05": "缺同一工作在 VS Code 的逐欄比對",
        "R10": "缺同版 VS Code 與 Codex 操作紀錄",
    }
    mapping = {
        "R01": (["H01", "H02"], [], "11 階段逐項對照缺證、反例、竄改和無關失敗", "缺證未阻擋"),
        "R02": (["H04"], [], "同版第 06、11 階段各自以新執行代號完整重放", "重用執行代號或未在乾淨環境重跑"),
        "R03": (["H04"], ["test_host"], "自動檢查宿主來源及模擬審查", "合成紀錄冒充獨立審查"),
        "R04": (["H02", "H04"], [], "第 06 及 11 階段完整重跑，核對全部證據鏈", "重放遺漏、使用舊結果"),
        "R05": (["H08"], [], "核對命令列及繁中報告的缺證狀態", "任一介面結果不同"),
        "R06": (
            ["H06"],
            [
                "test_exclusion_lifecycle_and_observed_failure",
                "test_partial_cannot_release",
                "test_replay_preserves_exclusions",
            ],
            "事前例外、實際失敗與部分結果",
            "事後放寬或部分通過能發布",
        ),
        "R07": (
            ["H04"],
            [
                "test_mechanical_review_list_cannot_substitute_for_judgment",
                "test_rerun_invalidates_review_even_on_same_source",
            ],
            "核對審查版本、反例及重跑後舊審查失效",
            "過期審查或機械清單被放行",
        ),
        "R08": (
            ["H08"],
            ["test_six_shortcuts_and_no_silent_authorization"],
            "單一入口與六種意圖",
            "誤分流或默認授權",
        ),
        "R09": (
            ["H08", "H02"],
            ["test_missing_risk_tamper_and_stale"],
            "精簡、標準、詳細及小型高風險變更",
            "切換畫面導致漏驗",
        ),
        "R10": (["H08"], [], "兩輪命令列操作", "以文字轉述代替實機"),
        "R11": (
            ["H05", "H06"],
            ["test_apply_scope", "test_no_implementation_without_review_and_authorization"],
            "授權、撤銷、續作和範圍",
            "撤銷後續作仍能寫入",
        ),
        "R12": (
            ["H08"],
            ["test_size_and_plain_language_batch"],
            "兩個新詞和整批確認的明確及模糊回覆",
            "模糊回覆被擅自採納",
        ),
    }
    require(set(mapping) == set(h["cases"]["requirements"]), "unmapped requirement")
    rows = []
    for k, (stages, tests, detail, negative) in mapping.items():
        ok = all(checks[n][2] == "PASS" for n in stages) and all(
            any(name.endswith("." + test) and state == "ok" for name, state in h["tests"].items())
            for test in tests
        )
        result = "FAIL" if not ok else "UNVERIFIED" if k in gaps else "PASS"
        if k in gaps:
            detail += "。" + gaps[k]
        rows.append([k, titles[k], result, detail, negative, ", ".join(stages + tests)])
    return rows


def summary(rows):
    return dict(Counter(r[2] for r in rows))


def thresholds(checks, cross, verifier, harness, data):
    matrix = cross["matrix"]
    primary = len([r for r in cross["cases"] if r["round"] == 1 and r["group"] == r["variant"]])
    core = [v for v in checks.values() if v[0].startswith(("H", "V"))]
    hit = sum(row["found"] == row["expected"] and not row["extra"] for row in cross["faults"].values())
    missing = (summary(verifier).get("UNVERIFIED", 0), summary(harness).get("UNVERIFIED", 0))
    failed = sum(r[2] == "FAIL" for r in [*checks.values(), *harness, *verifier])
    repeat = data["verifier"]["card"]["metrics"]["repeat"]

    def row(key, goal, value, condition, falsifier):
        return [key, goal, "PASS" if condition else "FAIL", value, falsifier]

    g = [
        row(
            "G01",
            "核定範圍案例覆蓋率 100%",
            f"{primary}/428。四組中含一項使用者決議",
            primary == 428
            and all(checks[k][2] == "PASS" for k in ("A01", "A02", "A03", "A04", "V01", "X01")),
            "任一已列輸入遺漏或缺來源",
        ),
        row(
            "G02",
            "自動化核心流程通過率 100%",
            f"{summary(core).get('PASS', 0)}/16",
            len(core) == summary(core).get("PASS", 0) == 16,
            "任一 V01 至 V08 或 H01 至 H08 未過",
        ),
        row(
            "G03", "預埋故障檢出率 100%", f"{hit}/8", hit == 8 and checks["V02"][2] == "PASS", "任一故障漏報"
        ),
        row(
            "G04",
            "誤報 0",
            f"{matrix.get('FP', 0)} / 1016",
            matrix.get("TN") == 1016
            and not matrix.get("FP")
            and not cross["missing"]
            and cross["stable"]
            and checks["V01"][2] == "PASS",
            "任一無差異輸入報錯",
        ),
        row(
            "G05",
            "漏報 0",
            f"{matrix.get('FN', 0)} / 360",
            matrix.get("TP") == 360 and not matrix.get("FN") and not cross["missing"] and cross["stable"],
            "任一預定差異未報",
        ),
        row(
            "G06",
            "重跑一致率 100%",
            f"固定配對 {cross['count']} 組，原回歸 {repeat[0]}/{repeat[1]}",
            cross["count"] == 1376 and repeat == [45, 45] and checks["X03"][2] == checks["V05"][2] == "PASS",
            "重複使用工作、輸出或判定不同",
        ),
        row(
            "G07",
            "證據完整性與拒收控制 100%",
            "封包與收據、階段證據鏈及指定負對照",
            all(checks[k][2] == "PASS" for k in ("V06", "H04", "X04")),
            "少檔、摘要錯誤或未攔截變造",
        ),
        row(
            "G08",
            "固定案例中新發現的重大缺陷 0",
            f"未通過判準 {failed} 項。預埋故障獨立計算",
            failed == 0,
            "原版結果或安全關卡出錯",
        ),
        [
            "G09",
            "整體驗收缺證 0",
            "UNVERIFIED" if any(missing) else "PASS",
            f"VCL 缺 {missing[0]}/{len(verifier)}、Harness 缺 {missing[1]}/{len(harness)}",
            "自動化測試或 AI 驗證缺收據",
        ],
    ]
    return g


def render(data):
    checks, cross, verifier, controls = evaluate(data)
    h = data["harness"]
    harness = harness_rows(h, checks)
    gates = thresholds(checks, cross, verifier, harness, data)
    count = cross["count"]
    stages = [checks[k] for k in STAGES]
    verdicts = {r[2] for r in [*stages, *verifier, *harness, *gates]}
    require(verdicts <= {"FAIL", "PASS", "UNVERIFIED"}, "unknown status")
    metrics = {
        "versions": SPEC["packages"],
        "oracle": data["baseline"]["truth"],
        "stages": summary(stages),
        "thresholds": summary(gates),
        "harness_requirements": summary(harness),
        "verifier_requirements": summary(verifier),
        "matrix": {k: cross["matrix"].get(k, 0) for k in ("TP", "FP", "TN", "FN", "unknown")},
        "pairs_per_run": count,
        "stable": cross["stable"],
        "reserved": cross["reserved"],
        "faults": cross["faults"],
        "runs": [r["summary"]["run"]["id"] for r in data["observations"]],
        "integrated": "FAIL" if "FAIL" in verdicts else "UNVERIFIED" if "UNVERIFIED" in verdicts else "PASS",
        "native": Counter(h["tests"].values()),
        "host": h["platform"],
        "linux_targeted": len(data["linux"]),
        "controls": [sum(t["rejected"] for t in controls), len(controls)],
        "verifier": data["verifier"]["card"]["metrics"],
        "verifier_sha256": data["verifier"]["sha"],
        "harness_sha256": h["zip"],
    }
    rows = []
    for a, b in zip(cross["cases"][:count], cross["cases"][count:], strict=True):
        require(all(a[k] == b[k] for k in ("variant", "args", "expected", "fault")), "case correspondence")
        rows.append(
            [
                a["group"],
                a["variant"],
                a["args"],
                a["expected"],
                a["fault"],
                a["reserved"],
                *[r[k] for r in (a, b) for k in ("direct", "vcl", "repeated", "detected", "model_ok")],
            ]
        )
    results = []
    for i, turn in enumerate(data["observations"]):
        for name, v in sorted(turn["results"].items()):
            p = cross["tests"][i][name]
            replay = turn["summary"]["replay"]["results"][name]
            results.append(
                [
                    i + 1,
                    name,
                    v["states"],
                    len(v["samples"]),
                    p["missing"],
                    v["engines"],
                    replay.get("status"),
                    replay.get("count"),
                    replay.get("differences"),
                ]
            )
    tests = [[k, v, "ok" if k in data["linux"] else ""] for k, v in sorted(h["tests"].items())]
    ux = [
        [
            n,
            label,
            *[len([r for r in u["calls"] if r["ux"] == n]) for u in data["ux"]],
            checks["H08"][2],
        ]
        for n, label in enumerate(h["cases"]["ux"], 1)
    ]
    return {
        "metrics.json": pretty(metrics),
        "controls.json": pretty(controls),
        "stages.csv": table("編號 項目 判定 觀測範圍 推翻條件", stages),
        "thresholds.csv": table("門檻 目標 判定 觀測 推翻條件", gates),
        "harness.csv": table("編號 需求 判定 依據與缺口 推翻條件 對照", harness),
        "verifier.csv": table("編號 需求 判定 預期 推翻條件", verifier),
        "pairs.csv": table(
            "group variant input expected faulty reserved direct1 vcl1 repeat1 reported1 model1 "
            "direct2 vcl2 repeat2 reported2 model2",
            rows,
        ),
        "native.csv": table("test host linux_targeted", tests),
        "diagnostics.csv": table(
            "round variant states samples missing engines replay count differences", results
        ),
        "ux.csv": table("路徑 操作 第一輪呼叫數 第二輪呼叫數 命令列整體", ux),
    }
