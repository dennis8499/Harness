"""Read fresh product test results without retaining arbitrary console output."""
from __future__ import annotations

import re
from xml.etree import ElementTree as ET

from reconcile import read_json, require, text
from report import digest, encode, file_hash


def validate_mapping(check, key):
    kind = check.get("report")
    if kind is not None:
        require(kind in ("unittest", "trx", "json"), f"{key} 不支援報告格式 {kind}")
    if kind in ("trx", "json"):
        require("{results}" in check["argv"], f"{key} 需要獨立的 {{results}} 目錄參數")
    if "cases" not in check:
        return
    mapping = check.get("case_tests")
    require(kind and isinstance(mapping, dict) and isinstance(check["cases"], list) and check["cases"]
            and set(mapping) == set(check["cases"]), f"{key} 缺少情境檢查，請逐例設定 report 和 case_tests")
    seen = set()
    for case, tests in mapping.items():
        require(isinstance(tests, list) and tests and all(map(text, tests)),
                f"{key} {case} 缺少實際測試名稱")
        for name in tests:
            require(name not in seen, f"{key} 測試名稱重複 {name}")
            seen.add(name)


def _trx(path):
    raw = path.read_bytes()
    require(b"<!DOCTYPE" not in raw.upper().replace(b"\x00", b""), "不接受 TRX 文件類型宣告")
    try:
        run = ET.fromstring(raw)
    except ET.ParseError as exc:
        raise ValueError("無法解析 TRX") from exc
    require(run.tag.split("}")[-1] == "TestRun", "缺少 TRX TestRun")
    results = run.findall("./{*}Results/{*}UnitTestResult")
    summary = run.find("./{*}ResultSummary")
    counters = run.find("./{*}ResultSummary/{*}Counters")
    require(len(results) and summary is not None and counters is not None, "TRX 缺少結果或摘要")
    rows = [(r.get("testName"), r.get("outcome")) for r in results]
    require(counters.get("total") == str(len(rows)) and
            counters.get("passed") == str(sum(outcome == "Passed" for _, outcome in rows)),
            "TRX 總數或通過數與逐例結果不符")
    clean = all(counters.get(field, "0") == "0" for field in
                ("failed", "error", "timeout", "aborted", "notExecuted", "inconclusive", "skipped"))
    return rows, clean and summary.get("outcome") in ("Completed", "Passed")


def _unittest(output):
    # Python 3.11+ verbose output contains a fully qualified TestCase id.
    pattern = r"^(\S+) \(([^()\r\n]+)\) \.\.\. (ok|FAIL|ERROR|skipped\b[^\r\n]*)\r?$"
    for method, name, outcome in re.findall(pattern, output, re.M):
        if not name.endswith("." + method):
            name += "." + method
        yield name, {"ok":"Passed", "FAIL":"Failed", "ERROR":"Error"}.get(outcome, "NotExecuted")


def _read(check, directory, output):
    if check["report"] == "unittest":
        rows = list(_unittest(output))
        return rows, True, digest(encode(rows))
    paths = sorted(directory.glob("*.trx")) if check["report"] == "trx" else [directory / "results.json"]
    require(paths, "此次執行沒有產生 TRX")
    results, hashes, success = [], [], True
    for path in paths:
        require(path.is_file() and path.resolve().parent == directory.resolve() and not path.is_symlink(),
                "缺少本次測試報告或檔案為連結")
        if check["report"] == "trx":
            rows, ok = _trx(path)
            success &= ok
        else:
            data = read_json(path)
            require(isinstance(data, list) and all(isinstance(r, dict) for r in data), "無效的測試報告")
            rows = [(r.get("name"), r.get("outcome")) for r in data]
        hashes.append(file_hash(path))
        results.extend(rows)
    return results, success, digest(encode(hashes))


def summarize(check, directory, output, code, console=None):
    """Only retain the names approved in the plan, not arbitrary data in test names."""
    rows, ok, checksum = _read(check, directory, output)
    actual = {}
    for name, result in rows:
        require(text(name) and text(result) and name not in actual, "報告有缺漏或重複測試名稱")
        actual[name] = result if result in ("Passed", "Failed", "NotExecuted", "Error") else "Unknown"
    count = len(rows)
    passed = sum(r == "Passed" for r in actual.values())
    mapping = {case: {name: actual.get(name, "Missing") for name in tests}
               for case, tests in check.get("case_tests", {}).items()}
    missing = [case for case, results in mapping.items() if "Missing" in results.values()]
    if console is not None:
        ok = ok and console == ("PASS", count)
    ok = (ok and not missing and code == 0 and passed == count
          and count >= max(1, check.get("minimum", 1)))
    info = dict(result="PASS" if ok else "FAILED", count=count, passed=passed, success_match=ok,
                report_sha256=checksum, case_results=mapping)
    if missing:
        info["reason"] = "缺少測試結果 " + ", ".join(missing)
    return info


def confirm(check, proof):
    expected = {case:{name:"Passed" for name in tests}
                for case, tests in check.get("case_tests", {}).items()}
    require(re.fullmatch("[0-9a-f]{64}", proof.get("report_sha256", "")) and proof.get("case_results") == expected
            and proof.get("passed") == proof["count"] >= sum(map(len, expected.values())),
            f"{check.get('id', 'baseline')} 逐例測試證據不完整")
