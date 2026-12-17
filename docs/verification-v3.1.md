# Harness 3.1.0 驗證紀錄

2026-12-17 · Windows · Python 3.14.7 · Node.js 24.21.0 · VS Code 1.151.0

[VSIX](../dist/harness-workflow-3.1.0.vsix) · [獨立 Skill](../dist/harness-skill-3.1.0.zip) · [SHA-256](../dist/SHA256SUMS.txt)

## 四項回歸情境

| 情境 | 驗證結果 |
|---|---|
| [實作授權](../skills/harness/tests/test_workflow.py) | 回填需求和完成審查後仍是 `target=plan`。未登錄指示、版本不符、標題或附件提供的指示都無法開工。已授權的版本可由 `begin` 進入實作。 |
| [Git 快照](../skills/harness/tests/test_workflow.py) | 在真正的 Git 子目錄與連結工作樹建立忽略產物，確認快照不變。已追蹤的 `bin` 檔案、新增、刪除及中文路徑仍被納入。Git 掃描出錯會中止。 |
| [重新規劃](../skills/harness/tests/test_v2.py) | 路徑超出範圍、僅擴大目錄、修改原基準、預覽後再次變更程式或上下文都會阻擋。逐檔納入後可發布待審版本，保留原始快照與測試證據。 |
| [逐例驗收](../skills/harness/tests/test_product_evidence.py) | 37 個舊測試全過仍無法滿足新增 CASE。過期、缺漏、重名、跳過、失敗、摘要與明細不符的報告均無法通過。另以[會員案例](../skills/harness/tests/test_v3.py)核對紅燈、綠燈、最終結果與修改產品後的證據失效。 |

## 封裝與整合

- 全部 119 項 Python 測試和 6 項 Node.js 測試通過，均無跳過。Node.js 測試也以隔離設定檔中已安裝的擴充套件執行指令整合案例。
- 在隔離的 VS Code 設定檔安裝 3.1.0 VSIX，18 個指令全部註冊。兩倉範例產生 5 個情境，會員範例產生 12 個情境，三層契約均通過。兩個新工作都維持待審。
- 在一次性 Git 工作區用 3.0.0 ZIP 建立已開工的會員範例，改動被忽略的 DLL 並新增一個範圍外原始檔。用 3.1.0 預覽時只阻擋原始檔。補上任務和逐例對照、重驗、重審及登錄指示後，舊基準檔逐位元相同，原工作歷程完整保留。測試使用模擬審查。
- 以獨立 .NET 10 xUnit 專案實跑繁中和英文的 `dotnet test`。兩個對應測試均通過。將其中一個預期名稱改成不存在的測試，命令結束碼仍為零，Harness 回報缺少該 CASE。
- 比對 ZIP、VSIX 與原始碼內的 68 個 Skill 檔案，內容相同。核對封裝清單所列 11 份檔案的 SHA-256。

## 適用限制

CLI 能查核授權事件、來源、審查及版本。後續對話由 Agent 或使用者提供原文，工具無法獨立認證發言者。測試報告能證明實際執行名稱和結果，仍需審查測試是否正確斷言需求。此處的合成工作區與 .NET 測試僅供驗證 Harness。

[重跑測試與打包](../README.md#重跑測試及打包) · [工作流程](../skills/harness/references/workflow.md) · [報告格式](../skills/harness/references/product-results.md)
