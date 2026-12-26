"""Parse and compile a generated feature without loading the target project's code."""
import json
import sys

from gherkin.parser import Parser
from gherkin.pickles.compiler import Compiler


def check(feature, data):
    if not feature.startswith(f"# revision {data['revision']}\n"):
        raise ValueError("Gherkin 版本不符")
    document = Parser().parse(feature)
    tokens = {step["id"]:step["keyword"].strip() for node in document["feature"]["children"]
              for step in node["scenario"]["steps"]}
    items = Compiler().compile(dict(document, uri="scenarios.feature"))
    for scenario, case in zip(items, data["scenarios"], strict=True):
        if scenario["name"] != case["id"] + "　" + " ".join(case["title"].splitlines()).strip():
            raise ValueError(f"{case['id']} Gherkin 標題不符")
        tags = [t["name"] for t in scenario["tags"]]
        names = [*case["terms"], *case["req"], case["ac"], *case["claims"], *case["rules"], *case["probes"], *case["decisions"], case["id"]]
        if "manual" in case:
            names.append("manual")
        if case["pending"]:
            names.append("pending")
        if case.get("exclusion"):
            names.append(case["exclusion"]["category"])
        if tags != ["@" + name for name in names]:
            raise ValueError(f"{case['id']} Gherkin 標籤錯誤")
        steps = [s["text"] for s in scenario["steps"]]
        def clean(value):
            return " ".join(value.splitlines()).strip()

        expected = [clean(case["given"])]
        for key, prefix in (("args", "輸入 JSON "), ("before", "舊版觀測 JSON ")):
            if key in case:
                expected.append(prefix + json.dumps(case[key], ensure_ascii=False, separators=(",", ":")))
        actions = case.get("steps") or [case["when"]]
        keywords = ["Given"] + ["And"] * (len(expected) - 1) + ["When"]
        expected.extend(map(clean, actions))
        if actions[-1] != case["when"]:
            expected.append("操作條件 " + clean(case["when"]))
        keywords.extend(["And"] * (len(expected) - len(keywords)) + ["Then"])
        expected.append(clean(case["then"]))
        if "expect" in case:
            expected.append("預期 JSON " + json.dumps(case["expect"], ensure_ascii=False, separators=(",", ":")))
        for key in case["claims"]:
            expected.append("禁止 " + key + " " + clean(data["claims"][key]["forbidden"]))
        if "manual" in case:
            expected.append("人工觀測 " + clean(case["manual"]))
        if case.get("exclusion"):
            expected.append("未驗證條件 " + clean(case["exclusion"]["reason"]))
        keywords.extend(["And"] * (len(expected) - len(keywords)))
        if steps != expected or [tokens[s["astNodeIds"][0]] for s in scenario["steps"]] != keywords:
            raise ValueError(f"{case['id']} Gherkin 步驟與交接資料不符")


if __name__ == "__main__":
    check(**json.load(sys.stdin))
