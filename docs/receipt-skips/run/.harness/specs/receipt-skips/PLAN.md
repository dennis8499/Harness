# 逐批核對 Harness 收據裡的跳過測試｜開發計畫

**正式計畫**　工作代號 receipt-skips　類型 bugfix　計畫審查 PASS

內容版本 `895236529b0624f20fdaffe2fa79b4918e57e61d3acad314438abcdb77d82964`

## 1. 目標及成功條件

辨認漏列、冒名、明細與結尾矛盾，保留正常批次統計。

- 使用者　使用 Harness 8 自動測試收據的維護者
- 成功條件　辨認漏列、冒名、明細與結尾矛盾，保留正常批次統計。

## 2. 需求與範圍

請修正隔離副本中 Harness 驗收工具漏報跳過測試的問題。比對每批的清單、原始紀錄及結尾統計，矛盾時拒絕通過，一致時保留正確數量。這是依使用者要求產生的測試工單，僅供副本實測。

- 納入　以現存五個 unittest 批次驗證清單、跳過明細與 OK 結尾之間的一致性。
- 排除　只在副本測試，不修改原版、實際收據或發布狀態，不執行遠端 CI。

### 現況與影響

舊版 verify 只累加 run.json 的 skipped 長度，原本 365 通過、2 跳過，清空後誤報 367 通過。

# 實測範圍及來源

使用者原話為「請使用真實專案完整執行 Harness 的 11 個階段，並提供實際驗收證據。」及「請幫我根據狀況產生來測試」。使用者先前指定忽略 CI。request.json 是依此產生的測試工單，僅於隔離副本演練開工，沒有正式修改或上線授權。

本次抽取目前工作樹的 tests/v8/check_receipts.py、requirements.json、實際打包的 ZIP、原有收據與相容性查驗用檔。舊收據內的練習審查僅為產品輸入，不作為本次審查身分或階段證據。

## 已查證的行為

tests/v8/run.py 依原始 unittest 輸出順序擷取完整 skipped 行。check_receipts.py 的 verify(folder) 檢查執行總數與 OK 結尾，卻直接加總清單長度。五批分別有 98、56、49、71、93 項，第二與第三批各有一筆跳過，原因分別是 POSIX 權限與連結不可用。手算合計 367，扣除兩項是 365。原始執行會正確報告，清空兩項後舊版仍回傳 0 並誤報為 367 通過。其他差異見 baseline_probe.py 與版本綁定的基準收據。

技術用語沿用 unittest 的原始格式，入口沒有新增業務詞彙。run_check.py 只在新暫存目錄解開指紋相符的原始安裝包，以命令列執行同一份查驗器，不執行套件中的程式。每個反例都以收據副本製作。不可把舊收據的練習結果當成新工單通過，亦不可把零跳過的人工控制組視為真實通過數。

## 審查補入的反例

只把第二批結尾由一改為零，第三批從一改成二。五批合計依然是 2，逐批則有兩處錯誤。CASE-07 控制清單與明細不變，能區別只比合計和逐批比對。同一工單修訂前的失敗審查保留，不採用舊版結果。

審查建議另以理由改寫及清單反轉區分只對名稱或集合的錯誤。CASE-10 刻意加入一筆跳過，作為 CASE-09 的雙筆正對照。這三例均為副本人為測試。

## 3. 使用情境與預期結果

