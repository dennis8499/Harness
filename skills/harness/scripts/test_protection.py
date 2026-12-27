"""Flag losses against the *first* worktree. Store locations and hashes, never test bodies."""
import ast
from collections import Counter
from pathlib import PurePosixPath
import re

from reconcile import require, text
from reviewing import _reason
from workspace import rows, hash_object

TEST_PATH = re.compile(r"(?:^|[/_.-])(?:tests?|specs?)(?:[/_.-]|$)|(?:Tests?|Spec)\.", re.I)
SKIP = re.compile(r"\b(?:Skip\s*=|Ignore\b|Explicit\b|SkipIf\b|SkipUnless\b|SkipTest\b|"
                  r"SkipWhen\b|skip(?:if|unless)?\b|xit\b|xdescribe\b|xtest\b|only\s*\()",re.I)
CSHARP = re.compile(r"\b(?:public|internal|private|protected)\s+(?:(?:static|async|override|virtual)\s+)*"
                    r"(?:void|(?:Value)?Task(?:<[^>]+>)?)\s+(\w+)\s*\(")
JS = re.compile(r"""\b(?:it|test|describe)(?:\.\w+)?\s*\(\s*['"\x60]([^'"\x60]+)""")
ASSERT = re.compile(r"(?:\b(?:Assert(?:\.\w+)?\.\w+|assert(?:\.\w+)?|expect(?:\.\w+)?|verify|CHECK|REQUIRE)"
                    r"(?:<[^;()]+>)?\s*\(|\.Should(?:\w+(?:<[^;()]+>)?\s*\(|\s*\(\s*\)))[^;]{0,4096}(?:;|$)",re.I)


def _assertion_tree(value):
    """Use AST structure, independent of version-specific ast.dump formatting."""
    if isinstance(value,ast.AST):
        fields = {key:_assertion_tree(item) for key,item in ast.iter_fields(value)
                  if item is not None and item != []}
        return [type(value).__name__,fields]
    if isinstance(value,list):
        return [_assertion_tree(item) for item in value]
    # Literal type and spelling matter, including bytes, complex numbers and bools.
    return repr(value)


def inventory(path, raw, declared=False):
    if not (declared or TEST_PATH.search(path)):
        return None
    suffix = PurePosixPath(path).suffix.lower()
    if not declared and suffix not in (".py",".cs",".js",".jsx",".ts",".tsx",".mjs",".cjs",
                                       ".java",".go",".rb",".rs",".php",".cpp",".kt",".fs",".vue"):
        return None
    try:
        source = raw.decode("utf-8-sig")
    except UnicodeError:
        return dict(unknown=True)
    tests, assertions, skips = [], [], []
    def add(bucket,kind,body,line):
        bucket.append(dict(digest=hash_object([kind,body]),line=line))
    if suffix==".py":
        try:
            tree = ast.parse(source)
        except (ValueError,SyntaxError):
            return dict(unknown=True)
        for node in ast.walk(tree):
            if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)) and node.name.startswith("test"):
                add(tests,"test",node.name,node.lineno)
            if isinstance(node,ast.Assert):
                add(assertions,"assert",_assertion_tree(node.test),node.lineno)
            if isinstance(node,ast.Call):
                name = getattr(node.func,"attr",getattr(node.func,"id",""))
                if name.startswith(("assert","fail")):
                    add(assertions,"assert",_assertion_tree(node),node.lineno)
            if isinstance(node,(ast.Attribute,ast.Name)):
                name = getattr(node,"attr",getattr(node,"id",""))
                if SKIP.search(name):
                    add(skips,"skip",name,node.lineno)
    else:
        for match in (CSHARP if suffix==".cs" else JS).finditer(source):
            add(tests,"test",match[1],source.count("\n",0,match.start())+1)
        for match in ASSERT.finditer(source):
            add(assertions,"assert",match[0].strip(),source.count("\n",0,match.start())+1)
        for match in SKIP.finditer(source):
            add(skips,"skip",match[0],source.count("\n",0,match.start())+1)
    return dict(tests=tests,assertions=assertions,skips=skips,unknown=bool(raw and not assertions))


def test_files(plan):
    return {(c["repo"],a["path"]) for c in plan.get("checks",[]) if c.get("kind")=="auto"
            for a in c.get("assertions",[]) if "path" in a}


