"""Standalone full-project coordinator. Legacy runs have separate receipts and inputs."""

from __future__ import annotations

import os
import platform
import shutil
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

import catalog
import supplements
from changes import identify, dependencies, reuse
from catalog import inspect_tree, local, read, require, save, signature
from contracts import discover
from decisions import preview
from coverage_report import publish
from dotnet_bundle import WINDOWS_DESKTOP, assembly_for
from executor import RUNTIME, ENVIRONMENT, IMAGES, run_cases
from environment import plan, runtime
from flow import FAILURES, parse_files
from frontends import EXT
from ledger import same
from languages import compile_graph
from paths import SCHEMA, get, hits, languages, meta, pack, page, tasks
from scheduler import Control, run, running, snapshot, writer
from report import inputs
from setup_env import HOME
from symbolic import load_solver

CODES = {"MATCH": 0, "CONFIRMED": 1, "UNVERIFIED": 2, "PAUSED": 2, "QUESTION": 3, "GAP": 3}


def toolchain():
    # Query metadata without starting SDKs, test commands or the product during status.
    versions = {"python": platform.python_version()}
    for name in ("dotnet", "node", "javac", "java"):
        exe = shutil.which(name)
        if exe and Path(exe).is_absolute():
            p = Path(exe).resolve()
            versions[name] = [str(p), p.stat().st_size, p.stat().st_mtime_ns]
        else:
            versions[name] = None
    return versions


def identity(root, index, env=None):
    return signature(
        [inputs(root, index, None), toolchain(), index.get("skipped", {}), IMAGES,
         ENVIRONMENT.get() if env is None else env]
    )


def hash_file(path):
    import hashlib

    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def current(work, subject=None, decisions=None):
    marker = read(local(work, "latest-full.json"))
    target = local(work, "full/" + marker["id"])
    for name, h in marker["files"].items():
        require(hash_file(local(target, name)) == h, f"全案證據已變更 {name}")
    if subject is not None:
        require(
            marker["subject"] == subject and marker["answers"] == signature(decisions),
            "原始碼、規則、工具或決議已變更，請重新 full",
        )
    require(marker.get("format") == 23, "舊版證據僅供 coverage --legacy 查閱，請建立新的 full")
    report = local(target, marker["snapshot"]) if marker.get("snapshot") else target
    return target, read(report / "coverage.json")


def view(c, target):
    return dict(
        **c["progress"],
        run=c["run"],
        state=c["state"],
        assessments=c["assessments"],
        counts=c["counts"],
        revision=c["revision"],
        metrics=c["metrics"],
        report=str(target / "REPORT.md"),
        coverage=str(target / "coverage.json"),
        questions=c["questions"],
        reused=c["reused"],
        complete=c["complete"],
    ), CODES[c["state"]]


def replay(args, root, index, target, c):
    funcs = read(target / "functions.json")
    from measure import outcome

    saved = read(target / "results.json")
    wanted = [k for k, f in funcs.items() if not args.check or args.check in (k, f["name"])]
    require(wanted and (not args.check or len(wanted) == 1), "請指定唯一函式或識別碼")
    proof_count = 0
    if args.proofs:
        from proofs import recheck

        dbpath = target / "paths.sqlite3" if c["complete"] else target.parent.parent / "paths.sqlite3"
        with closing(sqlite3.connect(dbpath.as_uri() + "?mode=ro", uri=True)) as db:
            proof_count = recheck((root, index, funcs, c["options"]), db, wanted, load_solver())
    result = {}
    for lang in sorted({funcs[k]["lang"] for k in wanted}):
        orig = {
            row.get("sample_key", k + "/" + str(i)): row
            for k in wanted
            if funcs[k]["lang"] == lang
            for i, row in enumerate(saved[k]["samples"])
            if ("actual" in row or "exception" in row)
            and ("unverified" not in row or row.get("observation") == "dotnet-bundle" and "actual" in row)
            and "source" not in row
        }
        if not orig:
            continue
        new = run_cases(
            root,
            index,
            funcs,
            {k: s["args"] for k, s in orig.items()},
            lang,
            args.executor,
            args.timeout,
            case_timeout=args.case_timeout,
        )
        for k, s in orig.items():
            result[k] = (
                same(new[k].get("calls", []), s.get("calls", []))
                and same(outcome(new[k]), outcome(s))
                and same(new[k]["trace"], s["trace"])
                and not new[k].get("unverified")
            )
    require((result or proof_count) and all(result.values()), "無可重放證據，或產品結果／路徑不一致")
    require(index == inspect_tree(root), "重放期間來源異動")
    return dict(
        state="REPRODUCED", count=len(result), proofs=proof_count, report=str(target / "REPORT.md")
    ), 0


