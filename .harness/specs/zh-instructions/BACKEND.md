# 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令｜後端開發文件

**正式版**　計畫審查 PASS　規格驗證 VERIFIED

內容版本 `4f408593c298d7398262e79662c0f02ea36d9c5ba1c6feed79fc8104b791a496`

[統一領域語言](GLOSSARY.md) · [開發計畫](PLAN.md) · [需求快照](request.json) · [情境](scenarios.json) · [驗證結果](verification/results.json) · [反例](verification/counterexamples.json)

[本版審查紀錄](reviews/0ba5720481e1e580ac169229b8172cc805d0beac4c848b1a6c3b7ac32fcfac4e.json)

## BE-1　中文開工指令語序（修改）

Harness 7.0.4 要求透過 @harness 後面接「來」且動詞在前，另有狹窄的「請把…修好」特例。兩次實際請求均在開工前被擋下。

契約核對 **PASS**　修改，核對 0 個欄位，skills/harness/scripts/intake.py · implementation_instruction

技術名稱　TECH-1

- 位置　app / skills/harness/scripts/intake.py · implementation_instruction
- 現況 SHA-256　921cc99a83ff2822521526cf7ce30515d38438c8a8e9b71306f7585ea969fcaf

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | intake.implementation_instruction | CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4, CLAIM-5, CLAIM-6, CLAIM-7 |
| 請求與 DTO | 直接文字 request 或後續回覆 reply，僅允許完整技能名稱，動詞可在問題之後。 | CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4, CLAIM-5, CLAIM-6, CLAIM-7 |
| 回應與 DTO | 符合時回傳原始文字，否則沿用 ValueError，流程不登錄開工授權。 | CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4, CLAIM-5, CLAIM-6, CLAIM-7 |
| 業務規則 | 先區分直接輸入和參考資料，再辨識完整技能標記與明確的問題修正句。動詞在後時限制目標、意圖與句尾，仍由共用檢查否決暫緩和問句。 支援將或把加上問題名稱，可接也、一起或一併，句末為修正、修好或修復。透過 @harness 後可用空白分隔，保留「來修正」的舊語序。舊「請把…修好」也須排除計畫書、評估與引用動詞，保留直接要求修好及補測的表達。 | CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4, CLAIM-5, CLAIM-6, CLAIM-7 |
| 權限 | 只採計直接輸入或回覆，維持審查及開工版本要求。 | 背景 · 本機工作副本，不改作業系統權限。 |
| 錯誤碼 | 問題名稱中含規劃或暫緩、句尾帶問句、來源錯誤或引用資料不作開工指令。 | CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4, CLAIM-5, CLAIM-6, CLAIM-7 |
| 交易範圍 | 沿用同一版證據界限 | 背景 · 保持既有命令交易範圍。 |
| 資料存取 | 不改資料表 | 背景 · 沿用現有證據儲存格式及檔案路徑。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-1, REQ-1, AC-1 | 本次直接輸入「請幫我透過 @harness 將中文指令語序辨識的問題也一起修正」 → 逐字回傳原話，保留原始來源，不允許傳入替代引文 | 漏判原始指令或改寫原句 | critical · 由 request.json 的直接輸入段落辨識指令 | CASE-01 | BE-1, TASK-1 | TEST-1 |
| CLAIM-2, REQ-2, AC-1 | 上次回覆「請幫我透過 @harness 將額外發現的空決議清單問題也一起修正」及直接修正變體 → 明確請求可辨識，保留原有空白、大小寫與句末標點 | 只接受一條固定字串或只支援一種來源 | critical · 由 reply 傳入完整原句，覆核將或把、問題、也一起或一併及修正動詞的順序 | CASE-02 | BE-1, TASK-1 | TEST-1 |
| CLAIM-3, REQ-3, AC-2 | 相同語句帶有疑問、否定、討論、計畫書或暫緩限制 → 拒絕開工，保留原本的規劃終點 | 把問句、前置評估或否定文字當作直接開工指令 | critical · 檢查問題名稱、後續文字和整段原始語意 | CASE-03 | BE-1, TASK-1 | TEST-1 |
| CLAIM-4, REQ-4, AC-2 | 輸入有相近的技能名稱、路徑後綴、引文、行內程式碼、附件或不完整指令 → 上述輸入不產生開工指示 | 借用附件、片段或其他技能的文字授權 | critical · 分別檢查正文與引用資料，核對完整技能標記和動詞 | CASE-04 | BE-1, TASK-1 | TEST-1 |
| CLAIM-5, REQ-5, AC-2 | 先前直接要求「請幫我透過 @harness來修正這12個問題」及既有中英文開工語句 → 有效指令逐字保留，只有開始執行或詢問時仍拒絕 | 修正語序時改變既有指令的判斷 | standard · 逐句比對既有動詞在前的請求及不明確的反例 | CASE-05 | BE-1, TASK-1 | TEST-1 |
| CLAIM-6, REQ-6, AC-3 | 直接輸入「請把計畫書中的問題修好」 → 不登錄計畫書修訂、評估或暫緩文字為實作指令 | 舊的請把修好捷徑略過意圖限制 | critical · 從回覆讀取舊句型，覆核問題所在的文件與限制 | CASE-06 | BE-1, TASK-1 | TEST-1 |
| CLAIM-7, REQ-7, AC-3 | 使用者只是要求把「登入問題修好」列為待討論事項 → 拒絕把引號內的修好或用作範例的句段當成開工指令 | 從引文中取得開工授權 | critical · 檢查被引用的動詞與後續實際要求 | CASE-07 | BE-1, TASK-1 | TEST-1 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-1, AC-1, CASE-01, CLAIM-1 | 本次直接輸入「請幫我透過 @harness 將中文指令語序辨識的問題也一起修正」，由 request.json 的直接輸入段落辨識指令 | 逐字回傳原話，保留原始來源，不允許傳入替代引文　[false,true,false,true] → true | TASK-1 | TEST-1 | MUT-1 |
| REQ-2, AC-1, CASE-02, CLAIM-2 | 上次回覆「請幫我透過 @harness 將額外發現的空決議清單問題也一起修正」及直接修正變體，由 reply 傳入完整原句，覆核將或把、問題、也一起或一併及修正動詞的順序 | 明確請求可辨識，保留原有空白、大小寫與句末標點　[false,false,true,true] → true | TASK-1 | TEST-1 | MUT-2 |
| REQ-3, AC-2, CASE-03, CLAIM-3 | 相同語句帶有疑問、否定、討論、計畫書或暫緩限制，檢查問題名稱、後續文字和整段原始語意 | 拒絕開工，保留原本的規劃終點　[true,true,true] → false | TASK-1 | TEST-1 | MUT-3 |
| REQ-4, AC-2, CASE-04, CLAIM-4 | 輸入有相近的技能名稱、路徑後綴、引文、行內程式碼、附件或不完整指令，分別檢查正文與引用資料，核對完整技能標記和動詞 | 上述輸入不產生開工指示　[false,true,false] → false | TASK-1 | TEST-1 | MUT-4 |
| REQ-5, AC-2, CASE-05, CLAIM-5 | 先前直接要求「請幫我透過 @harness來修正這12個問題」及既有中英文開工語句，逐句比對既有動詞在前的請求及不明確的反例 | 有效指令逐字保留，只有開始執行或詢問時仍拒絕　[true,true,false] → true | TASK-1 | TEST-1 | MUT-5 |
| REQ-6, AC-3, CASE-06, CLAIM-6 | 直接輸入「請把計畫書中的問題修好」，從回覆讀取舊句型，覆核問題所在的文件與限制 | 不登錄計畫書修訂、評估或暫緩文字為實作指令　[true,true,false] → false | TASK-1 | TEST-1 | MUT-6 |
| REQ-7, AC-3, CASE-07, CLAIM-7 | 使用者只是要求把「登入問題修好」列為待討論事項，檢查被引用的動詞與後續實際要求 | 拒絕把引號內的修好或用作範例的句段當成開工指令　[true,false,true] → false | TASK-1 | TEST-1 | MUT-7 |

- TEST-1　用隔離 Python 執行具名案例，分別檢查兩條輸入路徑的原始引文、授權限制和相容性。。各例符合預期且無跳過

## 驗證範圍

布林模型核對來源與判斷組合。字串、空白、路徑、附件和重播另用產品實測。CLI 無法驗證發言人身分。

本版以需求與固定的現況證據為依據。產品行為仍須在實作後依 CASE 實測。
