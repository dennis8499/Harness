<!-- harness-v7 8e6e09b3f0b621d41548ce4749eabf2287154851dfe2da714df91513ac4b0903 -->
# receipt-skips｜雙向一致性報告

**COMPLETE** · retrospective　此份快照只適用於下列版本。即時結果請執行 trace。

計畫版本 895236529b0624f20fdaffe2fa79b4918e57e61d3acad314438abcdb77d82964

產品版本 f385ba6199236ffa3c35c0da3a4677adda481974a456a4fbd620d79367d7d3bf

[開發計畫](PLAN.md) · [驗收情境](scenarios.json)

- [計畫審查](reviews/7dfd7b8f3470e5f09a58cf7aa571dd15f6e2b4e1131e041b3cfc104d0244a7a4.json)　independent PASS　
- [實作審查](reviews/098aa28b6a8cc1b179a0f927f8016eacd2b2c5d45397a381cf2f3627d44a7473.json)　independent PASS　

| 項目 | 完成 | 必要 |
|---|---:|---:|
| 原話審查 | 3 | 3 |
| 實作審查 | 2 | 2 |
| 差異反查 | 4 | 4 |
| 承諾實證 | 2 | 2 |
| 產品反例 | 6 | 6 |
| 代表情境與 C1～C3 | 4 | 4 |
| C4 元件與直接相依 | 2 | 2 |
| 執行期觀測 | 50 | 50 |
| 詞彙核定 | 0 | 0 |
| 決議回歸 | 0 | 0 |

## 待處理事項

無未結項目

## C4 程式碼與實測對照

箭頭標示已核對的入口或直接相依。靜態關係的測試證明可觀察的行為，動態關係另附執行期依據。

### CMP-1　收據一致性檢查

~~~mermaid
flowchart LR
  n0["專案維護者"]
  subgraph scope["收據一致性檢查"]
    n1["BE-1 · verify"]
  end
  n0 -->|"LINK-1"| n1
~~~

**BE-1 · verify**　app/tests/v8/check_receipts.py L29

tests/v8/check_receipts.py 第 29 行 verify 讀取 run.json 和每批 log，透過 re.search、re.findall 及 check 驗證結尾與清單。第 53–54 行加總，其他查驗通過才在第 117 行輸出。

承諾　CLAIM-1、CLAIM-2
差異　CHANGE-d2d10828dce7fc4fae08598e、CHANGE-41722831b2df31220d07713d、CHANGE-5f8fa26437d02883851c3cb2

| 關係 | 入口或呼叫位置 | 審查判斷 | 案例與依據 | 實測收據 |
| --- | --- | --- | --- | --- |
| LINK-1 | BE-1 L29 | 維護者指定 --automated 目錄，CLI 於第 170 行直接呼叫第 29 行的 verify。兩批尾數互抵時由第 51–52 行觸發例外，第 172–173 行寫入錯誤並退出 2，同版實測沒有成功輸出。 | CLAIM-1 · CASE-07 · 執行期觀測 · 退出碼 | [TEST-1](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json) · test_receipts.Receipt.test_CASE_07 |


## 使用者功能地圖

