# Harness 6.1.0 驗證紀錄

[VSIX](../dist/harness-workflow-6.1.0.vsix) · [獨立 Skill](../dist/harness-skill-6.1.0.zip) · [四個練習專案](../dist/harness-example-6.1.0.zip) · [SHA-256](../dist/SHA256SUMS.txt) · [Verify Code Logic 1.0.0](../dist/verify-code-logic-1.0.0.zip) · [Verify Code Logic SHA-256](../dist/verify-code-logic-1.0.0.sha256)

## 2026 年 12 月 23 日發行前重建

從目前 `main` 重建 6.1.0 安裝包，納入 Markdown 表格儲存格跳脫修正。完整會員範例已用目前 verifier 重跑，重新產生同版驗證、審查及追溯證據。

- Windows 使用 Python 3.14.7、Node.js 24.21.0、vsce 3.6.2 與 VS Code 1.151.1。Harness Python 測試 194 項，193 項通過，1 項僅適用 POSIX 權限的測試略過；Node 測試 8 項全通過；Skill 對話測試 13 項全通過。
- 新版 VSIX extension-host smoke 通過，註冊 30 個指令，reconcile、contract、Z3、Hypothesis、CrossHair、mutation 與 semantics 檢查全通過。會員範例的 19 個案例及前端、後端、資料表契約全通過。
- 會員、調撥與重送練習均重新通過。發行檢查核對 25 個 Harness 壓縮檔、103 個 Skill 檔案及 366 個文件連結；會員完整範例在暫時移除基準時受阻，還原原始基準後回到 `COMPLETE`。1.0.0 至 6.0.0 歷史安裝保護檢查均通過。
- Verify Code Logic 1.0.0 的 18 項測試全通過；獨立 ZIP 的校驗碼檢查與安裝、scan、run、status、replay smoke 均通過。

## 2026 年 12 月 22 日階段對話更新

