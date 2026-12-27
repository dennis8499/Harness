<!-- harness-v7 9e3644661c50965e420493ec5c465a16c743dc31204f2aefe56b580568f102e9 -->
# empty-decisions｜雙向一致性報告

**COMPLETE** · retrospective　此份快照只適用於下列版本。即時結果請執行 trace。

計畫版本 0d68f0f935318984c6bb02e7be5a7f6bc8dd6e6ca7becaef643a3ff1e62b7fbc

產品版本 75667cdea79ad27e934ef5e8f147213e2e596a020f0540c192486d2dfb032247

[開發計畫](PLAN.md) · [驗收情境](scenarios.json)

- [計畫審查](reviews/7cf811ed5bd99ccf558f8114fbd136d73009b3145a2ce5959018357eff0d85bb.json)　independent PASS　
- [實作審查](reviews/6a50fb76d3668d3b234b60972eab311b1c66d9daddc316c9a5b2e6b71c427417.json)　independent PASS　

| 項目 | 完成 | 必要 |
|---|---:|---:|
| 原話審查 | 1 | 1 |
| 實作審查 | 4 | 4 |
| 差異反查 | 17 | 17 |
| 承諾實證 | 4 | 4 |
| 產品反例 | 3 | 3 |
| 代表情境與 C1～C3 | 4 | 4 |
| C4 元件與直接相依 | 2 | 2 |
| 執行期觀測 | 0 | 0 |
| 詞彙核定 | 0 | 0 |
| 決議回歸 | 0 | 0 |

## 待處理事項

無未結項目

## C4 程式碼與實測對照

箭頭標示已核對的入口或直接相依。靜態關係的測試證明可觀察的行為，動態關係另附執行期依據。

### CMP-1　測試保護審查

~~~mermaid
flowchart LR
  n0["專案維護者"]
  subgraph scope["測試保護審查"]
    n1["BE-1 · validate"]
  end
  n0 -->|"LINK-1"| n1
~~~

**BE-1 · validate**　app/skills/harness/scripts/test_protection.py L152

第 156 行要求提示逐一對上。第 160 至 163 行保留 checks 和回答歷史核對，只有明確空陣列建立空決議索引。第 167 至 174 行查既有移除授權，其他說明在第 175 至 182 行核對封存收據、具名結果及引文。直接相依包括 workspace.rows、inquiry._history 及 delivery.archived。

承諾　CLAIM-1、CLAIM-2、CLAIM-3、CLAIM-4
差異　CHANGE-8048cbb8bea14d14ba7fe157

| 關係 | 入口或呼叫位置 | 審查判斷 | 案例與依據 | 實測收據 |
| --- | --- | --- | --- | --- |
| LINK-1 | BE-1 L152 | 維護者提交的審查由 workflow.py 第 676 至 681 行 audit 傳到 validate。第 686 至 688 行送審及第 694 至 696 行讀回已通過審查都會重查。具名測試直接呼叫相同入口，空陣列和有效封存證據得到預期的放行結果。 | CLAIM-1 · CASE-01 · 原始碼審查與具名測試 | [TEST-1](evidence/95492639ffdcc7baadd9c69a168dff57aeb6d96a406a3dc9984e78b56fadab6c.json) · test_empty_decisions.EmptyDecisions.test_replacement |


## 使用者功能地圖