| 功能 | 前提 | 操作 | 預期結果 | 案例 |
| --- | --- | --- | --- | --- |
| 逐批核對 Harness 收據裡的跳過測試 | 五批原始收據完全一致 | 不做改動後執行 --automated 查驗 | 退出 0，顯示 365 通過及 2 跳過 | CASE-05 |
| 逐批核對 Harness 收據裡的跳過測試 | 兩筆真實跳過仍在紀錄中 | 將各批 skipped 設為空陣列後執行 --automated 查驗 | 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS | CASE-01 |
| 逐批核對 Harness 收據裡的跳過測試 | 兩批各跳過不同測試 | 交換第二與第三批的清單後執行 --automated 查驗 | 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS | CASE-02 |
| 逐批核對 Harness 收據裡的跳過測試 | 第二批明細和清單各有一筆 | 只把該批結尾改為 OK後執行 --automated 查驗 | 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS | CASE-03 |
| 逐批核對 Harness 收據裡的跳過測試 | 第二批保留跳過統計與清單 | 只將該批跳過明細改成 ok後執行 --automated 查驗 | 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS | CASE-04 |
| 逐批核對 Harness 收據裡的跳過測試 | 從原始資料複製五批 | 在副本把兩筆跳過一起改成 ok 並同步清單及結尾後執行 --automated 查驗 | 退出 0，顯示 367 通過及 0 跳過 | CASE-06 |
| 逐批核對 Harness 收據裡的跳過測試 | 第二與第三批各有一筆跳過，清單和原始明細都保留 | 將兩批結尾由 1、1 改成 0、2，再用 --automated 送驗 | 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS | CASE-07 |
| 逐批核對 Harness 收據裡的跳過測試 | 第二批原始行仍標示 POSIX permissions | 只把清單的理由改為 changed reason再送驗 | 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS | CASE-08 |
| 逐批核對 Harness 收據裡的跳過測試 | 同批兩筆的原始行和結尾正確 | 只反轉 CASE-10 中的兩筆清單再送驗 | 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS | CASE-09 |
| 逐批核對 Harness 收據裡的跳過測試 | 第二批原本有一筆跳過 | 在副本把同批首筆成功改為跳過並依序更新清單與結尾後送驗 | 退出 0，顯示 364 通過及 3 跳過 | CASE-10 |

## 4. C1 系統情境

對一份現存測試輸出及其套件判定是否一致。

箭頭由發起端指向接收端。以下描述預期設計，實作結果另見同版追溯報告。

~~~mermaid
flowchart LR
  n0["使用者 · 專案維護者"]
  n1["系統 · Harness 自動驗收收據查驗器"]
  n0 -->|"避免不一致的測試紀錄誤報全數通過。"| n1
~~~

| 發起端 | 互動 | 接收端 | 關係與依據 |
| --- | --- | --- | --- |
| 使用者 · 專案維護者 | 避免不一致的測試紀錄誤報全數通過。 | 系統 · Harness 自動驗收收據查驗器 | LINK-1 · CLAIM-1、CLAIM-2 |

- 專案維護者　選擇收據目錄並依退出碼核對結果。

## 5. C2 容器與資料流

~~~mermaid
flowchart LR
  n0["使用者 · 專案維護者"]
  subgraph scope["Harness 自動驗收收據查驗器"]
    n1["容器 · 本機 Python CLI（Python 標準函式庫）"]
  end
  n0 -->|"以目錄送驗並取得退出碼和統計 · 命令列 --automated、stdout、stderr"| n1
~~~

| 發起端 | 互動 | 接收端 | 關係與依據 |
| --- | --- | --- | --- |
| 使用者 · 專案維護者 | 以目錄送驗並取得退出碼和統計 · 命令列 --automated、stdout、stderr | 容器 · 本機 Python CLI（Python 標準函式庫） | LINK-1 · CLAIM-1、CLAIM-2 |

| 容器 | 技術 | 責任 |
| --- | --- | --- |
| 本機 Python CLI | Python 標準函式庫 | 只讀取既有 ZIP、測試與收據，在程序結束時輸出結果。 |

## 6. C3 元件與變更

### 本機 Python CLI

只讀取既有 ZIP、測試與收據，在程序結束時輸出結果。

~~~mermaid
flowchart LR
  n0["使用者 · 專案維護者"]
  subgraph scope["本機 Python CLI"]
    n1["元件 · 收據一致性檢查"]
  end
  n0 -->|"以目錄送驗並取得退出碼和統計 · 命令列 --automated、stdout、stderr"| n1
~~~

