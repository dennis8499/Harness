"""Challenge real test suites in separate copies, never infer detection from a build failure."""

from __future__ import annotations

import ast
from functools import lru_cache
import inspect
import re
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path

from catalog import digest, local, require, save, strict
from executor import ENVIRONMENT, JAVA_TRACE, driver_java, emitted_js, invoke, run_cases, stage
from flow import FAILURES, part
from frontends import EXT, native
from measure import compare, outcome
from ledger import same
from proofs import prove
from paths import save_task


@lru_cache(maxsize=128)
def message_position(method):
    """Exclude the diagnostic argument in both positional and keyword form."""
    fn = getattr(unittest.TestCase, method, None)
    if inspect.isfunction(fn):
        params = list(inspect.signature(fn).parameters)[1:]
        if "msg" in params:
            return params.index("msg")
    return None


def assertion_locals(source):
    """Identify checked operands, diagnostic arguments and simple result bindings."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return {}
    lines = defaultdict(dict)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value is not None:
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if len(targets) == 1 and isinstance(targets[0], ast.Name):
                target = targets[0]
                for call in ast.walk(node.value):
                    if isinstance(call, ast.Call):
                        lines[call.lineno].setdefault("results", []).append(
                            (call.col_offset, target.id, target.lineno, target.col_offset)
                        )
        if isinstance(node, ast.Return) and isinstance(node.value, ast.Name):
            lines[node.lineno]["returned"] = node.value.id
        if isinstance(node, ast.Assert):
            operands = [(node.test, False)]
            if node.msg:
                operands.append((node.msg, True))
        elif isinstance(node, ast.Call) and getattr(node.func, "attr", "").startswith("assert"):
            if node.func.attr in ("assertRaises", "assertRaisesRegex"):
                lines[node.lineno]["raises"] = True
            msg = message_position(node.func.attr)
            operands = [(arg, i == msg) for i, arg in enumerate(node.args)]
            operands.extend((kw.value, kw.arg == "msg") for kw in node.keywords)
        else:
            continue
        for value, diagnostic in operands:
            # Trace positions use the line of the executed call. Attribute the
            # call to the assertion header only inside its operand's span.
            for line in range(value.lineno, value.end_lineno + 1):
                start = value.col_offset if line == value.lineno else 0
                end = value.end_col_offset if line == value.end_lineno else None
                field = "messages" if diagnostic else "operands"
                lines[line].setdefault(field, []).append((start, end, node.lineno))
            if diagnostic:
                continue
            for n in ast.walk(value):
                if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
                    lines[n.lineno].setdefault("reads", []).append((n.id, n.col_offset, node.lineno))
    return lines if any("results" in v or "operands" in v or "raises" in v for v in lines.values()) else {}


TEST_PY = r"""
import sys,json,unittest,os,inspect,dis
from functools import lru_cache
sys.path[:0]=[".", "src"]
suite=unittest.TestSuite()
spec=json.load(open("vlc_tests.json",encoding="utf8"))
for name in spec["tests"]:
    suite.addTests(unittest.defaultTestLoader.loadTestsFromName(name))
def norm(s):
    return os.path.normcase(os.path.abspath(s))
products={}
for p,line,name,key,decorated in spec["map"]:
    runtime_name="<lambda>" if name=="lambda" else name
    lines=range(max(1,line-5),line+1) if decorated else (line,)
    for start in lines:
        identity=(norm(p),start,runtime_name)
        bucket=products.setdefault(identity,[])
        if key not in bucket:bucket.append(key)
sources={norm(p):(p,lines) for p,lines in spec["lines"].items()}
bindings={norm(p):{int(k):v for k,v in rows.items()} for p,rows in spec["bindings"].items() if rows}
seen={}
locations={}
passed=set()
called={}
loads={}
@lru_cache(maxsize=1024)
def discard_sites(code):
    # f_lasti may point at an inline cache following CALL (CPython 3.11+).
    ops=list(dis.get_instructions(code))
    return {offset for op,nxt in zip(ops,ops[1:])
            if op.opname.startswith("CALL") and nxt.opname=="POP_TOP"
            for offset in range(op.offset,nxt.offset)}
def discarded(frame):
    return frame.f_lasti in discard_sites(frame.f_code)
def product_keys(code):
    return products.get((norm(code.co_filename),code.co_firstlineno,code.co_name),())
