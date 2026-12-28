"""Review complete, bounded scenarios. A checkpoint is never a verdict."""
from collections import defaultdict
import re

import delivery
import independent
import reviewing
import traceability
from reconcile import require, read_json
from workspace import child, fields, hash_object, coverage_ids, rows


def partition(plan, ledger, proofs):
    entries = traceability.index(plan, ledger)
    required = coverage_ids(plan, ledger, bool(proofs))
    require(entries.keys() == required, "覆核索引未涵蓋完整清單")
    owners = defaultdict(set)
    representatives = set(plan["summary_cases"])
    claims = rows(ledger, "claims")
    critical = {k for k,c in claims.items() if c["risk"] != "standard"}
    # Each representative owns itself. Give a multi-scenario commitment one
    # primary home, and keep its links visible from the other scenarios.
    for key in representatives:
        owners[key].add(key)
    for key, claim in claims.items():
        selected = representatives.intersection(claim["cases"])
        if not selected:  # An incomplete plan may be inspected, never accepted here.
            continue
        first = min(selected)
        owners[key].add(first)
        for ref in entries[key]["links"]:
            if ref not in representatives:
                owners[ref].add(first)
    # Propagate from the specific commitment before broader AC and REQ links.
    for kind in ("RULE","PROBE","DEC","Q","SRC","MUT","TASK","TEST","FAULT","FE","BE","DB"):
        for key,row in entries.items():
            if row["kind"] != kind:
                continue
            for types in ({"CLAIM"},{"CASE"},{"RULE","PROBE","DEC"},{"AC","REQ"}):
                targets = {g for ref in row["links"] if entries.get(ref,{}).get("kind") in types
                           for g in owners[ref]}
                if targets:
                    owners[key].update(targets)
                    break
    for key,row in entries.items():
        if row["kind"] == "FAULT" and row["value"]["claim"] in critical:
            critical.add(key)
    groups = {k:dict(items={},independent=[]) for k in sorted(representatives)}
    for key in sorted(entries):
        row = entries[key]
        targets = owners[key]
        name = next(iter(targets)) if len(targets)==1 else "SHARED-"+row["kind"]
        group = groups.setdefault(name,dict(items={},independent=[]))
        item = dict(source=row["source"],links=row["links"],value=row["value"])
        if key in proofs:
            item["receipt"] = proofs[key]
        if key=="ARCH-CASES":
            item["context"]={k:entries[k]["value"] if len(entries[k]["value"])>1 else
                             entries[entries[k]["links"][0]]["value"] for k in item["value"]}
        if row["kind"] == "CASE" and len(item["value"]) == 1:
            item["context"] = entries[row["links"][0]]["value"]
        item["digest"] = hash_object(item)
        group["items"][key] = item
        if key in critical:
            group["independent"].append(key)
    return groups


def _stored(work, events, stage, subject):
    saved = {}
    for e in events:
        if e["event"] == "review-save" and e["stage"] == stage and e["subject"] == subject:
            batch = delivery.archived(work,e["proof"])
            independent.validate(batch, stage, subject, read_json(child(work,"plan.json")), work)
            require(batch["subject"] == subject, "分批覆核版本不符")
            for key,note in batch["groups"].items():
                saved[key] = dict(note=note,by=batch["by"],mode=batch["mode"],reason=batch.get("reason"),
                                  subject=subject,proof=e["proof"])
        elif e["event"] == stage and e.get("subject",e.get("revision")) == subject:
            record = delivery.archived(work,e["proof"])
            if record.get("grouped"):
                if record.get("verdict") == "PASS":
                    independent.confirm(work, record, stage, subject, read_json(child(work,"plan.json")))
                    saved.update(record["group_reviews"])
    return saved