| 發起端 | 互動 | 接收端 | 關係與依據 |
| --- | --- | --- | --- |
| 使用者 · 專案維護者 | 以目錄送驗並取得退出碼和統計 · 命令列 --automated、stdout、stderr | 元件 · 收據一致性檢查 | LINK-1 · CLAIM-1、CLAIM-2 |

**CMP-1　收據一致性檢查**　在既有 verify 逐批核對跳過清單、原始行與尾端計數，全數符合才繼續合計。

| 設計 | 位置 | 變更或保留依據 | 任務 | 代表案例 | 驗收與測試 |
| --- | --- | --- | --- | --- | --- |
| [BE-1](BACKEND.md) · 修改 | app/tests/v8/check_receipts.py · verify | 舊版累加未經核對的清單。 | TASK-1 | CASE-05、CASE-01、CASE-02、CASE-03、CASE-04、CASE-06、CASE-07、CASE-08、CASE-09、CASE-10 | AC-1、AC-2、TEST-1 |

## 7. 介面與資料契約

沿用命令列與套件檢查。逐批核對完整明細及統計，矛盾直接拒絕，全部一致才輸出合計。

python tests/v8/check_receipts.py --automated <目錄>。完整一致時回傳 0，矛盾時回傳 2。

### 現況依據與影響範圍

- 原始依據　[request.json](<request.json>)
- 原始依據　[context.md](<context.md>)
- 原始依據　[../../../candidate/baseline_probe.py](<../../../candidate/baseline_probe.py>)
- 原始依據　[../../../candidate/docs/acceptance-v8/automated/run.json](<../../../candidate/docs/acceptance-v8/automated/run.json>)
- 原始依據　[../../../candidate/tests/v8/check_receipts.py](<../../../candidate/tests/v8/check_receipts.py>)
- 原始依據　[../../../candidate/run_check.py](<../../../candidate/run_check.py>)
- app（candidate，修改及驗證）　Harness 8 驗收工具在真實收據上的輸出與退出碼。

### 規則與不變條件

- **REQ-1**　逐批比對 run.json 的 skipped、原始跳過行和 OK 統計，任一矛盾須拒絕且不輸出通過。（SRC-1）　
- **REQ-2**　三者一致且其他查驗通過時保留通過數和跳過數，含零跳過。（SRC-2）　

### 三層開發文件

[前端](FRONTEND.md) · [後端](BACKEND.md) · [資料表](DB-TABLES.md) · [需求快照](request.json)

- FE-1　PASS　沒有畫面，所有使用者輸出由 CLI 回傳。
- BE-1　PASS　修改，核對 0 個欄位，tests/v8/check_receipts.py · verify
- DB-1　PASS　僅讀取既有收據，沒有資料表。

## 8. 開發順序與交付

### TASK-1　先跑十個固定 CLI 案例，確認七個錯誤重現及三個對照。只在副本補逐批查核，再核對結果與反例。

- 修改　app　tests/v8/check_receipts.py, test_receipts.py
- 前置任務　無
- 交付　逐批核對明細和跳過數的收據查驗器及 CLI 回歸測試。（AC-1, AC-2）

## 9. 產品驗收

### AC-1　回傳 2，標示跳過差異且沒有成功輸出。

- 前提　三種跳過資訊有矛盾
- 操作　對收據目錄執行 --automated
- 獨立依據　五個引數為清單總量、跳過明細總量、結尾總量、清單與明細逐批不符的批數、結尾與明細逐批不符的批數。比對每批完整行再分別計算不符批數。原版在這七個錯誤輸入均回傳 0。
- 基準　context.md　
- [0, 2, 2, 2, 0] → 原值 0，預期 2
- [2, 2, 2, 2, 0] → 原值 0，預期 2
- [2, 2, 1, 0, 1] → 原值 0，預期 2
- [2, 1, 2, 1, 1] → 原值 0，預期 2
- [2, 2, 2, 0, 2] → 原值 0，預期 2
- [2, 2, 2, 1, 0] → 原值 0，預期 2
- [3, 3, 3, 1, 0] → 原值 0，預期 2