def local_sites(code,lines):
    # A line event also fires for a false guard or a short-circuit. Match the
    # actual variable load at the source position of a checked operand.
    if code not in loads:
        sites={}
        for ins in dis.get_instructions(code):
            pos=ins.positions
            names=ins.argval if isinstance(ins.argval,tuple) else (ins.argval,)
            if ins.opname.startswith(("STORE_FAST","DELETE_FAST")) or ins.opname in (
                    "STORE_NAME","STORE_DEREF","DELETE_NAME","DELETE_DEREF"):
                # Apply a result only when this exact assignment executes.
                # A later store on the same line invalidates the old value.
                count=2 if ins.opname=="STORE_FAST_STORE_FAST" else 1
                for name in names[:count]:
                    sites.setdefault(ins.offset,[]).append((name,(name,pos.lineno,pos.col_offset)))
            if "LOAD_FAST" not in ins.opname and ins.opname not in ("LOAD_NAME","LOAD_DEREF"):
                continue
            reads=lines.get(pos.lineno,{}).get("reads",())
            for i,name in enumerate(names):
                for var,col,line in reads:
                    if var==name and (col==pos.col_offset or (i and col>pos.col_offset)):
                        sites.setdefault(ins.offset,[]).append((name,line))
        loads[code]=sites
    return loads[code]
class Observed(unittest.TestResult):
    def startTest(self,test):
        super().startTest(test)
        self.active=test.id()
        called[self.active]=set()
        self.locals={}
        # CPython 3.12 checks for an opcode-enabled frame when installing the trace.
        if sys.version_info[:2]==(3,12):
            sys._getframe().f_trace_opcodes=True
        sys.settrace(self.trace)
    def record(self,keys,source,line):
        hit=[self.active,source,line]
        for key in keys:
            bucket=seen.setdefault(key,[])
            if hit not in bucket:bucket.append(hit)
    def local_line(self,frame,event,arg):
        path,lines,values,sites=self.locals[frame]
        if event=="return":
            self.locals.pop(frame,None)
            name=lines.get(frame.f_lineno,{}).get("returned")
            if name in values and frame.f_locals.get(name) is arg:
                self.propagate(frame.f_back,values[name])
        elif event=="opcode":
            for name,site in sites.get(frame.f_lasti,()):
                if isinstance(site,tuple):
                    values[name]=values.pop(site,set())
                elif path in sources:
                    self.record(values.get(name,()),sources[path][0],site)
        return self.local_line
    def trace(self,frame,event,arg):
        if event!="call":return
        c=frame.f_code
        if c is unittest.case._AssertRaisesContext.__exit__.__code__:
            self.caught(frame.f_back,frame.f_locals.get("tb"))
            return
        path=norm(c.co_filename)
        keys=product_keys(c)
        if keys:
            called.setdefault(self.active,set()).update(keys)
            self.propagate(frame.f_back,keys)
        if path in bindings:
            lines=bindings[path]
            # Product locals may forward a result, but their own assertions
            # are never test evidence.
            sites=local_sites(c,lines)
            # Install the local trace before requesting instructions on this frame.
            frame.f_trace=self.local_line
            frame.f_trace_opcodes=bool(sites)
            self.locals[frame]=(path,lines,{},sites)
            return self.local_line
    def caught(self,caller,tb):
        # Only the exception that reached unittest counts. A successful call
        # earlier in a with block is absent from this traceback.
        while caller and (caller not in self.locals or self.locals[caller][0] not in sources):
            caller=caller.f_back
        if not caller:return
        path,lines,_,_=self.locals[caller]
        if not lines.get(caller.f_lineno,{}).get("raises"):return
        while tb:
            self.record(product_keys(tb.tb_frame.f_code),sources[path][0],caller.f_lineno)
            tb=tb.tb_next
    def propagate(self,caller,keys):
        while caller:
            if discarded(caller):
                return
            path=norm(caller.f_code.co_filename)
            location=sources.get(path)
            row=bindings.get(path,{}).get(caller.f_lineno,{})
            if location and ("operands" in row or "messages" in row):
                col=inspect.getframeinfo(caller,context=0).positions.col_offset
                def contains(span):
                    start,end,_=span
                    return start<=col and (end is None or col<end)
                if col is None or any(map(contains,row.get("messages",()))):
                    return
                for span in row.get("operands",()):
                    if contains(span):
                        self.record(keys,location[0],span[2])
                        return
            if caller in self.locals and "results" in row:
                _,_,values,_=self.locals[caller]
                col=inspect.getframeinfo(caller,context=0).positions.col_offset
                assigned_product_result=next((tuple(target) for start,*target in row["results"] if start==col),None)
                if assigned_product_result:
                    # Stop here. A subsequent return of that local, or an
                    # actual assertion load, is what connects it to a test.
                    values.setdefault(assigned_product_result,set()).update(keys)
                    return
            caller=caller.f_back
    def stopTest(self,test):
        sys.settrace(None)
        self.locals.clear()
        super().stopTest(test)
    def addSuccess(self,test):
        passed.add(test.id())
        super().addSuccess(test)
    def addFailure(self,test,err):
        tb=err[2]
        while tb:
            source=sources.get(norm(tb.tb_frame.f_code.co_filename))
            if source and tb.tb_lineno in source[1]:
                locations[test.id()]=[source[0],tb.tb_lineno]
                hit=[test.id(),source[0],tb.tb_lineno]
                for key in called.get(test.id(),()):
                    bucket=seen.setdefault(key,[])
                    if hit not in bucket:bucket.append(hit)
            tb=tb.tb_next
        super().addFailure(test,err)
    def addError(self,test,err):
        tb=err[2]
        while tb:
            source=sources.get(norm(tb.tb_frame.f_code.co_filename))
            if source and tb.tb_lineno in source[1]:
                locations[test.id()]=[source[0],tb.tb_lineno]
                hit=[test.id(),source[0],tb.tb_lineno]
                for key in called.get(test.id(),()):
                    bucket=seen.setdefault(key,[])
                    if hit not in bucket:bucket.append(hit)
            tb=tb.tb_next
        super().addError(test,err)
