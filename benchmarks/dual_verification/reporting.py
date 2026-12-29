"""Readable tables are derived from the same observations as the machine verdicts."""

import csv
import io
import json
from collections import Counter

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
    # Each row evaluates the entire written requirement, including external dependencies.
    mapping = {
        "R01": (["H01", "H02"], [], "11 階段逐項對照缺證、反例、竄改和無關失敗", "缺證未阻擋"),
        "R02": (None, [], "本機重放通過。缺同版同事與遠端 CI 的乾淨執行", "不同版或缺遠端收據"),
        "R03": (None, [], "本輪使用合成審查，無可信獨立複核或真人簽署", "模擬身分冒充真人"),
        "R04": (["H02", "H04"], [], "第 06 及 11 階段完整重跑，核對全部證據鏈", "重放遺漏、使用舊結果"),
        "R05": (None, [], "本輪驗命令列及繁中報告。缺同版遠端 CI 與 VS Code 逐欄比對", "任一介面結果不同"),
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
            None,
            [
                "test_mechanical_review_list_cannot_substitute_for_judgment",
                "test_rerun_invalidates_review_even_on_same_source",
            ],
            "版本失效與機械審查防護已測，缺真人判斷證據",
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
        "R10": (None, [], "命令列有實測，缺四種工具同版實際操作的完整證據", "以文字轉述代替實機"),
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
        ok = all(checks[n][2] == "PASS" for n in stages or []) and all(
            any(name.endswith("." + test) and state == "ok" for name, state in h["tests"].items())
            for test in tests
        )
        result = "FAIL" if not ok else "UNVERIFIED" if stages is None else "PASS"
        rows.append(
            [k, h["cases"]["requirements"][k], result, detail, negative, ", ".join((stages or []) + tests)]
        )
    return rows


def summary(rows):
    return dict(Counter(r[2] for r in rows))


def thresholds(checks, cross, verifier, harness, data):
    matrix = cross["matrix"]
    primary = len([r for r in cross["cases"] if r["round"] == 1 and r["group"] == r["variant"]])
    scoped = [v for k, v in checks.items() if k != "H09"]
    core = [v for v in scoped if v[0].startswith(("H", "V"))]
    hit = sum(row["found"] == row["expected"] and not row["extra"] for row in cross["faults"].values())
    missing = (summary(verifier).get("UNVERIFIED", 0), summary(harness).get("UNVERIFIED", 0))
    failed = sum(r[2] == "FAIL" for r in [*scoped, *harness, *verifier])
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
            f"{summary(core).get('PASS', 0)}/16。真人上手另計",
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
            f"未通過判準 {failed} 項。人工注錯獨立計算",
            failed == 0,
            "原版結果或安全關卡出錯",
        ),
        [
            "G09",
            "整體驗收缺證 0",
            "UNVERIFIED" if any(missing) or checks["H09"][2] != "PASS" else "PASS",
            f"原 VCL 缺 {missing[0]}/91、Harness 缺 {missing[1]}/12。H09 交疊，不合計",
            "真人、對話或外部驗收缺收據",
        ],
    ]
    return g


def render(data):
    checks, cross, verifier, controls = evaluate(data)
    h = data["harness"]
    harness = harness_rows(h, checks)
    gates = thresholds(checks, cross, verifier, harness, data)
    count = cross["count"]
    stages = [checks[k] for k in SPEC["stages"]]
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
            "UNVERIFIED",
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
        "ux.csv": table("路徑 操作 第一輪呼叫數 第二輪呼叫數 命令列整體 真人", ux),
    }
