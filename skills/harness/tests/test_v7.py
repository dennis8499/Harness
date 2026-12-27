"""Seven release regressions. All dispatch records are local synthetic fixtures."""
import unittest
from unittest.mock import patch

import test_workflow as tw
import challenges
import check_feature
import intake
import gate
import independent
import product_results
import test_protection
import verify
from review_fixtures import dispatch


class ReviewEffort(unittest.TestCase):
    def validate(self, selection, effort, **changes):
        record = dispatch("snapshot", "fixture")
        record.update(selection=selection, model="gpt-6-luna", effort=effort)
        record.update(changes)
        data = dict(by="fixture", mode="independent", subject="snapshot", delegation=record)
        independent.validate(data, "plan-review", "snapshot", dict(authors=["creator"]))

    def test_known_efforts_with_selected_and_inherited_models(self):
        for selection in ("selected", "host_default"):
            for effort in ("low", "medium", "high", "xhigh", "max"):
                with self.subTest(selection=selection, effort=effort):
                    self.validate(selection, effort)
            for effort in ("unlisted", "", None):
                with self.subTest(selection=selection, effort=effort), self.assertRaises(ValueError):
                    self.validate(selection, effort)

    def test_max_preserves_delegation_requirements(self):
        for fallback in ("host_default", "unknown"):
            self.validate("host_default", fallback)
            with self.assertRaises(ValueError):
                self.validate("selected", fallback)
            with self.assertRaises(ValueError):
                self.validate("selected", "max", model=fallback)
        with self.assertRaisesRegex(ValueError, "限制"):
            self.validate("host_default", "max", limitation="")
        for changes in (dict(agent_id="creator"), dict(subject="stale"),
                        dict(stage="implementation-review"), dict(dispatch_id="")):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.validate("selected", "max", **changes)


