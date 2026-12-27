<!-- harness-v7 82de9c8b73abf11436c3fd55b496a80742fa077d0b6d78dfa83fb957e23ba4ce -->
# zh-instructions｜雙向一致性報告

**COMPLETE** · retrospective　此份快照只適用於下列版本。即時結果請執行 trace。

計畫版本 4f408593c298d7398262e79662c0f02ea36d9c5ba1c6feed79fc8104b791a496

產品版本 1ddfa4739ad0b46b74a7ffd43f33efe77759defaac0fd52a2890a8574800d362

[開發計畫](PLAN.md) · [驗收情境](scenarios.json)

- [計畫審查](reviews/0ba5720481e1e580ac169229b8172cc805d0beac4c848b1a6c3b7ac32fcfac4e.json)　independent PASS　
- [實作審查](reviews/6f38dba312410c3826a311b360603eb514bcc18b7af5bb23f9c96c2d7771dbe6.json)　independent PASS　

| 項目 | 完成 | 必要 |
|---|---:|---:|
| 原話審查 | 1 | 1 |
| 實作審查 | 7 | 7 |
| 差異反查 | 26 | 26 |
| 承諾實證 | 7 | 7 |
| 產品反例 | 6 | 6 |
| 代表情境與 C1～C3 | 4 | 4 |
| C4 元件與直接相依 | 2 | 2 |
| 執行期觀測 | 0 | 0 |
| 詞彙核定 | 0 | 0 |
| 決議回歸 | 0 | 0 |

## 待處理事項

無未結項目

## C4 程式碼與實測對照

箭頭標示已核對的入口或直接相依。靜態關係的測試證明可觀察的行為，動態關係另附執行期依據。

### CMP-1　中文指令辨識

~~~mermaid
flowchart LR
  n0["專案維護者"]
  subgraph scope["中文指令辨識"]
    n1["BE-1 · implementation_instruction"]
  end
  n0 -->|"LINK-1"| n1
~~~

**BE-1 · implementation_instruction**　app/skills/harness/scripts/intake.py L305

skills/harness/scripts/intake.py:305 的 implementation_instruction(work, source, quote) 依 request.json 直接文字範圍或 reply 取句，沿用 clean 及來源限制。以分離的正文檢查前綴、受詞、動詞與否決，失敗拋 ValueError，成功回傳原句。函式不寫事件。

承諾　CLAIM-1、CLAIM-2、CLAIM-3、CLAIM-4、CLAIM-5、CLAIM-6、CLAIM-7
差異　CHANGE-c2c9cd386f455c418719d452、CHANGE-65920b302630e1bb921047bc、CHANGE-30fd056ce59ec060cb849bcc、CHANGE-54a8bbe7d0732a7701074699、CHANGE-3d518f1c007e9223d204a384、CHANGE-677614c19611c2913bd035b6、CHANGE-54e855ebdc54bb5fc093436d、CHANGE-0acd838e0cb2527b5838fefc

| 關係 | 入口或呼叫位置 | 審查判斷 | 案例與依據 | 實測收據 |
| --- | --- | --- | --- | --- |
| LINK-1 | BE-1 L305 | 使用者指令經 workflow.py:514–519 在版本及審查核對後交給此入口。test_request 在 final 逐字讀回原始輸入且拒絕替代文字。入口測試不證明發言人身分，另查 flow3 紀錄確認兩種來源原文入帳，五次拒絕未新增事件。 | CLAIM-1 · CASE-01 · 原始碼審查與具名測試 | [TEST-1](evidence/2ff1c7d3378dbcd577f039bf36eb0e181cf8d69448eaa666d4d60927633bc8bf.json) · test_chinese_instruction.ChineseInstruction.test_request |


## 使用者功能地圖

