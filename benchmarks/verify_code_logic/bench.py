"""Local independent benchmark for the workspace version of verify-code-logic."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf8")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import argparse
from datetime import datetime, timezone
import json
import subprocess
import zipfile

from common import HOME, HERE, PY, VERSION, SKILL, tree, get, stamp
from fixtures import put
from registry import CLAIMS
from audit import public_surface, surface_ok, require
from oracle import judge, same
from runner import work
from bundle import materialize, archive, verify, read, export
import live


def destination(path):
    return path or HOME / ("run-" + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f"))


def show(doc):
    print(json.dumps(doc, ensure_ascii=False, indent=2))


def publish(folder, raw, trials=None):
    files = materialize(raw, trials)
    card = verify(files)
    archive_path = folder / "evidence.zip"
    anchor = archive(archive_path, files)
    # New interpreter, read-only data. Failed claims can still have a valid, reproducible bundle.
    p = subprocess.run(
        [*PY, HERE / "bench.py", "verify", "--bundle", archive_path, "--anchor", anchor],
        capture_output=True,
        encoding="utf8",
        timeout=180,
    )
    require(
        p.returncode in (0, 1) and json.loads(p.stdout).get("integrity") == "VERIFIED",
        "fresh verifier: " + (p.stderr or p.stdout)[-500:],
    )
    export(files, folder / "report")
    show(
        dict(
            bundle=str(archive_path),
            sha256=anchor,
            report=str(folder / "report/REPORT.html"),
            status=card["status"],
            metrics=card["metrics"],
        )
    )
    return 0 if card["status"] in ("PASS", "OFFLINE_PASS") else 1


def reproduce(key, folder, jobs):
    require(key in CLAIMS, "unknown case")
    group = CLAIMS[key]["group"]
    require(
        group not in ("audit", "live"),
        "整體與對話要求請使用 offline 或 release --live。單一對話不得補跑挑選。",
    )
    raw = folder / "captures"
    work(raw, [group], jobs=jobs)
    results = [judge(key, get(raw / (group + "-" + str(i) + ".json")), tree(SKILL)) for i in (1, 2)]
    ok = same(*results) and all(r["status"] == "PASS" for r in results)
    detail = dict(case=key, criteria=CLAIMS[key], consistent=same(*results), results=results, raw=str(raw))
    put(folder / "case.json", detail)
    show(detail)
    return 0 if ok else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description="本機獨立驗證。只有 release --live 會使用 Codex。")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("inspect", help="列出版本、命令、選項、要求與執行環境")
    for command in ("offline", "release", "reproduce"):
        p = commands.add_parser(command)
        p.add_argument("--out", type=Path, help="新的輸出目錄")
        p.add_argument("--jobs", type=int, default=3, choices=range(1, 7))
        if command == "release":
            p.add_argument(
                "--live", action="store_true", required=True, help="固定 24 次真實合成專案對話，會消耗額度"
            )
            p.add_argument("--allow-fetch", action="store_true", help="額外執行合成專案 prepare --fetch")
            p.add_argument("--trials", type=Path, help="重評整批已凍結對話，禁止挑選或補跑")
            p.add_argument("--captures", type=Path, help="合併同一凍結版本的兩輪離線收據")
        if command == "reproduce":
            p.add_argument("--case", required=True, type=str.upper)
    for cmd in ("verify", "challenge", "export"):
        p = commands.add_parser(cmd)
        p.add_argument("--bundle", type=Path, required=True)
        p.add_argument("--anchor", help="由獨立來源取得的封包 SHA-256。預設讀同名 .sha256")
        if cmd == "export":
            p.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.action == "inspect":
        cap = public_surface()
        show(
            dict(
                version=VERSION,
                subject=stamp(tree(SKILL)),
                python=sys.version.split()[0],
                registered=surface_ok(cap),
                commands=cap["commands"],
                mapping=cap["mapping"],
                requirements={k: r["title"] for k, r in CLAIMS.items()},
            )
        )
        return 0 if surface_ok(cap) else 1
    if args.action in ("verify", "export", "challenge"):
        files = read(args.bundle, args.anchor)
        card = verify(files)
        if args.action == "export":
            export(files, args.out)
            show(dict(destination=str(args.out), status=card["status"]))
            return 0
        if args.action == "challenge":
            show(json.loads(files["challenges/results.json"]))
            return 0 if card["metrics"]["challenges"] == [12, 12] else 1
        show(dict(integrity="VERIFIED", status=card["status"], metrics=card["metrics"]))
        return 0 if card["status"] in ("PASS", "OFFLINE_PASS") else 1
    folder = destination(args.out).resolve()
    require(not folder.exists(), "輸出目錄已存在，請指定新目錄")
    if args.action == "reproduce":
        return reproduce(args.case, folder, args.jobs)
    raw = getattr(args, "captures", None) or folder / "captures"
    if not getattr(args, "captures", None):
        work(raw, fetch=getattr(args, "allow_fetch", False), jobs=args.jobs)
    elif args.allow_fetch:
        raise ValueError("--allow-fetch 不可套用到已完成的收據")
    trials = None
    if args.action == "release":
        trials = args.trials or folder / "trials"
        if not args.trials:
            live.run(trials)
    return publish(folder, raw, trials)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (
        ValueError,
        TypeError,
        KeyError,
        OSError,
        IndexError,
        AttributeError,
        RecursionError,
        RuntimeError,
        subprocess.SubprocessError,
        zipfile.BadZipFile,
    ) as error:
        show(dict(status="INVALID", reason=str(error)[:500]))
        sys.exit(2)
