# 兩倉調撥｜開發計畫

**正式計畫**　工作代號 demo　類型 feature　計畫審查 PASS

內容版本 `53d2d27c3e7fa544f8cc085b41c4a0b3560440ac18c9445526639901b4ef722c`

## 1. 目標及成功條件

庫管員能將庫存由 A 倉移往 B 倉，且總量不變。

- 使用者　負責調撥的庫管人員
- 成功條件　對足額、剛好足額、不足、空倉及單件情境正確更新或保留兩倉餘額。

## 2. 需求與範圍

設計兩倉調撥功能，數量不足時不准部分移轉，兩倉總量必須保持不變。

- 納入　一次正整數調撥，暫不含重送與並行請求。
- 排除　資料庫併發、負數調撥及跨單位換算。

### 現況與影響

獨立示例，只有兩倉的期初庫存，無既有程式。

這是獨立練習。來源為需求帳內的示例決議 D1，沒有既有倉儲程式。
假設以整件為單位，只有 A 與 B 兩倉，轉入倉無上限。重送與並發留待後續討論。

## 3. 使用情境與預期結果

| 功能 | 前提 | 操作 | 預期結果 | 案例 |
| --- | --- | --- | --- | --- |
| 兩倉調撥 | A 倉有 5 件庫存且 B 倉有 1 件 | 申請調撥 3 件 | A 倉剩餘 2 件、B 倉有 4 件，合計仍為 6 件 | CASE-01 |
| 兩倉調撥 | A 倉有 3 件庫存且 B 倉有 1 件 | 申請調撥 3 件 | A 倉剩餘 0 件、B 倉有 4 件，合計仍為 4 件 | CASE-02 |
| 兩倉調撥 | A 倉有 2 件庫存且 B 倉有 1 件 | 申請調撥 3 件 | 拒絕整筆調撥，兩倉分別保留 2 件及 1 件 | CASE-03 |

## 4. C1 系統情境

足額時一次移轉申請的全部件數，否則保留兩倉餘額。

箭頭由發起端指向接收端。以下描述預期設計，實作結果另見同版追溯報告。

~~~mermaid
flowchart LR
  n0["使用者 · 庫管員"]
  n1["系統 · 兩倉調撥"]
  n0 -->|"辦理兩倉調撥"| n1
~~~

| 發起端 | 互動 | 接收端 | 關係與依據 |
| --- | --- | --- | --- |
| 使用者 · 庫管員 | 辦理兩倉調撥 | 系統 · 兩倉調撥 | LINK-1 · CLAIM-1、CLAIM-2、CLAIM-3 |

- 庫管員　指定調撥數量並核對兩倉餘額。

## 5. C2 容器與資料流

~~~mermaid
flowchart LR
  n0["使用者 · 庫管員"]
  subgraph scope["兩倉調撥"]
    n1["容器 · 庫存運算（Python）"]
  end
  n0 -->|"輸入庫存與件數並取得餘額 · 函式呼叫"| n1
~~~

| 發起端 | 互動 | 接收端 | 關係與依據 |
| --- | --- | --- | --- |
| 使用者 · 庫管員 | 輸入庫存與件數並取得餘額 · 函式呼叫 | 容器 · 庫存運算（Python） | LINK-1 · CLAIM-1、CLAIM-2、CLAIM-3 |

| 容器 | 技術 | 責任 |
| --- | --- | --- |
| 庫存運算 | Python | 單次記憶體運算，回傳結果，不持久化。 |

## 6. C3 元件與變更

### 庫存運算

單次記憶體運算，回傳結果，不持久化。

~~~mermaid
flowchart LR
  n0["使用者 · 庫管員"]
  subgraph scope["庫存運算"]
    n1["元件 · 調撥規則"]
  end
  n0 -->|"輸入庫存與件數並取得餘額 · 函式呼叫"| n1
~~~

| 發起端 | 互動 | 接收端 | 關係與依據 |
| --- | --- | --- | --- |
| 使用者 · 庫管員 | 輸入庫存與件數並取得餘額 · 函式呼叫 | 元件 · 調撥規則 | LINK-1 · CLAIM-1、CLAIM-2、CLAIM-3 |

**CMP-1　調撥規則**　足額時一次移轉申請的全部件數，否則保留兩倉餘額。

| 設計 | 位置 | 變更或保留依據 | 任務 | 代表案例 | 驗收與測試 |
| --- | --- | --- | --- | --- | --- |
| [BE-1](BACKEND.md) · 新增 | app/stock.py · transfer | 新增純函式 | TASK-1 | CASE-01、CASE-02、CASE-03 | AC-1、TEST-1 |

## 7. 介面與資料契約

輸入兩倉庫存與調撥量，原子更新後傳回兩倉餘額。庫存不足則維持原值。

在 stock.py 公開 transfer(a, b, n)，輸入非負整數庫存及正整數件數，輸出 [A 餘額, B 餘額]。兩筆變化一起回傳。

### 現況依據與影響範圍

- 原始依據　[request.json](<request.json>)
- app（.，修改及驗證）　示範庫存公開介面與其測試