**同版更新提醒**　這次重建的 6.1.0 安裝包納入了前次打包後的驗證程式修正。可用上方 SHA-256 清單辨識安裝包。既有工作保存了工具版本，更新後若顯示證據失效，先用 `status <id> --explain` 核對原因，保留原始紀錄並依[續接與修訂](../skills/harness/references/diagnostics.md#續接與修訂)重驗。

- [對話檢查](../tests/test_skill_dialogue.py)涵蓋 Harness 的 11 個階段及 [Verify Code Logic](verify-code-logic.md) 的 5 個階段。執行 `python -I -B -X utf8 tests/test_skill_dialogue.py -v`，13 項均通過。檢查標題、交付物、轉場分工、代跑與重試的操作歸屬、重複起句、預期與實測、規則待決和觀測不足等情境。
- [操作分工複測](dialogue-eval-20261222/roles.md)、[起句複測](dialogue-eval-20261222/actions.md)、[語氣複測](dialogue-eval-20261222/tone.md)、[分工與交付物複測](dialogue-eval-20261222/retest.md)及[逐階段對照頁](dialogue-eval-20261222/index.html)保留三個模型修改前後的實際回答。兩套 Skill 更新對話指引與示例，沿用原版號重建安裝包。工作事件是合成資料，產品驗證結果另見下方紀錄。
- 詞彙練習已補上原文中的兩項需求和空白專案基準。實測未回答及已答 5 題時，`status --brief` 均停在第 02 階段。6 題全數核定後進入第 03 階段，規格待驗證，仍未授權實作。
- Harness 的 193 項 Python 測試有 192 項通過，Windows 略過 1 項 POSIX 權限測試。使用解開的 VSIX 執行 Node.js 測試，8 項均通過。會員、調撥與重送練習重新驗證後均能以待審狀態開啟，完整會員範例可還原為 `COMPLETE`。發行檢查核對 103 個 Skill 檔案，22 個歷史發行檔的雜湊維持不變。
- Verify Code Logic 1.0.0 的 18 項測試均通過。獨立 ZIP 經安裝、盤點、診斷、查詢與重放，能再次重現範例中的入庫錯誤。

## 2026 年 12 月 21 日工作目錄與升級

在 Windows 使用 Python 3.14.7、Node.js 24.21.0、vsce 3.6.2 與 VS Code 1.151.1 測試。

Python 測試共 188 項，187 項通過，1 項僅適用 POSIX 目錄權限的測試在 Windows 略過。Node.js 的 7 項測試均通過。另以已安裝的 VSIX 重跑指令整合測試，結果一致。

| 情境 | 核對項目 |
|---|---|
| 新工作 | 預覽與失效的建立請求不產生工作目錄。建立成功後，CLI 和側欄都使用 `.harness/specs/<代號>/`。 |
| Git 與產品快照 | 工作文件、共用詞彙表可加入 Git。備份、驗證快取及詞彙鎖檔預設忽略。Git 與非 Git 快照均排除 `.harness/`。 |
| 路徑與快取 | Windows 目錄接合點無法將專案輸出轉向另一個目錄。每次性質驗證使用獨立暫存區。開工原始碼快取和 Python 環境維持在專案外。 |
| VS Code | 在獨立設定檔安裝 6.1.0 VSIX，註冊 30 個指令。實機開啟 5 個調撥情境及 19 個會員案例，前端、後端和資料表契約均通過。 |
| 舊工作保護 | 對 1.0、2.0、3.0、3.1、3.2、4.0、5.0 和 6.0 工作分別執行 14 種操作。112 次均回傳結束碼 2 且原檔內容不變。 |
| 安裝升級 | 6.0.0 升級預檢不寫入檔案。實際更新後，`.harness/backups/` 的備份逐檔符合原安裝，舊工作保持原狀，新工作寫入 `.harness/specs/`。 |
| 發行檔 | 25 個壓縮檔的完整性與 SHA-256 全數通過，22 個歷史檔的雜湊不變。6.1.0 VSIX、獨立 ZIP 與原始碼的 103 個 Skill 檔案逐位元組相符。 |

6.1 保留 v6 格式。舊版 `docs/specs/` 下的工作與共用詞彙表留給原工具使用，不會自動遷移。需要並用兩版時，請分開工作區，避免舊版把新目錄算入產品差異。

## 重現共用詞彙核定

1. 解壓縮練習包，開啟 `language` 資料夾並安裝 6.1.0 Skill。
2. 對照[六題確認單](language-demo-v6.1.md)，開啟 `.harness/specs/language-demo/FOLLOW-UP.md`，依[回填格式](../skills/harness/references/questioning.md)分兩次核定兩題、四題。每次以最新題目版本登錄。
3. 執行 `workflow.py glossary language-demo` 預覽異動。只有取得獨立同意並套用當前提案，才會寫入 `.harness/ubiquitous-language.json`。
4. 另建工作檢查能否沿用已核定項目。既有工作保留自己的 `verification/language-base.json` 快照。若兩個工作對同一項目提出相異定義，先解決衝突再發布。

## 隔離範例實測

| 專案 | 規格案例 | 辨認的模型變異 | 通過的產品測試 | 辨認的產品反例 |
|---|---:|---:|---:|---:|
| 會員資料維護 | 19 | 11 | 36 | 8 |
| 兩倉調撥 | 5 | 4 | 5 | 3 |
| 交易重送 | 2 | 2 | 2 | 2 |
| 合計 | 26 | 17 | 43 | 13 |

三個專案在隔離環境完成驗收與回顧，模型、產品測試和反例均實際執行。核定、授權與審查採用合成資料。練習包保留三個待審草稿及獨立參考解答，重新開啟時均為 `PENDING`。第四個詞彙專案停在 `WAITING_DECISION`。

會員範例另做兩次檢查。讓回滾斷言失效後，36 項一般測試仍通過，驗收因漏掉 `FAULT-6` 而停止。加入一個沒有審查紀錄的通知行為後，36 項測試與 8 項反例檢查都通過，實作審查仍擋下該變更。

可對照[會員詞彙表](example-v6.1/GLOSSARY.md)、[完整追溯報告](example-v6.1/TRACEABILITY.md)及[逐筆實測](replay-v6.1.json)。如需重跑，請參閱[測試及打包說明](../README.md#重跑測試及打包)。