def fingerprint_rows(index, funcs):
    # Build once per initialization, after all rules and supplements have
    # been applied. Never retain serialized dependencies across revisions.
    inputs = ("rules", "fixture", "steps", "limits", "suggestions", "contracts")
    files = {p: catalog.encoded_row((p, entry["sha256"])) for p, entry in index["files"].items()}
    functions = {k: catalog.encoded_row((k, {field: fn.get(field) for field in inputs}))
                 for k, fn in funcs.items()}
    return files, functions


def fingerprint(index, funcs, f, opts, tools, support=(), *, rows=None):
    deps = set()
    visited = set()
    queue = [f["id"]]
    while queue:
        key = queue.pop()
        if key in visited:
            continue
        visited.add(key)
        fn = funcs[key]
        deps.add(fn["path"])
        deps.update(fn.get("imports", ()))
        for n in fn["steps"]:
            queue.extend(n.get("targets", []) + n.get("remote", []))
    # If resolution is uncertain, reuse only with a completely unchanged product.
    if any(funcs[k]["gaps"] for k in visited):
        deps.update(p for p, v in index["files"].items() if v["role"] == "product")
    # Static call edges omit imported constants and re-exports. Invalidate JS
    # callers conservatively until their full module graph is available.
    if any(funcs[k]["lang"] == "js" for k in visited):
        deps.update(p for p, entry in index["files"].items()
                    if entry["role"] == "product" and EXT.get(Path(p).suffix.lower()) == "js")
    deps.update(
        p
        for p, entry in index["files"].items()
        if entry["role"] in ("support", "config")
        and p != "verify-logic.json"
        or p in support
        or p.endswith((".sql", ".html"))
    )
    files, functions = rows if rows is not None else fingerprint_rows(index, funcs)
    return catalog.signature_with_rows(
        [tools, semantics(opts)],
        b",\n".join(files[p] for p in sorted(deps)),
        b",\n".join(functions[k] for k in sorted(visited)),
    )


