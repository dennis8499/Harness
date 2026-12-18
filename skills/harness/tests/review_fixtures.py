"""Synthetic evidence for disposable lifecycle tests only."""
from delivery import journal, last


def synthetic_notes(work, keys, subject=None):
    events = journal(work) if subject else []
    from reconcile import read_json
    owners = {f["id"]: c["id"] for c in read_json(work/"plan.json")["checks"] for f in c.get("faults", [])}
    notes = {}
    for index, key in enumerate(sorted(keys)):
        event = last(events, "check", check=owners.get(key,key), subject=subject)
        path = event["proof"] if event else (
            "plan.json" if key.startswith(("SRC-", "TASK-", "TEST-")) else "verification/ledger.json")
        content = (work/path).read_text("utf-8-sig")
        marker = '"result"' if event else '"request"' if path == "plan.json" else '"goal"'
        quote = next(line.strip() for line in content.splitlines() if marker in line)
        notes[key] = dict(judgment=f"合成觀測 {index} 僅供流程測試", evidence=dict(file=path, quote=quote))
        if subject and key.startswith("CLAIM-"):
            notes[key].update(assertions="測試用合成斷言 "+key,implementation="測試用合成差異 "+key)
    return notes


def member_changes(info):
    mapping = {"member.py":("BE-1", [1,2,3,4,5,6]),"schema.sql":("DB-1",[8]),"profile.html":("FE-1",[7])}
    result = {}
    for key,h in info["change_inventory"].items():
        row = dict(tasks=h["tasks"],reason="範例合成測試 "+key,impact="測試會員影響 "+key)
        if h["path"]=="test_current.py":
            n = {16:7,19:1,25:8}[h["new"][0]]
            row.update(kind="test",claims=["CLAIM-"+str(n)],cases=["CASE-05" if n==8 else "CASE-04"])
        else:
            d,cs = mapping[h["path"]]
            row.update(kind="behavior",designs=[d],claims=["CLAIM-"+str(i) for i in cs])
        result[key] = row
    return result


def question(prompt, key="Q-01"):
    return dict(id=key,prompt=prompt,source="request.json",scenario="合成對照情境",
                observed="模擬兩種結果",impact="會改變驗收",options={"A":"第一種結果","B":"第二種結果"},
                recommend="A",reason="測試決議")


def scope(text, n=1):
    return dict(id=f"DEC-{n}",kind="scope",text=text,reason="合成測試決議",
                source="request.json",quote='"request"')


def member_solution(filename, raw):
    raw=raw.replace(b"50", b"100").replace(b"51", b"101")
    if filename=="member.py":
        raw=raw.replace(b"len(name) <= 100:", 'len(name) <= 100 or not name.strip(" 　"):'.encode())
    if filename=="schema.sql":
        raw=raw.replace(b"BETWEEN 1 AND 100)", "BETWEEN 1 AND 100) CHECK (length(trim(display_name, ' 　'))>0)".encode())
    return raw
