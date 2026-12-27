"""Replay three real instructions through request and reply using untouched release archives."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
DIST = HERE.parents[2] / "dist"
VERSIONS = ("7.0.4", "7.0.5")


def matrix(recognize):
    """Count mismatches on a finite set of word orders and vetoes."""
    from itertools import product

    def accepted(text):
        try:
            result = recognize(None, "reply", text)
        except ValueError as exc:
            if "缺少明確實作指示" not in str(exc):
                raise
            return False
        if result != text:
            raise AssertionError("changed quote")
        return True

    prefixes = ("請", "請幫我透過 @harness ", "請幫我透過@harness", "請協助透過 @HARNESS 來",
                "請使用 @skills/harness/ ", "$harness 請")
    markers = ("將", "把")
    targets = ("中文指令語序辨識的問題", "這 12 個問題")
    modifiers = ("", "也", "一起", "一併", "也一起", "也一併")
    verbs = ("修正", "修好", "修復")
    holds = ("待評估的問題", "計畫書中的問題", "待討論的問題", "未確認的問題", "暫緩處理的問題", "先不要做的問題")
    suffixes = ("嗎？", "，暫緩開工", "，先不要實作", "前先評估", "？", "計畫書", "，等我確認", "的方法列成計畫")
    yes = ["".join(p) for p in product(prefixes, markers, targets, modifiers, verbs)]
    no = ["".join(p) for p in product(prefixes, markers, holds, verbs)]
    no += ["".join(p) for p in product(prefixes, markers, ("這個問題也一起",), verbs, suffixes)]
    return dict(requests=len(yes), restricted=len(no), missed=sum(not accepted(text) for text in yes),
                misclassified=sum(accepted(text) for text in no))


def replay(version):
    checksums = {name: expected for expected, name in (
        row.split() for row in (DIST / "SHA256SUMS.txt").read_text("ascii").splitlines() if row)}
    package = DIST / f"harness-skill-{version}.zip"
    digest = sha256(package.read_bytes()).hexdigest()
    if checksums[package.name] != digest:
        raise ValueError(f"Archive mismatch: {package}")
    sys.path.insert(0, str(package / "skills" / "harness" / "scripts"))
    from intake import implementation_instruction

    observed = []
    for name in ("review12", "empty-decisions", "zh-instructions"):
        work = HERE.with_name(name)
        record = json.loads((work / "request.json").read_bytes())
        span, = record["sources"][0]["spans"]
        text = record["request"][span["start"]:span["end"]]
        for source in ("request", "reply"):
            try:
                quote = implementation_instruction(work, source, text if source == "reply" else None)
            except ValueError as error:
                if "缺少明確實作指示" not in str(error):
                    raise
                quote = None
            expected = text if name == "review12" or version == "7.0.5" else None
            if quote != expected:
                raise AssertionError((version, name, source, quote))
            observed.append(dict(work=name, source=source, quote=quote))

    denied = [
        text + "嗎？", text + "，等我確認", text + "，先不要實作", text + "前先評估風險",
        text + "的方式列成計畫", text.replace("@harness", "@harness-old"),
        text.replace("@harness", "@harness/other"), "「" + text + "」是範例",
        "`" + text + "`", text.replace("修正", "`修正`"),
        "請幫我透過 @harness 將待討論的問題也一起修正",
        "請幫我透過 @harness 將未確認的問題一併修正",
        "請幫我透過 @harness 將暫緩處理的問題也一起修正",
        "請幫我透過 @harness 將計畫書中的問題修正",
    ]
    for sample in denied:
        try:
            implementation_instruction(None, "reply", sample)
        except ValueError as error:
            if "缺少明確實作指示" not in str(error):
                raise
        else:
            raise AssertionError((version, "unexpected grant", sample))
    legacy = {}
    for sample in ("請把計畫書中的問題修好", "請把「登入問題修好」列為待討論事項",
                   "請把問題修好", "請把登入問題修好並補測"):
        try:
            legacy[sample] = implementation_instruction(None, "reply", sample)
        except ValueError as error:
            if "缺少明確實作指示" not in str(error):
                raise
            legacy[sample] = None
        allowed = version == "7.0.4" or sample in ("請把問題修好", "請把登入問題修好並補測")
        if legacy[sample] != (sample if allowed else None):
            raise AssertionError((version, "legacy", sample, legacy[sample]))
    # Keep the full inputs found in the independent implementation review.
    restricted = list(json.loads((HERE / "initial-review-examples.json").read_bytes())["actual"])
    restricted.extend(json.loads((HERE / "clause-review-examples.json").read_bytes())["actual"])
    accepted = [
        "請把登入問題修好，謝謝",
        "請把登入問題修好，並補測",
        "請把這個問題修好，再執行驗證",
        "請把登入問題修好，完成後再告知我",
        "$harness 請把這個 bug 修好",
        "已切換到執行模式，請把登入問題修好並補測",
        "$harness 請把登入問題修好並補測",
        "請把登入問題修好 並補測",
        "請把登入問題修好後再補測",
        "請把問題修好之後再回覆",
        "請把檔案上傳的錯誤修好",
        "請把這個問題修好！",
    ]
    followup = {}
    for sample in restricted + accepted:
        try:
            followup[sample] = implementation_instruction(None, "reply", sample)
        except ValueError as error:
            if "缺少明確實作指示" not in str(error):
                raise
            followup[sample] = None
        if version == "7.0.5" and followup[sample] != (sample if sample in accepted else None):
            raise AssertionError((version, "followup", sample, followup[sample]))
    counts = matrix(implementation_instruction)
    if version == "7.0.5" and (counts["missed"] or counts["misclassified"]):
        raise AssertionError(counts)
    return dict(archive=package.name, sha256=digest, observations=observed, rejected=denied,
                legacy=legacy, counts=counts, followup=followup)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        results = [json.loads(subprocess.check_output([sys.executable, "-I", "-B", "-X", "utf8",
                                                       __file__, item])) for item in VERSIONS]
        print(json.dumps(results, ensure_ascii=False, indent=2))
    elif sys.argv[1] in VERSIONS:
        print(json.dumps(replay(sys.argv[1]), ensure_ascii=False))
    else:
        raise SystemExit("Unsupported version")