### 規則與不變條件

- **REQ-1**　足額時等量移轉，不足時拒絕整筆。（示例決議 D1）　TERM-001, TERM-002
- **REQ-2**　兩倉合計數量保持不變。（示例庫存規則）　TERM-002

### 三層開發文件

[前端](FRONTEND.md) · [後端](BACKEND.md) · [資料表](DB-TABLES.md) · [需求快照](request.json)

- FE-1　PASS　純函式，沒有畫面或持久化。
- BE-1　PASS　新增，核對 0 個欄位，stock.py · transfer
- DB-1　PASS　純函式，沒有畫面或持久化。

## 8. 開發順序與交付

### TASK-1　以公開介面測試足額、臨界值和拒絕，再實作調撥

- 修改　app　stock.py, test_stock.py
- 前置任務　無
- 交付　可呼叫的調撥函式及回歸測試（AC-1）

## 9. 產品驗收

### AC-1　足額全數移轉，不足兩倉不變，合計守恆。

- 前提　兩倉庫存非負
- 操作　申請由 A 至 B 的正整數調撥
- 獨立依據　依決議 D1 計算 A 倉剩餘量，B 倉為期初總量扣去 A 倉剩餘量。
- [5, 1, 3] → 預期 [2, 4]
- [3, 1, 3] → 預期 [0, 4]
- [2, 1, 3] → 預期 [2, 1]
- [3, 0, 3] → 預期 [0, 3]
- [5, 1, 1] → 預期 [4, 2]

**TEST-1**　app · 自動 · AC-1

- 操作　經公開函式逐例比對五組固定算例與庫存總額
- 通過門檻　五個測試全部通過，無跳過
- 留證　unittest 的 CASE 名稱、結果與測試數
- 執行參數　['{python}', '-B', '-m', 'unittest', 'test_stock', '-v']
- CASE-01　test_stock.WarehouseTransfer.test_CASE_01
- CASE-02　test_stock.WarehouseTransfer.test_CASE_02
- CASE-03　test_stock.WarehouseTransfer.test_CASE_03
- CASE-04　test_stock.WarehouseTransfer.test_CASE_04
- CASE-05　test_stock.WarehouseTransfer.test_CASE_05

## 10. 風險與復原

不足時誤扣會使帳目錯誤。資料庫版本另需驗證交易原子性。

此練習不持久化資料。若行為不符，停用本次新增的調撥入口並重跑原測試。

## 11. 決策及未決事項

沒有額外決議。

## 12. 雙向對帳與規格證據

| 需求 | 驗收 | 角色 | 開發任務 | 產品檢查 | 規格證據 |
|---|---|---|---|---|---|
| REQ-1, REQ-2 | AC-1 | target | TASK-1 | TEST-1 | z3 PASS / hypothesis PASS / crosshair PASS |

### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-1, TERM-001, TERM-002, REQ-1, AC-1 | 足額時 → 轉移完整數量 | 少轉或拒絕 | transfer · 比對兩倉餘額 | CASE-01, CASE-02, CASE-04, CASE-05 | BE-1, TASK-1 | TEST-1 |
| CLAIM-2, TERM-001, TERM-002, REQ-1, AC-1 | 庫存不足 → 兩倉維持原值 | 部分調撥 | transfer · 比對初始餘額 | CASE-03 | BE-1, TASK-1 | TEST-1 |
| CLAIM-3, TERM-002, REQ-2, AC-1 | 每次調撥 → 兩倉總數不變 | 產生或遺失庫存 | transfer · 核對前後合計 | CASE-01, CASE-02, CASE-03, CASE-04, CASE-05 | BE-1, TASK-1 | TEST-1 |


### 原話逐段對照

| 來源 | 原文 | 對應需求、排除決議或待決問題 |
|---|---|---|
| SRC-1 · 1 · 輸入文字 L1 | 設計兩倉調撥功能， | REQ-1 |
| SRC-2 · 1 · 輸入文字 L1 | 數量不足時不准部分移轉， | REQ-1 |
| SRC-3 · 1 · 輸入文字 L1 | 兩倉總量必須保持不變。 | REQ-2 |

### 規則、探索與決議

- RULE-01　TERM-001, TERM-002　設計兩倉調撥功能 → 全數移轉（CLAIM-1）
- RULE-02　TERM-001, TERM-002　數量不足時不准部分移轉 → 拒絕（CLAIM-2）
- RULE-03　TERM-002　兩倉總量必須保持不變 → 總量不變（CLAIM-3）
- PROBE-01　transfer → CASE-03　對照 CASE-02

### 開工基準

- app · new　空白專案首次新增調撥函式。

### BDD／TDD 情境

[結構化算例](scenarios.json) · [Gherkin](scenarios.feature)

