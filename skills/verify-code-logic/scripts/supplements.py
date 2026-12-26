"""Execute reviewed, versioned checks. Never turn an imported pass count into a path."""

from __future__ import annotations
from pathlib import Path
import copy
from types import SimpleNamespace
from xml.etree import ElementTree
from catalog import digest, local, read, require, signature
from ledger import reconcile
from report import inputs
from changes import label
from vocabulary import view


def manifest(root, path):
    if not path:
        return {}
    path = Path(path).absolute()
    require(path.resolve() == path and not path.is_relative_to(root), "補驗清單須在專案外")
    spec = read(path)
    require(
        spec["version"] == 1
        and set(spec) <= {"version", "language", "suites", "native", "technical", "causes"},
        "補驗清單欄位或版本不符",
    )
    names = set()
    for item in [*spec.get("suites", []), *spec.get("native", [])]:
        require(item["name"].strip() and item["name"] not in names, "補驗名稱重複")
        names.add(item["name"])
    return spec


def folder_for(root, base, name):
    p = (base / name).absolute()
    require(
        p.is_dir() and p.resolve() == p and not p.is_relative_to(root) and not root.is_relative_to(p),
        "雙帳檢查須位於專案外獨立目錄",
    )
    return p


def describe(root, index, path, answers):
    spec = manifest(root, path)
    lang = view(root, spec.get("language", {}), answers)
    parts = [spec, lang]
    for suite in spec.get("suites", []):
        folder = folder_for(root, path.parent, suite["checks"])
        parts.append(inputs(root, {"revision": ""}, folder))
    for item in spec.get("native", []):
        for f in item["files"]:
            parts.append(digest(local(path.parent, f).read_bytes()))
    return spec, lang, signature(parts)


def native(item, base, index):
    # Raw reports only describe their own collector. Branch identities across runs may differ.
    require(item["revision"] == index["revision"], "原生紀錄版本不符")
    cases, covered = {}, {}
    require(item["files"], "缺少原生紀錄")
    for name, h in item["files"].items():
        raw = local(base, name).read_bytes()
        require(digest(raw) == h, "原生證據雜湊不符")
        require(b"<!DOCTYPE" not in raw.upper(), "不支援 DTD")
        try:
            tree = ElementTree.fromstring(raw)
        except ElementTree.ParseError as err:
            raise ValueError("原生 XML 格式無效") from err
        if name.lower().endswith(".trx"):
            for test in tree.findall(".//{*}UnitTestResult"):
                key = test.get("testId") or test.attrib["testName"]
                cases.setdefault(key, set()).add(test.attrib["outcome"])
        else:
            require(tree.tag == "coverage", "需要 TRX 或 Cobertura")
            prior_keys = set(covered)
            observed = {}
            for cls in tree.findall(".//class"):
                filename = cls.attrib["filename"].replace("\\", "/")
                matches = [p for p in index.get("files", {}) if filename == p or filename.endswith("/" + p)]
                require(len(matches) <= 1, "原生檔名不唯一")
                filename = matches[0] if matches else item.get("paths", {}).get(filename, filename)
                for line in cls.findall("./lines/line"):
                    if line.get("branch", "").lower() != "true":
                        continue
                    start, total = line.attrib["condition-coverage"].split("(")[-1].strip(")").split("/")
                    k = (filename, cls.get("name", ""), int(line.attrib["number"]))
                    require(k not in observed, "原生分支位置重複")
                    observed[k] = int(start), int(total)
                    old, size = covered.get(k, (0, int(total)))
                    require(size == int(total) and 0 <= int(start) <= size, "原生分支分母不一致")
                    covered[k] = max(int(start), old), size
            require(not prior_keys or observed.keys() == prior_keys, "原生分支範圍不一致")
            for i, field in enumerate(("branches-covered", "branches-valid")):
                if field in tree.attrib:
                    require(
                        sum(row[i] for row in observed.values()) == int(tree.attrib[field]),
                        "原生分支合計不一致",
                    )
    passed = sum(s == {"Passed"} for s in cases.values())
    lower = sum(v[0] for v in covered.values())
    total = sum(v[1] for v in covered.values())
    require(cases or covered, "原生報告沒有觀測")
    return dict(
        name=item["name"],
        state="SUPPLEMENTAL",
        files=item["files"],
        passed=passed,
        tests=len(cases),
        at_least=lower,
        branches=total,
        summary=f"原生測試 {passed}/{len(cases)}，分支至少 {lower}/{total}，獨立統計",
    )


def unique(funcs, name):
    keys = [k for k, f in funcs.items() if name in (k, label(f), f["target_key"])]
    require(len(keys) == 1, "補驗目標不唯一 " + name)
    return keys[0]