def differences(repo,path,before,after):
    if before is None:
        return {}
    result = {}
    def gap(kind,item):
        issue = dict(repo=repo,path=path,kind=kind,**item)
        result["LOSS-"+hash_object(issue)[:20]]=issue
    if before.get("unknown") or before and after.get("unknown") and not after.get("tests"):
        gap("unparsed",{})
    for key in ("tests","assertions","skips"):
        old,new = (after,before) if key=="skips" else (before,after)
        current=Counter(i["digest"] for i in new.get(key,[]))
        for item in old.get(key,[]):
            if current[item["digest"]]:
                current[item["digest"]]-=1
            else:
                gap(key,item)
    return result


def filters(plan):
    selected={}
    for c in plan["checks"]:
        if c["kind"]!="auto":
            continue
        args=c["argv"]
        for i,arg in enumerate(args):
            if re.match(r"^(?:--filter|--testcasefilter|--test-name-pattern|-k|--grep)(?:=|:|$)",arg,re.I):
                selected.setdefault(c["id"],[]).append(args[i:i+2] if "=" not in arg and ":" not in arg else [arg])
    return selected


def compare(work,plan,roots,changes,records,initial,origin):
    from changes import original
    from workspace import child
    declared=test_files(initial) | test_files(plan)
    result={}
    for repo,paths in changes.items():
        for path in paths:
            ref=records[repo].get(path)
            is_test=(repo,path) in declared
            if not (is_test or TEST_PATH.search(path)):
                continue
            file=child(roots[repo],path)
            after=inventory(path,file.read_bytes() if file.exists() else b"",is_test)
            if after is None:
                continue
            if not ref:
                before={}
            elif ref["kind"]=="binary":
                before=dict(unknown=True)
            else:
                before=ref.get("test_baseline") or inventory(path,original(
                    work,roots[repo],path,origin[repo][path],ref),True)
            result.update(differences(repo,path,before,after))
    old=filters(initial)
    for key,value in filters(plan).items():
        if key in rows(initial,"checks") and value!=old.get(key):
            result["FILTER-"+key]=dict(kind="filter",check=key,digest=hash_object(value))
    latest=rows(plan,"checks")
    for key,check in rows(initial,"checks").items():
        current=latest.get(key,{})
        old_tests=check.get("case_tests",{})
        new_tests=current.get("case_tests",{})
        narrowed=any(not set(names)<=set(new_tests.get(case,[])) for case,names in old_tests.items())
        if check["kind"]=="auto" and (current.get("kind")!="auto" or narrowed or
                current.get("minimum",1)<check.get("minimum",1) or
                not set(check.get("cases",[]))<=set(current.get("cases",[]))):
            result["SCOPE-"+key]=dict(kind="scope",check=key)
    return result


def validate(work,plan,ledger,losses,review,proofs):
    from delivery import archived
    import inquiry
    notes=review.get("test_protection",{})
    require(isinstance(notes,dict) and notes.keys()==losses.keys(),
            f"既有測試保護缺口需逐項提供替代實測或移除決議 {list(losses)}")
    if not losses:
        return
    checks=rows(plan,"checks")
    # Replacement tests require no removal decisions. Missing or malformed lists still fail.
    decisions = {} if ledger.get("decisions") == [] else rows(ledger, "decisions")
    answers={a["id"]:a for h in inquiry._history(work) for a in h["answers"]}
    for key,note in notes.items():
        require(isinstance(note,dict),f"{key} 缺少替代說明")
        _reason(note.get("judgment"),key)
        if "decision" in note:
            decision=decisions.get(note["decision"],{})
            answer=answers.get(decision.get("question"),{})
            require(decision.get("kind") in ("scope","behavior") and answer
                    and answer.get("quote")==decision.get("source")
                    and text(note.get("basis")) and note["basis"] in decision["text"],
                    f"{key} 缺少已核定的移除決議與引文")
            continue
        check=checks.get(note.get("check"))
        require(check and check["kind"]=="auto" and check["id"] in proofs,
                f"{key} 缺少替代測試")
        test=note.get("test")
        receipt=archived(work,proofs[check["id"]])
        require(receipt["result"]=="PASS" and any(r.get(test)=="Passed" for r in receipt["case_results"].values())
                and any(test in a["tests"] and a["quote"]==note.get("quote") for a in check["assertions"]),
                f"{key} 缺少已通過的具名替代斷言")