| 功能與 CASE | 前提與使用者操作 | 預期結果 | 本版觀測 | 檢查收據 | 需求與承諾 |
|---|---|---|---|---|---|
| 修正空決議清單造成的替代實測誤拒 · CASE-01 | 決議為空陣列，具名測試、引文及封存的通過收據一致 → 審查有測試保護提示的工作 | 接受有效的替代證據 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/95492639ffdcc7baadd9c69a168dff57aeb6d96a406a3dc9984e78b56fadab6c.json) | REQ-1、AC-1、CLAIM-1 |
| 修正空決議清單造成的替代實測誤拒 · CASE-02 | 空決議搭配缺少說明、錯測試、錯引文、失敗結果或缺少收據 → 核對具名替代證據與收據 | 每種無效證據都遭拒 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/95492639ffdcc7baadd9c69a168dff57aeb6d96a406a3dc9984e78b56fadab6c.json) | REQ-2、AC-2、CLAIM-2 |
| 修正空決議清單造成的替代實測誤拒 · CASE-03 | 沒有決議或決議缺原始回答、引文或正確依據 → 對照核定回答及 scope 決議 | 未核定或原話不符一律拒絕，正式對應的核定才可移除 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/95492639ffdcc7baadd9c69a168dff57aeb6d96a406a3dc9984e78b56fadab6c.json) | REQ-3、AC-2、CLAIM-3 |
| 修正空決議清單造成的替代實測誤拒 · CASE-04 | 決議欄位遺失、空值、格式錯誤、缺少 ID 或編號重複 → 在有測試保護提示時解析決議索引 | 拒絕不合法的決議資料，保留非空決議與通用必填檢查 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/95492639ffdcc7baadd9c69a168dff57aeb6d96a406a3dc9984e78b56fadab6c.json) | REQ-4、AC-2、CLAIM-4 |

## 靜態檢查

掃描 14 個檔案，結果 PASS。

## 統一領域語言

[工作詞彙表](GLOSSARY.md)

- TECH-1　validate → 

## 語意規則與探索

- RULE-01 · SRC-1　請幫我透過 @harness 將額外發現的空決議清單問題也一起修正 → CLAIM-1
- RULE-02 · SRC-1　請幫我透過 @harness 將額外發現的空決議清單問題也一起修正 → CLAIM-2
- RULE-03 · SRC-1　請幫我透過 @harness 將額外發現的空決議清單問題也一起修正 → CLAIM-3
- RULE-04 · SRC-1　請幫我透過 @harness 將額外發現的空決議清單問題也一起修正 → CLAIM-4

## 決議與回歸案例


## CLAIM-1　接受有效的替代證據

決議為空陣列，具名測試、引文及封存的通過收據一致。禁止 在查驗收據前以 decisions 不可空白 拒絕。

風險 critical　驗法 審查有測試保護提示的工作

SRC-1 → REQ-1 → AC-1 → BE-1 → TASK-1

對應差異　CHANGE-8048cbb8bea14d14ba7fe157, CHANGE-f07953974031efbe5887e1ca

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-01 · TEST-1 · test_empty_decisions.EmptyDecisions.test_replacement | 接受有效的替代證據 | app/skills/harness/tests/test_empty_decisions.py L45 | [PASS](evidence/95492639ffdcc7baadd9c69a168dff57aeb6d96a406a3dc9984e78b56fadab6c.json) |

- FAULT-1　[PASS](evidence/95492639ffdcc7baadd9c69a168dff57aeb6d96a406a3dc9984e78b56fadab6c.json)　skills/harness/scripts/test_protection.py → test_empty_decisions.EmptyDecisions.test_replacement　預期失敗訊息「valid replacement rejected」

## CLAIM-2　每種無效證據都遭拒

空決議搭配缺少說明、錯測試、錯引文、失敗結果或缺少收據。禁止 空決議讓無效證據過關。

風險 critical　驗法 核對具名替代證據與收據

SRC-1 → REQ-2 → AC-2 → BE-1 → TASK-1

對應差異　CHANGE-8048cbb8bea14d14ba7fe157, CHANGE-f07953974031efbe5887e1ca

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-02 · TEST-1 · test_empty_decisions.EmptyDecisions.test_evidence_required | 每種無效證據都遭拒 | app/skills/harness/tests/test_empty_decisions.py L63 | [PASS](evidence/95492639ffdcc7baadd9c69a168dff57aeb6d96a406a3dc9984e78b56fadab6c.json) |

- FAULT-2　[PASS](evidence/95492639ffdcc7baadd9c69a168dff57aeb6d96a406a3dc9984e78b56fadab6c.json)　skills/harness/scripts/test_protection.py → test_empty_decisions.EmptyDecisions.test_evidence_required　預期失敗訊息「invalid evidence accepted」