| 功能與 CASE | 前提與使用者操作 | 預期結果 | 本版觀測 | 檢查收據 | 需求與承諾 |
|---|---|---|---|---|---|
| 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令 · CASE-01 | 本次直接輸入「請幫我透過 @harness 將中文指令語序辨識的問題也一起修正」 → 由 request.json 的直接輸入段落辨識指令 | 逐字回傳原話，保留原始來源，不允許傳入替代引文 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/2ff1c7d3378dbcd577f039bf36eb0e181cf8d69448eaa666d4d60927633bc8bf.json) | REQ-1、AC-1、CLAIM-1 |
| 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令 · CASE-02 | 上次回覆「請幫我透過 @harness 將額外發現的空決議清單問題也一起修正」及直接修正變體 → 由 reply 傳入完整原句，覆核將或把、問題、也一起或一併及修正動詞的順序 | 明確請求可辨識，保留原有空白、大小寫與句末標點 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/2ff1c7d3378dbcd577f039bf36eb0e181cf8d69448eaa666d4d60927633bc8bf.json) | REQ-2、AC-1、CLAIM-2 |
| 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令 · CASE-03 | 相同語句帶有疑問、否定、討論、計畫書或暫緩限制 → 檢查問題名稱、後續文字和整段原始語意 | 拒絕開工，保留原本的規劃終點 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/2ff1c7d3378dbcd577f039bf36eb0e181cf8d69448eaa666d4d60927633bc8bf.json) | REQ-3、AC-2、CLAIM-3 |
| 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令 · CASE-04 | 輸入有相近的技能名稱、路徑後綴、引文、行內程式碼、附件或不完整指令 → 分別檢查正文與引用資料，核對完整技能標記和動詞 | 上述輸入不產生開工指示 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/2ff1c7d3378dbcd577f039bf36eb0e181cf8d69448eaa666d4d60927633bc8bf.json) | REQ-4、AC-2、CLAIM-4 |
| 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令 · CASE-05 | 先前直接要求「請幫我透過 @harness來修正這12個問題」及既有中英文開工語句 → 逐句比對既有動詞在前的請求及不明確的反例 | 有效指令逐字保留，只有開始執行或詢問時仍拒絕 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/2ff1c7d3378dbcd577f039bf36eb0e181cf8d69448eaa666d4d60927633bc8bf.json) | REQ-5、AC-2、CLAIM-5 |
| 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令 · CASE-06 | 直接輸入「請把計畫書中的問題修好」 → 從回覆讀取舊句型，覆核問題所在的文件與限制 | 不登錄計畫書修訂、評估或暫緩文字為實作指令 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/2ff1c7d3378dbcd577f039bf36eb0e181cf8d69448eaa666d4d60927633bc8bf.json) | REQ-6、AC-3、CLAIM-6 |
| 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令 · CASE-07 | 使用者只是要求把「登入問題修好」列為待討論事項 → 檢查被引用的動詞與後續實際要求 | 拒絕把引號內的修好或用作範例的句段當成開工指令 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/2ff1c7d3378dbcd577f039bf36eb0e181cf8d69448eaa666d4d60927633bc8bf.json) | REQ-7、AC-3、CLAIM-7 |

## 靜態檢查

掃描 14 個檔案，結果 PASS。

## 統一領域語言

[工作詞彙表](GLOSSARY.md)

- TECH-1　implementation_instruction → 

## 語意規則與探索

- RULE-01 · SRC-1　請幫我透過 @harness 將中文指令語序辨識的問題也一起修正 → CLAIM-1
- RULE-02 · SRC-1　請幫我透過 @harness 將中文指令語序辨識的問題也一起修正 → CLAIM-2
- RULE-03 · SRC-1　請幫我透過 @harness 將中文指令語序辨識的問題也一起修正 → CLAIM-3
- RULE-04 · SRC-1　請幫我透過 @harness 將中文指令語序辨識的問題也一起修正 → CLAIM-4
- RULE-05 · SRC-1　請幫我透過 @harness 將中文指令語序辨識的問題也一起修正 → CLAIM-5
- RULE-06 · SRC-1　請幫我透過 @harness 將中文指令語序辨識的問題也一起修正 → CLAIM-6
- RULE-07 · SRC-1　請幫我透過 @harness 將中文指令語序辨識的問題也一起修正 → CLAIM-7

## 決議與回歸案例


## CLAIM-1　逐字回傳原話，保留原始來源，不允許傳入替代引文

本次直接輸入「請幫我透過 @harness 將中文指令語序辨識的問題也一起修正」。禁止 漏判原始指令或改寫原句。

風險 critical　驗法 由 request.json 的直接輸入段落辨識指令

SRC-1 → REQ-1 → AC-1 → BE-1 → TASK-1

對應差異　CHANGE-c2c9cd386f455c418719d452, CHANGE-65920b302630e1bb921047bc, CHANGE-30fd056ce59ec060cb849bcc, CHANGE-0acd838e0cb2527b5838fefc, CHANGE-7633138b037ff84dede566d1

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-01 · TEST-1 · test_chinese_instruction.ChineseInstruction.test_request | 逐字回傳原話，保留原始來源，不允許傳入替代引文 | app/skills/harness/tests/test_chinese_instruction.py L38 | [PASS](evidence/2ff1c7d3378dbcd577f039bf36eb0e181cf8d69448eaa666d4d60927633bc8bf.json) |