def init_db(root, index, db, opts, decisions, old, tools, fixed=None, reviewed=None):
    funcs, gaps = parse_files(index, root, include_modules=True)
    identify(funcs)
    info = discover(root, index, funcs, decisions)
    extra = {}
    if reviewed:
        path, spec, language = reviewed
        previous = read(old / "supplements.json") if old else None
        extra = supplements.execute(root, index, funcs, opts, path, spec, language, prior=previous)
        extra["language"] = language
        extra["manifest"] = spec
        if language["state"] != "READY":
            gaps.append(["glossary", "統一領域語言尚未對齊"])
    meta(db, "supplements", extra)
    for f in funcs.values():
        f["edges"] = [n["id"] + "." + str(i) for n in f["steps"] for i in n.get("choices", [])]
    bundle = ENVIRONMENT.get().get("dotnet_bundle")
    if bundle and "trace" in bundle:
        instrumented = bundle["trace"]["functions"]
        portable = {
            key: f
            for key, f in funcs.items()
            if f["lang"] == "cs" and assembly_for(bundle, f["path"]) not in (None, WINDOWS_DESKTOP)
        }
        require(instrumented.keys() <= portable.keys(), "C# 插樁函式與現行來源不符")
        for key, f in portable.items():
            edges = instrumented.get(key, [])
            require(set(edges) <= set(f["edges"]), f"C# 插樁分支與現行來源不符 {key}")
            f["trace_edges"] = edges
            if (
                key not in instrumented
                or set(f["edges"]) != set(edges)
                or any(n["k"] == "opaque" for n in f["steps"])
            ):
                f["partial_trace"] = True
                f["gaps"].append("C# 部分結構缺少執行期探針")
    gaps.extend([k, str(v)] for k, v in index["skipped"].items() if k != "其他檔案")
    if old:
        db.execute("attach database ? as prior", (str(old / "paths.sqlite3"),))
    stamps = dependencies(index, ENVIRONMENT.get().get("support", []))
    cached = 0
    rows = fingerprint_rows(index, funcs)
    for key, f in funcs.items():
        graph = compile_graph(f["steps"], opts["loop_bound"])
        db.execute("insert into language values(?,?)", (key, pack(graph)))
        fp = fingerprint(index, funcs, f, opts, tools, stamps["support"], rows=rows)
        f["test_stamp"] = stamps["tests"]
        if old and reuse(db, key, f, fp, stamps["tests"]):
            cached += 1
            continue
        db.execute("insert into task(id,fingerprint,doc) values(?,?,?)", (key, fp, pack(f)))
    if fixed:
        from paths import seed

        require(index["revision"] == fixed["revision"], "對照版本不符")
        for key, fid, path, args, _ in fixed["cases"]:
            require(
                fid in funcs
                and path == funcs[fid]["path"]
                and funcs[fid]["direct"]
                and isinstance(args, list)
                and len(args) == len(funcs[fid]["p"])
                and key == fid + "/" + signature(args)[:20],
                "對照輸入不符 " + key,
            )
            seed(db, funcs[fid], args)
    meta(db, "progress", dict(batches=0, last_commit=None))
    meta(db, "gaps", gaps)
    meta(db, "contracts", info)
    meta(db, "options", opts)
    meta(db, "revision", index["revision"])
    meta(
        db,
        "inventory",
        {p: {"role": v["role"], "sha256": v["sha256"]} for p, v in index["files"].items()},
    )
    meta(db, "reused", cached)
    meta(db, "prior_run", old.name if old else None)
    db.commit()
    if old:
        db.execute("detach database prior")


def semantics(opts):
    return {k: v for k, v in opts.items() if k not in ("batch_size", "slice_seconds")}


def historical(args, work):
    """Historical inputs may be reviewed. Old observations have no authority."""
    token = args.run_id
    if token is None:
        marker = "in-progress.json" if (work / "in-progress.json").is_file() else "latest-full.json"
        token = read(local(work, marker))["id"]
    require(token.isalnum(), "無效紀錄識別碼")
    path = local(work, "full/" + token + "/paths.sqlite3")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        extra = {}
        if getattr(args, "candidates", False):
            import json

            funcs = tasks(db)
            raw = []
            for key, k, args_json in db.execute("select key,fn,args from sample order by key"):
                args_list = json.loads(args_json)
                f = funcs.get(k, {})
                if (
                    not f.get("direct")
                    or len(args_list) != len(f["p"])
                    or key != k + "/" + signature(args_list)[:20]
                ):
                    continue
                raw.append([key, k, f["path"], args_list, "candidate"])
            extra["inputs"] = dict(revision=get(db, "revision"), cases=raw)
            extra["decisions"] = [
                dict(target=k, question=f.get("question"), rules=f["rules"])
                for k, f in funcs.items()
                if f.get("rules")
            ]
        return dict(
            **extra,
            state="HISTORICAL",
            verified=False,
            run=token,
            database=str(path),
            revision=get(db, "revision"),
            options=get(db, "options"),
            pending=db.execute("select count(*) from task where done=0").fetchone()[0],
            waiting=db.execute("select count(*) from sample where record is null").fetchone()[0],
        ), 2


