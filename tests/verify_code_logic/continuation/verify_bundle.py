"""Verify a published Harness evidence bundle using the standard library. No product is executed."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import csv
import hashlib
import io
import json
from pathlib import Path
import zipfile


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def sheet(data):
    return csv.DictReader(io.StringIO(data.decode("utf-8-sig")))


def check_receipt(rows):
    expected = {(a, n, u, v) for a in (0, 1, 5, 10, 25) for n in (1, 3, 9, 12, 30)
                for u in (1, 2, 3) for v in (1, 2, 3)}
    require(len(rows) == len(expected) and {tuple(r[0]) for r in rows} == expected, "receipt domain")
    for (a, n, u, v), actual, always, once in rows:
        oracle = [a + n, 1] if u == v else [a + 2*n, 2]
        require(all(type(k) is int for k in actual) and actual == oracle, "receipt value")
        require(always == [a+2*n, 2] and once == [a+n, 1], "wrong controls")


def check_profile(name):
    require(name["max"] == 100, "form drift")
    for mode, (sql_max, guard) in {"real": (50, 100), "wideDB": (100, 100), "shortGuard": (50, 50)}.items():
        rows = name["groups"][mode]
        require([r[0] for r in rows] == list(range(102)), "name domain")
        for length, form, sql, result in rows:
            expected = [422, 0] if not 1 <= length <= guard else [409, 0] if length > sql_max else [200, 1]
            require(form is (length <= 100) and sql is (1 <= length <= sql_max) and result == expected,
                    "name constraint drift")


def check_approval(data):
    r, name = data["receipt"], data["name"]
    require(r["id"] == "Q-6dcd6efe6721dd" and r["target"] == "skills/harness/assets/retry/stock.py::receive"
            and not data["conflicts"] and not r["replaces"], "wrong scope")
    require(len(r["rules"]) == 1 and r["rules"][0]["template"] == "idempotent"
            and r["rules"][0]["when"] == "start >= 0 and units > 0", "wrong domain")
    require(r["rules"][0]["text"] == "同編號只入庫一次，結餘 8 件。不同編號各入庫一次，結餘 11 件",
            "receipt wording")
    require(name["id"] == "Q-927c9c6cdbd12b" and name["state"] == "QUESTION"
            and name["target"] == "skills/verify-code-logic/assets/demo/project/profile.ts::saveName"
            and name["decision"] == "保留刻意矛盾的練習，維持待確認", "unapproved rule")


def check_scorecard(root, bench):
    with zipfile.ZipFile(root/"scorecard.zip") as archive:
        spec = json.loads(archive.read("REQUIREMENTS.json"))
        score = json.loads(archive.read("SCORECARD.json"))
    checks = list(sheet((root/"benchmark.csv").read_bytes()))
    require(score["mode"] == "offline" and score["metrics"] == bench["metrics"], "mode or score drift")
    require(set(spec["claims"]) == set(score["rows"]) and set(spec["slots"]) == set(score["trials"]),
            "benchmark coverage")
    values = {**score["rows"], **score["trials"]}
    require(len(checks) == len(values) == 91 and {r["編號"] for r in checks} == set(values),
            "duplicate or missing benchmark row")
    for row in checks:
        code = row["編號"]
        require(row["判定"] == values[code]["status"], "benchmark result " + code)
        if code in spec["claims"]:
            claim = spec["claims"][code]
            require(row["項目"] == claim["title"] and row["判準"] == claim["expected"]
                    and row["可推翻的情形"] == claim["falsifier"], "changed criterion " + code)
        else:
            require(row["判準"] == spec["scenarios"][int(code[2:4])-1] and row["判定"] == "UNVERIFIED",
                    "unearned dialogue credit")
    require(Counter(row["判定"] for row in checks) == {"PASS": 56, "UNVERIFIED": 35}, "benchmark totals")


def check_observations(root, focused):
    with zipfile.ZipFile(root/"observations.zip") as archive:
        for version in ("original", "with_regression"):
            items = json.loads(archive.read(version + ".json"))
            require({k: len(v) for k, v in items.items()} == {
                r["name"]: r["samples"] for r in focused[version]["checks"]
            }, "missing observations")
            require(all(sample["expected"] == sample["actual"] for group in items.values()
                        for sample in group), "inventory discrepancy")
        demo = json.loads(archive.read("demo.json"))
        require({k: len(v) for k, v in demo.items()} == {
            "receive": 204, "update": 103, "profile": 23, "transfer": 97
        }, "example inputs")
        for code, rows in demo.items():
            discrepancies = [row for row in rows if row["actual"] != row["expected"]]
            require(len(discrepancies) == focused["demo"][code]["differences"] and all(
                row["reproduced"] and row["repeat"] == row["actual"] for row in discrepancies
            ), "example discrepancies " + code)
        nested = json.loads(archive.read("nested.json"))
        for target in focused["nested"]["targets"]:
            # A nested call has a source, and is not an additional direct replay.
            samples = nested[target["id"]]["samples"]
            require(sum("source" not in row for row in samples) == target["samples"]
                    and target["replay"] == "REPRODUCED", "direct call count")


def check_proof(data):
    require(data["counts"] == {"inside": 204, "outside": 64}, "out-of-domain classification")
    require(data["paths"] == {"00": "HIT", "01": "HIT", "10": "OPEN", "11": "OPEN"}, "observed paths")
    require(set(data["proof"]) == set(data["paths"]), "missing proof obligation")
    for label, result in data["proof"].items():
        reachable = label[0] == "0"
        require(result["feasible"] == ("sat" if reachable else "unsat"), "path reachability")
        require(result["violation"] == ("unsat" if reachable else None), "vacuous proof")


def check_recovered(root, gates, final):
    lost = {r["識別碼"] for r in gates if r["執行原始"] == "PASS" and r["執行隔離環境"] != "PASS"}
    rows = list(sheet((root/"regressions.csv").read_bytes()))
    require(len(lost) == 16 and {r["識別碼"] for r in rows if r["來源"] == "執行失效"} == lost,
            "omitted execution regression")
    with zipfile.ZipFile(root/"regressions.zip") as archive:
        before, lab, a, b, callers, meta = (json.loads(archive.read(k+".json")) for k in
                                             ("baseline", "lab", "trial1", "trial2", "callers", "imports"))
    require(len(rows) == len(set(meta["targets"])) == 21
            and {r["識別碼"] for r in rows} == set(meta["targets"])
            and meta["run"] == final["run"] and meta["revision"] == final["revision"], "replay selection")
    require(set(lab) == set(a) and len(a) == 718 and a == b and len(before) == 689
            and {k: v for k, v in a.items() if k.partition("/")[0] in lost} == before, "baseline replay")
    require(all(v["args"] == a[k]["args"] for k, v in lab.items()), "changed regression input")
    first, second = callers["observations"]
    require(first == second and callers["revision"] == final["revision"], "caller drift")
    for row in rows:
        key = row["識別碼"]
        cases = [v for k, v in a.items() if k.startswith(key+"/")]
        require(cases and len(cases) == int(row["重放輸入"]) and sum(
            ">"+key in v["trace"] for v in cases
        ) == int(row["重放進入"]), "traces " + key)
        for field, column in (("actual", "回傳"), ("exception", "例外"), ("unverified", "缺證")):
            require(sum(field in v for v in cases) == int(row["重放"+column]), "outcome " + key)
        if key not in lost:
            location = Path(row["檔案"]).name+":"+row["行號"]
            require(first["trace_calls"][location] == int(row["另用正確呼叫端進入次數"]) > 0, "caller")
    retry = load(root/"workflowkit.json")
    attempts = list(sheet((root/"timeouts.csv").read_bytes()))
    require(retry["run"] == final["run"] and retry["revision"] == final["revision"]
            and retry["exits"] == [0, 0] and len({r["識別碼"] for r in attempts}) == retry["target_count"] == 55
            and len(attempts) == len({r["輸入鍵"] for r in attempts}) == retry["timed_out"] == 94
            and Counter(r["補驗"] for r in attempts) == retry["timeout_results"], "server replay")
    require(all((r["補驗"] == "different") == (r["第一次觀測雜湊"] != r["第二次觀測雜湊"])
                for r in attempts), "server observations")
    return {r["輸入鍵"] for r in attempts}


def challenge(receipt, profile, decisions, proof):
    def reject(test, item, change):
        wrong = deepcopy(item)
        change(wrong)
        try:
            test(wrong)
        except ValueError:
            return 1
        raise AssertionError("negative control accepted")

    return sum((
        reject(check_receipt, receipt, lambda rows: rows.pop()),
        reject(check_receipt, receipt, lambda rows: rows[0].__setitem__(1, [2, 2])),
        reject(check_profile, profile, lambda d: d["groups"]["real"][51].__setitem__(3, [200, 1])),
        reject(check_profile, profile, lambda d: d["groups"]["real"].pop(100)),
        reject(check_approval, decisions, lambda d: d["name"].update(state="MATCH")),
        reject(check_approval, decisions, lambda d: d["receipt"].update(target="model.py::receive")),
        reject(check_proof, proof, lambda d: d["proof"]["10"].update(violation="unsat")),
        reject(check_proof, proof, lambda d: d["counts"].update(inside=268))
    ))


def audit(root, anchor):
    path = root / "manifest.json"
    require(digest(path) == anchor, "manifest anchor mismatch")
    manifest = load(path)
    expected = manifest["files"]
    require(set(expected) == {p.name for p in root.iterdir() if p.name != "manifest.json"}, "artifact set")
    for name, checksum in expected.items():
        p = root / name
        require(p.is_file() and not p.is_symlink() and p.resolve().parent == root.resolve(), "invalid path")
        require(digest(p) == checksum, "checksum mismatch " + name)
        if name.endswith(".zip"):
            with zipfile.ZipFile(p) as archive:
                require(not archive.testzip() and len(archive.namelist()) == len(set(archive.namelist())),
                        "archive error " + name)

    decisions = load(root/"decisions.json")
    paired = load(root/"exercises.json")
    proof = load(root/"proof-receipts.json")
    check_approval(decisions)
    check_proof(proof)
    for label, test in (("retry", check_receipt), ("name", check_profile)):
        a, b = paired[label]["trials"]
        require(json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True), "different trials")
        test(a["rows"] if label == "retry" else a)
    controls = challenge(paired["retry"]["trials"][0]["rows"], paired["name"]["trials"][0], decisions, proof)
    native = load(root/"native.json")
    cases = list(sheet((root/"native.csv").read_bytes()))
    require(len({(r["範圍"], r["測試"]) for r in cases}) == len(cases) == native["passed"] == 428
            and all(r["重驗"] == "PASS" for r in cases), "native coverage")
    require(Counter(r["初跑"] for r in cases) == native["first"], "native first outcomes")
    history = load(root/"recheck70.json")
    require(len(history) == len({(r["suite"], r["test"]) for r in history}) == 70
            and all(r["result"] == "PASS" and native["logs"][r["log"]]["sha256"] == r["sha256"]
                    for r in history), "history")
    focused = load(root/"focused.json")
    check_observations(root, focused)
    require(focused["with_regression"]["counts"] == {"MATCH": 3}
            and sum(r["count"] for r in focused["replay"].values()) == 24
            and all(r["differences"] == 0 for r in focused["replay"].values()), "direct replay")
    mutations = focused["mutations"]
    require(mutations[0] == {"case": "baseline", "exit": 0, "failures": 0} and len(mutations) == 5
            and {row["case"] for row in mutations[1:] if row["exit"] == 1 and row["failures"] > 0} ==
            {"boundary", "wrong_destination", "partial", "lost"}, "mutation evidence")
    require(len(focused["nested"]["targets"]) == 7 and sum(
        r["samples"] for r in focused["nested"]["targets"]) == 81, "language suite")
    bench = load(root/"benchmark.json")
    check_scorecard(root, bench)
    faults = load(root/"challenge.json")
    require(bench["integrity"] == "VERIFIED" and bench["metrics"]["evidence"] == [56, 91]
            and bench["metrics"]["trials"] == {"UNVERIFIED": 24}
            and len(faults) == 12 and all(c["rejected"] and c["restored"] for c in faults), "benchmark")
    final = load(root/"full.json")
    details = load(root/"checks.json")
    require(details["verification"]["run"] == final["run"] and details["scheduler"]["complete"]
            and not details["scheduler"]["alive"] and details["verification"]["full_state"] == final["state"]
            and details["repeated"]["target1"] == details["repeated"]["target2"] == final["table_sha256"],
            "independent checks")
    require(details["receipt"]["question_id"] == decisions["receipt"]["id"]
            and details["release_stock"] == {
                "summary": {"matched": 204, "without_oracle": 64},
                "examples": [[[5, 3, 1, 1], [8, 1]], [[5, 3, 1, 2], [11, 2]]]
            } and details["receipt_replay"]["count"] == 268
            and details["receipt_replay"]["state"] == "REPRODUCED", "full receipt evidence")
    comparison = load(root/"comparison.json")
    last = comparison["comparisons"][-1]
    require(final["revision"] == comparison["revision"] == manifest["revision"] ==
            paired["revision"] == decisions["revision"], "revision")
    require(last["gates"] == final["gates"] and last["state"] == final["state"]
            and last["run"] == final["run"] and not final["progress"]["waiting"]
            and not final["progress"]["pending"], "scheduler")
    require(digest(root/"targets.csv") == final["table_sha256"], "target map changed")
    rows = list(sheet((root/"targets.csv").read_bytes()))
    ids = {r["識別碼"] for r in rows}
    require(len(rows) == len(ids) == comparison["targets"] == final["progress"]["functions_total"], "target set")
    table = list(sheet((root/"gates.csv").read_bytes()))
    require(len(table) == len(rows) and {r["識別碼"] for r in table} == ids, "gate scope")
    timeouts = check_recovered(root, table, final)
    targets = {r["識別碼"]: r for r in rows}
    for entry in table:
        target = targets[entry["識別碼"]]
        require(all(entry[k] == target[k] for k in ("檔案", "行號", "函式"))
                and entry["隔離環境回傳"] == target["實際回傳"], "different target")
    with zipfile.ZipFile(root/"blockers.zip") as archive:
        groups = {r["組別"]: r for r in sheet(archive.read("blockers.csv"))}
        require(len(groups) == last["blockers"], "missing blockers")
        sets = defaultdict(set)
        counts = Counter()
        for row in sheet(archive.read("sources.csv")):
            group = groups[row["組別"]]
            sets[group["範圍"]].add(row["目標識別碼"])
            counts[row["組別"]] += 1
        require(all(counts[k] == int(r["關聯目標數"]) for k, r in groups.items()), "links")
        questions = [r["問題編號"] for r in sheet(archive.read("questions.csv"))]
        require(len(questions) == len(set(questions)) == last["questions"]
                and {r["待核定問題"] for r in table if r["待核定問題"]} == set(questions)
                and decisions["name"]["id"] in questions and decisions["receipt"]["id"] not in questions,
                "open rule mismatch")
    for key, label in (("execution", "執行"), ("structure", "結構"), ("business", "商業"), ("tests", "測試")):
        verdict = final["gates"][key]
        initial = {r["識別碼"] for r in table if r[label+"原始"] == "PASS"}
        positive = {r["識別碼"] for r in table if r[label+"隔離環境"] == "PASS"}
        require(comparison["changes"][key] == dict(gained=len(positive-initial), lost=len(initial-positive),
                both=len(positive & initial), still_blocked=len(ids - positive - initial),
                outside_targets=len(sets[key]-ids)), "changes " + key)
        for suffix, stage in zip(("原始", "決議後", "隔離環境"), comparison["comparisons"], strict=True):
            require(sum(row[label+suffix] == "PASS" for row in table) == stage["gates"][key]["met"],
                    "stage total " + key)
        require(positive == ids - sets[key] and len(positive) == verdict["met"]
                and len(sets[key]) == verdict["blocked"] and len(ids | sets[key]) == verdict["total"],
                "gate totals " + key)
    with zipfile.ZipFile(root/"calls.zip") as archive:
        traces = list(sheet(archive.read("calls.csv")))
        require(len(traces) == native["pairs"] and
                len({r["識別碼"] for r in traces}) == native["functions"] and
                all(r["識別碼"] in ids and int(r["進入次數"]) > 0 for r in traces), "call records")
    flows = load(root/"flow-bounds.json")
    graph = list(sheet((root/"flow-bounds.csv").read_bytes()))
    require(len(graph) == len({r["id"] for r in graph}) == final["deferred_flow_counts"]
            and flows["run"] == final["run"], "graph inputs")
    for r in graph:
        require(r["id"] in ids and r["status"] in {"EXACT", "AT_LEAST_CAP"}
                and (r["status"] != "EXACT" or r["lower"] == r["upper"])
                and (r["status"] != "AT_LEAST_CAP" or int(r["lower"]) == 10**600), "invalid graph count")
    require(all(flows[k] == n for k, n in Counter(r["status"] for r in graph).items()), "graph summary")
    replays = load(root/"replays.json")
    with zipfile.ZipFile(root/"replays.zip") as archive:
        raw = archive.read("replays.csv")
        require(hashlib.sha256(raw).hexdigest() == replays["table"], "replay integrity")
    seen, previous_timeouts, partitions = set(), set(), defaultdict(Counter)
    for row in sheet(raw):
        require(row["key"] not in seen and row["fn"] in ids, "duplicate or unrelated replay")
        seen.add(row["key"])
        partitions[row["language"]][row["initial"]] += 1
        if row["supplement"]:
            partitions[row["supplement"]][row["result"]] += 1
        if row["shape"]:
            partitions["types"][row["shape"]] += 1
        if row["timeout"] == "True":
            previous_timeouts.add(row["key"])
            partitions["timeouts"][row["initial"]] += 1
    require(previous_timeouts == timeouts, "changed timeout subset")
    require(len(seen) == replays["rows"] and dict(partitions) == replays["results"], "replay counts")
    return dict(integrity="VERIFIED", targets=len(ids), questions=len(questions), native=native["passed"],
                replays=len(seen), negative_controls=controls, project=final["state"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--anchor", required=True)
    args = parser.parse_args()
    print(json.dumps(audit(args.directory, args.anchor), ensure_ascii=False))
