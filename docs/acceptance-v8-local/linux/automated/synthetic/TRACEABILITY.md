<!-- harness-v7 61db43dc56e9e9f89f05ba292fdddbe58798d43ca6a6334526827a41287b808d -->
# demo｜雙向一致性報告

**COMPLETE** · retrospective　此份快照只適用於下列版本。即時結果請執行 trace。

計畫版本 1b98bdb3b674e099cc92266b6ad4f12ae73dcf4b6d5bd3a88bd8d7fbe9897593

產品版本 2c0b6af520eaebd9f2259e7556715c7a2816d92c088f4023723f869436d81d04

[開發計畫](PLAN.md) · [驗收情境](scenarios.json)

- [計畫審查](reviews/7c74bfb342d6000ec323c8234d00bbbba3b2d7eecdf881077c7cbcb2833b2d82.json)　independent PASS　合成測試資料
- [實作審查](reviews/e75047f3db61aee1afc14639e9233f2b034d8f19dc0201ad84fc06ddd36785ae.json)　independent PASS　合成測試資料

| 項目 | 完成 | 必要 |
|---|---:|---:|
| 原話審查 | 3 | 3 |
| 實作審查 | 3 | 3 |
| 差異反查 | 2 | 2 |
| 承諾實證 | 3 | 3 |
| 產品反例 | 3 | 3 |
| 代表情境與 C1～C3 | 4 | 4 |
| C4 元件與直接相依 | 2 | 2 |
| 執行期觀測 | 5 | 5 |
| 詞彙核定 | 3 | 3 |
| 決議回歸 | 0 | 0 |

## 待處理事項

無未結項目

## C4 程式碼與實測對照

箭頭標示已核對的入口或直接相依。靜態關係的測試證明可觀察的行為，動態關係另附執行期依據。

### CMP-1　調撥規則

~~~mermaid
flowchart LR
  n0["庫管員"]
  subgraph scope["調撥規則"]
    n1["BE-1 · transfer"]
  end
  n0 -->|"LINK-1"| n1
~~~

**BE-1 · transfer**　app/stock.py L1

transfer(a, b, n) 計算兩倉餘額並一次回傳。

承諾　CLAIM-1、CLAIM-2、CLAIM-3
差異　CHANGE-3e2d021805addc900bed48f8

| 關係 | 入口或呼叫位置 | 審查判斷 | 案例與依據 | 實測收據 |
| --- | --- | --- | --- | --- |
| LINK-1 | BE-1 L1 | 核對庫存公開函式的呼叫與回傳值 | CLAIM-1 · CASE-01 · 原始碼審查與具名測試 | [TEST-1](evidence/3c9c5d9abad6b51529987781b566093fb62cbe78ec864d31e442a34a08caa8ef.json) · test_stock.WarehouseTransfer.test_CASE_01 |


## 使用者功能地圖

