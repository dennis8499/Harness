# Harness 2.0.0 驗證紀錄

Windows x64 · Python 3.14.7 · VS Code 1.150.0 · 2026-12-15

[VSIX](../dist/harness-workflow-2.0.0.vsix) · [獨立 Skill](../dist/harness-skill-2.0.0.zip) · [可執行範例](../dist/harness-example-2.0.0.zip) · [檔案雜湊](../dist/SHA256SUMS.txt)

## 兩倉調撥實驗

原先三個案例的 B 倉均為 1 件，調撥量均為 3 件。先在記憶體比對 A 為 0～5、B 為 0～3、調撥量為 1～5 的 120 組輸入。原產品全部符合獨立算法，四個錯誤版本也都保持總量。只驗證總量會放過下列錯誤。

| 錯誤版本 | 120 組中錯誤結果數 | 原三例能辨認 | v2 固定案例實測 |
|---|---:|---|---|
| 剛好足額時拒絕 | 20 | 是 | CASE-02、04 |
| 不足時部分移轉 | 40 | 是 | CASE-03 |
| B 倉為空便不調撥 | 15 | 否 | CASE-04 |
| 只調撥一件便不處理 | 20 | 否 | CASE-05 |

[規格結果](example-v2/verification/results.json)記錄 Z3 三項規則、Hypothesis 五個固定案例與 100 次生成測試、CrossHair 兩條契約，以及四個錯誤版本的逐例差異。[計畫](example-v2/PLAN.md)、[JSON](example-v2/scenarios.json) 和 [Gherkin](example-v2/scenarios.feature) 共用版本 `b9b4c28e9349459316440c1eeb2aa3158086cb71f61b9f5782b09a41d133e34d`。

[獨立計畫審查](example-v2/plan-review.json)通過後，在隔離專案用同一份 JSON 產生五個公開介面測試。刻意加入空倉與單件錯誤時，前三項通過，[新增兩項確實失敗](example-v2/evidence/red.log)。修正後[五項通過](example-v2/evidence/green.log)，[重構後再次通過](example-v2/evidence/refactor.log)。[獨立實作審查](example-v2/implementation-review.json)重跑五項並另核對 5,000 組輸入。工作已 [COMPLETE](example-v2/progress.jsonl)。紀錄中的本機測試路徑已縮為檔名。

## 工具驗收

| 檢查 | 實際結果 |
|---|---|
| Python unittest | 91 項通過，包含 15 項 v2 測試及 76 項既有測試 |
| Node.js | 4 項通過，另對實際裝入的 VSIX 程式重跑 4 項通過 |
| VS Code Extension Host | 隔離設定檔安裝 VSIX，啟動 2.0.0，確認 12 個命令、規格驗證、三種交付與 5 個情境，未審查時維持 PENDING |
| Skill 結構與封裝 | quick_validate 通過。VSIX 55 項、獨立 ZIP 48 項，所含 48 個 Skill 檔案逐一與工作區相符 |
| 可攜性 | 空白目錄解壓範例並另裝 ZIP，status 回報 COMPLETE，規格唯讀複核 VERIFIED，重跑 5 個公開測試通過 |
| 跨庫與舊版 | 合成 Bug 工作分別移除修改庫及消費端基準，兩次均阻擋。補齊後可待審，消費端異動後阻擋。重構同版替代紀錄、v1 行為及重規劃均有回歸測試 |

初審發現延期人工證據可能掩蓋變異紀錄缺失、重規劃時基準誤用新版本、未列入任務的既有檔案可能被當成空白專案，均補測並修正。另驗證中斷恢復與手改保護、缺漏原話、倖存錯誤版本、逾時、無效 Gherkin 以及舊審查失效。

## 重跑與限制

依[根目錄指引](../README.md)重跑測試。完整範例解壓後可直接在其根目錄執行 `python -B -m unittest test_stock -v`。如需複查完成狀態，將獨立 Skill 安裝至範例根目錄，執行 `python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py status transfer-demo`。已開工的工作請保留原規格證據。

機器可檢查原話是否完整對照、版本與實際算例差異。語意是否完整、錯誤版本是否合理、外部紀錄是否代表實際舊行為，仍需獨立判讀。Gherkin 經解析與編譯，產品測試使用 JSON。其他專案自行提供相應步驟定義。產品測試名稱、每項斷言與 TDD 歷程仍由審查者核對。這次未逐一驗證其他作業系統、Python 3.11～3.13 或不同產品框架。