## CLAIM-3　未核定或原話不符一律拒絕，正式對應的核定才可移除

沒有決議或決議缺原始回答、引文或正確依據。禁止 跳過移除授權核對。

風險 critical　驗法 對照核定回答及 scope 決議

SRC-1 → REQ-3 → AC-2 → BE-1 → TASK-1

對應差異　CHANGE-8048cbb8bea14d14ba7fe157, CHANGE-f07953974031efbe5887e1ca

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-03 · TEST-1 · test_empty_decisions.EmptyDecisions.test_removal | 未核定或原話不符一律拒絕，正式對應的核定才可移除 | app/skills/harness/tests/test_empty_decisions.py L84 | [PASS](evidence/95492639ffdcc7baadd9c69a168dff57aeb6d96a406a3dc9984e78b56fadab6c.json) |

- FAULT-3　[PASS](evidence/95492639ffdcc7baadd9c69a168dff57aeb6d96a406a3dc9984e78b56fadab6c.json)　skills/harness/scripts/test_protection.py → test_empty_decisions.EmptyDecisions.test_removal　預期失敗訊息「unapproved removal accepted」

## CLAIM-4　拒絕不合法的決議資料，保留非空決議與通用必填檢查

決議欄位遺失、空值、格式錯誤、缺少 ID 或編號重複。禁止 把錯誤輸入視為合法空陣列。

風險 standard　驗法 在有測試保護提示時解析決議索引

SRC-1 → REQ-4 → AC-2 → BE-1 → TASK-1

對應差異　CHANGE-8048cbb8bea14d14ba7fe157, CHANGE-f07953974031efbe5887e1ca

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-04 · TEST-1 · test_empty_decisions.EmptyDecisions.test_invalid_decisions | 拒絕不合法的決議資料，保留非空決議與通用必填檢查 | app/skills/harness/tests/test_empty_decisions.py L90 | [PASS](evidence/95492639ffdcc7baadd9c69a168dff57aeb6d96a406a3dc9984e78b56fadab6c.json) |

## 差異反查