| CASE | 需求／AC | 風險與情境 | 輸入 JSON | 預期 JSON／觀測 | 能辨認的錯誤 | 任務 | 產品檢查 |
|---|---|---|---|---|---|---|---|
| CASE-01 | REQ-1, REQ-2, AC-1, CLAIM-1, CLAIM-3 | 兩倉調撥 ／ 足額未調撥 ／ A 倉有 5 件庫存且 B 倉有 1 件 ／ 申請調撥 3 件 ／ A 倉剩餘 2 件、B 倉有 4 件，合計仍為 6 件 | [5,1,3] | [2,4] | — | TASK-1 | TEST-1 |
| CASE-02 | REQ-1, REQ-2, AC-1, CLAIM-1, CLAIM-3 | 兩倉調撥 ／ 剛好足額被拒絕 ／ A 倉有 3 件庫存且 B 倉有 1 件 ／ 申請調撥 3 件 ／ A 倉剩餘 0 件、B 倉有 4 件，合計仍為 4 件 | [3,1,3] | [0,4] | MUT-1 | TASK-1 | TEST-1 |
| CASE-03 | REQ-1, REQ-2, AC-1, CLAIM-2, CLAIM-3 | 兩倉調撥 ／ 不足時部分移轉 ／ A 倉有 2 件庫存且 B 倉有 1 件 ／ 申請調撥 3 件 ／ 拒絕整筆調撥，兩倉分別保留 2 件及 1 件 | [2,1,3] | [2,1] | MUT-2 | TASK-1 | TEST-1 |
| CASE-04 | REQ-1, REQ-2, AC-1, CLAIM-1, CLAIM-3 | 兩倉調撥 ／ 忽略空的目的倉 ／ A 倉有 3 件庫存且 B 倉為空 ／ 申請由 A 倉調撥 3 件至 B 倉 ／ A 倉剩餘 0 件、B 倉有 3 件，兩倉合計仍為 3 件 | [3,0,3] | [0,3] | MUT-1, MUT-3 | TASK-1 | TEST-1 |
| CASE-05 | REQ-1, REQ-2, AC-1, CLAIM-1, CLAIM-3 | 兩倉調撥 ／ 忽略最小調撥量 ／ A 倉有 5 件庫存且 B 倉有 1 件 ／ 申請調撥 1 件 ／ A 倉剩餘 4 件、B 倉有 2 件，合計仍為 6 件 | [5,1,1] | [4,2] | MUT-4 | TASK-1 | TEST-1 |
### 模型驗證與限制

規格工具回報 **VERIFIED**。產品驗收另依實際版本判定。

只驗證整數模型。資料庫交易與實際畫面不在此示例範圍。

- ledger · reconcile · PASS　需求與驗收雙向連結完整
- AC-1 · z3 · PASS　合規且守恆 前提可滿足，否定性質無解。足額 前提可滿足，否定性質無解。不足 前提可滿足，否定性質無解
- AC-1 · hypothesis · PASS　target 固定算例 5 組，性質測試 100 次
- AC-1 · crosshair · PASS　transfer L7 Confirmed over all paths. / transfer L8 Confirmed over all paths.
- MUT-1 · mutation · PASS　足額比較誤用嚴格大於，辨認案例 CASE-02, CASE-04
- MUT-2 · mutation · PASS　不足時允許部分移轉，辨認案例 CASE-03
- MUT-3 · mutation · PASS　把空倉當成不存在，辨認案例 CASE-04
- MUT-4 · mutation · PASS　排除最小調撥量，辨認案例 CASE-05
- FE-1 · contract · PASS　純函式，沒有畫面或持久化。
- BE-1 · contract · PASS　新增，核對 0 個欄位，stock.py · transfer
- DB-1 · contract · PASS　純函式，沒有畫面或持久化。
- ARCH-CASES · architecture · PASS　3 個代表情境，涵蓋各驗收、功能及承諾
- ARCH-C1 · architecture · PASS　兩倉調撥 與 1 個角色或外部系統
- ARCH-C2 · architecture · PASS　1 個應用程式或資料儲存
- ARCH-C3 · architecture · PASS　1 個元件、1 條關係、1 項開發設計
- semantics · semantics · PASS　核對 3 條規則，1 組固定探索

[完整紀錄](verification/results.json) · [反例](verification/counterexamples.json) · [需求與驗收帳](verification/ledger.json)

重跑規格驗證時，在專案根目錄執行下列指令。

~~~sh
python -I -B C:/Windows/Temp/v8-check-6uy0gs40/skills/harness/scripts/bootstrap.py --timeout 90 .harness/specs/demo
~~~


### 計畫審查與交接

本版審查　PASS

[isolated test reviewer 的審查紀錄](reviews/bb9928cac7cda8da1222bb0a2a187ea0a125d3b0fb3180faaeda642b4e9c33d5.json)　independent　測試用紀錄
- 獨立派工　test-event-plan-review　host_default / host_default　測試使用合成事件
- 從原話推導　合成需求
- 反例查核　合成反例
- 審查限制　僅用於測試

取得實作指示後，按任務順序開發，保留測試及差異，逐項驗證同一候選版本。所有必要檢查及實作審查通過後才能驗收。

[統一領域語言](GLOSSARY.md) · [上下文](context.md) · [計畫資料](plan.json) · [工作紀錄](progress.jsonl)
