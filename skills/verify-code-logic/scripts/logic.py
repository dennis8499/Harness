"""Inventory, test and replay business behavior without changing the target project."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from catalog import read, inspect_tree, inventory_md, overview, require, save, signature
from engines import analyze, model_inputs
from ledger import reconcile, same
from product import ERRORS, mutation_result, preflight, product_results
from report import inputs, previous, publish
from setup_env import FLAGS, HOME, prepare


def diagnose(root, index, folder, rule, check, adapters, env, args):
    states, notes = [], []
    if not rule.get("basis"):
        states.append("QUESTION")
        notes.append("缺少獨立依據。請確認此規則是否適用於現行版本。")
    if not check["tests"] or check.get("gap"):
        states.append("GAP")
        notes.append(check.get("gap") or "尚未找到對應的既有測試。")
    elif any(ref["line"] not in index["files"][ref["path"]]["assertions"] for ref in check["tests"]):
        states.append("UNVERIFIED")
        notes.append("部分測試引用未辨識到斷言，請核對測試輔助函式及斷言行號。")
    if env.get("python"):
        with model_inputs(root, index, folder, check) as source:
            engines, samples = analyze(env["python"], source, rule, check, args.timeout, args.examples)
    else:
        engines = {
            n: dict(status="UNVERIFIED", reason=env["error"]) for n in ("z3", "crosshair", "hypothesis")
        }
        samples = []
    if any(v["status"] == "UNVERIFIED" for v in engines.values()):
        states.append("UNVERIFIED")
    model_difference = any(v["status"] == "DIFFERENCE" for v in engines.values())
    adapter = adapters.get(check.get("adapter"))
    try:
        deviations = product_results(root, index, folder, adapter, check, rule, samples, args.timeout)
        if any(v["reproduced"] for v in deviations):
            states.append("CONFIRMED" if rule.get("basis") else "QUESTION")
        if any(not v["reproduced"] for v in deviations):
            states.append("UNVERIFIED")
            notes.append("相同輸入在新副本得到不同結果。")
        if "mutation" in check:
            mutation = mutation_result(root, index, folder, adapter, check, samples, args.timeout)
            engines["mutation"] = mutation
            if mutation["status"] == "GAP":
                states.append("GAP")
                notes.append("產品變異已改變輸出，指定測試仍通過。")
    except ERRORS as error:
        states.append("UNVERIFIED")
        notes.append(f"產品或測試缺證 {type(error).__name__} {error}")
    if model_difference and "CONFIRMED" not in states:
        notes.append("模型或分層契約有差異，請核對模型範圍與原始輸入。")
        # A model disagreement with a known rule is a technical gap until reproduced.
        if rule.get("basis"):
            states.append("UNVERIFIED")
    return dict(
        check=check,
        rule=rule,
        states=sorted(set(states)) or ["MATCH"],
        notes=notes,
        samples=samples,
        engines=engines,
    )


def replay(root, index, folder, report, adapters, args):
    results = {}
    for row in report["checks"]:
        check = row["check"]
        key = check["id"]
        if args.check and args.check != key:
            continue
        samples = [
            s.copy()
            for s in row["samples"]
            if "actual" in s
            and (
                "reason" in s
                or s["origin"] == "fixed"
                or "model_error" in s
                or not same(s.get("model"), s["expected"])
            )
        ]
        original = [s["actual"] for s in samples]
        try:
            deviations = product_results(
                root,
                index,
                folder,
                adapters.get(check.get("adapter")),
                check,
                row["rule"],
                samples,
                args.timeout,
            )
            stable = same(original, [s["actual"] for s in samples]) and all(
                s["reproduced"] for s in deviations
            )
            results[key] = dict(
                status="REPRODUCED" if stable else "UNVERIFIED",
                count=len(samples),
                differences=len(deviations),
                states=row["states"],
            )
        except ERRORS as error:
            results[key] = dict(status="UNVERIFIED", reason=str(error))
    require(results, "找不到指定檢查")
    return results


def environment():
    try:
        python = prepare()
        script = (
            "import json,platform,importlib.metadata as m; print(json.dumps(dict("
            "python=platform.python_version(), **{n:m.version(n) for n in "
            "('hypothesis','z3-solver','crosshair-tool')})))"
        )
        versions = subprocess.check_output([python, *FLAGS, "-c", script], timeout=20)
        return dict(python=python, versions=json.loads(versions))
    except (*ERRORS, RuntimeError) as error:
        return dict(error=str(error)[:800])


def execute(args):
    root = args.root.resolve(strict=True)
    work = (args.work or HOME / "projects" / signature(str(root))[:20]).absolute()
    folder = (args.checks or work / "checks").absolute()
    require(work.resolve() == work and folder.resolve() == folder, "工作目錄不可經由連結")
    require(
        not work.is_relative_to(root) and not folder.is_relative_to(root) and not work.is_relative_to(folder),
        "請將工作與檢查輸入放在產品目錄外，分開保存",
    )
    index = inspect_tree(root)
    view = dict(work=str(work), checks=str(folder), revision=index["revision"], inventory=overview(index))
    if args.command == "prepare":
        from environment import plan

        result = plan(root, index, args.fetch, True, args.with_tk, dotnet_bundle=args.dotnet_bundle)
        ready = not result["problems"] and not result["system"]
        return dict(state="READY" if ready else "UNVERIFIED", environment=result, **view), 0 if ready else 2
    if args.command == "scan":
        work.mkdir(parents=True, exist_ok=True)
        save(work / "inventory.json", index)
        save(work / "INVENTORY.md", inventory_md(index))
        if args.checks is None and not (folder / "ledger.json").exists():
            save(folder / "ledger.json", dict(version=1, rules=[], checks=[], adapters={}))
        return dict(state="SCANNED", **view), 0
    full_work = work if args.work is not None else work / "v2.3"
    if args.command in ("glossary", "cycle") or (args.command == "resolve" and "language" in read(args.file)):
        from workflow_cycle import command

        return command(args, root, index, full_work)
    if args.command in ("full", "coverage", "resolve", "pause", "paths") or (
        args.command in ("status", "replay")
        and (
            getattr(args, "full", False)
            or (
                args.checks is None
                and any((full_work / p).exists() for p in ("latest-full.json", "in-progress.json"))
                and not (work / "latest.json").exists()
            )
        )
    ):
        from complete import full_command

        return full_command(args, root, work, index)
    subject = inputs(root, index, folder)
    if args.command == "status":
        target, report = previous(work, subject, folder)
    else:
        rules, checks, adapters = reconcile(root, index, folder)
        if getattr(args, "preflight", False):
            issues = preflight(root, index, folder, checks, adapters, args.timeout)
            require(subject == inputs(root, inspect_tree(root), folder), "預檢期間來源異動")
            return dict(state="UNVERIFIED" if issues else "READY", issues=issues, **view), 2 if issues else 0
        if args.command == "replay":
            target, report = previous(work, subject, folder)
            results = replay(root, index, folder, report, adapters, args)
            require(subject == inputs(root, inspect_tree(root), folder), "重放期間輸入變更")
            good = all(v["status"] == "REPRODUCED" for v in results.values())
            return dict(
                state="REPRODUCED" if good else "UNVERIFIED",
                results=results,
                report=str(target / "REPORT.md"),
            ), 0 if good else 2
        env = environment()
        rows = [
            diagnose(root, index, folder, rules[check["rule"]], check, adapters, env, args)
            for check in checks.values()
        ]
        require(subject == inputs(root, inspect_tree(root), folder), "執行期間輸入變更，請重跑")
        target, report = publish(
            work,
            index,
            subject,
            rows,
            env.get("versions", {}),
            {"examples": args.examples, "timeout": args.timeout},
            folder,
        )
    counts = report["counts"]
    state = next(key for key in ("CONFIRMED", "UNVERIFIED", "QUESTION", "GAP", "MATCH") if key in counts)
    code = {"CONFIRMED": 1, "UNVERIFIED": 2, "QUESTION": 3, "GAP": 3, "MATCH": 0}[state]
    return dict(state=state, counts=counts, report=str(target / "REPORT.md"), **view), code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (
        ("cycle", "推進下一批驗證工作"),
        ("glossary", "檢視統一領域語言"),
        ("prepare", "準備離線執行環境"),
        ("scan", "盤點程式與測試"),
        ("run", "依雙帳實測"),
        ("replay", "重放同版案例"),
        ("status", "唯讀核對報告版本"),
        ("full", "有界全案驗證"),
        ("coverage", "唯讀查詢全案覆蓋"),
        ("paths", "查詢單一函式的有序路徑"),
        ("pause", "要求全案安全暫停"),
        ("resolve", "核定商業規則並重驗"),
    ):
        p = sub.add_parser(name, help=help_text)
        p.add_argument("--root", type=Path, default=Path.cwd(), help="受測專案")
        p.add_argument("--work", type=Path, help="專案外的診斷工作目錄")
        p.add_argument("--checks", type=Path, help="輸入目錄，預設為工作目錄下的 checks")
        if name in ("glossary", "cycle", "full", "coverage", "resolve", "pause", "replay", "paths", "status"):
            p.add_argument("--evidence", type=Path, help="已審閱的補驗清單")
        if name == "cycle":
            p.add_argument("--file", type=Path, help="本輪回覆、阻擋或修正紀錄")
            p.add_argument("--pause", action="store_true")
            p.add_argument(
                "--targeted", action="store_true", help="重放核准批次的原反例和控制組，保留原全案待辦"
            )
        if name in ("prepare", "cycle", "full", "status", "coverage", "paths", "pause", "resolve", "replay"):
            p.add_argument("--dotnet-bundle", type=Path, help="專案外與來源同版的 .NET 組件清單")
        if name in ("status", "replay"):
            p.add_argument("--full", action="store_true", help="指定全案驗證的結果")
        if name in ("run", "replay", "full", "resolve", "cycle"):
            p.add_argument("--timeout", type=int, default=90, help="每個引擎及命令的秒數上限")
        if name == "prepare":
            p.add_argument("--fetch", action="store_true")
            p.add_argument("--with-tk", action="store_true")
        if name == "run":
            p.add_argument("--examples", type=int, default=100)
            p.add_argument(
                "--preflight", action="store_true", help="先檢查引文、固定輸入、產品介面與基準測試"
            )
        if name == "replay":
            p.add_argument("--check", help="只重放指定檢查")
            p.add_argument("--proofs", action="store_true")
        if name in ("full", "resolve", "replay", "cycle"):
            p.add_argument("--executor", choices=("docker", "local"), default="docker")
        if name in ("full", "replay", "cycle"):
            p.add_argument(
                "--case-timeout", type=float, default=0, help="Docker Python 單筆秒數，0 表示僅限批次"
            )
        if name == "resolve":
            p.add_argument("--file", type=Path, required=True)
            p.add_argument("--preview", action="store_true")
        if name == "coverage":
            p.add_argument("--hotspots", action="store_true")
            p.add_argument("--delta", action="store_true")
            p.add_argument("--blockers", action="store_true")
            p.add_argument("--legacy-version", choices=("2.0", "2.1", "2.2"), default="2.0")
            p.add_argument("--legacy", action="store_true", help="唯讀查閱歷史資料")
            p.add_argument(
                "--candidates", action="store_true", help="列出舊版可重新審閱的案例和決議，需 --legacy"
            )
            p.add_argument("--run-id")
        if name == "paths":
            p.add_argument("--check", required=True)
            p.add_argument("--group", choices=("path", "flow"), default="flow")
            p.add_argument("--limit", type=int, default=20)
            p.add_argument("--cursor")
        if name in ("full", "cycle"):
            p.add_argument("--inputs", type=Path, help="同版對照輸入清單")
            p.add_argument("--slice-seconds", type=float, default=5, help="列舉時間片上限（秒）")
            mode = p.add_mutually_exclusive_group()
            mode.add_argument("--resume", action="store_true")
            mode.add_argument("--incremental", action="store_true")
            p.add_argument("--loop-bound", type=int, default=3)
            p.add_argument("--recursion-bound", type=int, default=3)
            p.add_argument("--flow-state-limit", type=int, default=4096,
                           help="每個遞迴群組的跨函式計數狀態上限，0 表示不限。超限保留圖及未驗證原因")
            p.add_argument("--batch-size", type=int, default=128)
            p.add_argument("--max-batches", type=int)
            p.add_argument("--examples", type=int, default=100)
    args = parser.parse_args()
    try:
        if getattr(args, "proofs", False):
            require(args.full, "--proofs 需搭配 replay --full")
        if getattr(args, "case_timeout", 0):
            require(
                0 < args.case_timeout <= args.timeout
                and args.executor == "docker"
                and (args.command in ("full", "cycle") or args.full),
                "--case-timeout 限全案 Docker，不能超過 --timeout",
            )
        require(
            1 <= getattr(args, "timeout", 1) <= 3600 and 1 <= getattr(args, "examples", 1) <= 10000,
            "timeout 或 examples 超出範圍",
        )
        require(not getattr(args, "candidates", False) or args.legacy, "候選查閱需搭配 --legacy")
        data, code = execute(args)
    except (*ERRORS, RuntimeError, sqlite3.Error, SyntaxError, RecursionError) as error:
        data, code = dict(state="UNVERIFIED", reason=f"{type(error).__name__} {error}"), 2
    sys.stdout.buffer.write((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
