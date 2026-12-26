"""Replay previously frozen requirements in memory. Never import or edit the sample project."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"skills/harness/scripts"))
import check_feature
import handoff
from reconcile import equal, read_json, require
from report import digest, encode
from workspace import child, hash_object

CASES = {"ai-native-enterprise-template":23, "hosted-shared-modules":37,
         "modules-auto-registration":11, "standardized-response":5,
         "global-exception-handling":9}


def replay(root):
    import json
    output = []
    for name, count in CASES.items():
        work = child(root, name)
        events = [json.loads(s) for s in (work/"progress.jsonl").read_text("utf-8-sig").splitlines()]
        event = next(e for e in reversed(events) if e["event"] == "plan")
        frozen = read_json(child(work,event["frozen"]))
        data = read_json(work/"scenarios.json")
        report = frozen["report"]
        require(hash_object(frozen) == event["revision"] == data["revision"]
                and data["subject"] == report["subject"], f"{name} 版本不符")
        fixed = {k:v for r in report["checks"] if r["engine"]=="hypothesis" and r["status"]=="PASS"
                 for k,v in r["fixed"].items()}
        ledger = frozen["ledger"]
        fresh = handoff.manifest(frozen["plan"], ledger, report, event["revision"], event["pending"])
        require(equal(fresh, data) and len(data["scenarios"]) == count == len(fixed), f"{name} 情境不同")
        raw = handoff.gherkin(ledger["title"],fresh).decode()
        check_feature.check(raw, fresh)
        for item in fresh["scenarios"]:
            key = item["id"]
            require(equal(item["args"], fixed[key]["args"]) and equal(item["expect"], fixed[key]["actual"]),
                    f"{name} {key} 模型結果不同")
            # Corrupt just this CASE, even when several scenarios repeat the same words.
            before, sep, after = raw.partition("  Scenario: " + key + "　")
            corrupt = before + sep + after.replace("    When ", "    When CHANGED ", 1)
            try:
                check_feature.check(corrupt, fresh)
            except ValueError as error:
                require(key in str(error), f"{name} 變異未指向原案例")
            else:
                raise ValueError(f"{name} {key} 步驟改寫未偵出")
            output.append(dict(sample=list(CASES).index(name)+1, case=key, steps=len(item["steps"]),
                               fixed=True, compiled=True, rejected_change=True))
    return dict(cases=len(output), multistep=sum(r["steps"]>1 for r in output), results=output)


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("specs",type=Path)
    args.add_argument("--output",type=Path)
    options = args.parse_args()
    result = replay(options.specs.resolve())
    if options.output:
        options.output.write_bytes(encode(result))
    print(result["cases"], "matched frozen model outputs, compiled and rejected altered steps;",
          result["multistep"], "multi-step scenarios")