r=Observed()
suite.run(r)
print(json.dumps(dict(ran=r.testsRun,errors=len(r.errors),skipped=len(r.skipped),seen=seen,locations=locations,
    passed=sorted(passed),failures=[t.id() for t,e in r.failures if "AssertionError" in e],
    error_tests=[t.id() for t,e in r.errors],called={k:sorted(v) for k,v in called.items()},
    failed=len(r.failures))))
"""
FLIP = {
    ">=": ">",
    "<=": "<",
    ">": ">=",
    "<": "<=",
    "==": "!=",
    "!=": "==",
    "===": "!==",
    "!==": "===",
    "+": "-",
    "-": "+",
}


def change(f, src):
    for n in f["steps"]:
        span = n.get("test") or n.get("value")
        if not span:
            continue
        value = part(src, span)
        for m in re.finditer(r"===|!==|<=|>=|==|!=|>|<|(?<=\w)\s*[+-](?=\s*\w)", value):
            if any(x in value[: m.start()] for x in ("'", '"')):
                continue
            old = m[0].strip()
            b = span[0] + m.end()
            return (f["path"], b - len(old), b, FLIP[old])
    return None


def suite(ctx, lang, tests, edit=None, evidence=None, selected=None):
    root, index, funcs, opts = ctx
    with tempfile.TemporaryDirectory(prefix="vlc-tests-") as tmp:
        folder = Path(tmp).resolve()
        stage(folder, root, index, funcs, {}, lang, False, edit)
        for path, info in index["files"].items() if lang == "py" else ():
            dest = local(folder, path)
            if dest.exists():
                continue
            raw = local(root, path).read_bytes()
            require(digest(raw) == info["sha256"], "測試副本來源已變動")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)
        if lang == "py":
            save(folder / "vlc_tests.py", TEST_PY)
            bindings = {p: assertion_locals(source) for p, source in tests.items()}
            for path in {f["path"] for f in funcs.values() if f["lang"] == "py"}:
                bindings[path] = assertion_locals(local(folder, path).read_text("utf-8-sig"))
            save(
                folder / "vlc_tests.json",
                dict(
                    tests=sorted(set(selected)) if selected else [p[:-3].replace("/", ".") for p in tests],
                    map=[
                        [f["path"], f["line"], f["name"], k, bool(f.get("decorated"))]
                        for k, f in funcs.items()
                        if f["lang"] == "py"
                    ],
                    lines={p: index["files"][p]["assertions"] for p in tests},
                    bindings=bindings,
                ),
            )
            for p, src in tests.items():
                save(local(folder, p), src)
        elif lang == "js":
            for p, src in native(lang, tests, emit=True).items():
                if Path(p).suffix.lower() == ".mjs":
                    save(local(folder, p), tests[p])
                else:
                    save(local(folder, Path(p).with_suffix(".js").as_posix()), emitted_js(src))
        elif lang in ("cs", "java"):
            cases = []
            for path, data in native(lang, tests).items():
                save(local(folder, path), tests[path])
                for n in data["nodes"]:
                    if n["k"] != "fn" or not n["direct"] or n["p"] or not re.match("(?i)test", n["name"]):
                        continue
                    name = n["owner"] + "." + n["name"]
                    if lang == "cs":
                        cases.append([n["owner"], n["name"], name, [], []])
                    else:
                        ns = re.search(r"(?m)^\s*package\s+([\w.]+)\s*;", tests[path])
                        n["package"] = ns[1] if ns else ""
                        cases.append(driver_java(n, name, []))
            if not cases:
                return "UNVERIFIED", []
            if lang == "cs":
                save(folder / "vlc_cases.json", cases)
            else:
                save(
                    folder / "vlctrace/VLogic.java",
                    "package vlctrace;\n" + JAVA_TRACE.replace("/*CASES*/", "\n".join(cases)),
                )
                files = [p.relative_to(folder).as_posix() for p in folder.rglob("*.java")]
                require(all(not any(c in path for c in '"\r\n') for path in files), "Java 檔名無效")
                save(folder / "vlc_sources", "\n".join('"./' + path + '"' for path in files))
        else:
            return "UNVERIFIED", []
        code, out, err = invoke(lang, folder, opts["executor"], opts["timeout"], test=True)
        if lang in ("cs", "java") and not code:
            observed = [strict(line[7:]) for line in out.splitlines() if line.startswith("__VLC__")]
            if len(observed) == len(cases):
                if all("actual" in r for _, _, r in observed):
                    return "PASS", []
                failures = [
                    name
                    for name, _, r in observed
                    if r.get("error")
                    in ("AssertionError", "AssertionException", "AssertFailedException", "XunitException")
                ]
                if failures:
                    return "FAIL", failures
        if lang == "py" and code == 0:
            r = strict(out.strip().splitlines()[-1])
            if evidence is not None:
                evidence.update(r)
            if r["ran"] > r["skipped"] and not r["errors"] and not r["failed"]:
                return "PASS", []
            failures = [*r["failures"], *r.get("error_tests", [])]
            if failures:
                return "FAIL", failures
        if lang == "js":
            if code == 0 and re.search(r"(?m)^# pass [1-9]", out):
                return "PASS", []
            if code == 1 and "ERR_ASSERTION" in out:
                return "FAIL", re.findall(r"(?m)^not ok \d+ - (.*)$", out)
        return "UNVERIFIED", []


def measure(ctx, db, control, z=None):
    root, index, funcs, opts = ctx
    tests = defaultdict(dict)
    for path, info in index["files"].items():
        if info["role"] != "test":
            continue
        raw = local(root, path).read_bytes()
        require(digest(raw) == info["sha256"], "測試已變動")
        tests[EXT.get(Path(path).suffix.lower())][path] = raw.decode("utf-8-sig")
    tokens = {p: set(re.findall(r"\w+", src)) for group in tests.values() for p, src in group.items()}
    sources = {}
    baseline = {}
    case_baselines = {}
    trace = {}
    if tests["py"] and any(
        f["lang"] == "py" and f["rules"] and not f.get("mutation") for f in funcs.values()
    ):
        if control.stopping():
            return False
        control.start("tests")
        try:
            baseline["py"] = suite(ctx, "py", tests["py"], evidence=trace)[0]
        except FAILURES:
            baseline["py"] = "UNVERIFIED"
    for key, f in funcs.items():
        if "mutation" in f:
            continue
        if control.stopping():
            return False
        control.start("mutation", key)
        lang = f["lang"]
        relevant = [
            p
            for p, src in tests[lang].items()
            if (
                f["name"] in tokens[p]
                if re.fullmatch(r"\w+", f["name"])
                else re.search(r"\b" + re.escape(f["name"]) + r"\b", src)
            )
        ]
        passed = set(trace.get("passed", []))
        assertions = [a for a in trace.get("seen", {}).get(key, []) if a[0] in passed]
        case_baseline = None
        selected = None
        if lang == "py" and assertions:
            relevant = sorted({a[1] for a in assertions})
            selected = sorted({a[0] for a in assertions})
            case_key = tuple(selected)
            if case_key not in case_baselines:
                selected_tests = {p: tests[lang][p] for p in relevant}
                try:
                    case_baselines[case_key] = suite(ctx, lang, selected_tests, selected=selected)[0]
                except FAILURES:
                    case_baselines[case_key] = "UNVERIFIED"
            case_baseline = case_baselines[case_key]
            if case_baseline != "PASS":
                f["test_sources"] = relevant
                f["test_evidence"] = []
                f["mutation"] = dict(state="UNVERIFIED", reason="對應測試案例無法重驗綠燈基準")
                save_task(db, f)
                control.commit(db)
                continue
        elif lang == "py" and f["rules"] and relevant and baseline.get("py") != "PASS":
            f["test_sources"] = relevant
            f["test_evidence"] = []
            f["mutation"] = dict(state="UNVERIFIED", reason="候選測試的綠燈基準未能完整驗證")
            save_task(db, f)
            control.commit(db)
            continue
        if lang == "py" and f["rules"] and not assertions:
            relevant = []
        f["test_sources"] = relevant
        f["test_evidence"] = assertions
        if relevant and f["path"] not in sources:
            source = local(root, f["path"]).read_bytes().decode("utf-8-sig")
            sources[f["path"]] = (
                source.replace("\r\n", "\n").replace("\r", "\n") if f["lang"] == "py" else source
            )
        edit = change(f, sources[f["path"]]) if relevant else None
        if not relevant or not edit:
            f["mutation"] = (
                dict(state="NO_TEST", reason="無可歸屬的實測斷言")
                if not relevant
                else dict(
                    state="NO_OPERATOR",
                    reason="條件與回傳式沒有支援的可替換運算子",
                    assertions=assertions,
                    baseline=case_baseline or baseline.get(lang),
                )
            )
            save_task(db, f)
            control.commit(db)
            continue
        f["mutation"] = dict(state="UNVERIFIED", edit=edit)
        try:
            require(f["rules"], "缺少獨立預期，無法判斷變異是否有效")
            require(
                lang != "cs" or not ENVIRONMENT.get().get("dotnet_bundle"), "原生 .NET 組件的變異需要獨立重建"
            )
            if lang == "py":
                require(case_baseline == "PASS", "對應測試案例沒有可用的綠燈基準")
            elif lang not in baseline:
                baseline[lang] = suite(ctx, lang, tests[lang])[0]
            if lang != "py":
                require(baseline[lang] == "PASS", "沒有可用的綠燈原生測試")
            f["mutation"].update(baseline=case_baseline or baseline.get(lang), assertions=assertions)
            samples = {
                k: strict(row)
                for k, row in db.execute(
                    "select key,record from sample where fn=? and record is not null", (key,)
                )
            }
            candidates = {
                k: v["args"]
                for k, v in samples.items()
                if ("actual" in v or "exception" in v)
                and not v.get("conflict")
                and not v.get("unverified")
                and v.get("checks")
                and all(check["match"] for check in v["checks"])
            }
            require(candidates, "無可核對的正確基準")
            mutant = run_cases(
                root,
                index,
                funcs,
                candidates,
                lang,
                opts["executor"],
                opts["timeout"],
                False,
                edit,
                opts.get("case_timeout", 0),
            )
            witness = next(
                (
                    k
                    for k, v in mutant.items()
                    if ("actual" in v or v.get("stage") == "call" and v.get("error") != "VLC_CASE_TIMEOUT")
                    and not same(outcome(v), outcome(samples[k]))
                    and any(not c["match"] for c in compare(f, v))
                    and not v.get("unverified")
                    and not v.get("conflict")
                ),
                None,
            )
            if not witness and f.get("certificate"):
                certificate = prove(ctx, key, z, edit=edit)
                if certificate:
                    f["mutation"].update(state="EQUIVALENT", proof=certificate)
                    save_task(db, f)
                    control.commit(db)
                    continue
            require(witness, "未觀測到有效變異")
            evidence = {}
            selected_tests = {p: tests[lang][p] for p in relevant} if selected else tests[lang]
            result, failures = suite(ctx, lang, selected_tests, edit, evidence, selected)
            if lang == "py" and failures:
                require(
                    any(
                        [name, *evidence["locations"].get(name, [])] in assertions
                        and key in evidence.get("called", {}).get(name, [])
                        for name in failures
                    ),
                    "無對應斷言",
                )
            f["mutation"].update(original=outcome(samples[witness]), mutated=outcome(mutant[witness]))
            require(result == "PASS" or bool(failures), "非指定斷言失敗")
            f["mutation"].update(
                state="GAP" if result == "PASS" else "DETECTED", witness=witness, tests=failures
            )
        except FAILURES as e:
            f["mutation"]["reason"] = str(e)[:160]
        save_task(db, f)
        control.commit(db)
    return True