### AC-2　回傳 0，通過數為總數扣掉跳過，另列跳過數。

- 前提　五批清單、跳過明細、結尾及其他查驗全數相符
- 操作　對收據目錄執行 --automated
- 獨立依據　將五個 Ran 的 98、56、49、71、93 相加。以 367 和跳過數為引數，原始逐批通過數為 98、55、48、71、93。控制組只有副本改成零跳過。 當副本額外增加一筆跳過時，合規的通過數為 364。
- 基準　context.md　
- [367, 2] → 預期 [365, 2]
- [367, 0] → 預期 [367, 0]
- [367, 3] → 預期 [364, 3]

**TEST-1**　app · 自動 · AC-1, AC-2

- 操作　對隔離副本逐例執行原始 CLI，核對退出碼、訊息與計數。零跳過為明列人工對照，沒有將它當作原始結果。
- 通過門檻　十個具名測試通過，六個指定錯誤版本均命中，無跳過。
- 留證　unittest 及 50 筆執行期讀值。未輸出統計以 -1 表示。
- 執行參數　['{python}', '-B', '-m', 'unittest', 'test_receipts', '-v']
- CASE-01　test_receipts.Receipt.test_CASE_01
- CASE-02　test_receipts.Receipt.test_CASE_02
- CASE-03　test_receipts.Receipt.test_CASE_03
- CASE-04　test_receipts.Receipt.test_CASE_04
- CASE-05　test_receipts.Receipt.test_CASE_05
- CASE-06　test_receipts.Receipt.test_CASE_06
- CASE-07　test_receipts.Receipt.test_CASE_07
- CASE-08　test_receipts.Receipt.test_CASE_08
- CASE-09　test_receipts.Receipt.test_CASE_09
- CASE-10　test_receipts.Receipt.test_CASE_10

## 10. 風險與復原

清單漏列會把跳過當通過。單比合計還會漏掉兩批互換。

保留工作樹原檔，在副本還原 check_receipts.py 並移除新增測試即可。

## 11. 決策及未決事項

沒有額外決議。

## 12. 雙向對帳與規格證據

| 需求 | 驗收 | 角色 | 開發任務 | 產品檢查 | 規格證據 |
|---|---|---|---|---|---|
| REQ-1 | AC-1 | reproduce | TASK-1 | TEST-1 | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-2 | AC-2 | preserve | TASK-1 | TEST-1 | z3 PASS / hypothesis PASS / crosshair PASS |

### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-1, REQ-1, AC-1 | 三種跳過資訊有矛盾 → 回傳 2，標示跳過差異且沒有成功輸出。 | 將不符的批次認為通過或印出成功合計 | critical · 以原 CLI 子程序讀退出碼、標準輸出與錯誤，逐例斷言。 | CASE-01, CASE-02, CASE-03, CASE-04, CASE-07, CASE-08, CASE-09 | BE-1, TASK-1 | TEST-1 |
| CLAIM-2, REQ-2, AC-2 | 五批清單、跳過明細、結尾及其他查驗全數相符 → 回傳 0，通過數為總數扣掉跳過，另列跳過數。 | 誤拒合規資料或誤算跳過 | critical · 以原 CLI 子程序讀退出碼、標準輸出與錯誤，逐例斷言。 | CASE-05, CASE-06, CASE-10 | BE-1, TASK-1 | TEST-1 |


### 原話逐段對照

| 來源 | 原文 | 對應需求、排除決議或待決問題 |
|---|---|---|
| SRC-1 · 1 · 輸入文字 L1 | 請修正隔離副本中 Harness 驗收工具漏報跳過測試的問題。比對每批的清單、原始紀錄及結尾統計，矛盾時拒絕通過， | REQ-1 |
| SRC-2 · 1 · 輸入文字 L1 | 一致時保留正確數量。 | REQ-2 |
| SRC-3 · 1 · 輸入文字 L1 | 這是依使用者要求產生的測試工單，僅供副本實測。 | 工單出處及隔離邊界，限定本次測試環境。 |