| 功能與 CASE | 前提與使用者操作 | 預期結果 | 本版觀測 | 檢查收據 | 需求與承諾 |
|---|---|---|---|---|---|
| 兩倉調撥 · CASE-01 | A 倉有 5 件庫存且 B 倉有 1 件 → 申請調撥 3 件 | A 倉剩餘 2 件、B 倉有 4 件，合計仍為 6 件 | 具名測試通過 1/1、TEST-1 兩倉讀值 True PASS | [TEST-1 PASS](evidence/3c9c5d9abad6b51529987781b566093fb62cbe78ec864d31e442a34a08caa8ef.json) | REQ-1、REQ-2、AC-1、CLAIM-1、CLAIM-3 |
| 兩倉調撥 · CASE-02 | A 倉有 3 件庫存且 B 倉有 1 件 → 申請調撥 3 件 | A 倉剩餘 0 件、B 倉有 4 件，合計仍為 4 件 | 具名測試通過 1/1、TEST-1 兩倉讀值 True PASS | [TEST-1 PASS](evidence/3c9c5d9abad6b51529987781b566093fb62cbe78ec864d31e442a34a08caa8ef.json) | REQ-1、REQ-2、AC-1、CLAIM-1、CLAIM-3 |
| 兩倉調撥 · CASE-03 | A 倉有 2 件庫存且 B 倉有 1 件 → 申請調撥 3 件 | 拒絕整筆調撥，兩倉分別保留 2 件及 1 件 | 具名測試通過 1/1、TEST-1 兩倉讀值 True PASS | [TEST-1 PASS](evidence/3c9c5d9abad6b51529987781b566093fb62cbe78ec864d31e442a34a08caa8ef.json) | REQ-1、REQ-2、AC-1、CLAIM-2、CLAIM-3 |
| 兩倉調撥 · CASE-04 | A 倉有 3 件庫存且 B 倉為空 → 申請由 A 倉調撥 3 件至 B 倉 | A 倉剩餘 0 件、B 倉有 3 件，兩倉合計仍為 3 件 | 具名測試通過 1/1、TEST-1 兩倉讀值 True PASS | [TEST-1 PASS](evidence/3c9c5d9abad6b51529987781b566093fb62cbe78ec864d31e442a34a08caa8ef.json) | REQ-1、REQ-2、AC-1、CLAIM-1、CLAIM-3 |
| 兩倉調撥 · CASE-05 | A 倉有 5 件庫存且 B 倉有 1 件 → 申請調撥 1 件 | A 倉剩餘 4 件、B 倉有 2 件，合計仍為 6 件 | 具名測試通過 1/1、TEST-1 兩倉讀值 True PASS | [TEST-1 PASS](evidence/3c9c5d9abad6b51529987781b566093fb62cbe78ec864d31e442a34a08caa8ef.json) | REQ-1、REQ-2、AC-1、CLAIM-1、CLAIM-3 |

## 靜態檢查

掃描 2 個檔案，結果 PASS。

## 統一領域語言

[工作詞彙表](GLOSSARY.md)

- TERM-001　調撥 → CLAIM-1, CLAIM-2
- TERM-002　庫存數量 → CLAIM-1, CLAIM-2, CLAIM-3
- ALIAS-001　移轉 → CLAIM-1, CLAIM-2
- TECH-001　transfer → CLAIM-1, CLAIM-2

## 語意規則與探索

- RULE-01 · SRC-1　設計兩倉調撥功能 → CLAIM-1
- RULE-02 · SRC-2　數量不足時不准部分移轉 → CLAIM-2
- RULE-03 · SRC-3　兩倉總量必須保持不變 → CLAIM-3
- PROBE-01 · transfer → CASE-03

## 決議與回歸案例


## CLAIM-1　轉移完整數量

足額時。禁止 少轉或拒絕。

風險 transfer　驗法 比對兩倉餘額

SRC-1, SRC-2 → REQ-1 → AC-1 → BE-1 → TASK-1

對應差異　CHANGE-3e2d021805addc900bed48f8, CHANGE-3ddb02ca1b46fdf82b6ef17c

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-01 · TEST-1 · test_stock.WarehouseTransfer.test_CASE_01 | 足額餘額 | app/test_stock.py L18 | [PASS](evidence/3c9c5d9abad6b51529987781b566093fb62cbe78ec864d31e442a34a08caa8ef.json) |
| CASE-02 · TEST-1 · test_stock.WarehouseTransfer.test_CASE_02 | 足額餘額 | app/test_stock.py L18 | [PASS](evidence/3c9c5d9abad6b51529987781b566093fb62cbe78ec864d31e442a34a08caa8ef.json) |
| CASE-04 · TEST-1 · test_stock.WarehouseTransfer.test_CASE_04 | 足額餘額 | app/test_stock.py L18 | [PASS](evidence/3c9c5d9abad6b51529987781b566093fb62cbe78ec864d31e442a34a08caa8ef.json) |
| CASE-05 · TEST-1 · test_stock.WarehouseTransfer.test_CASE_05 | 足額餘額 | app/test_stock.py L18 | [PASS](evidence/3c9c5d9abad6b51529987781b566093fb62cbe78ec864d31e442a34a08caa8ef.json) |

