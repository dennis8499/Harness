"""Dependencies and deltas. Path IDs stay local to each source revision."""

from collections import Counter
from catalog import signature
from paths import pack


def label(f):
    return f["path"] + "::" + (f["owner"] + "." if f["owner"] else "") + f["name"]


def identify(funcs):
    names = {k: signature([f["lang"], label(f), f["p"]])[:24] for k, f in funcs.items()}
    counts = Counter(names.values())
    for k, f in funcs.items():
        f["target_key"] = names[k] if counts[names[k]] == 1 else k


def dependencies(index, support):
    # The test runner can read any file staged by mutants.suite, including data fixtures.
    return dict(
        tests=signature(index["files"]),
        support=set(support),
    )


def reuse(db, key, f, fp, tests):
    hit = db.execute(
        "select doc from prior.task where id=? and fingerprint=? and done=1", (key, fp)
    ).fetchone()
    if not hit:
        return False
    import json

    old = json.loads(hit[0])
    if db.execute(
        """select 1 from prior.sample where fn=? and
            (record is null or record like '%"unverified":%') limit 1""",
        (key,),
    ).fetchone():
        return False
    # Keep results of execution and graph enumeration. Never carry an old question or test verdict.
    for field in ("question", "basis", "suggestions", "contracts", "target_key", "rules", "limits"):
        if field in f:
            old[field] = f[field]
        else:
            old.pop(field, None)
    if old.get("test_stamp") != tests:
        for field in ("mutation", "test_sources", "test_evidence"):
            old.pop(field, None)
    old["test_stamp"] = tests
    db.execute("insert into task values(?,?,?,1)", (key, fp, pack(old)))
    db.execute("insert into path select * from prior.path where fn=?", (key,))
    db.execute("insert into sample select * from prior.sample where fn=?", (key,))
    return True


def delta(c, prior):
    def targets(doc):
        keys = {f["id"]: f.get("target_key", f["id"]) for f in doc.get("functions", [])}
        return {
            (keys.get(t["id"], t["source"]), b["code"], b["reason"])
            for b in doc.get("blockers", [])
            for t in b["targets"]
        }

    a, b = targets(prior), targets(c)
    now = {f["target_key"] for f in c["functions"]}
    old = {f["target_key"] for f in prior.get("functions", [])}
    return dict(
        previous=prior.get("run"),
        previous_revision=prior.get("revision"),
        opened=sorted(b - a),
        persistent=sorted(b & a),
        cleared=sorted(e for e in a - b if e[0] in now),
        removed=sorted(old - now),
        new=sorted(now - old),
        reused=c["reused"],
        rechecked=len(now & old) - c["reused"],
    )


def priorities(blockers):
    rank = {
        "difference": 1,
        "environment": 2,
        "timeout": 2,
        "execution": 2,
        "entry": 2,
        "rule": 3,
        "path": 4,
        "flow": 4,
        "model": 4,
        "test": 5,
        "mutation": 5,
        "approval": 6,
        "pending": 0,
    }
    return sorted(blockers, key=lambda b: (rank.get(b["code"], 6), -len(b["targets"]), b["reason"]))


def overview(c, examples):
    change = c["delta"]
    rows = [
        "## 本輪進展",
        "",
        f"產品反例 {len(examples)} 筆，沿用 {change['reused']} 個目標，重驗 {change['rechecked']} 個，"
        f"新增 {len(change['new'])} 個，移出原清單 {len(change['removed'])} 個。",
        f"依目標及原因計算，新增缺口 {len(change['opened'])} 項，解除 {len(change['cleared'])} 項，"
        f"持續 {len(change['persistent'])} 項。移出範圍不算解除。[逐項比較](delta.json)",
        "",
    ]
    for record in c.get("supplements", []):
        rows.append(f"- {record['name']}　{record['state']}　{record['summary']}")
    rows.extend(["", "### 下一步", ""])
    for b in priorities(c["blockers"])[:3]:
        rows.append(f"- {b['reason']}，影響 {len(b['targets'])} 項。{b['action']}。")
    return "\n".join(rows) + "\n\n"
