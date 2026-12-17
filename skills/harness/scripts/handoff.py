"""Render three views from one ordered set of typed, versioned scenarios."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

from reconcile import scenarios, require
from report import cell, encode


def literal(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def line(value):
    return " ".join(value.splitlines()).strip()


def manifest(plan, ledger, report, revision, pending):
    items = []
    for ac in ledger["acceptance"]:
        for case in scenarios(ac):
            name = case["id"]
            item = dict(id=name, req=ac["req"], ac=ac["id"], risk=case["risk"],
                        title=case.get("title", "檢查風險「" + case["risk"] + "」"),
                        role=ac.get("role", "manual"), basis=ac["basis"],
                        pending=ac["id"] in pending,
                        tasks=[t["id"] for t in plan["tasks"] if ac["id"] in t["ac"]],
                        checks=[c["id"] for c in plan["checks"] if name in c["cases"]],
                        detects=[r["id"] for r in report["checks"] if name in r.get("killed_by", [])])
            item["tests"] = {c["id"]: c["case_tests"][name] for c in plan["checks"]
                             if c["kind"] == "auto" and name in c["cases"]}
            for key in ("given", "when", "then"):
                item[key] = case.get(key, ac[key])
            if "manual" in ac:
                item["manual"] = ac["manual"]
                if "before" in ac:
                    item["before"] = ac["before"]
            else:
                for key in ("args", "expect", "before"):
                    if key in case:
                        item[key] = case[key]
            if plan["version"] == 3:
                from development import items as designs
                item["development"] = [i["id"] for _, i in designs(ledger) if ac["id"] in i.get("ac", [])]
            items.append(item)
    return dict(version=plan["version"], revision=revision, subject=report["subject"], scenarios=items)


def gherkin(title, data):
    lines = [f"# revision {data['revision']}", f"Feature: {line(title)}"]
    for item in data["scenarios"]:
        tags = [*item["req"], item["ac"], item["id"]]
        if "manual" in item:
            tags.append("manual")
        if item["pending"]:
            tags.append("pending")
        lines += ["", "  " + " ".join("@" + tag for tag in tags),
                  f"  Scenario: {item['id']}　{line(item['title'])}",
                  f"    Given {line(item['given'])}"]
        if "args" in item:
            lines.append(f"    And 輸入 JSON {literal(item['args'])}")
        if "before" in item:
            lines.append(f"    And 舊版觀測 JSON {literal(item['before'])}")
        lines += [f"    When {line(item['when'])}", f"    Then {line(item['then'])}"]
        if "expect" in item:
            lines.append(f"    And 預期 JSON {literal(item['expect'])}")
    return ("\n".join(lines) + "\n").encode()


def artifacts(ledger, data):
    return {"scenarios.json": encode(data), "scenarios.feature": gherkin(ledger["title"], data)}


def check_feature(work, feature, data):
    """Check the actual bytes before publication. Status only compares saved bytes."""
    venv = work.parents[2] / ".verify-requirements" / ".venv"
    python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not (venv / ".verify-requirements-v1").is_file() or not python.is_file():
        python = sys.executable
    program = Path(__file__).with_name("check_feature.py")
    result = subprocess.run([python, "-I", "-B", "-X", "utf8", program],
                            input=encode(dict(feature=feature.decode(), data=data)),
                            capture_output=True, timeout=30)
    require(result.returncode == 0, "Gherkin 驗證失敗，請核對情境或重跑 bootstrap.py --setup-only。"
            + result.stderr.decode("utf8", "replace")[-600:])


def tables(plan, data, baselines, request=None):
    lines = ["", "### 原話逐段對照", "", "| 來源 | 原文 | 對應需求、排除決議或待決問題 |",
             "|---|---|---|"]
    from intake import locate
    labels = locate(request, plan["source_map"]) if request else None
    for row in plan["source_map"]:
        target = ", ".join(row["req"]) if "req" in row else row.get("excluded", row.get("question"))
        position = " · " + cell(next(labels)) if labels else ""
        lines.append(f"| {row['id']}{position} | {cell(row['quote'])} | {cell(target)} |")
    lines += ["", "### 開工基準", ""]
    for repo, info in baselines.items():
        details = info["summary"]
        if info.get("revision"):
            details += f"　版本 `{info['revision']}`"
            spec = next(r["baseline"] for r in plan["repos"] if r["id"] == repo)
            path = spec["file"] if info["kind"] == "record" else f"evidence/{info['sha256']}.json"
            details += f"　[基準證據](<{path}>)"
        lines.append(f"- {repo} · {info['kind']}　{details}")
    lines += ["", "### BDD／TDD 情境", "",
              "[結構化算例](scenarios.json) · [Gherkin](scenarios.feature)", "",
              "| CASE | 需求／AC | 風險與情境 | 輸入 JSON | 預期 JSON／觀測 | 能辨認的錯誤 | 任務 | 產品檢查 |",
              "|---|---|---|---|---|---|---|---|"]
    for item in data["scenarios"]:
        actual = literal(item["args"]) if "args" in item else "人工"
        expected = literal(item["expect"]) if "expect" in item else item["manual"]
        if item["pending"]:
            expected += "（待實測）"
        scenario = " ／ ".join(item[k] for k in ("risk", "given", "when", "then"))
        row = [item["id"], ", ".join([*item["req"], item["ac"]]), scenario, actual, expected,
               ", ".join(item["detects"]) or "—", ", ".join(item["tasks"]), ", ".join(item["checks"])]
        lines.append("| " + " | ".join(map(cell, row)) + " |")
    return lines
