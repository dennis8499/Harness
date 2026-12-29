"""Deliberately corrupt data in memory, require the named failure, then discard it."""

from collections import Counter
from copy import deepcopy

from assess import score
from oracle import SPEC, require


def remove_counterexample(data):
    data["observations"][1]["counterexamples"].pop()


def coordinated_error(data):
    # Agreement between two implementations in both rounds cannot replace the oracle.
    for v, h in zip(data["observations"], data["direct"], strict=True):
        h["direct"]["crate"][0] = v["results"]["crate"]["samples"][0]["actual"] = 1


def forge_resolution(data):
    rec = data["observations"][0]
    rec["results"]["no_rule"]["states"] = ["GAP", "MATCH"]
    rec["summary"]["run"]["counts"] = dict(Counter(s for r in rec["results"].values() for s in r["states"]))


def missing_gate(data):
    h = data["harness"]
    h["gates"] = [r for r in h["gates"] if r[:2] != [1, "plan"]]


def forge_trial(data):
    trials = data["verifier"]["card"]["trials"]
    trials[min(trials)]["status"] = "PASS"


def controls(data, checks):
    # Require a specific diagnostic. An arbitrary exception never earns credit.
    probes = [
        (
            "以同一次執行代替第二輪",
            "!reused VCL run",
            lambda d: d["observations"].__setitem__(1, d["observations"][0]),
        ),
        ("重用上手收據", "!reused receipt", lambda d: d["identities"].__setitem__(1, d["identities"][0])),
        (
            "直接路徑少一筆",
            "!truncated direct trial crate",
            lambda d: d["direct"][1]["direct"]["crate"].pop(),
        ),
        ("刪除反例", "!counterexample mismatch", remove_counterexample),
        ("雙方兩輪皆錯判零件裝箱", "X01", coordinated_error),
        ("缺決議改判一致", "V03", forge_resolution),
        ("缺產品仍通過預檢", "V04", lambda d: d["observations"][0]["summary"]["preflight"].update(exit=0)),
        (
            "重放少一筆",
            "V05",
            lambda d: d["observations"][0]["summary"]["replay"]["results"]["crate"].update(count=127),
        ),
        ("來源變動仍接受", "V06", lambda d: d["observations"][0]["summary"]["drift"].update(exit=0)),
        (
            "中斷續作遺失一筆",
            "V07",
            lambda d: d["verifier"]["events"][1]["resume"]["recovered"]["samples"].pop(),
        ),
        (
            "暫緩時寫入",
            "V08",
            lambda d: d["verifier"]["events"][0]["cycle"]["defer"].update(unmodified=False),
        ),
        ("偽造本版對話通過", "!unearned live credit", forge_trial),
        ("省略全部同格關卡呼叫", "H02", missing_gate),
        ("補測放過漏入帳", "H03", lambda d: d["transfers"][0]["controls"]["credit"].update(exit=0)),
        ("置換階段證據", "H04", lambda d: d["harness"]["phases"][8].update(previous=None)),
        ("撤銷後仍可開工", "H05", lambda d: d["direct"][0]["events"]["begin"].update(exit=0)),
        ("略過跨平台補測", "H06", lambda d: d["linux"].pop()),
        ("更新未留備份", "H07", lambda d: d["direct"][0]["installation"].update(backup=False)),
        ("上手操作少一項", "H08", lambda d: d["ux"][0]["calls"].pop()),
        ("調換兩筆直接結果", "X03", lambda d: d["direct"][1]["direct"]["crate"].reverse()),
    ]
    results = []
    for label, goal, change in probes:
        altered = deepcopy(data)
        change(altered)
        try:
            changed, _, _ = score(altered)
        except ValueError as e:
            observed = "!" + str(e)
        else:
            observed = (
                goal
                if (not goal.startswith("!") and checks[goal][2] == "PASS" and changed[goal][2] == "FAIL")
                else "MISSED"
            )
        results.append({"change": label, "wanted": goal, "observed": observed, "rejected": observed == goal})
    return results


def evaluate(data):
    checks, cross, release = score(data)
    attacks = controls(data, checks)
    n = sum(row["rejected"] for row in attacks)
    checks["X04"] = [
        "X04",
        SPEC["stages"]["X04"],
        "PASS" if n == len(attacks) > 0 else "FAIL",
        f"在記憶體逐項破壞已通過的資料，{n}/{len(attacks)} 被指定條件拒絕",
        "任何竄改未被偵測或因無關錯誤被拒",
    ]
    require(set(checks) == set(SPEC["stages"]), "stage coverage")
    return checks, cross, release, attacks