def _inherit(work, events, first, frozen, groups):
    previous = delivery.last(events[:events.index(first)],"plan")
    if not previous or previous["revision"] == first["revision"]:
        return {}
    prior_events = events[events.index(previous):events.index(first)]
    prior = _stored(work,prior_events,"plan-review",previous["revision"])
    if not prior:
        return {}
    old = delivery.archived(work,previous["frozen"])
    changes = traceability.difference(old,frozen["plan"],frozen["ledger"])
    # A global constraint, model, source file, verifier or baseline change
    # invalidates evidence even when the visible identifiers stayed the same.
    def external(f):
        indexed = {"plan.json","ledger.json","development-spec.md","verification/results.json",
                   "verification/counterexamples.json","verification/scenarios.json","verification/scenarios.feature"}
        inputs = {k:v for k,v in f["input_hashes"].items() if k not in indexed}
        sources = {k:v for k,v in f["report"]["inputs"].items() if k.startswith("source/")}
        return inputs,sources,f["report"]["versions"]
    if (changes["global_fields"] or external(old)!=external(frozen)
            or old["base"]!=frozen["base"] or old["guards"]!=frozen["guards"]):
        return {}
    affected = {k for ids in changes["affected"].values() for k in ids}
    direct = set(changes["added"]+changes["edited"]+changes["removed"])
    affected.update(direct)
    for item in (old,frozen):
        for key,entry in traceability.index(item["plan"],item["ledger"]).items():
            if key in direct:
                affected.update(entry["links"])
    def results(f):
        return {(r["id"],r["engine"]):r for r in f["report"]["checks"]}
    before,after = results(old),results(frozen)
    changed = {k for k in before.keys()|after.keys() if before.get(k)!=after.get(k)}
    if changed:
        entries = traceability.index(frozen["plan"],frozen["ledger"])
        if any(k not in entries for k,_ in changed):
            return {}
        affected.update(traceability.affected(entries,{k for k,_ in changed}))
    inherited = {}
    for key,g in groups.items():
        if key not in prior or g["independent"] or affected.intersection(g["items"]):
            continue
        if any(affected.intersection(v["links"]) for v in g["items"].values()):
            continue
        row = prior[key]
        if row["note"]["evidence"] == evidence(g):
            inherited[key] = dict(row, reused_from=previous["revision"],
                                  basis="普通情境的來源、關聯及證據一致，未受修訂影響")
    return inherited


def evidence(group):
    return {key:item["digest"] for key,item in group["items"].items()}


def load(work, events, stage, subject, proofs):
    first = delivery.last(events,"plan")
    frozen = delivery.archived(work,first["frozen"])
    require(hash_object(frozen)==first["revision"],"覆核版本已變動")
    groups = partition(frozen["plan"],frozen["ledger"],proofs)
    saved = _stored(work,events[events.index(first):],stage,subject)
    if stage=="plan-review":
        require(first["revision"]==subject,"審查版本不符")
        saved = _inherit(work,events,first,frozen,groups) | saved
    return groups,saved


def _validate(groups, saved, implementation):
    errors = []
    seen = set()
    names = [k for group in groups.values() for k in group["items"]]
    remove_ids = re.compile("|".join(map(re.escape,sorted(names+list(groups),key=len,reverse=True))))

    def judgment(value, key):
        reviewing._reason(value,key)
        pattern = remove_ids.sub("", "".join(value.split())).strip(" -：:。").casefold()
        reviewing._reason(pattern,key)
        require(pattern not in seen,f"{key} 缺少獨立判斷或重複使用樣板")
        seen.add(pattern)

    for key, record in saved.items():
        try:
            require(key in groups,f"未知的情境 {key}")
            group, note = groups[key], record["note"]
            allowed={"judgment","evidence","independent"} | ({"claims"} if implementation else set())
            require(isinstance(note,dict) and not note.keys()-allowed,f"{key} 需要有效的覆核資料")
            judgment(note.get("judgment"),key)
            supplied = note.get("evidence",{})
            expected = evidence(group)
            require(isinstance(supplied,dict),f"{key} 證據格式錯誤")
            bad = sorted(k for k in supplied.keys() | expected.keys() if supplied.get(k)!=expected.get(k)
                         or k not in expected)
            if bad:
                errors.append(f"{key} 缺漏或變動的引文 {bad}")
            separate = note.get("independent",{})
            require(isinstance(separate,dict) and set(separate)==set(group["independent"]),
                    f"{key} 須獨立判斷 {group['independent']}")
            for name,value in separate.items():
                judgment(value,name)
            if implementation:
                claims = {k for k in group["items"] if k.startswith("CLAIM-")}
                detail = note.get("claims",{})
                require(isinstance(detail,dict) and detail.keys()==claims,f"{key} 缺少承諾實作及斷言")
                for claim, entry in detail.items():
                    for field in ("assertions","implementation"):
                        reviewing._reason(entry.get(field),claim+" "+field)
        except (ValueError,TypeError,AttributeError) as exc:
            errors.append(str(exc))
    return errors


def progress(groups,saved):
    pending = [k for k in groups if k not in saved]
    return dict(total=len(groups),completed=len(saved),remaining=len(pending),
                reused=sum("reused_from" in r for r in saved.values()),
                ids=sum(len(g["items"]) for g in groups.values()),
                covered=sum(len(groups[k]["items"]) for k in saved),next_batch=pending[:5],
                last_saved=next((k for k in reversed(saved) if "reused_from" not in saved[k]),None))