def query(args, work, subject, decisions, pending):
    if pending.exists():
        marker = read(pending)
        require(marker.get("format") == 23, "舊版紀錄請用 coverage --legacy")
        require(
            marker["subject"] == subject and marker["answers"] == signature(decisions),
            "執行中的工作版本已變更",
        )
        target = local(work, "full/" + marker["id"])
        alive = running(work)
        if args.command == "pause":
            require(alive, "執行器已停止，請用 full --resume")
            save(local(target, "pause-" + marker["lease"]), "pause\n")
            return dict(state="PAUSE_REQUESTED", run=marker["id"], complete=False), 0
        path = target / "paths.sqlite3"
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
            db.execute("begin")
            if args.command == "paths":
                return page(db, args, marker["id"])
            data = snapshot(db, path, getattr(args, "hotspots", False))
            current_file = local(target, "current.json")
            active = read(current_file) if current_file.exists() else {}
            if active.get("lease") != marker["lease"]:
                active = {}
            return dict(
                state="IN_PROGRESS" if alive else "INTERRUPTED",
                complete=False,
                alive=alive,
                run=marker["id"],
                revision=get(db, "revision"),
                execution=active if alive else None,
                interrupted_at=None if alive else active,
                **data,
            ), 2
    target, c = current(work, subject, decisions)
    report = local(target, c["snapshot"]) if c.get("snapshot") else target
    require(args.command != "pause", "沒有執行中的工作")
    result, code = view(c, report)
    if getattr(args, "delta", False):
        result["delta"] = c["delta"]
    if getattr(args, "blockers", False):
        result["blockers"] = c["blockers"]
    if args.command == "paths" or getattr(args, "hotspots", False):
        path = target / "paths.sqlite3"
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
            if args.command == "paths":
                return page(db, args, target.name)
            result["hotspots"] = snapshot(db, path, True)["hotspots"]
    return result, code


def full_command(args, root, work, index):
    if getattr(args, "legacy", False):
        return historical(
            args,
            local(work, "v" + args.legacy_version)
            if args.work is None and args.legacy_version != "2.0"
            else work,
        )
    require(not getattr(args, "run_id", None), "--run-id 僅供 coverage --legacy 查閱")
    env = plan(root, index, dotnet_bundle=args.dotnet_bundle)
    run_env = runtime(env, getattr(args, "executor", "")) if not getattr(args, "preview", False) else {}
    runtime_token = RUNTIME.set(run_env)
    token = ENVIRONMENT.set(env)
    try:
        return selected(args, root, work, index)
    finally:
        ENVIRONMENT.reset(token)
        RUNTIME.reset(runtime_token)


def selected(args, root, work, index):
    if args.work is None:
        work = local(work, "v2.3")
    pending = local(work, "in-progress.json")
    answers = local(work, "decisions.json")
    decisions = read(answers) if answers.exists() else {}
    subject = identity(root, index)
    path = getattr(args, "evidence", None)
    language_answers = work / "language-answers.json"
    args.reviewed = None
    if path:
        path = path.absolute()
        spec, language, stamp = supplements.describe(
            root, index, path, read(language_answers) if language_answers.exists() else {}
        )
        args.reviewed = (path, spec, language)
        args.stamp = stamp
        subject = signature([subject, stamp])
    if args.command in ("coverage", "status", "pause", "paths"):
        return query(args, work, subject, decisions, pending)
    if args.command == "replay":
        require(not pending.exists(), "請先暫停全案並核對版本")
        target, summary = current(work, subject, decisions)
        report = local(target, summary["snapshot"]) if summary.get("snapshot") else target
        require(args.executor == summary["options"]["executor"], "重放執行環境不符")
        require(summary["options"].get("runtime", {}) == RUNTIME.get(), "重放環境與原映像不符")
        result, code = replay(args, root, index, report, summary)
        if args.reviewed:
            path, spec, language = args.reviewed
            funcs = read(report / "functions.json")
            wanted = {k for k, f in funcs.items() if args.check in (k, f["name"])} if args.check else None
            actual = supplements.execute(
                root, index, funcs, summary["options"], path, spec, language, selected=wanted
            )
            old = read(report / "supplements.json")
            if wanted:
                old["links"] = [x for x in old["links"] if x["target"] in wanted]
            _, _, after = supplements.describe(
                root, inspect_tree(root), path, read(language_answers) if language_answers.exists() else {}
            )
            require(after == args.stamp and inspect_tree(root) == index, "補驗重放期間輸入已改變")
            require(same(supplements.comparable(actual), supplements.comparable(old)), "補驗重放結果不同")
            result["supplements"] = len(actual["links"])
        return result, code
    if args.command == "resolve" and args.preview:
        require(not pending.exists(), "請先續跑中斷的工作")
        prior, summary = current(work, subject, decisions)
        require(summary["complete"], "先續跑已暫停的全案")
        result, _ = preview(args.file, prior)
        return result, 2 if result["conflicts"] else 0
    with writer(work):
        return execute_full(args, root, work, index, subject, decisions, pending, answers)