### 規則、探索與決議

- RULE-1　　請修正隔離副本中 Harness 驗收工具漏報跳過測試的問題。比對每批的清單、原始紀錄及結尾統計，矛盾時拒絕通過 → 回傳 2，標示跳過差異且沒有成功輸出。（CLAIM-1）
- RULE-2　　一致時保留正確數量 → 回傳 0，通過數為總數扣掉跳過，另列跳過數。（CLAIM-2）
- PROBE-1　erase → CASE-01　對照 CASE-05
- PROBE-2　swap → CASE-02　對照 CASE-05
- PROBE-3　footer → CASE-03　對照 CASE-05
- PROBE-4　detail → CASE-04　對照 CASE-05
- PROBE-5　zero → CASE-06　對照 CASE-05
- PROBE-6　offset → CASE-07　對照 CASE-05
- PROBE-7　reason → CASE-08　對照 CASE-05
- PROBE-8　reverse → CASE-09　對照 CASE-10

### 開工基準

- app · local　七種錯誤均重現原版誤收，保留原始、零跳過與同批多筆三組一致對照。　Verified 10 baseline observations / Verified 10 baseline observations，2026-12-28T13:23:47.070062+00:00　版本 `92e97dbec8956ca16d7563ce2801eb76afac45ee4289e391deda2d5847df71ec`　[基準證據](<evidence/dd497cf56da1c6a65f1ede7758b0de069ceff76bbcb9d85b4f53557c3c27baa1.json>)

### BDD／TDD 情境

[結構化算例](scenarios.json) · [Gherkin](scenarios.feature)

