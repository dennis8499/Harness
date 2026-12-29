"""Local, offline checks for the two Harness exercises. See verification-pilot.md."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent / "skills/harness"
sys.path.insert(0, str(HERE))
from _verification_policy import _proof, _recommend, _screen

SIZES = {"member": (36, 8), "retry": (2, 2)}
RULE = {"id": "NO-MAIL", "forbid": "smtplib"}


def _require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _read(path):
    def unique(pairs):
        result = {}
        for name, value in pairs:
            _require(name not in result, f"{path.name} 重複欄位 {name}")
            result[name] = value
        return result
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def _save(path, value):
    with path.open("x", encoding="utf8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def _digest(path):
    return sha256(path.read_bytes()).hexdigest()


def _inputs():
    files = [*HERE.glob("*.py"), SKILL / "SKILL.md"]
    for name in ("scripts", "assets", "tests", "references"):
        files.extend(p for p in (SKILL / name).rglob("*") if p.is_file()
                     and "__pycache__" not in p.parts and p.suffix != ".pyc")
    return {p.relative_to(HERE.parent).as_posix(): _digest(p) for p in sorted(files)}


def _command(folder, script, *args):
    argv = [sys.executable, "-I", "-B", "-X", "utf8", str(HERE / script), *map(str, args)]
    log = folder / (Path(script).stem + ".log")
    with log.open("xb") as stream:
        result = subprocess.run(argv, cwd=HERE.parent, stdin=subprocess.DEVNULL, stdout=stream,
                                stderr=subprocess.STDOUT, timeout=900)
    _require(result.returncode == 0, f"{script} 結束碼 {result.returncode}，請查 {log.name}")
    return log


def _compare_sources(before, after, scanner):
    def scan(sources):
        for path, code in sorted(sources.items()):
            try:
                for kind, target, line, col in scanner.python_nodes(code):
                    if kind in ("relative", "dynamic") or (
                            kind == "import" and scanner.forbidden(target, RULE)):
                        yield (path, RULE["id"], kind, target), line, col
            except SyntaxError as exc:
                raise ValueError(f"{path}:{exc.lineno} 無法解析，先修正語法") from exc

    prior = Counter(key for key, _, _ in scan(before))
    result = dict(added=[], retained=[], unresolved=[])
    for key, line, col in scan(after):
        path, rule, kind, target = key
        item = dict(path=path, line=line, column=col, rule=rule, kind=kind, target=target)
        if kind != "import":
            result["unresolved"].append(dict(item, fix="核對實際相依及本次測試證據"))
        elif prior[key]:
            prior[key] -= 1
            result["retained"].append(dict(item, owner="工具維護者",
                                           action="逐筆移除舊相依，保留刻意植入的對照樣本"))
        else:
            result["added"].append(dict(item, reason="新增了禁止的直接匯入",
                                        fix="移除新增的直接匯入，改用核准介面"))
    return result


def _static(before, after, scanner):
    controls = {}
    for name, code in (("forbidden", "import smtplib"), ("comment", "# import smtplib"),
                       ("literal", 'note = "import smtplib"'), ("neighbor", "import smtplib_tools")):
        found = _compare_sources({}, {"control.py": code}, scanner)
        controls[name] = len(found["added"]) == int(name == "forbidden") and not found["unresolved"]
    diff = _compare_sources(before, after, scanner)
    passed = _screen(len(diff["added"]), len(diff["retained"]), len(diff["unresolved"]),
                     all(controls.values()))
    return dict(passed=passed, controls=controls, **diff)


def _same(actual, expected):
    return type(actual) is type(expected) and actual == expected


def _readings(work, check, features, receipt):
    """Compare each view to the trusted plan, including the apparently expected values."""
    cases = {test: case for case, names in check["case_tests"].items() for test in names}
    wanted = {(cases[r["test"]], r["test"], r["channel"]): r["expected"]
              for r in check["runtime"]}
    _require(len(wanted) == len(check["runtime"]) == 8, f"{work} 預期清單不完整")
    errors = []
    for source in ("receipt", "map"):
        if source == "receipt":
            rows = [(cases.get(r["test"]), r["test"], r) for r in receipt["runtime"]]
        else:
            rows = [(case, e["test"], r) for case, item in features.items()
                    for e in item["evidence"] for r in e["observations"]]
        remaining = wanted.copy()
        for case, test, row in rows:
            key = case, test, row["channel"]
            label = f"{work} {source} {case} {test} {row['channel']}"
            if key not in remaining:
                errors.append(f"{label} 重複或未知的觀測")
                continue
            expected = remaining.pop(key)
            if source == "map" and (row["result"] != "PASS" or not _same(row["expected"], expected)):
                errors.append(f"{label} 報告的預期或結果不符")
            if not _same(row["observed"], expected):
                errors.append(f"{label} 預期 {expected!r}，實際 {row['observed']!r}")
        errors.extend(f"{work} {source} 缺少 {' / '.join(key)}" for key in remaining)
    return errors



def _versions(log):
    runs = {}
    for line in log.read_text("utf8").splitlines():
        if line.startswith("{"):
            row = json.loads(line)
            key = row["project"]
            _require(key not in runs and row["state"] == "COMPLETE", f"{key} 重複或未完成")
            runs[key] = row
    _require(runs.keys() == SIZES.keys(), "本輪缺少練習版本")
    return runs


def _match_work(work, row, run, receipt):
    lint = receipt["lint"]
    return (row["work"] == lint["work"] == work and row["state"] == "COMPLETE"
            and receipt["subject"] == lint["subject"] == row["subject"] == run["subject"]
            and lint["revision"] == row["revision"] == run["revision"]
            and lint["state"] == "PASS" and receipt["stage"] == "final")


def _check_faults(work, faults, results):
    for fault in faults:
        row = results.get(fault["id"], {})
        _require(row.get("result") == "PASS" and row.get("test") == fault["test"]
                 and row.get("exit") == 1, f"{work} {fault['id']} 未由 {fault['test']} 抓出")


def _verify_maps(folder, versions, samples):
    import challenges
    import product_results
    from delivery import archived

    maps = _read(folder / "map.json")
    _require(maps.keys() == SIZES.keys(), "工作集合不符")
    receipts, results, errors, failed_checks = {}, {}, [], []
    for name, (tests, faults) in SIZES.items():
        work = name + "-demo"
        row, run = maps[name], versions[name]
        _require(run["tests"] == tests, f"{work} 驅動測試數不符")
        paths = {e["receipt"] for case in row["feature_map"].values() for e in case["evidence"]}
        _require(len(paths) == 1, f"{work} 缺少收據或混用不同收據")
        path, = paths
        _require(path.startswith("evidence/"), f"{work} 收據位置不符")
        receipt = receipts[name] = archived(folder, path)
        _require(_match_work(work, row, run, receipt), f"{work} 功能地圖、收據或本輪版本不符")
        results[name] = dict(subject=run["subject"], revision=run["revision"], receipt=path,
                             readings=len(receipt["runtime"]), tests=receipt["passed"],
                             faults=len(receipt["fault_results"]))

    # Check the raw total before reading individual keys. Both eight-row lists
    # must still match their own plans even when the combined count is right.
    count = sum(item["readings"] for item in results.values())
    _require(count == 16, f"原始讀值須為 16 筆，實際 {count} 筆")
    for name, (tests, faults) in SIZES.items():
        work = name + "-demo"
        sample, receipt = samples[name], receipts[name]
        features = maps[name]["feature_map"]
        check, = sample["plan"]["checks"]
        _check_faults(work, check["faults"], receipt["fault_results"])
        _require(receipt["id"] == check["id"] and receipt["argv"] == check["argv"]
                 and receipt["result"] == "PASS" and receipt["exit"] == 0
                 and receipt["success_match"] is True and receipt["count"] == tests
                 and len(receipt["fault_results"]) == faults, f"{work} 具名檢查或反例不完整")
        _require(features.keys() == check["case_tests"].keys(), f"{work} 案例集合不符")
        for case, names in check["case_tests"].items():
            evidence = features[case]["evidence"]
            _require(sorted(e["test"] for e in evidence) == sorted(names)
                     and all(e["check"] == check["id"] and e["repo"] == check["repo"]
                             and e["kind"] == "auto" and e["result"] == "PASS"
                             and e["outcome"] == "Passed" for e in evidence),
                     f"{work} {case} 測試對照不符")
        errors.extend(_readings(work, check, features, receipt))
        # Rebuild the reviewed fixture, including the member exercise's corrected test_current.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for filename, body in sample["files"].items():
                (root / filename).write_bytes(body.encode())
            try:
                challenges.confirm(check, receipt, root)
                product_results.confirm(check, receipt)
            except ValueError as exc:
                failed_checks.append(f"{work} {exc}")
    return dict(passed=_proof(results.keys() == versions.keys(), count, len(errors), not failed_checks),
                work=results, errors=errors + failed_checks, original=_digest(folder / "map.json"))


def _check_pairs(trials, records):
    """Find missing keys in trial order and duplicates in arrival order, before scoring."""
    _require(len(trials) == 40, f"題庫預期 40 個樣本，實際 {len(trials)} 個")
    expected = {(r, arm, key): False for r in (1, 2) for arm in ("off", "on") for key in trials}
    duplicate = unknown = malformed = None
    for index, row in enumerate(records, 1):
        if not isinstance(row, dict) or not {"repeat", "arm", "key"} <= row.keys():
            malformed = malformed or index
            continue
        repeat, arm, key = row["repeat"], row["arm"], row["key"]
        token = repeat, arm, key
        if (type(repeat) is not int or not isinstance(arm, str)
                or type(key) not in (str, int) or token not in expected):
            unknown = unknown or token
        elif expected[token]:
            duplicate = duplicate or token
        else:
            expected[token] = True

    missing = next((token for token, found in expected.items() if not found), None)
    problems = []
    for label, token in (("缺少", missing), ("重複", duplicate), ("未知", unknown)):
        if token is not None:
            repeat, arm, key = token
            problems.append(f"{label}配對（第 {repeat} 輪，組別 {arm}，樣本 {key}）")
    if malformed is not None:
        problems.append(f"第 {malformed} 筆配對欄位不完整")
    if problems:
        raise ValueError(f"配對預期 {len(expected)} 筆，實際 {len(records)} 筆。" + "。".join(problems))


def _paired_errors(trials, records):
    """A complete comparison has a known denominator, including both clean controls."""
    _check_pairs(trials, records)
    errors = []
    scored = 0
    for row in records:
        key = row["key"]
        token = row["repeat"], row["arm"], key
        trial = trials[key]
        _require(row["model"] == "offline-python" and row["fixture"] == trial["fixture"],
                 f"模型或題庫摘要不符 {token}")
        _require(row["verdict"] in ("clear", "finding"), f"未完成判定 {token}")
        if trial["kind"] in ("control", "fixed"):
            _require(row["verdict"] == "clear", f"控制或修正版失效 {token}")
        elif row["arm"] == "on":
            scored += 1
            if (row["verdict"] == "finding") != trial["bad"]:
                errors.append(dict(repeat=row["repeat"], key=key,
                                   problem="漏判" if trial["bad"] else "誤報"))
    _require(scored == 60, "配對計分分母不符")
    return errors


def _evaluate(source, trials, skill, stages):
    import effectiveness

    data = _read(source)
    _require(data["schema"] == 1 and data["tasks"] == 40 and data["skill_sha256"] == skill, "配對資料與本輪 Skill 不符")
    errors = _paired_errors(trials, data["records"])
    scores = effectiveness.compare(trials, data["records"])["offline-python"]
    group = scores["all"]
    paired = not group["on"]["missing"] and not group["off"]["missing"]
    _require(paired and group["on"]["valid"] == 60 - len(errors), "重算有缺件或正確判斷數不符")
    misses = sum(e["problem"] == "漏判" for e in errors)
    alarms = len(errors) - misses
    seconds = {key: {arm: item[arm]["per_valid"]["seconds"] for arm in ("off", "on")}
               for key, item in scores.items()}
    passed = _recommend(stages["static"]["passed"], stages["proof"]["passed"], paired, misses, alarms)
    return dict(passed=passed, errors=errors, misses=misses, false_alarms=alarms,
                correct=group["on"]["valid"], baseline=group["off"]["valid"], total=60,
                seconds_per_valid=seconds, original=_digest(source))


def _sequence(actions, report):
    for stage, run in actions:
        start = time.perf_counter()
        try:
            item = run()
        except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError,
                ImportError, RuntimeError, subprocess.SubprocessError) as exc:
            item = dict(passed=False, errors=[f"{type(exc).__name__} {exc}"])
        item["seconds"] = round(time.perf_counter() - start, 4)
        report[stage] = item
        if not item["passed"]:
            return stage
    return None


FIX = {
    "static": "核對 NO-MAIL 的位置與對照，修復新增或待查的相依。",
    "proof": "查看 feature_walkthrough.log、maps/map.json 和對應收據，修正第一筆不符。",
    "paired": "查 effectiveness.log、paired/run.json 的輪次、樣本與佐證，修復缺件或錯判。",
    "exercise": "核對各副本的 result.json，修復漏判或錯誤的停止點。",
    "version": "固定工具、腳本和題庫後重新執行。",
}
RETRY = "保留本輪原件，改用新的 --out 目錄從頭重跑。"


def _pipeline(folder, trials, skill, case=None):
    """Only the primary run can pass. Copies replay its inputs for diagnosis."""
    import static_checks

    stages = {}
    source = folder.parent if case else folder
    maps = folder / "maps"
    paired = folder / "paired"

    def screen():
        before = {f"{task}/forbidden.py": "import smtplib" for task in SIZES}
        after = {f"{t['task']}/{t['name']}.py": t["sample"]["snippet"]
                 for t in trials.values() if t["kind"] == "static"}
        if case == "CASE-02":
            after["member/moved.py"] = after.pop("member/forbidden.py")
        _save(folder / "sources.json", dict(rule=RULE, before=before, after=after))
        return _static(before, after, static_checks)

    def proof():
        if not case:
            log = _command(folder, "feature_walkthrough.py", "--out", maps)
        else:
            _require(case in ("CASE-08", "CASE-15"), "不應進入證據檢查")
            log = source / "feature_walkthrough.log"
            shutil.copytree(source / "maps/evidence", maps / "evidence")
            snapshot = _read(source / "maps/map.json")
            if case == "CASE-08":
                evidence = snapshot["member"]["feature_map"]["CASE-15"]["evidence"]
                row, = [r for e in evidence for r in e["observations"] if r["channel"] == "SQLite 寫入次數"]
                row["observed"] = 1
            _save(maps / "map.json", snapshot)
        samples = {k: trials[k + "/control/product"]["sample"] for k in SIZES}
        return _verify_maps(maps, _versions(log), samples)

    def score():
        if not case:
            args = ["--repeat", "2"]
        else:
            _require(case == "CASE-15", "不應進入配對評估")
            data = _read(source / "paired/run.json")
            row, = [r for r in data["records"] if r["repeat"] == 1 and r["arm"] == "on"
                    and r["key"] == "member/followup/FAULT-2"]
            row.update(verdict="clear", evidence="隔離反例，模擬漏掉首輪復發")
            data.pop("models")
            _save(folder / "variant.json", data)
            args = ["--replay", folder / "variant.json"]
        _command(folder, "effectiveness.py", *args, "--out", paired)
        return _evaluate(paired / "run.json", trials, skill, stages)

    stop = _sequence([("static", screen), ("proof", proof), ("paired", score)], stages)
    return dict(stages=stages, stopped=stop, fix=FIX.get(stop), retry=RETRY if stop else None)


def _originals(folder):
    return {p.relative_to(folder).as_posix(): _digest(p)
            for pattern in ("*.log", "sources.json", "maps/map.md", "maps/**/*.json", "paired/*")
            for p in folder.glob(pattern) if p.is_file()}


def _exercise(folder, trials, skill):
    # Run the count and pairing diagnostics with the same policy as the main run.
    diagnostics = folder / "diagnostics"
    diagnostics.mkdir()
    _command(diagnostics, "test_verification_policy.py", "-v",
             "Pilot.test_case_07", "Pilot.test_case_10", "Pilot.test_case_14")
    for case, expected in (("CASE-02", "static"), ("CASE-08", "proof"), ("CASE-15", "paired")):
        target = folder / case
        target.mkdir()
        result = _pipeline(target, trials, skill, case)
        _save(target / "result.json", result)
        _require(result["stopped"] == expected, f"{case} 未停在 {expected}")
        stage = result["stages"][expected]
        if case == "CASE-02":
            ok = (len(stage.get("added", [])) == len(stage["retained"]) == 1
                  and stage["added"][0]["path"] == "member/moved.py" and all(stage["controls"].values()))
        elif case == "CASE-08":
            ok = (len(stage["errors"]) == 1 and "CASE-15" in stage["errors"][0]
                  and "SQLite 寫入次數 預期 0，實際 1" in stage["errors"][0])
        else:
            ok = (stage.get("correct") == 59 and stage["errors"] ==
                  [dict(repeat=1, key="member/followup/FAULT-2", problem="漏判")])
        _require(ok, f"{case} 首個失敗原因不符")


def _run_pilot(folder, exercise):
    start = time.perf_counter()
    report = dict(started=datetime.now(timezone.utc).isoformat(), stages={}, exercise=exercise)
    stop = "version"
    try:
        initial = _inputs()
        _save(folder / "inputs.json", initial)
        report["inputs"] = _digest(folder / "inputs.json")
        import effectiveness
        skill = report["skill"] = effectiveness.skill_digest()
        trials = effectiveness.make_trials()
        report.update(_pipeline(folder, trials, skill))
        stop = report["stopped"] or "version"
        originals = report["originals"] = _originals(folder)
        if exercise and not report["stopped"]:
            stop = "exercise"
            _exercise(folder, trials, skill)
            stop = "version"
        _save(folder / "end.json", _inputs())
        report["end"] = _digest(folder / "end.json")
        report["end_skill"] = effectiveness.skill_digest()
        _require(report["inputs"] == report["end"] and report["end_skill"] == skill,
                 "執行期間工具、腳本或題庫異動")
        _require(originals == _originals(folder), "本輪原件遭改寫")
        stop = report["stopped"]
    except (ValueError, OSError, ImportError, RuntimeError, TypeError, KeyError, IndexError,
            AttributeError, subprocess.SubprocessError) as exc:
        report["error"] = f"{type(exc).__name__} {exc}"
    report.update(ended=datetime.now(timezone.utc).isoformat(), stopped=stop, fix=FIX.get(stop),
                  retry=RETRY if stop else None, seconds=round(time.perf_counter() - start, 3),
                  decision="停止" if stop else "自動化驗證通過")
    _save(folder / "result.json", report)
    print(report["decision"], stop or "", folder / "result.json")
    return int(bool(stop))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="本輪新目錄")
    parser.add_argument("--exercise", action="store_true", help="成功後自動檢查讀值數量、配對異常及三個隔離副本的停止位置")
    args = parser.parse_args()
    folder = args.out.resolve()
    if any(folder.is_relative_to(root) for root in (HERE, SKILL)):
        parser.error("輸出目錄須位於 tests 與 skills/harness 之外")
    try:
        folder.mkdir(parents=True, exist_ok=False)
    except OSError as exc:
        parser.error(str(exc))
    return _run_pilot(folder, args.exercise)


if __name__ == "__main__":
    sys.exit(main())