| 編號與位置 | 類別 | 依據 | 理由及影響 |
|---|---|---|---|
| CHANGE-e7215c3bc85b8a90a18fc79e · app/.github/workflows/harness-70.yml -[1, 1] +[1, 1] | technical | TASK-1 | 工作流程第一行跟隨本機發行版本改名。 Actions 顯示 Harness 7.0.4 acceptance。 |
| CHANGE-84bed144673c3621ffbb9af3 · app/README.md -[1, 1] +[1, 1] | technical | TASK-1 | 根目錄說明文件的主標題標示補丁版。 入口頁面顯示 Harness 7.0.4。 |
| CHANGE-7deb45a9e791ea46fd818bb2 · app/README.md -[5, 1] +[5, 1] | technical | TASK-1 | 更新根目錄下載區的版本及三個發行檔的相對路徑。 VSIX、Skill 與範例連結都指向實存的 7.0.4 檔案。 |
| CHANGE-8b858d00aeb89e83cf76fc10 · app/dist/SHA256SUMS.txt -[17, 0] +[17, 1] | technical | TASK-1 | 清單第 17 行新增範例包的 SHA-256。 重算 harness-example-7.0.4.zip 的摘要得 01aec69c…7650c699，完整值與該列相同。 |
| CHANGE-b37cef29109e439b9916d77e · app/dist/SHA256SUMS.txt -[35, 0] +[36, 1] | technical | TASK-1 | 第 36 行加入獨立 Skill 的新版校驗值。 本機 7.0.4 ZIP 實算 999e6a10…52bb109a，完整摘要同清單與 CI 範本。 |
| CHANGE-109c0d055c531cd225b54999 · app/dist/SHA256SUMS.txt -[53, 0] +[55, 1] | technical | TASK-1 | 第 55 行補上本版擴充套件的雜湊。 VSIX 實算 cb476ff7…09f1c797，整串與清單一致。 |
| CHANGE-f214294dc1a48d589e52b119 · app/dist/harness-example-7.0.4.zip -[1, 0] +[1, 0] | technical | TASK-1 | 新增可配合本機新版本使用的五組練習。 範例 ZIP 有 152 項，CRC 均有效。新增的六個以雜湊命名的證據檔均與檔名相符。 |
| CHANGE-7b3825a8412c43475fed797d · app/dist/harness-skill-7.0.4.zip -[1, 0] +[1, 0] | technical | TASK-1 | 把已審查的檢查函式與具名回歸封入 7.0.4 獨立 Skill。 144 個成員無重名或 CRC 錯誤，內容逐檔等同工作區，新增 test_empty_decisions.py。 |
| CHANGE-eb3f592f16aa80c0f0b93eb2 · app/dist/harness-workflow-7.0.4.vsix -[1, 0] +[1, 0] | technical | TASK-1 | VSIX 隨本次修正更新內含的 Harness。 152 項解壓校驗通過，manifest 和 package 版本同為 7.0.4。內含 Skill 的 144 項與獨立 ZIP 逐位元相同。 |
| CHANGE-afaba158ef280626359070cb · app/docs/ci-gate-v7.0.yml -[39, 2] +[39, 2] | technical | TASK-1 | 將 CI 使用範本的來源 URL 和預期 SHA-256 配對更新。 套用範本時選取 v7.0.4 的 Skill 並核對與本機 ZIP 一致的完整摘要。 |
| CHANGE-284b8a81888471dbf6b1eef1 · app/docs/replay-v7.0.json -[2, 1] +[2, 1] | technical | TASK-1 | 重播清單的 archive 改指向新範例檔。 本機可依名稱找到具有相符五組練習的 7.0.4 ZIP。 |
| CHANGE-6a7972876d6b7cefeea03b98 · app/skills/harness/SKILL.md -[6, 1] +[6, 1] | technical | TASK-1 | Skill 文件第 6 行更新套件標題。 讀者可對應手上的 7.0.4 安裝包。 |
| CHANGE-5cb9722f173f9d39192de197 · app/skills/harness/agents/openai.yaml -[2, 1] +[2, 1] | technical | TASK-1 | OpenAI 代理設定同步顯示版本。 選單中的顯示名稱可對上 7.0.4。 |
| CHANGE-8048cbb8bea14d14ba7fe157 · app/skills/harness/scripts/test_protection.py -[161, 1] +[161, 2] | behavior | TASK-1, CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4, BE-1 | 7.0.3 在核對替代收據前無條件要求非空決議。第 161 至 162 行加註解並將明確的空陣列轉成空索引。其他值交給原本的 rows。 工作流程送審及重查同一項測試保護時，具名實測可在零決議下成立。查無授權、資料格式錯誤、收據與斷言不合仍然失敗。新條件檢查清單是否為空，未增加掃描、外部寫入或新相依。 |
| CHANGE-f07953974031efbe5887e1ca · app/skills/harness/tests/test_empty_decisions.py -[1, 0] +[1, 94] | test | TASK-1, CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4, CASE-01, CASE-02, CASE-03, CASE-04 | 新增 94 行 unittest，以獨立暫存工作建出封存收據與核定回答，直接執行正式模組。新增檔案逐位元符合基準探針。 四個測試分別辨別誤拒、無效替代、未獲授權及格式錯誤。原有測試及篩選範圍未縮減，測試清理只影響個別暫存目錄。 |
| CHANGE-924c37d0da0b64f25e44e03d · app/vscode-extension/README.md -[1, 1] +[1, 1] | technical | TASK-1 | 擴充說明首頁同步修補版次。 安裝說明與 VSIX 身分一致。 |
| CHANGE-3abe1a57bedf57de2721f652 · app/vscode-extension/package.json -[5, 1] +[5, 1] | technical | TASK-1 | 擴充套件 package.json 宣告 7.0.4。 封裝的 Identity.Version 與 extension/package.json 均反映新版號。 |