| CASE | 需求／AC | 風險與情境 | 輸入 JSON | 預期 JSON／觀測 | 能辨認的錯誤 | 任務 | 產品檢查 |
|---|---|---|---|---|---|---|---|
| CASE-01 | REQ-1, AC-1, CLAIM-1 | 逐批核對 Harness 收據裡的跳過測試 ／ 漏列造成全通過 ／ 兩筆真實跳過仍在紀錄中 ／ 將各批 skipped 設為空陣列後執行 --automated 查驗 ／ 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS | [0,2,2,2,0] | 2 | MUT-2 | TASK-1 | TEST-1 |
| CASE-02 | REQ-1, AC-1, CLAIM-1 | 逐批核對 Harness 收據裡的跳過測試 ／ 只核對總數 ／ 兩批各跳過不同測試 ／ 交換第二與第三批的清單後執行 --automated 查驗 ／ 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS | [2,2,2,2,0] | 2 | MUT-1, MUT-2, MUT-4 | TASK-1 | TEST-1 |
| CASE-03 | REQ-1, AC-1, CLAIM-1 | 逐批核對 Harness 收據裡的跳過測試 ／ 未對照 OK 行 ／ 第二批明細和清單各有一筆 ／ 只把該批結尾改為 OK後執行 --automated 查驗 ／ 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS | [2,2,1,0,1] | 2 | MUT-2, MUT-3 | TASK-1 | TEST-1 |
| CASE-04 | REQ-1, AC-1, CLAIM-1 | 逐批核對 Harness 收據裡的跳過測試 ／ 忽略逐行紀錄 ／ 第二批保留跳過統計與清單 ／ 只將該批跳過明細改成 ok後執行 --automated 查驗 ／ 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS | [2,1,2,1,1] | 2 | MUT-2, MUT-4 | TASK-1 | TEST-1 |
| CASE-07 | REQ-1, AC-1, CLAIM-1 | 逐批核對 Harness 收據裡的跳過測試 ／ 只比摘要總數會漏掉同時多報和少報。 ／ 第二與第三批各有一筆跳過，清單和原始明細都保留 ／ 將兩批結尾由 1、1 改成 0、2，再用 --automated 送驗 ／ 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS | [2,2,2,0,2] | 2 | MUT-1, MUT-2, MUT-3, MUT-4, MUT-7 | TASK-1 | TEST-1 |
| CASE-08 | REQ-1, AC-1, CLAIM-1 | 逐批核對 Harness 收據裡的跳過測試 ／ 只核對測試名稱會漏掉理由錯誤。 ／ 第二批原始行仍標示 POSIX permissions ／ 只把清單的理由改為 changed reason再送驗 ／ 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS | [2,2,2,1,0] | 2 | MUT-1, MUT-2, MUT-4 | TASK-1 | TEST-1 |
| CASE-09 | REQ-1, AC-1, CLAIM-1 | 逐批核對 Harness 收據裡的跳過測試 ／ 只比較集合會接受錯序。 ／ 同批兩筆的原始行和結尾正確 ／ 只反轉 CASE-10 中的兩筆清單再送驗 ／ 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS | [3,3,3,1,0] | 2 | MUT-1, MUT-2, MUT-4 | TASK-1 | TEST-1 |
| CASE-05 | REQ-2, AC-2, CLAIM-2 | 逐批核對 Harness 收據裡的跳過測試 ／ 把真實跳過算成通過 ／ 五批原始收據完全一致 ／ 不做改動後執行 --automated 查驗 ／ 退出 0，顯示 365 通過及 2 跳過 | [367,2] | [365,2] | MUT-5 | TASK-1 | TEST-1 |
| CASE-06 | REQ-2, AC-2, CLAIM-2 | 逐批核對 Harness 收據裡的跳過測試 ／ 零跳過遭誤拒 ／ 從原始資料複製五批 ／ 在副本把兩筆跳過一起改成 ok 並同步清單及結尾後執行 --automated 查驗 ／ 退出 0，顯示 367 通過及 0 跳過 | [367,0] | [367,0] | MUT-6 | TASK-1 | TEST-1 |
| CASE-10 | REQ-2, AC-2, CLAIM-2 | 逐批核對 Harness 收據裡的跳過測試 ／ 同批多筆遭誤拒。 ／ 第二批原本有一筆跳過 ／ 在副本把同批首筆成功改為跳過並依序更新清單與結尾後送驗 ／ 退出 0，顯示 364 通過及 3 跳過 | [367,3] | [364,3] | MUT-5 | TASK-1 | TEST-1 |
### 模型驗證與限制

規格工具回報 **VERIFIED**。產品驗收另依實際版本判定。

限 run.py 的 verbose unittest 格式。這是內部一致性檢查，所有輸入遭同步等價改寫時無法證明來源真實性。