- FAULT-1　[PASS](evidence/2ff1c7d3378dbcd577f039bf36eb0e181cf8d69448eaa666d4d60927633bc8bf.json)　skills/harness/scripts/intake.py → test_chinese_instruction.ChineseInstruction.test_request　預期失敗訊息「object-first request lost」

## CLAIM-2　明確請求可辨識，保留原有空白、大小寫與句末標點

上次回覆「請幫我透過 @harness 將額外發現的空決議清單問題也一起修正」及直接修正變體。禁止 只接受一條固定字串或只支援一種來源。

風險 critical　驗法 由 reply 傳入完整原句，覆核將或把、問題、也一起或一併及修正動詞的順序

SRC-1 → REQ-2 → AC-1 → BE-1 → TASK-1

對應差異　CHANGE-c2c9cd386f455c418719d452, CHANGE-65920b302630e1bb921047bc, CHANGE-30fd056ce59ec060cb849bcc, CHANGE-54a8bbe7d0732a7701074699, CHANGE-0acd838e0cb2527b5838fefc, CHANGE-7633138b037ff84dede566d1

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-02 · TEST-1 · test_chinese_instruction.ChineseInstruction.test_reply | 明確請求可辨識，保留原有空白、大小寫與句末標點 | app/skills/harness/tests/test_chinese_instruction.py L47 | [PASS](evidence/2ff1c7d3378dbcd577f039bf36eb0e181cf8d69448eaa666d4d60927633bc8bf.json) |

- FAULT-2　[PASS](evidence/2ff1c7d3378dbcd577f039bf36eb0e181cf8d69448eaa666d4d60927633bc8bf.json)　skills/harness/scripts/intake.py → test_chinese_instruction.ChineseInstruction.test_reply　預期失敗訊息「repair reply lost」

## CLAIM-3　拒絕開工，保留原本的規劃終點

相同語句帶有疑問、否定、討論、計畫書或暫緩限制。禁止 把問句、前置評估或否定文字當作直接開工指令。

風險 critical　驗法 檢查問題名稱、後續文字和整段原始語意

SRC-1 → REQ-3 → AC-2 → BE-1 → TASK-1

對應差異　CHANGE-65920b302630e1bb921047bc, CHANGE-30fd056ce59ec060cb849bcc, CHANGE-54a8bbe7d0732a7701074699, CHANGE-677614c19611c2913bd035b6, CHANGE-54e855ebdc54bb5fc093436d, CHANGE-0acd838e0cb2527b5838fefc, CHANGE-7633138b037ff84dede566d1

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-03 · TEST-1 · test_chinese_instruction.ChineseInstruction.test_intent | 拒絕開工，保留原本的規劃終點 | app/skills/harness/tests/test_chinese_instruction.py L57 | [PASS](evidence/2ff1c7d3378dbcd577f039bf36eb0e181cf8d69448eaa666d4d60927633bc8bf.json) |

- FAULT-3　[PASS](evidence/2ff1c7d3378dbcd577f039bf36eb0e181cf8d69448eaa666d4d60927633bc8bf.json)　skills/harness/scripts/intake.py → test_chinese_instruction.ChineseInstruction.test_intent　預期失敗訊息「non-command authorized」

## CLAIM-4　上述輸入不產生開工指示

輸入有相近的技能名稱、路徑後綴、引文、行內程式碼、附件或不完整指令。禁止 借用附件、片段或其他技能的文字授權。

風險 critical　驗法 分別檢查正文與引用資料，核對完整技能標記和動詞

SRC-1 → REQ-4 → AC-2 → BE-1 → TASK-1

對應差異　CHANGE-c2c9cd386f455c418719d452, CHANGE-65920b302630e1bb921047bc, CHANGE-30fd056ce59ec060cb849bcc, CHANGE-54a8bbe7d0732a7701074699, CHANGE-3d518f1c007e9223d204a384, CHANGE-677614c19611c2913bd035b6, CHANGE-7633138b037ff84dede566d1

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-04 · TEST-1 · test_chinese_instruction.ChineseInstruction.test_sources | 上述輸入不產生開工指示 | app/skills/harness/tests/test_chinese_instruction.py L64 | [PASS](evidence/2ff1c7d3378dbcd577f039bf36eb0e181cf8d69448eaa666d4d60927633bc8bf.json) |

