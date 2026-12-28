# 逐批核對 Harness 收據裡的跳過測試

**正式版 · VERIFIED**　Bug 修正　2026-12-28T13:23:47+00:00

本次驗證範圍以模型、來源版本及實證為限。驗證編號為 `d37be2790abca35458928e3bd9ff3f64f4fe825d2d7ab827eb2bd23ffce32f52`。

## 1. 需求背景與目標

辨認漏列、冒名、明細與結尾矛盾，保留正常批次統計。

## 2. 現況調查與證據

舊版 verify 只累加 run.json 的 skipped 長度，原本 365 通過、2 跳過，清空後誤報 367 通過。

- request.json
- context.md
- ../../../candidate/baseline_probe.py
- ../../../candidate/docs/acceptance-v8/automated/run.json
- ../../../candidate/tests/v8/check_receipts.py
- ../../../candidate/run_check.py

## 3. 功能範圍與排除事項

以現存五個 unittest 批次驗證清單、跳過明細與 OK 結尾之間的一致性。

## 4. 業務規則與不變條件

- **REQ-1**　逐批比對 run.json 的 skipped、原始跳過行和 OK 統計，任一矛盾須拒絕且不輸出通過。（SRC-1）
- **REQ-2**　三者一致且其他查驗通過時保留通過數和跳過數，含零跳過。（SRC-2）

### 原話與規則

- RULE-1　SRC-1「請修正隔離副本中 Harness 驗收工具漏報跳過測試的問題。比對每批的清單、原始紀錄及結尾統計，矛盾時拒絕通過」→ 回傳 2，標示跳過差異且沒有成功輸出。　CLAIM-1
- RULE-2　SRC-2「一致時保留正確數量」→ 回傳 0，通過數為總數扣掉跳過，另列跳過數。　CLAIM-2

### 逐批核對 Harness 收據裡的跳過測試｜統一領域語言

工作快照基準　2dbf34ce51b812031bd470efa9bde32f8d48e1d7723198774bb4a32df3ae851f

業務核定 0 / 0 項。技術對照 1 項。原文及各層實際名稱保留供追溯。

僅核對既有 unittest 輸出與技術檔案格式，沒有新增或變更業務概念。

#### 業務定義

| 編號 | 上下文 | 標準名稱 | 定義或對應 | 來源 | 核定紀錄 |
|---|---|---|---|---|---|

#### 別名

| 編號 | 上下文 | 標準名稱 | 定義或對應 | 來源 | 核定紀錄 |
|---|---|---|---|---|---|

#### 技術名稱

| 編號 | 上下文 | 標準名稱 | 定義或對應 | 來源 | 核定紀錄 |
|---|---|---|---|---|---|
| TECH-001 | 技術設計 | verify | tests/v8/check_receipts.py function verify | context.md verify(folder) | 技術對照   |


### 可驗證承諾

- **CLAIM-1** （REQ-1）三種跳過資訊有矛盾 → 回傳 2，標示跳過差異且沒有成功輸出。。禁止 將不符的批次認為通過或印出成功合計。驗法 以原 CLI 子程序讀退出碼、標準輸出與錯誤，逐例斷言。（CASE-01, CASE-02, CASE-03, CASE-04, CASE-07, CASE-08, CASE-09）
- **CLAIM-2** （REQ-2）五批清單、跳過明細、結尾及其他查驗全數相符 → 回傳 0，通過數為總數扣掉跳過，另列跳過數。。禁止 誤拒合規資料或誤算跳過。驗法 以原 CLI 子程序讀退出碼、標準輸出與錯誤，逐例斷言。（CASE-05, CASE-06, CASE-10）

## 5. 雙向對帳表

| 需求 | 驗收 | 角色 | 驗證結果 |
|---|---|---|---|
| REQ-1 | AC-1 | reproduce | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS / mutation PASS / mutation PASS / mutation PASS / mutation PASS |
| REQ-2 | AC-2 | preserve | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS / mutation PASS |

## 6. 系統設計與介面契約

沿用命令列與套件檢查。逐批核對完整明細及統計，矛盾直接拒絕，全部一致才輸出合計。

## 7. 驗收條件與測試情境

### AC-1 · verdict

- 前提　三種跳過資訊有矛盾
- 操作　對收據目錄執行 --automated
- 預期　回傳 2，標示跳過差異且沒有成功輸出。
- 獨立依據　五個引數為清單總量、跳過明細總量、結尾總量、清單與明細逐批不符的批數、結尾與明細逐批不符的批數。比對每批完整行再分別計算不符批數。原版在這七個錯誤輸入均回傳 0。
- CASE-01 漏列造成全通過　`[0, 2, 2, 2, 0]` → 原行為 0， 預期 `2`
- CASE-02 只核對總數　`[2, 2, 2, 2, 0]` → 原行為 0， 預期 `2`
- CASE-03 未對照 OK 行　`[2, 2, 1, 0, 1]` → 原行為 0， 預期 `2`
- CASE-04 忽略逐行紀錄　`[2, 1, 2, 1, 1]` → 原行為 0， 預期 `2`
- CASE-07 只比摘要總數會漏掉同時多報和少報。　`[2, 2, 2, 0, 2]` → 原行為 0， 預期 `2`
- CASE-08 只核對測試名稱會漏掉理由錯誤。　`[2, 2, 2, 1, 0]` → 原行為 0， 預期 `2`
- CASE-09 只比較集合會接受錯序。　`[3, 3, 3, 1, 0]` → 原行為 0， 預期 `2`

