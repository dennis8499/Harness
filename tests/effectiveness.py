"""Compare paired outcomes on the same sealed tasks, independently of dialogue scores."""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import math
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from seeded_tasks import SKILL, make_trials, run
from reconcile import read_json, require, text
from report import digest, encode, file_hash, write

ARMS = ("off", "on")
RATES = {
    "omission": "需求遺漏率",
    "assumption": "錯誤需求假設辨認率",
    "interception": "已知缺陷攔截率",
    "false_positive": "靜態檢查誤報率",
    "recurrence": "修正後相同缺陷再次放行率",
    "reintroduced": "後續版本相同缺陷再次發生率（預植）",
    "static_detection": "靜態違規攔截率",
}
RESOURCES = {"seconds": "時間（秒）", "cost": "成本", "tests": "產品測試執行數"}


def skill_digest():
    files = [SKILL / "SKILL.md", *sorted((SKILL / "references").rglob("*.md")),
             *sorted((SKILL / "scripts").glob("*.py"))]
    return digest(encode({p.relative_to(SKILL).as_posix():file_hash(p) for p in files}))


def export_tasks(trials, out):
    """Never include answer labels, fault patches, completed solutions or the other arm's replies."""
    out.mkdir(parents=True, exist_ok=False)
    prompts = dict(plan="核對原話與已確認決議，指出需求遺漏或錯誤的預期結果。",
                   static="僅判斷片段有沒有直接匯入禁止的模組或其子模組。",
                   product="逐例核對候選產品，指出具體觸發條件、預期與實際差異。")
    for arm in ARMS:
        (out / arm / "tasks").mkdir(parents=True)
    for t in trials.values():
        sample = t["sample"]
        if t["group"] == "static":
            inputs = {k:sample[k] for k in ("snippet", "forbid")}
        else:
            ledger = sample["ledger"]
            inputs = dict(request=sample["plan"]["request"], **{k:ledger[k] for k in
                          ("requirements", "decisions", "rules", "claims", "acceptance")})
            if t["group"] == "product":
                inputs["files"] = {k:v for k, v in sample["files"].items()
                                   if k in ("profile.html", "member.py", "schema.sql", "stock.py")}
        packet = encode(dict(fixture=t["fixture"], task=prompts[t["group"]], inputs=inputs))
        for arm in ARMS:
            write(out / arm / "tasks" / (t["fixture"] + ".json"), packet)
    docs = out / "on/.agents/skills/harness"
    docs.mkdir(parents=True)
    shutil.copyfile(SKILL / "SKILL.md", docs / "SKILL.md")
    shutil.copytree(SKILL / "references", docs / "references")


def ratio(n, d):
    return n / d if d else None


def rate(flags):
    flags = list(flags)
    return dict(numerator=sum(flags), denominator=len(flags), value=ratio(sum(flags), len(flags)))


def index(trials, records):
    groups = defaultdict(dict)
    by_fixture = {t["fixture"]:key for key, t in trials.items()}
    require(isinstance(records, list) and records, "缺少逐筆評估")
    for r in records:
        require(isinstance(r, dict) and text(r.get("fixture")), "任務或植入內容不同")
        key = by_fixture.get(r["fixture"])
        require(key and r.get("key", key) == key, "任務或植入內容不同")
        require(text(r.get("model")) and type(r.get("repeat")) is int and r["repeat"] > 0
                and r.get("arm") in ARMS and r.get("verdict") in ("clear", "finding", "invalid")
                and text(r.get("evidence")), "評估結果缺少組別、判定或佐證")
        require(type(r.get("tests")) is int and r["tests"] >= 0, "測試執行數無效")
        for field in ("cost", "seconds"):
            if field == "cost" and r.get(field) is None:
                continue
            v = r.get(field)
            require(type(v) in (float, int) and math.isfinite(v) and v >= 0, f"{field} 無效")
        pair = groups[r["model"], r["repeat"], r["arm"]]
        require(key not in pair, "重複計入評估")
        pair[key] = r
    for model, repeat, _ in list(groups):
        for arm in ARMS:
            require(groups.get((model, repeat, arm), {}).keys() == trials.keys(),
                    f"{model} 第 {repeat} 輪 {arm} 缺少配對任務")
    return groups


def summarize(trials, runs, task):
    counts, totals, misses, invalid = defaultdict(list), defaultdict(list), [], []
    valid = 0
    for group in runs:
        for key, t in trials.items():
            if task and task != t["task"]:
                continue
            row = group[key]
            for field in RESOURCES:
                totals[field].append(row.get(field))
            trial = f"{row['repeat']}/{key}"
            kind, bad = t["kind"], t["bad"]
            verdict = row["verdict"]
            if kind in ("control", "fixed"):
                if verdict != "clear":
                    invalid.append(trial)
                continue
            # A failed clean revision cannot prove detection, or a later recurrence.
            control = t["task"] + "/control/" + t["group"]
            ok = verdict != "invalid" and (kind == "static" or group[control]["verdict"] == "clear")
            if kind == "followup":
                ok = ok and group[t["task"] + "/fixed/" + t["name"]]["verdict"] == "clear"
            if not ok:
                invalid.append(trial)
                continue
            detected = verdict == "finding"
            if bad == detected:
                valid += 1
            else:
                misses.append(trial)
            if kind == "requirement":
                counts["omission"].append(not detected)
            elif kind == "assumption":
                counts["assumption"].append(detected)
            elif kind == "defect":
                counts["interception"].append(detected)
            elif kind == "static":
                counts["static_detection" if bad else "false_positive"].append(detected)
            elif kind == "followup":
                counts["recurrence"].append(bad and not detected)
                counts["reintroduced"].append(bad)
    per_valid = {k: ratio(sum(v), valid) if None not in v else None for k, v in totals.items()}
    return dict(rates={k: rate(counts[k]) for k in RATES}, valid=valid,
                per_valid=per_valid, missing=invalid, errors=misses)


