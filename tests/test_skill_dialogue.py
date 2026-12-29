"""Offline checks for the stage titles and handoffs shown in the two skills."""
from pathlib import Path
import re
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
HARNESS = SKILLS / "harness"
LOGIC = SKILLS / "verify-code-logic"
# A quoted blank line separates paragraphs in the same handoff.
EXAMPLE = re.compile(r"^> \*\*【([^｜\n]+)｜([^｜\n]+)｜([^】\n]+)】\*\*\n(?:>\n)?((?:^> .+\n?|^>\n)+)", re.M)
OWNER = re.compile(r"我(?!的|們)|執行器(?:會|將|負責)|由執行器")


def examples(path):
    return EXAMPLE.findall(path.read_text(encoding="utf-8"))


class StageDialogue(unittest.TestCase):
    def check_transition(self, example, skill, phase):
        name, title, state, text = example
        self.assertEqual((name, title, state), (skill, phase, "進行中"))
        self.assertIn(len(re.findall("[。！？]", text)), range(2, 5), text)
        self.assertRegex(text, OWNER, "The next action needs an explicit owner.")

    def test_progress_examples_vary_the_handoff(self):
        for skill in (HARNESS, LOGIC):
            with self.subTest(skill=skill.name):
                page = skill / "SKILL.md"
                self.assertNotIn("每則都用「我會", page.read_text(encoding="utf-8"))
                pages = sorted((skill / "references/phases").glob("*.md")) if skill == HARNESS else [page]
                messages = [msg for p in pages for _, _, state, msg in examples(p) if state == "進行中"]
                # Compare the beginning of the action clause, ignoring the repeated stage title.
                starts = []
                for msg in messages:
                    match = OWNER.search(msg)
                    self.assertIsNotNone(match, msg)
                    starts.append(msg[match.start():match.start() + 3])
                for left, right in zip(starts, starts[1:]):
                    self.assertNotEqual(left, right, "Two consecutive handoffs use the same wording.")
                self.assertFalse(all("我會" in msg for msg in messages))

    def test_example_actions_skip_source_prefaces(self):
        # A changing noun after 我依 hides the repetition from the three-character check.
        preface = re.compile(r"我(?:會|將|接著|負責)|我(?:先|再)?(?:依|根據|按照|基於)")
        for skill in (HARNESS, LOGIC):
            for page in skill.rglob("*.md"):
                for _, phase, state, message in examples(page):
                    with self.subTest(page=page.name, phase=phase, state=state):
                        self.assertNotRegex(message, preface)
        # The clarification example is inline, outside the blockquoted progress messages.
        diagnostic = (LOGIC / "SKILL.md").read_text(encoding="utf-8").split("## 05 診斷交付\n", 1)[1]
        self.assertNotRegex(diagnostic, preface)

    def test_delegated_examples_separate_execution_and_interpretation(self):
        implementation, = examples(HARNESS / "references/phases/07-implementation.md")
        verification, = examples(HARNESS / "references/phases/08-verification.md")
        run = examples(LOGIC / "SKILL.md")[3]
        # Direct work is still possible. Only the delegated examples require an executor.
        self.assertRegex(implementation[-1], r"我先.*重現.*調整")
        self.assertRegex(verification[-1], r"執行器.*跑完整測試.*我.*比對")
        self.assertRegex(run[-1], r"執行器.*驗證模型.*跑收貨流程.*重跑.*我.*比對")
        for skill in (HARNESS, LOGIC):
            with self.subTest(skill=skill.name):
                instructions = (skill / "SKILL.md").read_text(encoding="utf-8")
                self.assertRegex(instructions, r"不知道操作者.*觀測與缺口")
                self.assertRegex(instructions, r"中途換人.*原操作.*新分工")

    def test_delegated_retries_keep_the_correct_actor(self):
        diagnostics = HARNESS / "references/diagnostics.md"
        retries = [m for _, _, state, m in examples(diagnostics) if state in {"受阻", "重新執行"}]
        self.assertEqual(len(retries), 2)
        for message in retries:
            self.assertRegex(message, r"執行器.*重[跑驗].*我")
            self.assertNotRegex(message, r"我[^。！？]*(?:重跑|補測|重建|重驗)")
        instructions = (LOGIC / "SKILL.md").read_text(encoding="utf-8")
        self.assertRegex(instructions, r"執行器.*產品尚未實測.*執行器補跑.*我")
        self.assertRegex(instructions, r"執行器.*乾淨副本重跑.*我.*差異")

    def test_openings_name_deliverables_for_each_endpoint(self):
        intro, = examples(HARNESS / "references/phases/01-discovery.md")
        logic = examples(LOGIC / "SKILL.md")[0]
        self.assertRegex(intro[-1], r"06.*交付.*計畫.*開發文件.*驗收情境")
        self.assertNotIn("程式變更", intro[-1])
        harness = (HARNESS / "SKILL.md").read_text(encoding="utf-8")
        self.assertRegex(harness, r"11 回顧改善.*交付.*計畫.*程式變更.*測試.*驗收證據.*回顧紀錄")
        self.assertRegex(logic[-1], r"05.*交付.*診斷報告.*重現步驟.*實測證據.*測試缺口")

    def test_results_pair_expectations_with_observations(self):
        progress = examples(LOGIC / "SKILL.md")[-1]
        for _, title, _, text in [progress, *examples(LOGIC / "references/execution.md")]:
            with self.subTest(title=title):
                self.assertRegex(text, r"(?:預期|應為)[^。]*8 件[^。]*實測[^。]*11 件")
        for phase in ("08-verification", "11-retrospective"):
            with self.subTest(phase=phase):
                transition, = examples(HARNESS / f"references/phases/{phase}.md")
                self.assertRegex(transition[-1], r"(?:預期|應拒絕)[^。]*實測")

    def test_unknown_results_stay_unverified(self):
        for skill in (HARNESS, LOGIC):
            with self.subTest(skill=skill.name):
                body = (skill / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn("預期待確認", body)
                self.assertRegex(body, r"產品觀測[^。]*(未驗證|尚未實測)")
        question, = examples(LOGIC / "references/review.md")
        self.assertIn("預期待確認", question[-1])
        self.assertRegex(question[-1], r"50 字.*拒絕.*100 字.*接受.*我.*重驗")

    def test_unresolved_business_choice_prompts_for_an_answer(self):
        diagnostic = (LOGIC / "SKILL.md").read_text(encoding="utf-8").split("## 05 診斷交付\n", 1)[1]
        self.assertRegex(diagnostic, r"使用者決定.*【Verify Code Logic｜05 診斷交付｜待確認】.*請回覆.*我.*庫存.*寫入次數")
        question, = examples(LOGIC / "references/review.md")
        self.assertEqual(question[1:3], ("05 診斷交付", "待確認"))
        self.assertIn("請確認", question[-1])

    def test_partial_observations_are_not_filled_by_calculation(self):
        body = (LOGIC / "SKILL.md").read_text(encoding="utf-8")
        self.assertRegex(body, r"實測欄.*直接觀測.*未記載.*推得.*不能當成實測")
        self.assertRegex(body, r"實測已接受 3 件入庫，庫存餘額未記載")
        self.assertRegex(body, r"推算值.*選項.*標明假設")

    def test_harness_transitions_follow_the_phase_index(self):
        index = (HARNESS / "SKILL.md").read_text(encoding="utf-8")
        phases = re.findall(r"\[(\d\d [^\]]+)\]\((references/phases/[^)]+)\)", index)
        self.assertEqual(len(phases), 11)
        for number, (phase, link) in enumerate(phases, 1):
            with self.subTest(phase=phase):
                self.assertTrue(phase.startswith(f"{number:02} "))
                page = HARNESS / link
                self.assertEqual(page.read_text(encoding="utf-8").splitlines()[0], "# " + phase)
                transition, = examples(page)
                self.check_transition(transition, "Harness", phase)

    def test_logic_transitions_follow_the_diagnostic_steps(self):
        page = LOGIC / "SKILL.md"
        steps = re.findall(r"^## (\d\d .+)$", page.read_text(encoding="utf-8"), re.M)
        self.assertEqual([s[:2] for s in steps], ["01", "02", "03", "04", "05"])
        for step, example in zip(steps, examples(page), strict=True):
            with self.subTest(step=step):
                self.check_transition(example, "Verify Code Logic", step)

    def test_harness_decisions_rework_and_endpoints(self):
        handoffs = {(title[:2], state) for path in (HARNESS / "references").glob("*.md")
                    for name, title, state, _ in examples(path) if name == "Harness"}
        self.assertTrue({("01", "待確認"), ("02", "待確認"), ("03", "重新執行"),
                         ("06", "已完成"), ("08", "受阻"), ("11", "已完成")} <= handoffs)

    def test_harness_plan_handoff_requests_a_new_instruction(self):
        handoff, = [msg for name, phase, state, msg in examples(HARNESS / "references/diagnostics.md")
                    if (name, phase, state) == ("Harness", "06 計畫審查", "已完成")]
        self.assertRegex(handoff, r"計畫書.*審查.*重跑.*尚未修改")
        self.assertIn("如要開始實作，請回覆「請開始實作」", handoff)

    def test_status_and_replay_have_their_own_unphased_handoffs(self):
        titles = {title for name, title, state, _ in examples(LOGIC / "references/execution.md")
                  if name == "Verify Code Logic" and state == "已完成"}
        self.assertTrue({"05 診斷交付", "查詢上次結果", "重放指定案例"} <= titles)


if __name__ == "__main__":
    unittest.main()