- FAULT-4　[PASS](evidence/2ff1c7d3378dbcd577f039bf36eb0e181cf8d69448eaa666d4d60927633bc8bf.json)　skills/harness/scripts/intake.py → test_chinese_instruction.ChineseInstruction.test_sources　預期失敗訊息「invalid source authorized」

## CLAIM-5　有效指令逐字保留，只有開始執行或詢問時仍拒絕

先前直接要求「請幫我透過 @harness來修正這12個問題」及既有中英文開工語句。禁止 修正語序時改變既有指令的判斷。

風險 standard　驗法 逐句比對既有動詞在前的請求及不明確的反例

SRC-1 → REQ-5 → AC-2 → BE-1 → TASK-1

對應差異　CHANGE-c2c9cd386f455c418719d452, CHANGE-65920b302630e1bb921047bc, CHANGE-30fd056ce59ec060cb849bcc, CHANGE-54a8bbe7d0732a7701074699, CHANGE-3d518f1c007e9223d204a384, CHANGE-54e855ebdc54bb5fc093436d, CHANGE-0acd838e0cb2527b5838fefc, CHANGE-7633138b037ff84dede566d1

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-05 · TEST-1 · test_chinese_instruction.ChineseInstruction.test_legacy | 有效指令逐字保留，只有開始執行或詢問時仍拒絕 | app/skills/harness/tests/test_chinese_instruction.py L86 | [PASS](evidence/2ff1c7d3378dbcd577f039bf36eb0e181cf8d69448eaa666d4d60927633bc8bf.json) |

## CLAIM-6　不登錄計畫書修訂、評估或暫緩文字為實作指令

直接輸入「請把計畫書中的問題修好」。禁止 舊的請把修好捷徑略過意圖限制。

風險 critical　驗法 從回覆讀取舊句型，覆核問題所在的文件與限制

SRC-1 → REQ-6 → AC-3 → BE-1 → TASK-1

對應差異　CHANGE-30fd056ce59ec060cb849bcc, CHANGE-3d518f1c007e9223d204a384, CHANGE-677614c19611c2913bd035b6, CHANGE-54e855ebdc54bb5fc093436d, CHANGE-0acd838e0cb2527b5838fefc, CHANGE-7633138b037ff84dede566d1

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-06 · TEST-1 · test_chinese_instruction.ChineseInstruction.test_planning_target | 不登錄計畫書修訂、評估或暫緩文字為實作指令 | app/skills/harness/tests/test_chinese_instruction.py L75 | [PASS](evidence/2ff1c7d3378dbcd577f039bf36eb0e181cf8d69448eaa666d4d60927633bc8bf.json) |

- FAULT-6　[PASS](evidence/2ff1c7d3378dbcd577f039bf36eb0e181cf8d69448eaa666d4d60927633bc8bf.json)　skills/harness/scripts/intake.py → test_chinese_instruction.ChineseInstruction.test_planning_target　預期失敗訊息「planning target authorized」

## CLAIM-7　拒絕把引號內的修好或用作範例的句段當成開工指令

使用者只是要求把「登入問題修好」列為待討論事項。禁止 從引文中取得開工授權。

風險 critical　驗法 檢查被引用的動詞與後續實際要求

SRC-1 → REQ-7 → AC-3 → BE-1 → TASK-1

對應差異　CHANGE-30fd056ce59ec060cb849bcc, CHANGE-3d518f1c007e9223d204a384, CHANGE-677614c19611c2913bd035b6, CHANGE-0acd838e0cb2527b5838fefc, CHANGE-7633138b037ff84dede566d1

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-07 · TEST-1 · test_chinese_instruction.ChineseInstruction.test_quoted_target | 拒絕把引號內的修好或用作範例的句段當成開工指令 | app/skills/harness/tests/test_chinese_instruction.py L80 | [PASS](evidence/2ff1c7d3378dbcd577f039bf36eb0e181cf8d69448eaa666d4d60927633bc8bf.json) |

- FAULT-7　[PASS](evidence/2ff1c7d3378dbcd577f039bf36eb0e181cf8d69448eaa666d4d60927633bc8bf.json)　skills/harness/scripts/intake.py → test_chinese_instruction.ChineseInstruction.test_quoted_target　預期失敗訊息「quoted target authorized」

## 差異反查