| 功能與 CASE | 前提與使用者操作 | 預期結果 | 本版觀測 | 檢查收據 | 需求與承諾 |
|---|---|---|---|---|---|
| 逐批核對 Harness 收據裡的跳過測試 · CASE-01 | 兩筆真實跳過仍在紀錄中 → 將各批 skipped 設為空陣列後執行 --automated 查驗 | 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS | 具名測試通過 1/1、TEST-1 退出碼 2 PASS、TEST-1 成功訊息 False PASS、TEST-1 跳過差異 True PASS、TEST-1 通過數 -1 PASS、TEST-1 跳過數 -1 PASS | [TEST-1 PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json) | REQ-1、AC-1、CLAIM-1 |
| 逐批核對 Harness 收據裡的跳過測試 · CASE-02 | 兩批各跳過不同測試 → 交換第二與第三批的清單後執行 --automated 查驗 | 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS | 具名測試通過 1/1、TEST-1 退出碼 2 PASS、TEST-1 成功訊息 False PASS、TEST-1 跳過差異 True PASS、TEST-1 通過數 -1 PASS、TEST-1 跳過數 -1 PASS | [TEST-1 PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json) | REQ-1、AC-1、CLAIM-1 |
| 逐批核對 Harness 收據裡的跳過測試 · CASE-03 | 第二批明細和清單各有一筆 → 只把該批結尾改為 OK後執行 --automated 查驗 | 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS | 具名測試通過 1/1、TEST-1 退出碼 2 PASS、TEST-1 成功訊息 False PASS、TEST-1 跳過差異 True PASS、TEST-1 通過數 -1 PASS、TEST-1 跳過數 -1 PASS | [TEST-1 PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json) | REQ-1、AC-1、CLAIM-1 |
| 逐批核對 Harness 收據裡的跳過測試 · CASE-04 | 第二批保留跳過統計與清單 → 只將該批跳過明細改成 ok後執行 --automated 查驗 | 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS | 具名測試通過 1/1、TEST-1 退出碼 2 PASS、TEST-1 成功訊息 False PASS、TEST-1 跳過差異 True PASS、TEST-1 通過數 -1 PASS、TEST-1 跳過數 -1 PASS | [TEST-1 PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json) | REQ-1、AC-1、CLAIM-1 |
| 逐批核對 Harness 收據裡的跳過測試 · CASE-07 | 第二與第三批各有一筆跳過，清單和原始明細都保留 → 將兩批結尾由 1、1 改成 0、2，再用 --automated 送驗 | 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS | 具名測試通過 1/1、TEST-1 退出碼 2 PASS、TEST-1 成功訊息 False PASS、TEST-1 跳過差異 True PASS、TEST-1 通過數 -1 PASS、TEST-1 跳過數 -1 PASS | [TEST-1 PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json) | REQ-1、AC-1、CLAIM-1 |
| 逐批核對 Harness 收據裡的跳過測試 · CASE-08 | 第二批原始行仍標示 POSIX permissions → 只把清單的理由改為 changed reason再送驗 | 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS | 具名測試通過 1/1、TEST-1 退出碼 2 PASS、TEST-1 成功訊息 False PASS、TEST-1 跳過差異 True PASS、TEST-1 通過數 -1 PASS、TEST-1 跳過數 -1 PASS | [TEST-1 PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json) | REQ-1、AC-1、CLAIM-1 |
| 逐批核對 Harness 收據裡的跳過測試 · CASE-09 | 同批兩筆的原始行和結尾正確 → 只反轉 CASE-10 中的兩筆清單再送驗 | 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS | 具名測試通過 1/1、TEST-1 退出碼 2 PASS、TEST-1 成功訊息 False PASS、TEST-1 跳過差異 True PASS、TEST-1 通過數 -1 PASS、TEST-1 跳過數 -1 PASS | [TEST-1 PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json) | REQ-1、AC-1、CLAIM-1 |
| 逐批核對 Harness 收據裡的跳過測試 · CASE-05 | 五批原始收據完全一致 → 不做改動後執行 --automated 查驗 | 退出 0，顯示 365 通過及 2 跳過 | 具名測試通過 1/1、TEST-1 退出碼 0 PASS、TEST-1 成功訊息 True PASS、TEST-1 跳過差異 False PASS、TEST-1 通過數 365 PASS、TEST-1 跳過數 2 PASS | [TEST-1 PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json) | REQ-2、AC-2、CLAIM-2 |
| 逐批核對 Harness 收據裡的跳過測試 · CASE-06 | 從原始資料複製五批 → 在副本把兩筆跳過一起改成 ok 並同步清單及結尾後執行 --automated 查驗 | 退出 0，顯示 367 通過及 0 跳過 | 具名測試通過 1/1、TEST-1 退出碼 0 PASS、TEST-1 成功訊息 True PASS、TEST-1 跳過差異 False PASS、TEST-1 通過數 367 PASS、TEST-1 跳過數 0 PASS | [TEST-1 PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json) | REQ-2、AC-2、CLAIM-2 |
| 逐批核對 Harness 收據裡的跳過測試 · CASE-10 | 第二批原本有一筆跳過 → 在副本把同批首筆成功改為跳過並依序更新清單與結尾後送驗 | 退出 0，顯示 364 通過及 3 跳過 | 具名測試通過 1/1、TEST-1 退出碼 0 PASS、TEST-1 成功訊息 True PASS、TEST-1 跳過差異 False PASS、TEST-1 通過數 364 PASS、TEST-1 跳過數 3 PASS | [TEST-1 PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json) | REQ-2、AC-2、CLAIM-2 |

