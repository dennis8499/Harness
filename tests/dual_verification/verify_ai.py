"""Regrade the sealed offline run plus one complete AI cohort. No model calls."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "benchmarks/dual_verification")]
import bench
from experiment import ENV, PY, load, sha
from oracle import require, tag
from reporting import evaluate, harness_rows, pretty, summary, table, thresholds
import ai_harness as harness

OFFLINE = bench.DISTRIBUTION
ANCHOR = "59258f4de6383ade8a9bf62ddda00f6d38f3bc85a603d206e194f225794115cf"
OUT = ROOT / "docs/dual-verification-ai"
INPUTS = ("verifier.zip", "vscode.json", "status.json", "transfer.json", "transfer-repeat.json")
PROGRAMS = (*harness.SMOKE, "tests/live_skill_dialogue.py", "tests/v8/codex_live.py",
            "tests/v8/transfer_probe.py", "tests/v8/host_reviews.py",
            "tests/dual_verification/codex_candidate.py", "tests/dual_verification/ai_harness.py",
            "tests/dual_verification/verify_ai.py", "tests/dual_verification/test_ai.py")


def inputs(folder):
    return dict(base=harness.BASE, offline=ANCHOR, programs={n: sha(ROOT / n) for n in PROGRAMS},
                receipts={n: sha(folder / n) for n in INPUTS})


def baseline():
    bench.manifest(OFFLINE, ANCHOR)
    data = bench.reconcile(OFFLINE)
    checks, cross, original, _ = evaluate(data)
    rows = harness_rows(data["harness"], checks)
    require(summary(list(checks.values())) == {"PASS": 24} and summary(rows) == {"PASS": 9, "UNVERIFIED": 3}
            and summary(original) == {"PASS": 56, "UNVERIFIED": 35}
            and data["harness"]["zip"] == harness.DIGEST
            and sha(ROOT / "dist/verify-code-logic-2.3.10.zip") == harness.VCL, "unexpected baseline")
    return data, checks, cross, original, rows


def live(path, digest):
    # Only the trusted local grader executes. An authentic FAIL also has an intact archive.
    result = subprocess.run([*PY, bench.VCL, "verify", "--bundle", path, "--anchor", digest],
                            cwd=ROOT, env=ENV, capture_output=True, timeout=180)
    report = json.loads(result.stdout)
    require(result.returncode in (0, 1) and report.get("integrity") == "VERIFIED",
            "live regrade failed " + str(report.get("reason", ""))[:160])
    with zipfile.ZipFile(OFFLINE / "verifier.zip") as old, zipfile.ZipFile(path) as new:
        original = json.loads(old.read("MANIFEST.json"))
        meta = json.loads(new.read("MANIFEST.json"))
        card = json.loads(new.read("SCORECARD.json"))
        require(meta["mode"] == card["mode"] == "release" and meta["lock"] == original["lock"]
                and meta["receipt"] == original["receipt"]
                and all(meta["raw"][n] == h for n, h in original["raw"].items()),
                "different frozen source or observation")
        require(card["metrics"] == report["metrics"] and card["status"] == report["status"],
                "different live score")
        trials = [json.loads(new.read(f"agent-trials/{key}.json")) for key in card["trials"]]
        plan = json.loads(new.read("agent-trials/plan.json"))
        for t in trials:
            if "end" in t:
                require(t["model"] == plan["model"] and t["effort"] == plan["effort"]
                        and plan["start"] <= t["started"] <= t["end"], "trial identity or timing")
        last = max([plan["start"], *(t["end"] for t in trials if "end" in t)])
        rows = []
        for trial in trials:
            key = trial["slot"]
            score = card["trials"][key]
            observed = score["observed"]
            detail = observed if isinstance(observed, dict) else {"gap": observed}
            events = trial.get("events", [])
            rows.append([key, score["status"], len(events), sum(bool(e["error"]) for e in events),
                         [k for k, ok in detail.get("checks", {}).items() if not ok],
                         detail.get("actions", []), detail.get("gap", ""), f"agent-trials/{key}.json"])
        return card, last, table("試次 判定 工具紀錄數 工具錯誤數 未過檢查 動作 缺證說明 封包路徑", rows)


def classify(original, rows, card, review):
    # Recompute *every* VCL result. Some offline passes, e.g. P07, can regress in live mode.
    scores = card["rows"] | card["trials"]
    require(len(card["rows"]) == 67 and len(card["trials"]) == 24
            and set(scores) == {r[0] for r in original}, "denominator drift")
    verifier = [[key, title, scores[key]["status"], *rest] for key, title, _, *rest in original]
    details = {
        "R03": (review, "Codex 原宿主派工、獨立答覆及本版輸入指紋見 host-reviews.json"),
        "R05": ("PASS", "同一工作 CLI、VS Code、繁中報告共 11 階段逐欄比對見 vscode.json"),
        "R10": ("PASS", "原兩輪 CLI、實裝 VSIX 及 Codex 兩次唯讀呼叫見 vscode.json 與 status.json"),
    }
    require({r[0] for r in rows if r[2] == "UNVERIFIED"} == set(details), "prerequisites changed")
    updated = [[key, title, *details.get(key, (state, detail)), *rest]
               for key, title, state, detail, *rest in rows]
    return verifier, updated


def calculate(folder, source, record):
    data, checks, cross, original, rows = baseline()
    card, last, trials = live(folder / "verifier.zip", source["receipts"]["verifier.zip"])
    vs = load(folder / "vscode.json")
    status = load(folder / "status.json")
    audit = harness.editor(vs)
    harness.codex(status, "status", audit)
    extra = [load(folder / n) for n in ("transfer.json", "transfer-repeat.json")]
    require(status["finished"] <= extra[0]["started"] < extra[0]["finished"] <= extra[1]["started"],
            "reused exercise")
    exercises = [harness.codex(d, "transfer") for d in extra]
    review = "UNVERIFIED"
    if record is not None:
        end = max(harness.milliseconds(x) for x in (last, vs["finished"], extra[-1]["finished"]))
        review = "PASS" if harness.reviews(record, tag(source), end) else "FAIL"
    verifier, requirements = classify(original, rows, card, review)
    data["verifier"]["card"] = card
    gates = thresholds(checks, cross, verifier, requirements, data)
    states = {r[2] for r in [*checks.values(), *verifier, *requirements, *gates]}
    require(states <= {"PASS", "FAIL", "UNVERIFIED"}, "invalid verdict")
    verdict = "FAIL" if "FAIL" in states else "UNVERIFIED" if "UNVERIFIED" in states else "PASS"
    metrics = dict(integrated=verdict, subject=tag(source), stages=summary(list(checks.values())),
                   verifier=summary(verifier), harness=summary(requirements), thresholds=summary(gates),
                   trials=card["metrics"]["trials"], transfer_exercises=exercises,
                   failed=[r[0] for r in verifier + requirements if r[2] == "FAIL"],
                   missing=[r[0] for r in verifier + requirements if r[2] == "UNVERIFIED"])
    return {
        "metrics.json": pretty(metrics),
        "verifier.csv": table("編號 需求 判定 預期 推翻條件", verifier),
        "harness.csv": table("編號 需求 判定 依據與缺口 推翻條件 對照", requirements),
        "thresholds.csv": table("門檻 目標 判定 觀測 推翻條件", gates),
        "trials.csv": trials,
    }


def run(args):
    folder = args.out.resolve()
    source = inputs(folder)
    host_file = folder / "host-reviews.json"
    manifest = folder / "manifest.json"
    if args.action == "verify":
        require(args.anchor and sha(manifest) == args.anchor, "supply original manifest SHA-256")
        record = load(host_file)
        if args.host:
            require(harness.read_host(args.thread) == record, "original host review mismatch")
    else:
        record = harness.read_host(args.thread) if args.action == "collect" else None
    outputs = calculate(folder, source, record)
    require(inputs(folder) == source, "evidence changed during verification")
    bench.manifest(OFFLINE, ANCHOR)
    result = json.loads(outputs["metrics.json"])
    if args.action == "inspect":
        return dict(mode="pre-review", **result)
    if args.action == "collect":
        require(set(bench.files(folder)) == set(INPUTS) and not manifest.exists(), "use a fresh directory")
        for name, raw in {"host-reviews.json": pretty(record), **outputs}.items():
            with (folder / name).open("xb") as f:
                f.write(raw)
        with manifest.open("xb") as f:
            f.write(pretty(dict(schema=1, source=source, files=bench.files(folder))))
    require(set(bench.files(folder)) == {*INPUTS, *outputs, host_file.name}
            and load(manifest) == dict(schema=1, source=source, files=bench.files(folder))
            and all((folder / name).read_bytes() == raw for name, raw in outputs.items())
            and (args.action != "verify" or sha(manifest) == args.anchor), "AI evidence drift")
    return dict(integrity="VERIFIED", anchor=sha(manifest),
                reviews="host" if args.host or args.action == "collect" else "archive", **result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("inspect", "collect", "verify"))
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--anchor", help="SHA-256 of the AI manifest, required for verify")
    parser.add_argument("--host", action="store_true", help="also re-read the original local Codex host")
    parser.add_argument("--thread", help="original thread ID for a host read")
    args = parser.parse_args()
    try:
        result = run(args)
        print(pretty(result).decode())
        if args.action == "verify":
            sys.exit({"PASS": 0, "FAIL": 1, "UNVERIFIED": 2}[result["integrated"]])
    except (ValueError, KeyError, TypeError, OSError, IndexError, subprocess.SubprocessError,
            zipfile.BadZipFile) as error:
        print(json.dumps(dict(integrity="INVALID", reason=str(error)[:400]), ensure_ascii=False))
        sys.exit(2)