### AC-2 · counts

- 前提　五批清單、跳過明細、結尾及其他查驗全數相符
- 操作　對收據目錄執行 --automated
- 預期　回傳 0，通過數為總數扣掉跳過，另列跳過數。
- 獨立依據　將五個 Ran 的 98、56、49、71、93 相加。以 367 和跳過數為引數，原始逐批通過數為 98、55、48、71、93。控制組只有副本改成零跳過。 當副本額外增加一筆跳過時，合規的通過數為 364。
- CASE-05 把真實跳過算成通過　`[367, 2]` → 預期 `[365, 2]`
- CASE-06 零跳過遭誤拒　`[367, 0]` → 預期 `[367, 0]`
- CASE-10 同批多筆遭誤拒。　`[367, 3]` → 預期 `[364, 3]`

## 8. 詰問及決策紀錄

無

### 待決問題

無

## 9. 驗證結果、反例與重跑方式

- ledger · reconcile · **PASS**　需求與驗收雙向連結完整
- AC-1 · z3 · **PASS**　一致才通過 前提可滿足，否定性質無解。同數不同項 前提可滿足，否定性質無解。兩批結尾抵銷 前提可滿足，否定性質無解。結尾漏列 前提可滿足，否定性質無解
- AC-2 · z3 · **PASS**　合計 前提可滿足，否定性質無解。零跳過 前提可滿足，否定性質無解
- AC-1 · hypothesis · **PASS**　reproduce 固定算例 7 組，性質測試 100 次
- AC-2 · hypothesis · **PASS**　preserve 固定算例 3 組，性質測試 100 次
- AC-1 · crosshair · **PASS**　verdict L4 Confirmed over all paths. / verdict L5 Confirmed over all paths. / old_verdict L14 Confirmed over all paths.
- AC-2 · crosshair · **PASS**　counts L22 Confirmed over all paths. / counts L23 Confirmed over all paths. / old_counts L31 Confirmed over all paths.
- MUT-1 · mutation · **PASS**　只比總數，辨認案例 CASE-02, CASE-07, CASE-08, CASE-09
- MUT-2 · mutation · **PASS**　照單全收，辨認案例 CASE-01, CASE-02, CASE-03, CASE-04, CASE-07, CASE-08, CASE-09
- MUT-3 · mutation · **PASS**　忽略結尾數字，辨認案例 CASE-03, CASE-07
- MUT-4 · mutation · **PASS**　忽略明細，辨認案例 CASE-02, CASE-04, CASE-07, CASE-08, CASE-09
- MUT-7 · mutation · **PASS**　只比對結尾合計，未逐批比對。，辨認案例 CASE-07
- MUT-5 · mutation · **PASS**　把跳過算成通過，辨認案例 CASE-05, CASE-10
- MUT-6 · mutation · **PASS**　零跳過時硬扣一項，辨認案例 CASE-06
- FE-1 · contract · **PASS**　沒有畫面，所有使用者輸出由 CLI 回傳。
- BE-1 · contract · **PASS**　修改，核對 0 個欄位，tests/v8/check_receipts.py · verify
- DB-1 · contract · **PASS**　僅讀取既有收據，沒有資料表。
- ARCH-CASES · architecture · **PASS**　10 個代表情境，涵蓋各驗收、功能及承諾
- ARCH-C1 · architecture · **PASS**　Harness 自動驗收收據查驗器 與 1 個角色或外部系統
- ARCH-C2 · architecture · **PASS**　1 個應用程式或資料儲存
- ARCH-C3 · architecture · **PASS**　1 個元件、1 條關係、1 項開發設計
- semantics · semantics · **PASS**　核對 2 條規則，8 組固定探索

[完整執行紀錄](verification/results.json) · [失敗與反例](verification/counterexamples.json) · [需求與驗收帳](verification/ledger.json)

在專案根目錄執行以下指令。若已移除專用環境，請用 Python 3.11～3.14 取代指令開頭的直譯器路徑，由啟動程式重建環境。修改需求、程式來源、驗收或模型後應重新驗證。

```sh
python -I -B C:/Users/denni/OneDrive/Desktop/Harness/skills/harness/scripts/bootstrap.py --timeout 90 .harness/specs/receipt-skips
```

## 10. 驗證限制、風險與結論

限 run.py 的 verbose unittest 格式。這是內部一致性檢查，所有輸入遭同步等價改寫時無法證明來源真實性。

本版必要驗收均取得範圍內有效證據。產品實作仍須依本文件驗收。
