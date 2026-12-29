"""Bind bounded, reviewed measurements to named tests in the current run."""
import re

from reconcile import equal, read_json, require, text

ENV = "HARNESS_RUNTIME"
DIR_ENV = "HARNESS_RUNTIME_DIR"
PARTS = "observations"
FILE = "runtime.json"


def _value(value):
    # Test adapters must reduce product data to counts, predicates or known codes.
    return (type(value) is bool or type(value) is int and abs(value) < 2**53
            or isinstance(value, str) and re.fullmatch(r"[A-Z][A-Z0-9_.-]{0,47}", value))


def specification(check):
    require(check.get("runtime_mode","single") in ("single","fragments") and
            ("runtime_mode" not in check or "runtime" in check),"無效的執行期觀測輸出模式")
    if "runtime" not in check:
        return {}
    rows = check["runtime"]
    require(check.get("kind") == "auto" and isinstance(rows, list) and rows,
            "runtime 僅適用於具名自動檢查，請列出必要觀測")
    tests = {t for names in check["case_tests"].values() for t in names}
    result = {}
    for row in rows:
        require(isinstance(row, dict) and set(row) == {"test", "channel", "expected"}
                and text(row["test"]) and row["test"] in tests and _value(row["expected"]),
                "執行期觀測須指定本項具名測試與預期值")
        channel = row["channel"]
        require(text(channel) and channel == channel.strip() and channel.isprintable() and len(channel) <= 80,
                "執行期觀測名稱必須是簡短單行文字")
        key = row["test"], channel
        require(key not in result, f"執行期觀測重複 {key}")
        result[key] = row["expected"]
    return result


def collect(check, directory, info):
    required = specification(check)
    path = directory / FILE
    folder = directory / PARTS
    require(not directory.is_symlink(),"無效的執行期目錄")
    if check.get("runtime_mode")=="fragments":
        require(folder.is_dir() and not folder.is_symlink() and folder.resolve().parent==directory.resolve()
                and not path.exists() and not path.is_symlink(), "缺少觀測目錄或混用 runtime.json")
        paths=[]
        for part in folder.iterdir():
            require(part.suffix==".json" and len(paths)<len(required), "觀測分檔格式或數量不符")
            paths.append(part)
        parent = folder
    else:
        paths,parent = [path],directory
        require(not folder.exists(), "不可混用觀測分檔")
    # Check the entire set before decoding any fragment. Directory order
    # must not decide whether a too-large batch fails as malformed JSON.
    size=0
    for part in paths:
        require(part.is_file() and not part.is_symlink() and part.resolve().parent==parent.resolve(),
                "缺少本次 runtime.json，或檔案無效")
        size+=part.stat().st_size
        require(size<=1024*1024,"執行期觀測超過容量限制")
    rows=[]
    for part in paths:
        try:
            batch=read_json(part)
        except (OSError, ValueError, RecursionError) as exc:
            raise ValueError("本次 runtime.json 無法讀取") from exc
        require(isinstance(batch,list) and batch,"執行期觀測筆數不符")
        rows.extend(batch)
    require(isinstance(rows, list) and len(rows) == len(required), "執行期觀測筆數不符")
    actual = {}
    for row in rows:
        require(isinstance(row, dict) and set(row) == {"test", "channel", "observed"}
                and text(row["test"]) and text(row["channel"]) and _value(row["observed"]),
                "執行期觀測格式或讀值無效")
        key = row["test"], row["channel"]
        require(key in required and key not in actual, "執行期觀測未宣告或重複")
        actual[key] = row["observed"]
    info["runtime"] = []
    for (test, channel), expected in required.items():
        value = actual[test, channel]
        if not equal(value, expected):
            info.update(result="FAILED", reason=f"執行期觀測不符 {test} {channel}")
            if isinstance(value, str):
                value = None  # Never archive an unapproved string.
        info["runtime"].append(dict(test=test, channel=channel, observed=value))


def confirm(check, proof):
    expected = [dict(test=t, channel=c, observed=v) for (t, c), v in specification(check).items()]
    require(equal(proof.get("runtime", []), expected), "執行期觀測收據與計畫不符")


def measurements(check, proof):
    actual = {(r["test"], r["channel"]): r["observed"] for r in proof.get("runtime", [])}
    tests = {}
    for key, expected in specification(check).items():
        test, channel = key
        result = "UNVERIFIED" if key not in actual else ("PASS" if equal(actual[key], expected) else "FAILED")
        tests.setdefault(test, []).append(dict(channel=channel, expected=expected,
                                               observed=actual.get(key), result=result))
    return tests


def case_result(tests, readings):
    if set(tests.values()) != {"Passed"}:
        return "FAILED"
    results = {row["result"] for test in tests for row in readings.get(test, [])}
    return next((r for r in ("FAILED", "UNVERIFIED") if r in results), "PASS")
