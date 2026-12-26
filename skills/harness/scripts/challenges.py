"""Bind test assertions to a candidate and exercise reviewed changes in disposable trees."""
from __future__ import annotations

from pathlib import Path, PureWindowsPath
import tempfile
import ast

from layout import SPECS
from changes import sensitive
from delivery import run_product
from product_results import failure_exit
from reconcile import require
from report import digest, file_hash
from workspace import child, hash_object, rows


def locate(source, label, path, quote, method=None):
    start, end = 0, len(source)
    if method:
        require(isinstance(method, str) and method.isidentifier(), f"{label} 無效方法名稱")
        if path.endswith(".py"):
            try:
                nodes = ast.walk(ast.parse(source))
                ranges = [(n.lineno, n.end_lineno) for n in nodes if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))
                          and n.name == method]
            except SyntaxError:
                ranges = []
        elif path.endswith(".cs"):
            from test_protection import CSHARP
            matches = list(CSHARP.finditer(source))
            ranges = [(source.count("\n",0,m.start())+1,
                       source.count("\n",0,matches[i+1].start()) if i+1<len(matches) else len(source.splitlines()))
                      for i,m in enumerate(matches) if m[1] == method]
        else:
            ranges = []
        require(len(ranges)==1, f"{label} {path} 找不到唯一方法 {method}，請使用唯一引文")
        first, last = ranges[0]
        lines = source.splitlines(keepends=True)
        start, end = len("".join(lines[:first-1])), len("".join(lines[:last]))
    count = source.count(quote,start,end)
    require(count == 1, f"{label} {path} 找到 {count} 處斷言，請指定唯一引文或方法")
    return source[:source.index(quote,start,end)].count("\n")+1


def precheck(checks, roots):
    errors = []
    for check in checks:
        if check["kind"] != "auto":
            continue
        root = roots[check["repo"]]
        for a in check["assertions"]:
            try:
                anchors(dict(assertions=[a]), root)
            except (ValueError, OSError) as error:
                errors.append(f"{check['id']} {error}")
        for f in check.get("faults",[]):
            try:
                file = child(root, f["path"])
                count = file.read_text("utf-8-sig").count(f["old"].replace("\r\n","\n")) if file.is_file() else 0
                if count != 1:
                    errors.append(f"{f['id']} {f['path']} 找到 {count} 處反例目標，需唯一命中")
            except (ValueError, OSError) as error:
                errors.append(f"{f['id']} {error}")
    return errors


def anchors(check, root):
    result = []
    for a in check["assertions"]:
        path = child(root,a["path"])
        require(path.is_file(),f"缺少 {a['claims']} 的測試檔 {a['path']}")
        raw = path.read_bytes()
        source = raw.decode("utf-8-sig").replace("\r\n","\n")
        line = locate(source, a["claims"], a["path"], a["quote"], a.get("method"))
        result.append(dict(path=a["path"],line=line,sha256=digest(raw),quote_hash=digest(a["quote"].encode()),
                           tests=a["tests"],claims=a["claims"]))
    return result


def _attempt(work,plan,roots,after,check,fault):
    with tempfile.TemporaryDirectory(prefix="harness-product-") as folder:
        base = Path(folder).resolve()
        repos = rows(plan,"repos")
        copied = {}
        for repo,files in after.items():
            output = child(base,repos[repo]["path"],dot=True)
            output.mkdir(parents=True,exist_ok=True)
            for name,sha in files.items():
                src = child(roots[repo],name)
                raw = src.read_bytes()
                require(digest(raw)==sha, f"{name} 反例執行前輸入改變")
                if sensitive(name,raw):
                    continue
                dest = child(output,name)
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(raw)
                copied[dest] = sha
        # BDD tests may read the reviewed, typed scenario file outside the product directory.
        scenarios = child(base, f"{SPECS}/{work.name}/scenarios.json")
        scenarios.parent.mkdir(parents=True,exist_ok=True)
        scenarios.write_bytes(child(work,"scenarios.json").read_bytes())
        copied[scenarios] = file_hash(scenarios)
        root = child(base,repos[check["repo"]]["path"],dot=True)
        if fault:
            file = child(root,fault["path"])
            require(file in copied,f"{fault['id']} 缺少可隔離的產品檔")
            raw = file.read_bytes()
            nl = "\r\n" if b"\r\n" in raw else "\n"
            old,new = [fault[k].replace("\r\n","\n").replace("\n",nl).encode() for k in ("old","new")]
            require(raw.count(old)==1 and old != new,f"{fault['id']} 必須精確命中一處產品程式")
            file.write_bytes(raw.replace(old,new,1))
            copied[file] = file_hash(file)
        info = run_product(check,root,fault=fault)
        require(all(p.is_file() and file_hash(p)==h for p,h in copied.items()),"反例測試期間受測檔案有變動")
        return info


def measure(work, plan, roots, after, check, info):
    if info["result"] != "PASS":
        return
    try:
        issues = precheck([check], roots)
        require(not issues, "、".join(issues))
        info["assertions"] = anchors(check,roots[check["repo"]])
        info["fault_results"] = {}
        if not check.get("faults"):
            return
        for arg in check["argv"][1:]:
            path = arg.split("=", 1)[-1]
            require(not Path(path).is_absolute() and not PureWindowsPath(path).is_absolute(),
                    "反例參數請使用副本內的相對路徑")
        control = _attempt(work,plan,roots,after,check,None)
        require(control["result"]=="PASS" and control["case_results"]==info["case_results"]
                and control["count"] == info["count"],"隔離環境的正確版本未通過相同測試")
        info["control_sha256"] = control["report_sha256"]
        for f in check["faults"]:
            run = _attempt(work,plan,roots,after,check,f)
            detected = run.get("detected") is True and run["count"] == info["count"]
            info["fault_results"][f["id"]] = dict(claim=f["claim"],test=f["test"],fault=hash_object(f),
                result="PASS" if detected else "FAILED", report_sha256=run.get("report_sha256"),
                output_sha256=run.get("output_sha256"),exit=run.get("exit"))
        missed = [k for k,v in info["fault_results"].items() if v["result"] != "PASS"]
        if missed:
            info.update(result="FAILED",reason=f"指定斷言未辨認產品反例 {missed}")
    except (ValueError,OSError,KeyError,TypeError) as exc:
        info.update(result="UNVERIFIED",reason=str(exc))


def confirm(check, proof, root):
    require(proof.get("assertions") == anchors(check,root),"斷言或測試檔案與本版不符")
    results = proof.get("fault_results",{})
    require(set(results) == {f["id"] for f in check.get("faults",[])}, "反例證據不完整")
    for f in check.get("faults",[]):
        record = results[f["id"]]
        require(record["result"]=="PASS" and record["claim"]==f["claim"] and record["test"]==f["test"]
                and record["exit"]==failure_exit(check) and record["fault"]==hash_object(f) and record["report_sha256"]
                and record["output_sha256"] and proof.get("control_sha256"),f"{f['id']} 反例證據不符")