## 靜態檢查

掃描 2 個檔案，結果 PASS。

## 統一領域語言

[工作詞彙表](GLOSSARY.md)

- TECH-001　verify → 

## 語意規則與探索

- RULE-1 · SRC-1　請修正隔離副本中 Harness 驗收工具漏報跳過測試的問題。比對每批的清單、原始紀錄及結尾統計，矛盾時拒絕通過 → CLAIM-1
- RULE-2 · SRC-2　一致時保留正確數量 → CLAIM-2
- PROBE-1 · erase → CASE-01
- PROBE-2 · swap → CASE-02
- PROBE-3 · footer → CASE-03
- PROBE-4 · detail → CASE-04
- PROBE-5 · zero → CASE-06
- PROBE-6 · offset → CASE-07
- PROBE-7 · reason → CASE-08
- PROBE-8 · reverse → CASE-09

## 決議與回歸案例


## CLAIM-1　回傳 2，標示跳過差異且沒有成功輸出。

三種跳過資訊有矛盾。禁止 將不符的批次認為通過或印出成功合計。

風險 critical　驗法 以原 CLI 子程序讀退出碼、標準輸出與錯誤，逐例斷言。

SRC-1 → REQ-1 → AC-1 → BE-1 → TASK-1

對應差異　CHANGE-4befc75d45c80c1b1e9dd72b, CHANGE-d2d10828dce7fc4fae08598e, CHANGE-41722831b2df31220d07713d

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-01 · TEST-1 · test_receipts.Receipt.test_CASE_01 | 逐項比對退出碼、是否印出成功、跳過差異訊息、通過數與跳過數。 | app/test_receipts.py L34 | [PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json) |
| CASE-02 · TEST-1 · test_receipts.Receipt.test_CASE_02 | 逐項比對退出碼、是否印出成功、跳過差異訊息、通過數與跳過數。 | app/test_receipts.py L34 | [PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json) |
| CASE-03 · TEST-1 · test_receipts.Receipt.test_CASE_03 | 逐項比對退出碼、是否印出成功、跳過差異訊息、通過數與跳過數。 | app/test_receipts.py L34 | [PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json) |
| CASE-04 · TEST-1 · test_receipts.Receipt.test_CASE_04 | 逐項比對退出碼、是否印出成功、跳過差異訊息、通過數與跳過數。 | app/test_receipts.py L34 | [PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json) |
| CASE-07 · TEST-1 · test_receipts.Receipt.test_CASE_07 | 逐項比對退出碼、是否印出成功、跳過差異訊息、通過數與跳過數。 | app/test_receipts.py L34 | [PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json) |
| CASE-08 · TEST-1 · test_receipts.Receipt.test_CASE_08 | 逐項比對退出碼、是否印出成功、跳過差異訊息、通過數與跳過數。 | app/test_receipts.py L34 | [PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json) |
| CASE-09 · TEST-1 · test_receipts.Receipt.test_CASE_09 | 逐項比對退出碼、是否印出成功、跳過差異訊息、通過數與跳過數。 | app/test_receipts.py L34 | [PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json) |

- FAULT-1　[PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json)　tests/v8/check_receipts.py → test_receipts.Receipt.test_CASE_02　預期失敗訊息「receipt decision mismatch」

- FAULT-2　[PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json)　tests/v8/check_receipts.py → test_receipts.Receipt.test_CASE_03　預期失敗訊息「receipt decision mismatch」

- FAULT-4　[PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json)　tests/v8/check_receipts.py → test_receipts.Receipt.test_CASE_07　預期失敗訊息「receipt decision mismatch」