- ledger · reconcile · PASS　需求與驗收雙向連結完整
- AC-1 · z3 · PASS　一致才通過 前提可滿足，否定性質無解。同數不同項 前提可滿足，否定性質無解。兩批結尾抵銷 前提可滿足，否定性質無解。結尾漏列 前提可滿足，否定性質無解
- AC-2 · z3 · PASS　合計 前提可滿足，否定性質無解。零跳過 前提可滿足，否定性質無解
- AC-1 · hypothesis · PASS　reproduce 固定算例 7 組，性質測試 100 次
- AC-2 · hypothesis · PASS　preserve 固定算例 3 組，性質測試 100 次
- AC-1 · crosshair · PASS　verdict L4 Confirmed over all paths. / verdict L5 Confirmed over all paths. / old_verdict L14 Confirmed over all paths.
- AC-2 · crosshair · PASS　counts L22 Confirmed over all paths. / counts L23 Confirmed over all paths. / old_counts L31 Confirmed over all paths.
- MUT-1 · mutation · PASS　只比總數，辨認案例 CASE-02, CASE-07, CASE-08, CASE-09
- MUT-2 · mutation · PASS　照單全收，辨認案例 CASE-01, CASE-02, CASE-03, CASE-04, CASE-07, CASE-08, CASE-09
- MUT-3 · mutation · PASS　忽略結尾數字，辨認案例 CASE-03, CASE-07
- MUT-4 · mutation · PASS　忽略明細，辨認案例 CASE-02, CASE-04, CASE-07, CASE-08, CASE-09
- MUT-7 · mutation · PASS　只比對結尾合計，未逐批比對。，辨認案例 CASE-07
- MUT-5 · mutation · PASS　把跳過算成通過，辨認案例 CASE-05, CASE-10
- MUT-6 · mutation · PASS　零跳過時硬扣一項，辨認案例 CASE-06
- FE-1 · contract · PASS　沒有畫面，所有使用者輸出由 CLI 回傳。
- BE-1 · contract · PASS　修改，核對 0 個欄位，tests/v8/check_receipts.py · verify
- DB-1 · contract · PASS　僅讀取既有收據，沒有資料表。
- ARCH-CASES · architecture · PASS　10 個代表情境，涵蓋各驗收、功能及承諾
- ARCH-C1 · architecture · PASS　Harness 自動驗收收據查驗器 與 1 個角色或外部系統
- ARCH-C2 · architecture · PASS　1 個應用程式或資料儲存
- ARCH-C3 · architecture · PASS　1 個元件、1 條關係、1 項開發設計
- semantics · semantics · PASS　核對 2 條規則，8 組固定探索

[完整紀錄](verification/results.json) · [反例](verification/counterexamples.json) · [需求與驗收帳](verification/ledger.json)

重跑規格驗證時，在專案根目錄執行下列指令。

~~~sh
python -I -B C:/Users/denni/OneDrive/Desktop/Harness/skills/harness/scripts/bootstrap.py --timeout 90 .harness/specs/receipt-skips
~~~


### 計畫審查與交接

本版審查　PASS

[/root/receipt_plan 的審查紀錄](reviews/7dfd7b8f3470e5f09a58cf7aa571dd15f6e2b4e1131e041b3cfc104d0244a7a4.json)　independent　新版已補足逐批結尾相抵與同批反序的識別，兩個原有意見均可結案。計畫可通過，十個產品測試和六個產品錯誤版本尚待實作後驗收。
- 獨立派工　call_763c086556994ee1a179e2182f505b9b　host_default / xhigh　派工指定 xhigh 強度，模型由宿主沿用預設設定，沒有另選模型。派工的外部查證由宿主完成。
- 從原話推導　重新對照原話、五份 verbose 紀錄、清單、舊版查驗器與 run.py 的順序擷取。各批 98、56、49、71、93 項，明細分別 0、1、1、0、0 筆。獨立以各批清單等於完整行且結尾等於該批行數為判準，再由總數 367 扣掉合規的跳過數。從這些原始資料在記憶體重建十例，對照兩本帳、Gherkin、模型、執行計畫與採樣輸出。舊版輸出按實際基準命令的次序和換行重建後，雜湊符合 evidence/baseline-app.json。
- 反例查核　固定五批原始明細，各批結尾取零至二，共 243 組，模型只放行 [0,1,1,0,0]。兩批改成 0、2 時新模型回 2，省略逐批結尾資料的 MUT-7 回 0。第二批只改理由或顛倒兩行順序也各回 2，雙筆正序則回 0 且得到 364、3。十例重建值與 50 個預定觀測值逐項相符。
- 審查限制　結論僅涵蓋此隔離工單的計畫及指定格式。重建與模型測試在記憶體進行，基準引用既有收據，未重跑產品 CLI。產品解析、訊息、實際退出碼、六個錯誤版本與同版證據仍需後續查驗。不能由此判定原始資料真偽、實作完成或取得主檔修改及發布許可。

取得實作指示後，按任務順序開發，保留測試及差異，逐項驗證同一候選版本。所有必要檢查及實作審查通過後才能驗收。

[統一領域語言](GLOSSARY.md) · [上下文](context.md) · [計畫資料](plan.json) · [工作紀錄](progress.jsonl)