def execute_full(args, root, work, index, subject, decisions, pending, answers):
    if (work / "latest-full.json").is_file():
        require(read(work / "latest-full.json").get("format") == 23, "歷史紀錄唯讀，請使用新的工作目錄")
    if pending.exists():
        active = read(pending)
        require(active.get("format") == 23, "請保留舊版工作目錄並使用新版獨立目錄")
    if (work / "latest-full.json").exists() and read(work / "latest-full.json").get("evidence"):
        require(args.reviewed, "前輪使用補驗清單，請保留 --evidence")
    prior = None
    resume = getattr(args, "resume", False)
    fixed = read(args.inputs) if getattr(args, "inputs", None) else None
    if args.command == "resolve":
        require(not pending.exists(), "請先續跑中斷的工作")
        prior, summary = current(work, subject, decisions)
        require(summary["complete"], "先續跑已暫停的全案")
        proposed, updates = preview(args.file, prior)
        require(not proposed["conflicts"], "決議衝突，請用 --preview 核對")
        for q, rules in updates.items():
            if rules:
                decisions[q] = rules
            else:
                decisions.pop(q, None)
        opts = dict(summary["options"], executor=args.executor, timeout=args.timeout)
        opts["runtime"] = RUNTIME.get()
        if not opts["runtime"]:
            opts.pop("runtime")
        if args.executor != "docker":
            opts["case_timeout"] = 0
    else:
        require(
            0 <= args.loop_bound <= 256
            and 0 <= args.recursion_bound <= 64
            and args.flow_state_limit >= 0
            and 1 <= args.batch_size <= 10000
            and 0 < args.slice_seconds <= 3600,
            "bound or batch size out of range",
        )
        require(args.max_batches is None or args.max_batches >= 1, "max-batches must be positive")
        opts = {
            key: getattr(args, key)
            for key in (
                "loop_bound",
                "recursion_bound",
                "flow_state_limit",
                "batch_size",
                "examples",
                "timeout",
                "executor",
                "slice_seconds",
                "case_timeout",
            )
        }
        if RUNTIME.get():
            opts["runtime"] = RUNTIME.get()
        if fixed is not None:
            opts["input_digest"] = signature(fixed)
        if resume and pending.exists() and getattr(args, "restart_if_changed", False):
            # Keep the interrupted folder for inspection if recovery needs a fresh run.
            resume = (
                active["subject"] == subject
                and active["answers"] == signature(decisions)
                and semantics(active["options"]) == semantics(opts)
            )
        if resume:
            if pending.exists():
                require(
                    active["subject"] == subject and active["answers"] == signature(decisions),
                    "中斷後輸入已變更，請重新 full",
                )
                prior = local(work, "full/" + active["id"])
                c = dict(options=active["options"], complete=False)
            else:
                prior, c = current(work, subject, decisions)
            if not fixed and "input_digest" in c["options"]:
                opts["input_digest"] = c["options"]["input_digest"]
            require(semantics(opts) == semantics(c["options"]), "續跑需相同分析界限、環境與抽樣設定")
            if c["complete"]:
                return view(c, prior)
        elif args.incremental and (work / "latest-full.json").is_file() and not pending.exists():
            prior, previous = current(work)
            if not previous["complete"]:
                prior = None
    lease = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    target = prior if resume else local(work, "full/" + lease)
    token = target.name
    if "input_digest" in opts:
        if fixed is None:
            fixed = read(prior / "fixed.json")
        require(signature(fixed) == opts["input_digest"], "對照輸入已變更")

    if not resume:
        target.mkdir(parents=True)
        if fixed is not None:
            save(target / "fixed.json", fixed)
        save(target / "inventory.json", index)
        save(target / "decisions.json", decisions)
        if args.command == "resolve":
            save(target / "decision-change.json", proposed)
        save(
            target / "environment.json",
            dict(
                sdk=toolchain(),
                images=IMAGES if opts["executor"] == "docker" else {},
                python=ENVIRONMENT.get(),
                runtime=RUNTIME.get(),
            ),
        )
    path = local(target, "paths.sqlite3")
    require(not resume or path.exists(), "缺少續跑資料庫")
    os.environ["HYPOTHESIS_STORAGE_DIRECTORY"] = str(HOME / "hypothesis")
    marker = dict(
        format=23,
        evidence=getattr(args, "stamp", None),
        id=token,
        subject=subject,
        answers=signature(decisions),
    )
    with closing(sqlite3.connect(path)) as db:
        if not resume:
            db.executescript(SCHEMA)
            init_db(
                root,
                index,
                db,
                opts,
                decisions,
                prior,
                identity(root, {"revision": ""}),
                fixed,
                args.reviewed,
            )
            if opts["executor"] == "docker":
                meta(
                    db,
                    "gaps",
                    get(db, "gaps") + [["environment", e] for e in ENVIRONMENT.get().get("problems", [])],
                )
            if RUNTIME.get().get("problem"):
                meta(db, "gaps", get(db, "gaps") + [["environment", RUNTIME.get()["problem"]]])
            meta(db, "identity", marker)
            db.commit()
        else:
            require(get(db, "identity") == marker, "中斷資料庫與工作指紋不符")
        if args.command == "resolve":
            save(answers, decisions)
        save(pending, dict(**marker, lease=lease, options=opts))
        meta(db, "options", opts)
        db.commit()
        funcs = tasks(db)
        control = Control(target, lease, getattr(args, "max_batches", None) or -1, funcs, db)
        control.start("prepare")
        try:
            z = load_solver()
        except (*FAILURES, RuntimeError, ImportError) as err:
            z = None
            meta(db, "gaps", get(db, "gaps") + [["model", str(err)[:180]]])
        try:
            complete = run((root, index, funcs, opts), db, z, control)
        except KeyboardInterrupt:
            db.rollback()
            funcs = tasks(db)
            complete = False
        control.start("publish")
        if not complete:
            hits(db, funcs, languages(db, opts))
        db.commit()
        require(
            subject
            == (
                signature([identity(root, inspect_tree(root)), args.stamp])
                if args.reviewed
                else identity(root, inspect_tree(root))
            )
            and plan(root, index, dotnet_bundle=args.dotnet_bundle) == ENVIRONMENT.get(),
            "執行期間來源或環境變更，請重新驗證",
        )
        if args.reviewed:
            answers_path = work / "language-answers.json"
            _, _, updated = supplements.describe(
                root, index, args.reviewed[0], read(answers_path) if answers_path.exists() else {}
            )
            require(updated == args.stamp, "補驗輸入已改變")
        relative = "" if complete else "pauses/" + lease
        report = local(target, relative) if relative else target
        progress = dict(snapshot(db, path), alive=False)
        coverage = publish(
            db, report, complete, get(db, "reused"), dict(run=token, snapshot=relative, progress=progress)
        )
    evidence = [target / name for name in ("inventory.json", "environment.json", "paths.sqlite3")]
    evidence.extend(
        p
        for p in report.iterdir()
        if p.is_file() and p.name != "current.json" and not p.name.startswith("pause-") and p not in evidence
    )
    receipt = dict(
        **marker,
        snapshot=relative,
        files={p.relative_to(target).as_posix(): hash_file(p) for p in evidence},
    )
    save(work / "latest-full.json", receipt)
    pending.unlink()
    result, code = view(coverage, report)
    # Only an execution that saved a new checkpoint can announce a transition.
    # Reading a prior result (including --resume on a completed run) cannot.
    if not complete or resume:
        command = getattr(args, "launch_command", "full")
        saved = f"已保存 {progress['batches']} 批，累計 {progress['observed']} 筆產品觀測。"
        if not complete:
            notice = (
                "【Verify Code Logic｜04 實跑｜已暫停】\n"
                f"{command} 任務 {token} {'續跑後再次暫停' if resume else '已暫停'}。{saved}"
                f"請先向使用者回報此次暫停與進度。收到續跑要求後，沿用原參數執行 {command} --resume。"
            )
        else:
            notice = (
                f"{command} 任務 {token} 已從保存位置續跑。{saved}"
                "請核對原任務代號與範圍，向使用者說明暫停前後的進度和目前判定。"
            )
        result = dict(progress_notice=notice, **result)
    return result, code