def action(work,status,args):
    stage = status["phase"]
    require(stage in ("plan-review","implementation-review") and status["state"]!="READY",
            "目前沒有待審版本")
    implementation = stage=="implementation-review"
    subject = status["review_subject"] if implementation else status["revision"]
    events = delivery.journal(work)
    first = delivery.last(events,"plan")
    require(first["revision"]==status["revision"],"覆核期間版本變動")
    checks = rows(delivery.archived(work,first["frozen"])["plan"],"checks")
    proofs = delivery.review_proofs(events[events.index(first):],status.get("subject"),checks) if implementation else {}
    groups,saved = load(work,events,stage,subject,proofs)
    out = dict(work=work.name,phase=stage,subject=subject,state="DRAFT",
               revision=first["revision"],can_begin=False,review_progress=progress(groups,saved),
               open_findings=delivery.open_findings(work,events,stage))
    frozen = delivery.archived(work, first["frozen"])
    out.update(independent.template(stage, subject, frozen["plan"], frozen["ledger"]))
    if args.command=="review-template":
        key = getattr(args,"group",None)
        if key:
            require(key in groups, "未知的情境")
            group = groups[key]
            draft = dict(judgment="",evidence=evidence(group),independent=dict.fromkeys(group["independent"],""))
            if implementation:
                draft["claims"]={k:dict(assertions="",implementation="") for k in group["items"]
                                 if k.startswith("CLAIM-")}
                out["test_protection"]=status.get("test_protection",{})
            out.update(group=dict(id=key,**group),saved=saved.get(key),
                       template=dict(subject=subject,by="",mode="independent",delegation=out["delegation"],groups={key:draft}))
        else:
            out["groups"] = {k:dict(count=len(g["items"]),independent=g["independent"],
                                state="reused" if "reused_from" in saved.get(k,{}) else
                                "saved" if k in saved else "pending") for k,g in groups.items()}
        return out
    if getattr(args,"file",None):
        batch = read_json(child(work,args.file))
        require(isinstance(batch,dict),"覆核批次須為 JSON 物件")
        fields(batch,"subject","by","mode")
        require(batch["subject"]==subject and batch["mode"] in ("self","independent"),
                "分批覆核版本或方式不符")
        independent.validate(batch, stage, subject, frozen["plan"], work)
        require(isinstance(batch.get("groups"),dict) and batch["groups"]
                and not batch.keys()-{"subject","by","mode","reason","groups","delegation","signature"},
                "分批只保存判斷，不可省略群組或夾帶正式結論")
        saved.update({k:dict(note=v) for k,v in batch["groups"].items()})
    errors = _validate(groups,saved,implementation)
    if args.command=="review-save":
        require(getattr(args,"file",None) and not errors,"、".join(errors) or "缺少批次")
        link = delivery.archive(work,"reviews",batch)
        delivery.append(work,events,"review-save",stage=stage,subject=subject,proof=link)
        out.update(state="SAVED",proof=link)
    else:
        missing = sorted(groups.keys()-saved.keys())
        blocking = [k for k,v in out["open_findings"].items() if reviewing.blocking(v)]
        out.update(missing=missing,errors=errors,blocking=blocking,
                   reused=sorted(k for k,v in saved.items() if "reused_from" in v),
                   state="BLOCKED" if missing or errors or blocking else "CHECKED")
    out["review_progress"] = progress(groups,saved)
    return out


def assemble(work, events, stage, data, proofs, required):
    require(data.get("coverage") is None and "group_reviews" not in data,
            "分組覆核只能引用已保存的批次")
    groups,saved = load(work,events,stage,data["subject"],proofs)
    errors = _validate(groups,saved,stage=="implementation-review")
    missing = sorted(groups.keys()-saved.keys())
    require(not missing and not errors, f"待覆核 {missing} "+ "、".join(errors))
    require(data["mode"]!="independent" or all(r["mode"]=="independent" for r in saved.values()),
            "含自審批次，不可宣稱全數獨立審查")
    data["group_reviews"] = saved
    data["coverage"] = {}
    for name,g in groups.items():
        note = saved[name]["note"]
        for key,item in g["items"].items():
            entry = dict(group=name,evidence={k:v for k,v in item.items() if k!="value" and k!="context"})
            if key in note.get("independent",{}):
                entry["judgment"] = note["independent"][key]
            if stage=="implementation-review" and key.startswith("CLAIM-"):
                for field in ("assertions","implementation"):
                    entry[field] = note["claims"][key][field]
            data["coverage"][key] = entry
    require(data["coverage"].keys()==required,"群組未涵蓋所有必要項目")