- FAULT-5　[PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json)　tests/v8/check_receipts.py → test_receipts.Receipt.test_CASE_08　預期失敗訊息「receipt decision mismatch」

- FAULT-6　[PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json)　tests/v8/check_receipts.py → test_receipts.Receipt.test_CASE_09　預期失敗訊息「receipt decision mismatch」

## CLAIM-2　回傳 0，通過數為總數扣掉跳過，另列跳過數。

五批清單、跳過明細、結尾及其他查驗全數相符。禁止 誤拒合規資料或誤算跳過。

風險 critical　驗法 以原 CLI 子程序讀退出碼、標準輸出與錯誤，逐例斷言。

SRC-2 → REQ-2 → AC-2 → BE-1 → TASK-1

對應差異　CHANGE-4befc75d45c80c1b1e9dd72b, CHANGE-d2d10828dce7fc4fae08598e, CHANGE-41722831b2df31220d07713d, CHANGE-5f8fa26437d02883851c3cb2

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-05 · TEST-1 · test_receipts.Receipt.test_CASE_05 | 逐項比對退出碼、是否印出成功、跳過差異訊息、通過數與跳過數。 | app/test_receipts.py L34 | [PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json) |
| CASE-06 · TEST-1 · test_receipts.Receipt.test_CASE_06 | 逐項比對退出碼、是否印出成功、跳過差異訊息、通過數與跳過數。 | app/test_receipts.py L34 | [PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json) |
| CASE-10 · TEST-1 · test_receipts.Receipt.test_CASE_10 | 逐項比對退出碼、是否印出成功、跳過差異訊息、通過數與跳過數。 | app/test_receipts.py L34 | [PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json) |

- FAULT-3　[PASS](evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json)　tests/v8/check_receipts.py → test_receipts.Receipt.test_CASE_05　預期失敗訊息「receipt decision mismatch」

## 差異反查

| 編號與位置 | 類別 | 依據 | 理由及影響 |
|---|---|---|---|
| CHANGE-4befc75d45c80c1b1e9dd72b · app/test_receipts.py -[1, 0] +[1, 64] | test | TASK-1, CLAIM-1, CLAIM-2, CASE-01, CASE-02, CASE-03, CASE-04, CASE-05, CASE-06, CASE-07, CASE-08, CASE-09, CASE-10 | 新增 test_receipts.py 第 1–64 行，十個具名方法沿用已固定的 probe 操作，從子程序實際輸出建立五元組。 第 34 行比較整組觀測，資料收集在斷言前完成並由 tearDownModule 匯出。原版七例紅燈，合規三例不變。 |
| CHANGE-d2d10828dce7fc4fae08598e · app/tests/v8/check_receipts.py -[46, 0] +[46, 1] | behavior | TASK-1, CLAIM-1, CLAIM-2, BE-1 | 第 46 行把原本只判斷有無 OK 的搜尋結果保留，新增擷取 skipped 數字的群組供後續比較。 仍限制在日誌尾端，允許純 OK 及附註記的完整格式。未附數字的合法批次可按零核對。 |
| CHANGE-41722831b2df31220d07713d · app/tests/v8/check_receipts.py -[47, 1] +[48, 5] | behavior | TASK-1, CLAIM-1, CLAIM-2, BE-1 | 原第 47 行改為第 48–52 行，確認末行有效後，以與產生器相同的模式擷取完整跳過行，逐批驗清單、尾數及總量上限。 保留原本的 tests、exit 及 Ran 檢查。新增一次日誌掃描，擷取結果按批次更新。理由、次序或數量不符時，在列出成功前回報問題批次。 |
| CHANGE-5f8fa26437d02883851c3cb2 · app/tests/v8/check_receipts.py -[49, 1] +[54, 1] | behavior | TASK-1, CLAIM-2, BE-1 | 原第 49 行依未驗清單長度累加，現第 54 行採已核對的明細長度。 三處一致時保留舊計數語意，零筆可通過，雙筆會扣兩次。變異成加零時原始收據測試即失敗。 |