def execute(root, index, funcs, opts, path, spec, language, prior=None, selected=None):
    from logic import environment, diagnose
    from product import ISOLATION
    from executor import ENVIRONMENT

    previous = {x["key"]: x for x in (prior or {}).get("links", []) if x["states"] == ["MATCH"]}
    records, links, seen = [], [], set()
    for item in spec.get("native", []) if not selected else []:
        records.append(native(item, path.parent, index))
    settings = SimpleNamespace(timeout=opts["timeout"], examples=opts["examples"])
    env = None
    for suite in spec.get("suites", []):
        folder = folder_for(root, path.parent, suite["checks"])
        rules, checks, adapters = reconcile(root, index, folder)
        require(set(checks) == set(suite["targets"]), "檢查項目與雙帳映射不一致")
        env = environment() if env is None else env
        dependencies = inputs(root, index, folder)
        for name, check in checks.items():
            mapping = suite["targets"][name]
            k = unique(funcs, mapping["target"])
            f = funcs[k]
            if selected and k not in selected:
                continue
            require(
                any(
                    loc["path"] == f["path"] and f["line"] <= loc["line"] <= f["last_line"]
                    for loc in check["sources"]
                ),
                "目標不在檢查來源或函式範圍內",
            )
            identity = signature(
                [
                    dependencies,
                    name,
                    k,
                    mapping,
                    env.get("versions", {}),
                    ENVIRONMENT.get(),
                    {n: opts.get(n) for n in ("runtime", "executor", "timeout", "examples")},
                    [
                        (t, language["items"][t], language["approved"].get(t))
                        for t in mapping.get("terms", [])
                    ],
                ]
            )
            if identity in seen:
                continue
            seen.add(identity)
            terms = mapping.get("terms", [])
            require(all(term in language["items"] for term in terms), "未登錄領域詞")
            approved = all(term in language["approved"] for term in terms)
            if language["items"]:
                require(terms, "請列出檢查使用的領域詞")
            token = ISOLATION.set(opts["executor"])
            try:
                if identity in previous:
                    data = copy.deepcopy(previous[identity])
                else:
                    data = diagnose(root, index, folder, rules[check["rule"]], check, adapters, env, settings)
            finally:
                ISOLATION.reset(token)
            data.update(
                target=k,
                key=identity,
                reused=identity in previous,
                terms=terms,
                suite=suite["name"],
                cause=mapping.get("cause", label(f)),
            )
            if not approved:
                data["states"] = ["QUESTION"]
            if mapping.get("direct") and approved and data["rule"].get("basis"):
                # Only raw, identical argument/result contracts can drive direct function verification.
                from contracts import validate

                cases = [dict(args=r["args"], expect=r["expected"]) for r in data["samples"] if "actual" in r]
                if cases:
                    rule = validate(dict(text=data["rule"]["text"], cases=cases), f)
                    f["rules"].append(dict(rule, source="supplement:" + identity))
            links.append(data)
            records.append(
                dict(
                    name=suite["name"] + "/" + name,
                    state="/".join(data["states"]),
                    target=k,
                    reused=identity in previous,
                    engines={key: val.get("status") for key, val in data["engines"].items()},
                    summary=f"產品觀測 {sum('actual' in s for s in data['samples'])} 筆，對應 {label(f)}",
                )
            )
    return dict(
        records=records,
        links=links,
        versions=env.get("versions", {}) if env else {},
        linkage=[
            dict(
                target=link["target"],
                terms=link["terms"],
                suite=link["suite"],
                check=link["check"]["id"],
                rule=link["rule"]["id"],
                basis=link["rule"].get("basis"),
                sources=link["check"]["sources"],
                tests=link["check"]["tests"],
                key=link["key"],
                states=link["states"],
            )
            for link in links
        ],
    )


def integrate(data, rows, funcs):
    from assessments import ORDER

    for link in data.get("links", []):
        k = link["target"]
        row = rows[k]
        require(row.get("classification") != "declaration", "請對應到具體實作")
        row.setdefault("linked_checks", []).append(link["key"])
        for state in link["states"]:
            if state == "MATCH":
                continue
            if state == "CONFIRMED":
                for sample in link["samples"]:
                    if sample.get("reproduced") and "reason" in sample:
                        row["confirmed"].append(
                            dict(
                                **sample,
                                origin_check=link["key"],
                                cause=link["cause"],
                                checks=[dict(match=False, expected=sample["expected"])],
                            )
                        )
            area, code = {
                "CONFIRMED": ("business", "difference"),
                "QUESTION": ("business", "approval"),
                "UNVERIFIED": ("execution", "execution"),
                "GAP": ("tests", "test"),
            }[state]
            row["issues"].append(
                dict(
                    area=area,
                    code=code,
                    state=state,
                    samples=[],
                    reason=link["suite"] + "/" + link["check"]["id"] + " " + state,
                )
            )
        row["states"] = [s for s in ORDER if any(i["state"] == s for i in row["issues"])] or ["MATCH"]


def comparable(data):
    return [
        (
            x["key"],
            x["states"],
            [(v["args"], v.get("actual"), v["expected"], v.get("repeat")) for v in x["samples"]],
            {k: r["status"] for k, r in x["engines"].items()},
        )
        for x in data.get("links", [])
    ]