- FAULT-1　[PASS](evidence/3c9c5d9abad6b51529987781b566093fb62cbe78ec864d31e442a34a08caa8ef.json)　stock.py → test_stock.WarehouseTransfer.test_CASE_02　預期失敗訊息「balance mismatch」

## CLAIM-2　兩倉維持原值

庫存不足。禁止 部分調撥。

風險 transfer　驗法 比對初始餘額

SRC-1, SRC-2 → REQ-1 → AC-1 → BE-1 → TASK-1

對應差異　CHANGE-3e2d021805addc900bed48f8, CHANGE-3ddb02ca1b46fdf82b6ef17c

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-03 · TEST-1 · test_stock.WarehouseTransfer.test_CASE_03 | 拒絕整筆 | app/test_stock.py L18 | [PASS](evidence/3c9c5d9abad6b51529987781b566093fb62cbe78ec864d31e442a34a08caa8ef.json) |

- FAULT-2　[PASS](evidence/3c9c5d9abad6b51529987781b566093fb62cbe78ec864d31e442a34a08caa8ef.json)　stock.py → test_stock.WarehouseTransfer.test_CASE_03　預期失敗訊息「balance mismatch」

## CLAIM-3　兩倉總數不變

每次調撥。禁止 產生或遺失庫存。

風險 transfer　驗法 核對前後合計

SRC-3 → REQ-2 → AC-1 → BE-1 → TASK-1

對應差異　CHANGE-3e2d021805addc900bed48f8, CHANGE-3ddb02ca1b46fdf82b6ef17c

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-01 · TEST-1 · test_stock.WarehouseTransfer.test_CASE_01 | 兩倉合計 | app/test_stock.py L17 | [PASS](evidence/3c9c5d9abad6b51529987781b566093fb62cbe78ec864d31e442a34a08caa8ef.json) |
| CASE-02 · TEST-1 · test_stock.WarehouseTransfer.test_CASE_02 | 兩倉合計 | app/test_stock.py L17 | [PASS](evidence/3c9c5d9abad6b51529987781b566093fb62cbe78ec864d31e442a34a08caa8ef.json) |
| CASE-03 · TEST-1 · test_stock.WarehouseTransfer.test_CASE_03 | 兩倉合計 | app/test_stock.py L17 | [PASS](evidence/3c9c5d9abad6b51529987781b566093fb62cbe78ec864d31e442a34a08caa8ef.json) |
| CASE-04 · TEST-1 · test_stock.WarehouseTransfer.test_CASE_04 | 兩倉合計 | app/test_stock.py L17 | [PASS](evidence/3c9c5d9abad6b51529987781b566093fb62cbe78ec864d31e442a34a08caa8ef.json) |
| CASE-05 · TEST-1 · test_stock.WarehouseTransfer.test_CASE_05 | 兩倉合計 | app/test_stock.py L17 | [PASS](evidence/3c9c5d9abad6b51529987781b566093fb62cbe78ec864d31e442a34a08caa8ef.json) |

- FAULT-3　[PASS](evidence/3c9c5d9abad6b51529987781b566093fb62cbe78ec864d31e442a34a08caa8ef.json)　stock.py → test_stock.WarehouseTransfer.test_CASE_01　預期失敗訊息「quantity mismatch」

## 差異反查

| 編號與位置 | 類別 | 依據 | 理由及影響 |
|---|---|---|---|
| CHANGE-3e2d021805addc900bed48f8 · app/stock.py -[1, 0] +[1, 2] | behavior | TASK-1, CLAIM-1, CLAIM-2, CLAIM-3, BE-1 | 測試合成 CHANGE-3e2d021805addc900bed48f8 調撥 |
| CHANGE-3ddb02ca1b46fdf82b6ef17c · app/test_stock.py -[1, 0] +[1, 24] | test | TASK-1, CLAIM-1, CLAIM-2, CLAIM-3, CASE-01, CASE-02, CASE-03, CASE-04, CASE-05 | 測試合成 CHANGE-3ddb02ca1b46fdf82b6ef17c 調撥 |