class Contract(unittest.TestCase):
    def setUp(self):
        f = self.f = tw.Case()
        f.setUp()
        self.addCleanup(f.doCleanups)

    def test_max_plan_and_implementation_receipts(self):
        f = self.f
        info = f.prepare()
        plan = dispatch(info["revision"], "isolated fixture")
        plan.update(selection="selected", model="gpt-6-luna", effort="max", limitation="")
        self.assertEqual(f.review(info, delegation=plan)["state"], "READY")
        self.assertIn("gpt-6-luna / max", (f.work/"PLAN.md").read_text("utf8"))
        f.op("authorize", revision=info["revision"], source="reply", quote="請實作")
        f.op("begin", revision=info["revision"])
        f.code()
        result = f.op("test", only=None)
        impl = dispatch(result["review_subject"], "isolated fixture", True)
        impl.update(model="gpt-6.3-astra", effort="max")
        self.assertEqual(f.review(result, True, delegation=impl)["phase"], "acceptance")
        self.assertEqual(f.op("accept")["state"], "ACCEPTED")
        self.assertEqual(f.op("gate", target="accept")["verdict"], "PASS")

    def test_nullable_is_not_a_question_or_permission(self):
        for example in ("`請開始實作` 是開工口令範例，尚未授權。", "`please fix` is an example of a fix request."):
            with self.assertRaises(ValueError):
                intake.implementation_instruction(self.f.work, "reply", example)
        request = "請修正 `x?.value` 的取值"
        self.assertEqual(intake.implementation_instruction(self.f.work, "reply", request), request)
        code = "\n```cs\npublic T? Get(string? key) => default;\n```"
        quote = "請開始實作" + code
        self.assertEqual(intake.implementation_instruction(self.f.work, "reply", quote), quote)
        for allowed in ("請依規格實作修改", "已切換到執行模式，請幫我開始實作 Harness 7.0"):
            self.assertEqual(intake.implementation_instruction(self.f.work, "reply", allowed), allowed)
        for invalid in ("請修正 `草稿`", "請修正 `規格`", "請修正 `PLAN.md`", "請修正 `需求規格`", "請修正`計畫書`", "請`修正`", quote + "\n要先確認嗎？", code.replace("public", "請開始實作"), quote + "\n請勿實作"):
            with self.assertRaises(ValueError):
                intake.implementation_instruction(self.f.work, "reply", invalid)

    def test_estimates_and_discussion_do_not_authorize_work(self):
        for prefix in ("", "已切換到執行模式，", "$harness 已切換到執行模式，"):
            for request in ("請依規格估算實作工時", "請依照需求評估實作成本", "請根據需求分析重構風險",
                            "請按照需求討論實作方式", "請依規格評估需求後進行實作"):
                with self.subTest(prefix=prefix, request=request), self.assertRaises(ValueError):
                    intake.implementation_instruction(self.f.work, "reply", prefix + request)
            for request in ("請依這版計畫進行實作", "請根據上面兩項建議修正程式", "請實作成本估算功能"):
                quote = prefix + request
                self.assertEqual(intake.implementation_instruction(self.f.work, "reply", quote), quote)

    def test_discussion_of_implementation_is_not_a_grant(self):
        for prefix in ("請", "已切換到執行模式，請", "請使用 @skills/harness/ "):
            for request in ("針對需求實作方式進行討論", "針對這個問題修復所需的工時進行估算",
                            "針對這份設計實作方式提出建議", "針對本次需求實作成本做個評估",
                            "針對這個問題修正前後的差異進行分析", "針對需求實作方式進行討論並說明原因"):
                with self.subTest(prefix=prefix, request=request), self.assertRaises(ValueError):
                    intake.implementation_instruction(self.f.work, "reply", prefix + request)

    def test_reference_is_data_and_action_must_be_prose(self):
        for quote in ("請根據 `PLAN.md` 實作", "請依照附件實作", "請使用 `@skills/harness/` 實作",
                      "請依照 `docs/需求.md` 進行實作", "請依照下列步驟修正", "請針對需求實作成本估算功能"):
            with self.subTest(quote=quote):
                self.assertEqual(intake.implementation_instruction(self.f.work, "reply", quote), quote)
        for quote in ("請根據 `PLAN.md` `實作`", "請使用 `@skills/harness-old/` 實作",
                      "請依照附件評估實作成本", "請根據 `PLAN.md` 實作嗎？", "請修正 `PLAN.md`"):
            with self.subTest(quote=quote), self.assertRaises(ValueError):
                intake.implementation_instruction(self.f.work, "reply", quote)

    def test_csharp_expression_body_includes_terminator(self):
        source = """class Tests {
    [Fact] public void First() => Assert.True(ok);
    [Fact] public void Second() => Assert.True(ok);
    public void Other() => Assert.False(ok);
}"""
        for quote in ("Assert.True(ok);", "Assert.True(ok)"):
            self.assertEqual(challenges.locate(source, "case", "A.cs", quote, "Second"), 3)
        with self.assertRaises(ValueError):
            challenges.locate(source, "case", "A.cs", "Assert.False(ok);", "Second")

    def test_shouldly_loss_among_other_assertions(self):
        src = b'public void A() { Assert.True(ok); value.ShouldBe(3); }'
        inv = test_protection.inventory("aTests.cs", src)
        self.assertEqual(len(inv["assertions"]), 2)
        self.assertNotEqual(inv, test_protection.inventory("aTests.cs", src.replace(b"3", b"4")))

    def test_gherkin_before_architecture(self):
        f = self.f
        f.plan.pop("architecture")
        f.ledger.pop("development")
        f.ledger.pop("design")
        f.plan.update(tasks=[], checks=[])
        f.ledger["acceptance"][0]["examples"][0]["steps"] = ["送出請求", "確認餘額"]
        tw.write(f.work/"plan.json", tw.encode(f.plan))
        tw.write(f.v/"ledger.json", tw.encode(f.ledger))
        report, document = tw.generate(f.work, 90)
        tw.publish(f.work, report, document)
        self.assertEqual(report["status"], "UNVERIFIED")
        self.assertFalse((f.work/"PLAN.md").exists())
        data = tw.read_json(f.v/"scenarios.json")
        feature = (f.v/"scenarios.feature").read_text("utf8")
        self.assertIn("送出請求", feature)
        self.assertIn(f.ledger["claims"][0]["forbidden"], feature)
        check_feature.check(feature, data)
        for changed in (feature.replace("送出請求", "刪除請求"), feature.replace("Then ", "Given ", 1)):
            with self.assertRaises(ValueError):
                check_feature.check(changed, data)
        from verify import existing
        existing(f.work)
        (f.v/"scenarios.feature").write_text(feature + "# stale", encoding="utf8")
        with self.assertRaises(ValueError):
            existing(f.work)

    def test_edit_and_review_boundaries(self):
        f = self.f
        self.assertEqual(f.plan["version"], 7)
        self.assertFalse(f.op("preflight", task="TASK-1", path=["stock.py"])["can_edit"])
        info = f.prepare()
        with self.assertRaisesRegex(ValueError, "獨立"):
            f.review(info, mode="self")
        with self.assertRaisesRegex(ValueError, "派工"):
            f.review(info, delegation={})
        f.review(info)
        self.assertFalse(f.op("preflight", task="TASK-1", path=["stock.py"])["can_edit"])
        f.op("authorize", revision=info["revision"], source="reply", quote="請開始實作")
        f.op("begin", revision=info["revision"])
        self.assertTrue(f.op("preflight", task="TASK-1", path=["stock.py"])["can_edit"])
        self.assertFalse(f.op("preflight", task="TASK-1", path=["other.py"])["can_edit"])
        (f.root/"test_stock.py").write_text(tw.TEST_SOURCE, encoding="utf8")
        self.assertNotEqual(f.op("test", only=None, stage="red")["state"], "RECORDED")
        (f.root/"stock.py").write_text(tw.PRODUCT, encoding="utf8")
        self.assertNotEqual(f.op("test", only=None)["phase"], "implementation-review")
        self.assertNotEqual(f.op("gate", target="verify")["exit_code"], 0)

    def test_real_mtp_assertion_only(self):
        folder = self.f.root
        trx = folder/"one.trx"
        xml = ('<TestRun><Results><UnitTestResult testName="A" outcome="Failed"><Output>'
               '<ErrorInfo><Message>Shouldly.ShouldAssertException : wrong value</Message></ErrorInfo>'
               '</Output></UnitTestResult></Results><ResultSummary outcome="Failed">'
               '<Counters total="1" passed="0" failed="1"/></ResultSummary></TestRun>')
        trx.write_text(xml, encoding="utf8")
        check = dict(report="trx", runner="mtp", case_tests={"CASE-1":["A"]})
        def detected(c):
            return product_results.detected(c, folder, "", {"exit":2}, dict(test="A", message="wrong value"))
        self.assertTrue(detected(check))
        self.assertFalse(detected(dict(check, runner="vstest")))
        for broken in (xml.replace("Shouldly.ShouldAssertException", "System.Exception"),
                       xml.replace('failed="1"', 'failed="0"')):
            trx.write_text(broken, encoding="utf8")
            self.assertFalse(detected(check))

    def test_exclusion_lifecycle_and_observed_failure(self):
        f = self.f
        ac = dict(id="AC-UI", req=["REQ-1"], case_id="CASE-UI", given="調撥完成", when="查看倉庫實機",
                  then="畫面顯示正確", basis="附加顯示", manual="實機可讀性", risk="顯示",
                  after_implementation=True, transfer=False, no_fields="不新增欄位",
                  exclusion=dict(category="ui", reason="需要現場終端機"))
        f.ledger["acceptance"].append(ac)
        f.ledger["claims"].append(dict(id="CLAIM-UI", ac=ac["id"], req=ac["req"], cases=["CASE-UI"],
                  when=ac["when"], then=ac["then"], forbidden="重疊", method=ac["manual"], risk="standard"))
        f.ledger["rules"][0]["claims"].append("CLAIM-UI")
        design = f.ledger["development"]["backend"][0]
        design["ac"].append(ac["id"])
        design["bindings"]["response"].append("CLAIM-UI")
        f.plan["summary_cases"].append("CASE-UI")
        f.plan["architecture"]["relationships"][0]["claims"].append("CLAIM-UI")
        task = f.plan["tasks"][0]
        task["claims"].append("CLAIM-UI")
        task["ac"].append(ac["id"])
        f.plan["checks"].append(dict(id="TEST-UI", repo="app", kind="human", ac=["AC-UI"],
            cases=["CASE-UI"], method=ac["manual"], threshold="可讀", evidence="照片",
            assertions=[dict(claims=["CLAIM-UI"], tests=["CASE-UI"], observe="可讀")]))
        f.start()
        self.assertIn("@manual @pending @ui", (f.work/"scenarios.feature").read_text("utf8"))
        f.code()
        info = f.op("test", only=None)
        self.assertEqual(info["phase"], "implementation-review", info.get("tdd"))
        self.assertEqual(f.op("gate",target="accept")["exit_code"], 2)
        with self.assertRaisesRegex(ValueError,"獨立"):
            f.review(info, True, mode="self")
        with self.assertRaisesRegex(ValueError,"逐例"):
            f.review(info, True, case_review={})
        f.review(info, True)
        self.assertEqual(f.op("accept")["state"], "ACCEPTED")
        tw.write(f.work/"retrospective.md", b"UI pending")
        self.assertEqual(f.op("retro")["state"], "COMPLETE")
        for data in [f.op("gate", target="complete"), f.op("summary"), f.op("trace", write=True)]:
            self.assertEqual(data["verdict"], "PASS_WITH_EXCLUSIONS", data.get("reasons"))
            self.assertEqual(data["message"], "可驗證範圍通過，另有 1 項未驗證")
            self.assertEqual(data["exclusions"][0]["case"], "CASE-UI")
        self.assertFalse(f.op("trace")["claims"]["CLAIM-UI"]["verified"])
        tw.write(f.work/"note.txt", b"overlap")
        record = dict(id="TEST-UI", by="operator", file="note.txt", subject=info["subject"], result="FAILED",
                      sha256=tw.file_hash(f.work/"note.txt"), observations=[
                          dict(claim="CLAIM-UI", case="CASE-UI", observed="重疊", result="FAILED")])
        tw.write(f.work/"manual.json", tw.encode(record))
        self.assertEqual(f.op("observe", file="manual.json")["state"], "FAILED")
        self.assertEqual(f.op("gate",target="complete")["exit_code"], 1)

    def test_replan_uses_only_unchanged_initial_proof(self):
        f = self.f
        f.start()
        f.code()
        tested = f.op("test", only=None)
        self.assertFalse(tested["tdd"]["gaps"])
        f.plan["risks"] += " 再查組態檔"
        f.ledger["sources"].append("../../../stock.py")
        info = f.prepare()
        f.review(info)
        f.op("authorize",revision=info["revision"],source="reply",quote="請開始實作")
        f.op("begin",revision=info["revision"])
        self.assertTrue(f.op("test", only=None)["tdd"]["gaps"])
        f.op("test", only=None, stage="green")
        new = f.op("test", only=None)
        self.assertEqual(new["tdd"]["checks"]["TEST-1"]["initial_revision"], tested["revision"])
        self.assertEqual(new["phase"], "implementation-review")

    def test_replan_existing_design_retains_original_failure_only(self):
        f = self.f
        path = f.root/"stock.py"
        path.write_bytes((tw.ROOT/"assets/stock.stub.txt").read_bytes())
        f.ledger["development"]["backend"][0]["mode"] = "change"
        f.plan.pop("red_scaffolds")
        f.ledger["sources"].append("../../../stock.py")
        f.start()
        tests = f.root/"test_stock.py"
        tests.write_text(tw.TEST_SOURCE, encoding="utf8")
        self.assertEqual(f.op("test", only=None, stage="red")["state"], "RECORDED")
        path.write_text(tw.PRODUCT, encoding="utf8")
        f.op("test", only=None, stage="green")
        tested = f.op("test", only=None)
        self.assertEqual(tested["phase"], "implementation-review")
        f.plan["risks"] += " 再查組態檔"
        info = f.prepare()
        f.review(info)
        f.op("authorize",revision=info["revision"],source="reply",quote="請開始實作")
        f.op("begin",revision=info["revision"])
        f.op("test", only=None, stage="green")
        new = f.op("test", only=None)
        self.assertFalse(new["tdd"]["gaps"])
        self.assertEqual(new["tdd"]["checks"]["TEST-1"]["initial_revision"], tested["revision"])
        tests.write_text(tw.TEST_SOURCE+"\n", encoding="utf8")
        f.op("test", only=None, stage="green")
        self.assertTrue(f.op("test", only=None)["tdd"]["gaps"])

    def test_changed_input_withdraws_generated_cases(self):
        f = self.f
        design = verify.design_checks

        def change_input(work, ledger):
            rows = design(work, ledger)
            with (f.v/"ledger.json").open("ab") as src:
                src.write(b"\n")
            return rows

        with patch.object(verify, "design_checks", change_input):
            report, doc = tw.generate(f.work, 90)
        self.assertEqual(report["status"], "UNVERIFIED")
        self.assertEqual(report["checks"][-1]["engine"], "snapshot")
        self.assertFalse(report.get("verified_cases"))
        tw.publish(f.work, report, doc)
        self.assertFalse((f.v/"scenarios.feature").exists())

    def test_recover_interrupted_publish_with_changed_output_set(self):
        f = self.f
        report, doc = tw.generate(f.work, 90)
        tw.publish(f.work, report, doc)
        failure = dict(report, status="FAILED", verified_cases=None)

        def interrupt(data):
            def crash(path, raw):
                if path.name == "counterexamples.json":
                    raise OSError("disk full")
                tw.write(path, raw)
            with patch.object(verify, "write", crash), self.assertRaisesRegex(OSError, "disk full"):
                tw.publish(f.work, data, doc)

        interrupt(failure)
        tw.publish(f.work, report, doc)
        changed = dict(report, verified_cases=dict(report["verified_cases"], subject="new"))
        interrupt(changed)
        interrupt(failure)
        tw.publish(f.work, failure, doc)
        tw.publish(f.work, report, doc)
        interrupt(failure)
        with (f.v/"scenarios.feature").open("ab") as feature:
            feature.write(b"# changed")
        with self.assertRaisesRegex(ValueError, "人工修改|額外變更"):
            tw.publish(f.work, report, doc)

    def test_republish_after_failed_run_protects_manual_edits(self):
        f = self.f
        report, doc = tw.generate(f.work, 90)
        tw.publish(f.work, report, doc)
        failure = dict(report, status="FAILED", verified_cases=None)
        tw.publish(f.work, failure, doc)
        tw.publish(f.work, failure, doc)
        self.assertFalse(tw.read_json(f.v/"results.json")["case_hashes"])
        tw.publish(f.work, report, doc)
        tw.publish(f.work, failure, doc)
        with (f.v/"scenarios.feature").open("ab") as feature:
            feature.write(b"# changed")
        with self.assertRaisesRegex(ValueError, "人工修改"):
            tw.publish(f.work, report, doc)

    def test_supplement_reopens_discovery_without_authorization(self):
        f = self.f
        before = f.plan["request"]
        tw.write(f.root/"update.md", "請實作新的查詢".encode())
        result = f.op("supplement",request_stdin=False, request_file=["update.md"])
        self.assertEqual(result["phase"],"discovery")
        self.assertFalse(result["can_edit"])
        source = tw.read_json(f.work/"request.json")
        updated = tw.read_json(f.work/"plan.json")
        intake.validate(source, updated, f.root)
        self.assertTrue(updated["request"].startswith(before))
        self.assertEqual(updated["request"][result["start"]:],"請實作新的查詢")
        with self.assertRaises(ValueError):
            intake.implementation_instruction(f.work,"request",None)

    def test_legacy_is_never_a_v7_gate(self):
        f = self.f
        tw.write(f.work/"plan.json", tw.encode(dict(f.plan, version=6)))
        tw.write(f.v/"ledger.json", tw.encode(dict(f.ledger, version=6)))
        self.assertEqual(f.op("summary")["state"],"READ_ONLY")
        for op,opts in [("gate",dict(target="complete")),("plan",{}),("begin",{})]:
            with self.assertRaisesRegex(ValueError,"v7"):
                f.op(op,**opts)

    def test_precheck_and_model_coverage(self):
        import tdd
        f = self.f
        checks = f.plan["checks"]
        self.assertGreaterEqual(len(challenges.precheck(checks, {"app":f.root})), 6)
        cs = "public void First() { value.ShouldBe(1); }\npublic void Last() { value.ShouldBe(1); }"
        self.assertEqual(challenges.locate(cs, "case", "A.cs", "value.ShouldBe(1)", "Last"), 2)
        helper = 'class Tests { public void TestFirst() { var text = "}"; } private bool Validate() { Assert.True(x); return x; } }'
        with self.assertRaises(ValueError):
            challenges.locate(helper, "case", "A.cs", "Assert.True(x)", "TestFirst")
        self.assertEqual(challenges.locate(helper, "case", "A.cs", "Assert.True(x)", "Validate"), 1)
        with self.assertRaises(ValueError):
            challenges.locate(cs, "case", "A.cs", "value.ShouldBe(1)")
        checks[0]["kind"] = "human"
        checks[0]["assertions"] = [dict(tests=["CASE-01"], claims=["CLAIM-1"])]
        with self.assertRaisesRegex(ValueError, "自動測試"):
            tdd.validate_plan(f.plan, f.ledger)

    def test_staged_gate_rejects_a_partial_commit(self):
        import subprocess
        f = self.f
        def git(*args):
            subprocess.run(["git", "-C", str(f.root), *args], check=True, capture_output=True)
        git("init", "--quiet")
        f.start()
        f.code()
        self.assertEqual(f.op("test", only=None)["phase"], "implementation-review")
        git("add", "stock.py")
        result = f.op("gate", target="verify", staged=True)
        self.assertEqual(result["reasons"], [dict(code="STAGED_MISMATCH", ids=["app/test_stock.py"])])
        git("add", "test_stock.py")
        self.assertEqual(f.op("gate", target="verify", staged=True)["exit_code"], 0)
        git("update-index","--assume-unchanged","stock.py")
        self.assertEqual(f.op("gate", target="verify", staged=True)["exit_code"], 2)
        git("update-index","--no-assume-unchanged","stock.py")
        path = f.root/"stock.py"
        saved = path.read_bytes()
        path.write_bytes(saved+b"# drift\n")
        git("add", "stock.py")
        path.write_bytes(saved)
        self.assertEqual(f.op("gate", target="verify")["exit_code"], 0)
        self.assertEqual(f.op("gate", target="verify", staged=True)["exit_code"], 2)

    def test_visible_partial_result(self):
        item = dict(case="CASE-UI", category="ui", reason="需實機")
        data = gate.response("work", "complete", 0, {"exclusions":[item]})
        self.assertEqual(data["verdict"], "PASS_WITH_EXCLUSIONS")
        self.assertEqual(data["message"], "可驗證範圍通過，另有 1 項未驗證")
        self.assertEqual(data["exclusions"], [item])
        self.assertEqual(gate.response("work", "complete", 1, {"exclusions":[item]})["verdict"], "FAIL")
