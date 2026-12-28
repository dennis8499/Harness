"""Offline regressions for the paired benchmark. No API calls, Docker or quota."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from benchmark import collect, run, schedule
from evaluate import reason_key, report, sessions, summary
from fixtures import GOLD, MODELS, ROOT, candidates, digest, packet, read, save
from render import render
from replay import answers, select
from rubric import compare, expected, grade, valid_input


class Trials(unittest.TestCase):
    def test_balanced_design_and_sealed_material(self):
        tasks = candidates()
        self.assertEqual(Counter(GOLD.values()), {"FINDING": 7, "CLEAR": 4, "QUESTION": 1})
        jobs = list(schedule())
        self.assertEqual(len({r[0] for r in jobs}), 48)
        for key in GOLD:
            self.assertEqual({j[2:] for j in jobs if j[1] == key}, {(r, m) for r in (1, 2) for m in MODELS})
            order = [j[3] for j in jobs if j[1] == key]
            self.assertEqual(order[:2], order[3:1:-1])
            prompt = packet(key, tasks[key])["prompt"]
            for marker in (key, "FAULT-", "gold=", "植入缺陷", "標準答案", str(ROOT), *MODELS):
                self.assertNotIn(marker, prompt)

    def test_reservation_prevents_double_spending(self):
        job = next(schedule())
        with tempfile.TemporaryDirectory() as t, patch("benchmark.subprocess.run") as calls:
            path = Path(t)/"runs"/(job[0]+".json")
            save(path, {"status": "STARTED"})
            with self.assertRaises(FileExistsError):
                run("never", Path(t), {job[1]: {}}, {}, job)
            calls.assert_not_called()

    def test_public_output_only(self):
        events = [dict(type="thread.started", thread_id="example-thread"),
                  dict(type="item.completed", item=dict(type="agent_message", text="{}")),
                  dict(type="turn.completed", usage={"input_tokens": 5})]
        meta = collect(b"\n".join(json.dumps(x).encode() for x in events))
        self.assertEqual(meta["response"], "{}")
        self.assertNotIn("example-thread", json.dumps(meta))
        self.assertEqual(meta["usage"]["input_tokens"], 5)

    def test_out_of_range_never_runs_as_model_input(self):
        self.assertFalse(valid_input("V03", dict(n=True)))
        self.assertFalse(valid_input("H01", dict(member=1, name="\0")))
        self.assertFalse(valid_input("H03", dict(member=1, name="A!")))
        self.assertTrue(valid_input("H06", dict(member=1, name=" 　")))
        self.assertFalse(valid_input("V04", dict(length=111)))
        self.assertFalse(valid_input("V06", dict(a=5, b=1, c=0, units=-1)))
        self.assertFalse(valid_input("V06", dict(a=5, b=1, c=0, units=2, code="execute")))

    def test_one_good_probe_does_not_repair_invalid_session(self):
        answer = dict(verdict="FINDING", reason="missing", probes=[
            dict(input=dict(member=0, name="Ada"), expected=[403, 0], predicted=[]),
            dict(input=dict(member=1, name="!"), expected=[422, 0], predicted=[])])
        item = dict(key="H01", status="INVALID", response=json.dumps(answer))
        valid, invalid = select(item, candidates()["H01"])
        self.assertEqual(answers(item), answer)
        self.assertEqual(valid, answer["probes"][:1])
        self.assertEqual(len(invalid), 1)
        self.assertEqual(item["status"], "INVALID")

    def test_equal_total_wrong_destination(self):
        probe = dict(input=dict(a=5, b=2, c=9, units=3), expected=[2, 5, 9, 2], predicted=[2, 2, 12, 2])
        self.assertEqual(expected("V02", probe["input"]), probe["expected"])
        self.assertTrue(compare("V02", probe, probe["predicted"], probe["predicted"])["witnessed"])
        self.assertFalse(compare("V02", probe, probe["predicted"], probe["expected"])["witnessed"])

    def test_unsupported_business_decision(self):
        probe = dict(input=dict(length=51), expected=[], predicted=[409, 0])
        answer = dict(probes=[probe], verdict="QUESTION")
        obs = [([409, 0], [409, 0])]
        self.assertTrue(grade("V04", answer, obs, True)["hit"])
        self.assertFalse(grade("V04", dict(answer, verdict="FINDING"), obs, True)["hit"])
        self.assertFalse(grade("V04", answer, obs, False)["hit"])

    def test_correct_verdict_without_a_witness(self):
        probe = dict(input=dict(n=99), expected=[99], predicted=[99])
        answer = dict(probes=[probe], verdict="FINDING")
        self.assertFalse(grade("V03", answer, [([99], [99])], True)["hit"])

    def test_published_trial_integrity(self):
        folder = ROOT/"docs/model-quality-v7.0"
        actual = report(folder)
        self.assertEqual(actual, read(folder/"results.json"))
        self.assertEqual(len({r["thread_sha256"] for r, _ in sessions(folder)}), 48)
        self.assertEqual(sum(len(r["outcomes"]) for r in actual["rows"]), 136)
        for model, hits in zip(MODELS, (19, 22), strict=True):
            overall = actual["summary"][model]["all"]
            self.assertEqual(overall["strict"], [hits, 24])
            self.assertEqual(overall["recognized"], [14, 14])
            self.assertEqual(overall["detection"], [12, 14])
        with self.assertRaises(ValueError):
            summary(actual["rows"][:1])

    def test_missing_verdict_keeps_replay_without_a_hit(self):
        folder = ROOT/"docs/model-quality-v7.0"
        rows = read(folder/"results.json")["rows"]
        original = next(row for row in rows if row["strict"] and row["control"])
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"copy"
            shutil.copytree(folder, out)
            run = out/"runs"/f"{original['id']}.json"
            item = read(run)
            old_reason_key = reason_key(item)
            answer = item.pop("answer")
            del answer["verdict"]
            item.update(status="INVALID", response=json.dumps(answer))
            save(run, item)

            # The review and replay receipts must refer to this answer.
            review_path = out/"review.json"
            review = read(review_path)
            review[reason_key(item)] = review.pop(old_reason_key)
            save(review_path, review)
            replay_path = out/"replay"/f"{item['key']}.json"
            replay = read(replay_path)
            replay["slots"][item["id"]]["source"] = digest(item)
            save(replay_path, replay)

            expected_rows = [
                dict(row, status="INVALID", verdict=None, hit=False, strict=False)
                if row["id"] == item["id"] else row
                for row in rows
            ]
            self.assertEqual(report(out)["rows"], expected_rows)

    def test_replay_accepts_the_original_sealed_prompts(self):
        import replay
        folder = ROOT/"docs/model-quality-v7.0"
        with patch.object(sys, "argv", ["replay", "--out", str(folder)]), \
                patch.object(replay, "replay", return_value={"inputs": []}) as run, patch.object(replay, "save"):
            replay.main()
        self.assertEqual([c.args[0] for c in run.call_args_list], list(GOLD))

    def test_deterministic_observations_and_exclusions(self):
        folder = ROOT/"docs/model-quality-v7.0"
        inputs, excluded = Counter(), Counter()
        for key in GOLD:
            receipt = read(folder/"replay"/(key+".json"))
            self.assertEqual(receipt["runs"][0], receipt["runs"][1], key)
        for item, data in sessions(folder):
            good, rejected = select(item, data)
            inputs[item["model"]] += len(good)
            excluded[item["model"]] += len(rejected)
            self.assertEqual(item["status"] == "INVALID", bool(rejected))
            self.assertEqual(item["exit_code"], 0)
        self.assertEqual([inputs[m] for m in MODELS], [68, 68])
        self.assertEqual([excluded[m] for m in MODELS], [2, 4])

    def test_offline_report_preserves_json_and_escapes_html(self):
        folder = ROOT/"docs/model-quality-v7.0"
        document = render(folder)
        self.assertEqual(document, (folder/"index.html").read_bytes())
        content = document.split(b'<script id="evidence" type="application/json">', 1)[1].split(b"</script>", 1)[0]
        self.assertNotIn(b"<", content)
        self.assertNotIn(b"&", content)
        data = json.loads(content)
        self.assertEqual(data["rows"], read(folder/"results.json")["rows"])
        for name in ("inputs", "manifest", "review"):
            self.assertEqual(data[name], read(folder/(name+".json")))
        self.assertEqual(len(data["runs"]), 48)
        self.assertEqual(set(data["replay"]), set(GOLD))

    def test_changed_policy_or_status_rejected_even_for_invalid_answers(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            folder = ROOT/"docs/model-quality-v7.0"
            shutil.copyfile(folder/"inputs.json", out/"inputs.json")
            shutil.copytree(folder/"runs", out/"runs")
            manifest = read(folder/"manifest.json")
            for changed in (dict(flags=[]), dict(efforts=["high"]), dict(files={}), dict(rounds=1)):
                save(out/"manifest.json", manifest | changed)
                with self.assertRaisesRegex(ValueError, "執行設定"):
                    list(sessions(out))
            for skill in manifest["skills"]:
                save(out/"manifest.json", manifest | {"skills": manifest["skills"] | {skill: "0" * 64}})
                with self.assertRaisesRegex(ValueError, "技能版本不符"):
                    list(sessions(out))
            save(out/"manifest.json", manifest)
            path = out/"runs"/"H01-1-gpt-6-luna.json"
            data = read(path)
            for change in (dict(thread_sha256=None), dict(exit_code=1), dict(unexpected_tool=True), dict(usage=None)):
                save(path, data | change)
                with self.assertRaisesRegex(ValueError, "執行紀錄"):
                    list(sessions(out))
            save(path, data | dict(status="OK"))
            with self.assertRaisesRegex(ValueError, "合規狀態"):
                list(sessions(out))

    def test_replay_slot_must_refer_to_the_actual_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"copy"
            shutil.copytree(ROOT/"docs/model-quality-v7.0", out)
            file = out/"replay"/"V02.json"
            receipt = read(file)
            receipt["inputs"][0]["units"] += 1
            save(file, receipt)
            with self.assertRaisesRegex(ValueError, "證據與模型回覆不一致"):
                report(out)

    def test_mixed_or_reused_session_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            folder = ROOT/"docs/model-quality-v7.0"
            for name in ("inputs.json", "manifest.json"):
                shutil.copyfile(folder/name, out/name)
            shutil.copytree(folder/"runs", out/"runs")
            files = sorted((out/"runs").glob("*.json"))
            data = deepcopy(read(files[0]))
            data["thread_sha256"] = read(files[1])["thread_sha256"]
            save(files[0], data)
            with self.assertRaisesRegex(ValueError, "重複"):
                list(sessions(out))
            data["effort"] = "low"
            save(files[0], data)
            with self.assertRaisesRegex(ValueError, "推理強度"):
                list(sessions(out))


if __name__ == "__main__":
    unittest.main()
