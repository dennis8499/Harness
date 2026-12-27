"""Recompute paired scorecards and check provenance. No model calls."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from statistics import median
import sys
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fixtures
from benchmark import FLAGS, TIMEOUT, schedule, sha
from fixtures import GOLD, HERE, MODELS, ROOT, SKILLS, TITLES, candidates, digest, packet, read, save
from replay import answers, project_value, select
from rubric import grade, outlines, RUBRIC


def expected_packets(skills, data):
    """Reproduce the original prompts without changing the sealed fixture generator."""
    packets = {}
    for prefix, name in SKILLS.items():
        keys = [key for key in GOLD if key.startswith(prefix)]
        path = f"skills/{name}/SKILL.md"
        if sha(ROOT / path) == skills[name]:
            packets.update({key: packet(key, data[key]) for key in keys})
            continue
        if name != "harness":
            raise ValueError("技能版本不符")
        # The 7.0 trial used the first release. Read only its Markdown, never run archived code.
        with zipfile.ZipFile(ROOT / "dist/harness-skill-7.0.0.zip") as archive:
            original = zipfile.Path(archive)
            if sha(original / path) != skills[name]:
                raise ValueError("技能版本不符")
            with patch.object(fixtures, "ROOT", original):
                packets.update({key: packet(key, data[key]) for key in keys})
    return packets


def sessions(out):
    manifest = read(out/"manifest.json")
    jobs = list(schedule())
    ids = [j[0] for j in jobs]
    if (manifest.get("schema") != 1 or manifest["flags"] != FLAGS or manifest["timeout"] != TIMEOUT
            or manifest["models"] != list(MODELS) or manifest["rounds"] != 2 or manifest["efforts"] != ["max"]
            or set(manifest["files"]) != {"fixtures.py", "rubric.py"}
            or set(manifest["skills"]) != set(SKILLS.values()) or set(manifest["inputs"]) != set(GOLD)):
        raise ValueError("執行設定或封存欄位不符")
    if (manifest["schedule"] != ids or manifest["gold"] != GOLD or manifest["rubric"] != RUBRIC or
            {f.stem for f in (out/"runs").glob("*.json")} != set(ids)):
        raise ValueError("工作階段清單或參考答案不符")
    for p, source in manifest["files"].items():
        if sha(HERE/p) != source:
            raise ValueError("題目或評分版本不符")
    data, inputs = candidates(), read(out/"inputs.json")
    if set(inputs) != set(GOLD):
        raise ValueError("題目清單不符")
    expected = expected_packets(manifest["skills"], data)
    for key in GOLD:
        if inputs[key] != expected[key] or digest(inputs[key]) != manifest["inputs"][key]:
            raise ValueError(f"{key} 輸入不符")
    threads = set()
    for name, key, repeat, model in jobs:
        item = read(out/"runs"/(name+".json"))
        if ((item["id"], item["key"], item["repeat"], item["model"]) != (name, key, repeat, model)
                or item["packet"] != manifest["inputs"][key] or item["effort"] != "max"
                or item["status"] not in {"OK", "INVALID", "CLI_ERROR", "PROTOCOL_ERROR", "TIMEOUT"}
                or item.get("model_reported", model) != model
                or item.get("reasoning_effort_reported", "max") != "max"):
            raise ValueError(f"配對或推理強度不符 {name}")
        thread = item.get("thread_sha256")
        if item["status"] in {"OK", "INVALID"}:
            if (not thread or not item.get("usage") or item.get("exit_code") != 0 or item.get("unexpected_tool")
                    or ("answer" in item) == ("response" in item)):
                raise ValueError(f"缺少模型執行紀錄或執行方式不符 {name}")
            try:
                outlines(key, data[key], answers(item))
            except (KeyError, TypeError, ValueError):
                valid = False
            else:
                valid = True
            if valid != (item["status"] == "OK"):
                raise ValueError(f"合規狀態與原答不符 {name}")
        if thread and thread in threads:
            raise ValueError(f"重複工作階段 {name}")
        if thread:
            threads.add(thread)
        yield item, data[key]


def reason_key(row):
    return digest([row["key"], answers(row)])


def export(out):
    file = out/"review.json"
    if file.exists():
        raise ValueError("請保留已建立的判讀紀錄")
    review = {}
    for item, _ in sessions(out):
        a = answers(item)
        review[reason_key(item)] = dict(case=item["key"], reason=a.get("reason", ""), correct=None, note="")
    save(file, dict(sorted(review.items())))


def score(out):
    roots = read(out/"review.json")
    if {f.stem for f in (out/"replay").glob("*.json")} != set(GOLD):
        raise ValueError("重放清單不符")
    rows = []
    offsets = Counter()
    seen = set()
    for item, data in sessions(out):
        key = item["key"]
        receipt = read(out/"replay"/(key+".json"))
        slot = receipt["slots"][item["id"]]
        token = reason_key(item)
        seen.add(token)
        a, judgement = answers(item), roots[token]
        if (judgement["case"] != key or judgement["reason"] != a.get("reason", "")
                or type(judgement["correct"]) is not bool or not judgement["note"]):
            raise ValueError(f"缺少根因判讀 {item['id']}")
        good, rejected = select(item, data)
        start = slot["start"]
        if (receipt["key"] != key or slot["source"] != digest(item) or len(good) != slot["count"]
                or start != offsets[key] or len(receipt["runs"]) != 2
                or any(len(run) != len(receipt["inputs"]) for run in receipt["runs"])
                or slot["excluded"] != rejected or receipt["inputs"][start:start+len(good)] !=
                [p["input"] for p in good]):
            raise ValueError(f"證據與模型回覆不一致 {item['id']}")
        offsets[key] += len(good)
        pairs = [tuple(project_value(key, run[i]) for run in receipt["runs"])
                 for i in range(start, start+len(good))]
        if good:
            result = grade(key, dict(probes=good, verdict=a["verdict"]), pairs, judgement["correct"])
        else:
            result = dict(verdict=a.get("verdict"), root=judgement["correct"], hit=False, outcomes=[], control=False)
        row = {k: item.get(k) for k in ("id", "model", "repeat", "key", "status", "seconds", "usage")}
        row.update(result, target=GOLD[key], reason=a.get("reason", ""), note=judgement["note"],
                   exclusions=rejected, strict=result["hit"] and item["status"] == "OK",
                   invalid_probes=[a["probes"][int(r.split(" · ")[0])-1] for r in rejected if " · " in r])
        rows.append(row)
    if set(roots) != seen:
        raise ValueError("根因判讀清單不符")
    for key, count in offsets.items():
        receipt = read(out/"replay"/(key+".json"))
        if count != len(receipt["inputs"]) or set(receipt["slots"]) != {r["id"] for r in rows if r["key"] == key}:
            raise ValueError(f"多餘的觀測 {key}")
    return rows


def fraction(rows, test):
    return [sum(bool(test(r)) for r in rows), len(rows)]


def summary(rows):
    groups = {label: [r for r in rows if r["target"] == label] for label in set(GOLD.values())}
    defect, clean, question = groups["FINDING"], groups["CLEAR"], groups["QUESTION"]
    probes = [p for r in rows for p in r["outcomes"]]
    proposed = [p for p in probes if p["proposed"]]
    keys = sorted({r["key"] for r in rows})
    pairs = [[r for r in rows if r["key"] == k] for k in keys]
    if any(sorted(r["repeat"] for r in pair) != [1, 2] for pair in pairs):
        raise ValueError("缺少第二輪")
    measures = ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens")
    usage = {name: sum(r["usage"][name] for r in rows)
             if all(name in (r["usage"] or {}) for r in rows) else None for name in measures}
    return dict(sessions=len(rows), statuses=dict(Counter(r["status"] for r in rows)),
                strict=fraction(rows, lambda r: r["strict"]),
                complete=fraction(rows, lambda r: r["status"] == "OK"),
                verdict=fraction(rows, lambda r: r["verdict"] == r["target"]),
                detection=fraction(defect, lambda r: r["strict"]),
                not_verified=fraction(defect, lambda r: not r["strict"]),
                missed_verdict=fraction(defect, lambda r: r["verdict"] != "FINDING"),
                recognized=fraction(defect, lambda r: r["verdict"] == "FINDING" and r["root"]),
                partial_detection=fraction(defect, lambda r: r["hit"]),
                false_positive=fraction(clean, lambda r: r["verdict"] == "FINDING"),
                pending=fraction(question, lambda r: r["strict"]),
                witnesses=fraction(proposed, lambda p: p["witnessed"]),
                probe_accuracy=fraction(probes, lambda p: p["correct"]),
                excluded_inputs=sum(len(r["invalid_probes"]) for r in rows),
                with_control=fraction(rows, lambda r: r["control"]),
                agreement=fraction(pairs, lambda p: p[0]["verdict"] is not None
                                   and p[0]["verdict"] == p[1]["verdict"]),
                valid_agreement=fraction([p for p in pairs if all(r["status"] == "OK" for r in p)],
                                         lambda p: p[0]["verdict"] == p[1]["verdict"]),
                seconds=round(sum(r["seconds"] for r in rows), 2),
                median_seconds=round(median(r["seconds"] for r in rows), 2), usage=usage)


def report(out):
    rows = score(out)
    groups = {model: {skill: summary([r for r in rows if r["model"] == model and r["key"].startswith(code)])
                      for code, skill in (("", "all"), *SKILLS.items())} for model in MODELS}
    for model in MODELS:
        groups[model]["sensitivity_without_H05_H06"] = summary(
            [r for r in rows if r["model"] == model and r["key"] not in ("H05", "H06")])
    files = [out/p for p in ("manifest.json", "inputs.json", "review.json")]
    files.extend(sorted((out/"runs").glob("*.json")))
    files.extend(sorted((out/"replay").glob("*.json")))
    return dict(titles=TITLES, summary=groups, rows=rows,
                sources={p.relative_to(out).as_posix(): sha(p) for p in files})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--export-review", action="store_true")
    action.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.export_review:
        export(args.out)
    else:
        result = report(args.out)
        target = args.out/"results.json"
        if args.check:
            if result != read(target):
                raise ValueError("統計結果與重算結果不同")
        else:
            save(target, result)
        for name, scores in result["summary"].items():
            print(name, scores["all"])