| 編號與位置 | 類別 | 依據 | 理由及影響 |
|---|---|---|---|
| CHANGE-7e2df2f2ef6a43fb2291bc7e · app/.github/workflows/harness-70.yml -[1, 1] +[1, 1] | technical | TASK-1 | 驗收工作名稱從 7.0.4 改為 7.0.5。 CI 頁面可辨識本版工作。 |
| CHANGE-b31e32539286c7a41a0b7527 · app/README.md -[1, 1] +[1, 1] | technical | TASK-1 | 專案標題對齊新增的本機安裝包版本。 使用者可識別本文所對應版本。 |
| CHANGE-7893db930ae440e4a33f6a2e · app/README.md -[5, 1] +[5, 1] | technical | TASK-1 | 三個下載連結指向本版 VSIX、Skill 及練習包。 核對目標檔存在且列入雜湊清單。 |
| CHANGE-f05e6bfa809ba587236171a4 · app/README.md -[24, 0] +[24, 2] | technical | TASK-1 | 新增將問題放前面和來修正兩種示範，說明計畫審查及開工限制。 兩句都可由本版入口辨識，未向讀者承諾略過審查。 |
| CHANGE-edc6cc88455cd2e03118ee04 · app/dist/SHA256SUMS.txt -[18, 0] +[18, 1] | technical | TASK-1 | 登錄本版練習 ZIP 的 SHA-256。 重算雜湊以 83452b56 開頭，與 152 個成員的成品相符。 |
| CHANGE-47266961ccfa80b38793400b · app/dist/SHA256SUMS.txt -[37, 0] +[38, 1] | technical | TASK-1 | 新增獨立 Skill 的發行雜湊。 核對重播包與 CI 都使用 6711b4b7 開頭的同一份內容。 |
| CHANGE-05cfe3dc8ac0e9b549edffbc · app/dist/SHA256SUMS.txt -[56, 0] +[58, 1] | technical | TASK-1 | 補入 7.0.5 擴充套件摘要。 VSIX 實算值以 87c9dbd8 開頭，對上存檔。 |
| CHANGE-1f0e624b2e513b2e20b94e8d · app/dist/harness-example-7.0.5.zip -[1, 0] +[1, 0] | technical | TASK-1 | 重建與本版規格工具相符的本機練習包。 查驗新舊包同為 152 個成員，練習與參考實作的 Python 程式未變。 |
| CHANGE-64314222262a139641dc0b8d · app/dist/harness-skill-7.0.5.zip -[1, 0] +[1, 0] | technical | TASK-1 | 本版獨立安裝包收進辨識程式和具名回歸。 145 個成員，逐檔核對產品來源，另直接從 ZIP 匯入函式完成兩版重播。 |
| CHANGE-27c517dcd2b9187fc8e4602f · app/dist/harness-workflow-7.0.5.vsix -[1, 0] +[1, 0] | technical | TASK-1 | 擴充套件攜帶同一版 Skill。 核對 153 個成員及內含 Python 檔，測試與辨識器和獨立包相同。 |
| CHANGE-1672fce9b83e1ca15b8b6818 · app/docs/ci-gate-v7.0.yml -[39, 2] +[39, 2] | technical | TASK-1 | 同步示範下載路徑與預期雜湊。 版本及 SHA-256 對上本地 ZIP，遠端可下載性不在本機驗證範圍。 |
| CHANGE-a22c0acf3b89059c0ba4c90b · app/docs/replay-v7.0.json -[2, 1] +[2, 1] | technical | TASK-1 | 重播資料指向 7.0.5 練習包。 檔名與實際包一致，舊版題目及案例關聯保持原樣。 |
| CHANGE-c92460b844fc67801afb80cc · app/skills/harness/SKILL.md -[6, 1] +[6, 1] | technical | TASK-1 | 技能說明標題標為 7.0.5。 對齊獨立包及 VSIX 的版本標示。 |
| CHANGE-0e90eda3a5bf277ed37077f4 · app/skills/harness/agents/openai.yaml -[2, 1] +[2, 1] | technical | TASK-1 | 更新技能選單的顯示版本。 使用者能區辨本版與先前工具。 |
| CHANGE-c2c9cd386f455c418719d452 · app/skills/harness/scripts/intake.py -[335, 1] +[335, 2] | behavior | TASK-1, CLAIM-1, CLAIM-2, CLAIM-4, CLAIM-5, BE-1 | 沿用合法前綴，透過 @harness 後准許「來」或緊接將、把的語序。 原兩句不再需要「來」，同時攔下 -old、數字和子路徑等相似標記。 |
| CHANGE-65920b302630e1bb921047bc · app/skills/harness/scripts/intake.py -[341, 0] +[342, 5] | behavior | TASK-1, CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4, CLAIM-5, BE-1 | 新增有結尾限制的修正句，區分受詞、可選副詞與句末三種修正動詞。 支援一併、一起等原文變體，問句、附帶條件和缺動詞無法當作完整句。 |
| CHANGE-30fd056ce59ec060cb849bcc · app/skills/harness/scripts/intake.py -[342, 2] +[348, 7] | behavior | TASK-1, CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4, CLAIM-5, CLAIM-6, CLAIM-7, BE-1 | 共用英文與原有命令前綴，移出舊的寬鬆修好分支，另外限制無「來」的前置動詞。 「修正登入問題」可讀取，「修正登入問題的方法列成計畫」不能沿用前置動詞誤放。 |
| CHANGE-54a8bbe7d0732a7701074699 · app/skills/harness/scripts/intake.py -[349, 1] +[360, 1] | behavior | TASK-1, CLAIM-2, CLAIM-3, CLAIM-4, CLAIM-5, BE-1 | 讓既有技能路徑語法共用完整指令條件。 正確路徑可接將字句，路徑邊界仍受既有 path 分隔限制。 |
| CHANGE-3d518f1c007e9223d204a384 · app/skills/harness/scripts/intake.py -[351, 0] +[362, 6] | behavior | TASK-1, CLAIM-4, CLAIM-5, CLAIM-6, CLAIM-7, BE-1 | 保留一般 bug 及補測的舊句型，限定目標字元與修好後的合法分界。 前綴、空白與後續行動的正例可用，引號內修好及當成範例的動詞不獲授權。 |
| CHANGE-677614c19611c2913bd035b6 · app/skills/harness/scripts/intake.py -[352, 0] +[369, 7] | behavior | TASK-1, CLAIM-3, CLAIM-4, CLAIM-6, CLAIM-7, BE-1 | 讀出 issue，排除空目標、規劃、待批准後執行及計畫檔案。 PLAN.md 即使由行內程式碼表示也會檢查，避免文件修訂成為開工依據。 |
| CHANGE-69ad507cf30d88dc190bf8dd · app/skills/harness/scripts/intake.py -[360, 0] +[384, 1] | technical | TASK-1 | 說明含主管同意條件的尾句可能延後整體要求。 讓維護者了解為何需要整句判定。 |
| CHANGE-54e855ebdc54bb5fc093436d · app/skills/harness/scripts/intake.py -[361, 1] +[386, 3] | behavior | TASK-1, CLAIM-3, CLAIM-5, CLAIM-6, BE-1 | 擴充整句否決，處理等待核准、先評估與行動前再討論。 授權條件在逗號後仍生效。重播另確認「並補測」和「完成後再告知我」仍可接受。 |
| CHANGE-0acd838e0cb2527b5838fefc · app/skills/harness/scripts/intake.py -[367, 2] +[394, 2] | behavior | TASK-1, CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-5, CLAIM-6, CLAIM-7, BE-1 | 把問題目標的限制納入最終判定，並辨識修好後的名詞描述。 原話只在全部檢查後返回。修好後的畫面列為討論事項會被拒，修好後再補測則保留。 |
| CHANGE-7633138b037ff84dede566d1 · app/skills/harness/tests/test_chinese_instruction.py -[1, 0] +[1, 88] | test | TASK-1, CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4, CLAIM-5, CLAIM-6, CLAIM-7, CASE-01, CASE-02, CASE-03, CASE-04, CASE-05, CASE-06, CASE-07 | 新增七項具名 unittest 和暫存工作目錄，逐例核對原文、受限來源及舊捷徑。 測試只使用暫存資料，固定斷言與改前探針及紅綠燈雜湊一致，既有 test_start_instruction.py 保留。 |
| CHANGE-af92bbb2c99cbd5b24cd9a75 · app/vscode-extension/README.md -[1, 1] +[1, 1] | technical | TASK-1 | 擴充功能說明標題更新至 7.0.5。 套件內說明和中繼資料顯示相同版號。 |
| CHANGE-282735645dcf058d2c6938dc · app/vscode-extension/package.json -[5, 1] +[5, 1] | technical | TASK-1 | 擴充功能版本由 7.0.4 調到 7.0.5。 與 VSIX 名稱及套件清單一致。 |