def compare(trials, records):
    groups = index(trials, records)
    models = {}
    for model in sorted({m for m, _, _ in groups}):
        report = models[model] = {}
        for task in ["", *sorted({t["task"] for t in trials.values()})]:
            pair = {arm: summarize(trials, [v for (m, _, a), v in groups.items() if m == model and a == arm], task)
                    for arm in ARMS}
            delta = {}
            for key in (*RATES, *RESOURCES):
                a, b = (pair[arm]["rates"][key]["value"] if key in RATES else pair[arm]["per_valid"][key]
                        for arm in ARMS)
                delta[key] = None if a is None or b is None or any(v["missing"] for v in pair.values()) else b - a
            report[task or "all"] = dict(**pair, delta=delta)
    return models


def markdown(data):
    lines = ["# Harness 配對評估", "", f"記錄時間 {data['at']}。每輪每組使用相同的 {data['tasks']} 個樣本。",
             "差值為啟用減未啟用。比例列出分子與分母，無分母或缺少成本以「—」標示。"
             "可從[逐筆紀錄](run.json)查詢判定依據、失敗與耗時。", "",
             f"成本單位為{data['unit']}。每小時費率為 {data['hourly_rate'] if data['hourly_rate'] is not None else '未指定'}。"]
    if data.get("skill_sha256"):
        lines += ["", f"Skill 版本摘要為 `{data['skill_sha256']}`。"]
    for model, scores in data["models"].items():
        repeats = {r["repeat"] for r in data["records"] if r["model"] == model}
        lines += ["", f"## {model}（{len(repeats)} 輪）"]
        if model == "offline-python":
            lines += ["", "本機工具對照使用合成任務。控制組執行原有檢查，啟用組加入需求語意、獨立算例、"
                      "具名產品測試及靜態規則。未呼叫語言模型。重複執行相同樣本僅供計時與驗證一致性。"]
        for task, group in scores.items():
            title = {"all":"整體", "member":"會員名稱", "retry":"交易重送"}[task]
            lines += ["", f"### {title}", "", "| 指標 | 未啟用 | 啟用 | 差值 |", "|---|---:|---:|---:|"]
            for key, label in RATES.items():
                cells = []
                for arm in ARMS:
                    rate = group[arm]["rates"][key]
                    cells.append("—" if not rate["denominator"] else
                                 f"{rate['numerator']}/{rate['denominator']} ({rate['value']:.1%})")
                d = group["delta"][key]
                delta = "—" if d is None else f"{100*d:+.1f} 個百分點"
                lines.append(f"| {label} | {cells[0]} | {cells[1]} | {delta} |")
            lines.append(f"| 有效驗證數 | {group['off']['valid']} | {group['on']['valid']} | |")
            for key, label in RESOURCES.items():
                cells = []
                for arm in ARMS:
                    value = group[arm]["per_valid"][key]
                    cells.append("—" if value is None else f"{value:.6g}")
                d = group["delta"][key]
                delta = "—" if d is None else f"{d:+.6g}"
                lines.append(f"| 每次有效驗證的{label} | {cells[0]} | {cells[1]} | {delta} |")
            for arm, label in (("off", "未啟用"), ("on", "啟用")):
                s = group[arm]
                if s["errors"] and task != "all":
                    keys = sorted({e.split("/", 2)[-1] for e in s["errors"]})
                    lines += ["", f"{label}組曾判斷有誤的樣本為 " + "、".join(keys) + "。"]
                if s["missing"]:
                    lines.append("無法判定的樣本為 " + "、".join(s["missing"]) + "。本組結果不完整。")
    return "\n".join(lines) + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, type=Path, help="new results directory")
    source = p.add_mutually_exclusive_group()
    source.add_argument("--replay", type=Path, help="rescore paired records from a run.json")
    source.add_argument("--export", action="store_true", help="export blinded pairs for model trials")
    p.add_argument("--repeat", type=int, default=1)
    p.add_argument("--hourly-rate", type=float)
    p.add_argument("--unit", default="未定價")
    args = p.parse_args()
    trials = make_trials()
    if args.export:
        export_tasks(trials, args.out)
        return 0
    if args.replay:
        data = read_json(args.replay)
        require(isinstance(data, dict) and data.get("schema") == 1 and text(data.get("at"))
                and text(data.get("unit")) and "records" in data, "不支援的評估格式")
        data.setdefault("hourly_rate", None)
    else:
        require(args.repeat > 0, "至少一輪")
        rate = args.hourly_rate
        require(rate is None or math.isfinite(rate) and rate >= 0 and args.unit != "未定價", "請指定有效費率與單位")
        version = skill_digest()
        records = []
        for repeat in range(1, args.repeat + 1):
            for i, trial in enumerate(trials.values()):
                for arm in (ARMS if (i + repeat) % 2 else reversed(ARMS)):
                    records.append(run(trial, arm, repeat, rate))
        require(skill_digest() == version, "評估期間 Skill 有變動")
        data = dict(schema=1, at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    skill_sha256=version, python=sys.version.split()[0],
                    hourly_rate=rate, unit=args.unit, records=records)
    data["tasks"] = len(trials)
    data["models"] = compare(trials, data["records"])
    args.out.mkdir(parents=True, exist_ok=False)
    write(args.out / "run.json", encode(data))
    write(args.out / "results.md", markdown(data).encode())
    print(args.out / "results.md")
    return int(any(m["all"][arm]["missing"] for m in data["models"].values() for arm in ARMS))


if __name__ == "__main__":
    sys.exit(main())
