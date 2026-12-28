"""Reproduce GAP-02/GAP-07. Real handler and SQLite, no changes to historical files."""
from pathlib import Path
import importlib.util
import json
import sqlite3


BASE=Path(__file__).resolve().parents[2]/"docs/example-v7.0"
SPEC=importlib.util.spec_from_file_location("member",BASE/"sample/member.py")
MEMBER=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MEMBER)
SCHEMA=(BASE/"sample/schema.sql").read_text("utf8")
CASES=json.loads((BASE/"scenarios.json").read_bytes())["scenarios"]
VALUE="林\u3000美"


def observe(case,fault):
    db=sqlite3.connect(":memory:")
    try:
        db.executescript(SCHEMA)
        names=lambda:dict(db.execute("SELECT id,display_name FROM members"))
        before=names()
        count=db.total_changes
        if case["id"]=="CASE-13":
            db.executescript("""CREATE TEMP TRIGGER fail_write AFTER UPDATE ON members
                             BEGIN SELECT RAISE(FAIL, 'after write'); END;""")
            try:
                MEMBER.update_profile(db,1,{"displayName":"小林"})
            except sqlite3.IntegrityError as exc:
                if "after write" not in str(exc):
                    raise
                return dict(case=case["id"],expected=["rollback",before,False],
                            observed=["rollback",names(),db.in_transaction])
            raise AssertionError("transaction must fail")
        user,value=case["args"]
        status,writes,target,_=case["expect"]
        submitted=value.replace("\u3000"," ") if fault in ("db","both") and isinstance(value,str) else value
        code,body=MEMBER.update_profile(db,user or None,{} if value==-1 else {"displayName":submitted})
        if fault=="api" and code==200:
            body=body.replace("\u3000"," ")
        if fault=="db" and code==200:
            body=value
        expected=dict(before)
        if status==200:
            expected[target]=value
        error={403:"FORBIDDEN",422:"INVALID_NAME"}
        return dict(case=case["id"],expected=[status,value if status==200 else error[status],writes,expected,False],
                    observed=[code,body,db.total_changes-count,names(),db.in_transaction])
    finally:
        db.close()


def run():
    if len(CASES)!=19 or len({x["id"] for x in CASES})!=19:
        raise AssertionError("historical 19 cases changed")
    extra=dict(id="INTERNAL-SPACE",args=[1,VALUE],expect=[200,1,1,len(VALUE)])
    output={}
    for mode in ("original","api","db","both"):
        samples=[observe(case,mode) for case in CASES+[extra]]
        mismatches=[x["case"] for x in samples if x["expected"]!=x["observed"]]
        if mismatches!=([] if mode=="original" else ["INTERNAL-SPACE"]):
            raise AssertionError((mode,mismatches))
        api,db=samples[-1]["observed"][1],samples[-1]["observed"][3][1]
        if (api==VALUE,db==VALUE)!=(mode not in ("api","both"),mode not in ("db","both")):
            raise AssertionError("wrong failure channel")
        output[mode]=dict(mismatches=mismatches,readings=samples if mode=="original" else samples[-1:])
    return output


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
