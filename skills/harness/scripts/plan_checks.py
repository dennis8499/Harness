"""Pure checks that can be performed before product code is written."""
from pathlib import Path
import re

from workspace import child, matches


def review(root,plan,ledger):
    repos={r["id"]:child(root,r["path"],dot=True) for r in plan.get("repos",[])}
    def planned(repo,path):
        return any(t.get("repo")==repo and matches(path,t.get("paths",[])) for t in plan.get("tasks",[]))
    def issue(key,code,detail,level="BLOCKED"):
        return dict(phase="planning",check=key,tool=code,level=level,detail=detail)

    def strings(item):
        if isinstance(item,str):
            yield item
        elif isinstance(item,list):
            for entry in item:
                yield from strings(entry)
        elif isinstance(item,dict):
            for value in item.values():
                yield from strings(value)
    for label,data in (("plan",plan),("ledger",ledger)):
        if any("\ufffd" in s or re.fullmatch(r"[\s?？]{3,}",s) and "?" in s for s in strings(data)):
            yield issue(label,"encoding","發現替代字元或損壞文字，請從 UTF-8 來源重新核對")
    tests = {(c["repo"],a["path"].casefold()) for c in plan.get("checks",[]) if c.get("kind")=="auto"
             for a in c.get("assertions",[]) if a.get("path")}
    for task in plan.get("tasks", []):
        paths = task.get("paths", [])
        if paths and all(Path(p).suffix.lower() in (".md",".rst",".txt",".adoc") for p in paths):
            yield issue(task["id"],"documentation","純文件任務無法提供行為差異，請併入對應實作任務")
    for layer in ledger.get("development",{}).values():
        for design in layer:
            if design.get("mode")=="na" or design.get("repo") not in repos:
                continue
            key,path,repo=design["id"],design["path"],design["repo"]
            if (repo,path.casefold()) in tests:
                yield issue(key,"design-test","測試斷言檔不能兼作 C4 產品實作 "+path)
            if path.endswith("/") or child(repos[repo],path).is_dir():
                yield issue(key,"design-file","C4 必須指定程式檔 "+path)
                continue
            file=child(repos[repo],path)
            if design.get("mode")=="reuse" and not file.is_file():
                yield issue(key,"design","沿用的程式檔不存在 "+path)
            if design.get("mode") in ("new","change") and not planned(repo,path):
                yield issue(key,"scope","設計檔缺少修改任務 "+path)
            if file.suffix.lower() in (".js",".mjs",".ts",".jsx",".tsx",".cs",".py") and not re.fullmatch(
                    r"[@$\w]+(?:\.[@$\w]+)*",design.get("symbol","")):
                yield issue(key,"symbol","請按原始碼填寫程式識別字，UI 顯示文字另列")
    observed=set()
    writers={}
    for check in plan.get("checks",[]):
        key,repo=check["id"],check["repo"]
        if repo not in repos:
            continue
        runtime={r["test"] for r in check.get("runtime",[])}
        argv=check.get("argv",[])
        dotnet=argv and Path(argv[0]).stem.lower()=="dotnet" and "test" in argv
        if dotnet and check.get("report") == "trx":
            import json
            config = child(repos[repo],"global.json")
            runner = None
            if config.is_file():
                try:
                    runner = json.loads(config.read_text("utf-8-sig")).get("test",{}).get("runner")
                except (ValueError, AttributeError):
                    yield issue(key,"runner","無法讀取 global.json 的 test.runner，請確認測試平台","WARNING")
            uses_mtp = "--report-trx" in argv or runner == "Microsoft.Testing.Platform"
            declared = check.get("runner","vstest")
            if uses_mtp and declared != "mtp" or declared=="mtp" and not "--report-trx" in argv:
                yield issue(key,"runner","MTP 要明列 runner=mtp 並使用 --report-trx；VSTest 使用 --logger trx")
            elif declared=="mtp" and any(a.startswith("--logger") for a in argv):
                yield issue(key,"runner","MTP 不可混用 VSTest 的 --logger")
            else:
                yield issue(key,"runner",declared,"OK")
        if dotnet:
            for arg in argv:
                if arg.lower().endswith((".csproj",".sln",".slnx")) and not arg.startswith("-"):
                    path=arg.replace("\\","/")
                    if not child(repos[repo],path).is_file() and not planned(repo,path):
                        yield issue(key,"project","測試專案不存在 "+path)
        for a in check.get("assertions",[]):
            if check.get("kind")=="human" or runtime.intersection(a.get("tests",[])):
                observed.update(a.get("claims",[]))
            if "path" not in a:
                continue
            file=child(repos[repo],a["path"])
            if not file.is_file():
                if not planned(repo,a["path"]):
                    yield issue(key,"test-file","找不到測試或建立任務 "+a["path"])
                else:
                    yield issue(key,"planned","待實作查驗 "+a["path"],"PENDING")
                continue
            if dotnet and file.suffix.lower()==".cs":
                raw=file.read_text("utf-8-sig")
                namespaces=set(re.findall(r"(?m)^\s*namespace\s+([\w.]+)\s*[;{]",raw))
                classes=set(re.findall(r"\bclass\s+(\w+)",raw))
                for test in a.get("tests",[]):
                    parts=test.partition("(")[0].split(".")
                    if len(parts)>=3 and len(namespaces)==1 and parts[-2] in classes and ".".join(parts[:-2]) not in namespaces:
                        yield issue(key,"fqn",f"{test} 與 {a['path']} 的命名空間不符")
        if dotnet and runtime and check.get("runtime_mode")!="fragments":
            project=next((a for a in argv if a.lower().endswith(".csproj")),".")
            writers.setdefault((repo,project),[]).append((key,argv))
    for checks in writers.values():
        if len(checks)>1:
            for key,argv in checks:
                if not any(a.startswith("--filter") for a in argv):
                    yield issue(key,"runtime-writers","同專案有多個觀測寫入者，請指定互斥測試範圍或逐筆輸出")
    for edge in plan.get("architecture",{}).get("relationships",[]):
        if edge.get("dynamic") and not observed.intersection(edge.get("claims",[])):
            yield issue(edge["id"],"runtime","動態關係需要對應的具名測試觀測或人工實證")
