"""Read the Harness v6 vocabulary. Task decisions never publish to the project."""

import json
import re
from catalog import digest, local, read, require, signature


def identity(item, items):
    def semantic(row):
        return {k: v for k, v in row.items() if k not in ("source", "quote")}

    parent = items[item.get("term", item["id"])]
    return digest(
        json.dumps(
            [semantic(item), semantic(parent)], ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode()
    )


def validate(rows):
    index, names = {}, {}
    for item in rows:
        k = item["id"]
        require(re.fullmatch(r"(TERM|ALIAS|TECH)-[\w.-]{1,56}", k) and k not in index, "詞彙代號無效或重複")
        require(
            isinstance(item["name"], str) and item["name"].strip() and "\n" not in item["name"], "名稱無效"
        )
        if k.startswith("TERM-"):
            require(
                item["context"].strip() and item["definition"].strip() and "term" not in item,
                "缺少上下文或定義",
            )
        elif k.startswith("TECH-"):
            require(
                item.get("owner")
                and item["role"] in ("symbol", "field", "table", "api", "dto", "state", "class", "function"),
                "技術名稱需要擁有者與角色",
            )
        else:
            require(item.get("term"), "別名沒有標準詞")
        index[k] = item
    for k, item in index.items():
        term = index[item.get("term", k)]
        if "term" in item:
            require(term["id"].startswith("TERM-"), "詞彙關聯無效")
        for name in [item["name"]] + ([item["english"]] if item.get("english") else []):
            if k.startswith("TECH-"):
                key = ("technical", item["owner"], item["role"], name)
            else:
                key = ("domain", term["context"].strip().casefold(), name.strip().casefold())
                require(
                    key[-1] not in {v.strip().casefold() for v in term.get("distinct", [])}, "不可混用的詞彙"
                )
            require(names.setdefault(key, k) == k, f"詞彙衝突 {name}")
    return index


def view(root, language, decisions):
    # A component can use its enclosing repository's approved language.
    owner = next((p for p in (root, *root.parents) if (p / ".git").exists()), root)
    path = local(root, ".harness/ubiquitous-language.json")
    if not path.exists():
        path = local(owner, ".harness/ubiquitous-language.json")
    base = read(path) if path.exists() else {"version": 6, "entries": []}
    require(base["version"] == 6, "不支援的 Harness 詞彙表版本")
    require("sample" not in base, "合成詞彙表不能當作正式核定")
    require(
        not base["entries"] or base.get("publication", {}).get("quote") == "同意更新專案詞彙表",
        "共用詞彙表缺少獨立發佈同意",
    )
    shared = validate([e["item"] for e in base["entries"]])
    for e in base["entries"]:
        approval, item = e["approval"], e["item"]
        require(
            approval["choice"] == "A"
            and approval["quote"].strip()
            and approval["revision"]
            and approval["work"]
            and approval["question"].startswith("Q-UL-" + item["id"] + "-")
            and approval["digest"] == identity(item, shared),
            "詞彙核定證據無效",
        )
    active = validate([shared[row] if isinstance(row, str) else row for row in language.get("items", [])])
    validate(list({**shared, **active}.values()))
    questions, approved = [], {}
    for k, item in active.items():
        stamp = identity(item, active)
        if k in shared and stamp == identity(shared[k], shared):
            approved[k] = "project"
            continue
        require(item.get("source") and item.get("quote", "").strip(), f"{k} 需要來源與引文")
        source = item["source"]
        if source not in ("user", "conversation"):
            text = local(root, source).read_text("utf-8-sig")
            require(item["quote"] in text, "詞彙引文與現版來源不符 " + k)
        if k.startswith("TECH-"):
            approved[k] = "technical"
            continue
        q = "Q-UL-" + k + "-" + stamp[:14]
        answer = decisions.get(q, {})
        if answer.get("choice") == "A" and answer.get("quote", "").strip():
            approved[k] = answer["quote"]
        else:
            questions.append(dict(id=q, item=item, returned=answer.get("choice") == "B"))
    reviewed = language.get("reviewed") is True and bool(active or language.get("none", "").strip())
    state = "DRAFT" if not reviewed else "WAITING_DECISION" if questions else "READY"
    return dict(
        state=state,
        base=signature(base),
        available=shared,
        items=active,
        questions=questions,
        approved=approved,
        none=language.get("none"),
        revision=signature([base, language]),
    )


def answer(root, language, updates, prior):
    before = view(root, language, prior)
    require(before["revision"] == updates["revision"], "詞彙已變更，請重新預覽")
    ids = {q["id"] for q in before["questions"]}
    require(updates["answers"] and set(updates["answers"]) <= ids, "核定題號不符")
    for a in updates["answers"].values():
        require(a["choice"] in ("A", "B") and a["quote"].strip(), "請保留決議與回覆原文")
    return {**prior, **updates["answers"]}


def markdown(v):
    lines = ["# 統一領域語言", "", v["state"], "", "| 編號 | 名稱 | 定義或對應 | 狀態 |", "|---|---|---|---|"]
    for k, row in v["items"].items():
        definition = (
            row.get("context", row.get("owner", "")) + " " + row.get("definition", row.get("term", ""))
        ).strip()
        lines.append(
            f"| {k} | {row['name']} | {definition} | {'已對齊' if k in v['approved'] else '待確認'} |"
        )
    return "\n".join(lines + ["", v.get("none") or "", ""])
