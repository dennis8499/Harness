# 修正空決議清單造成的替代實測誤拒

**正式版 · VERIFIED**　Bug 修正　2026-12-27T08:34:08+00:00

本次驗證範圍以模型、來源版本及實證為限。驗證編號為 `a3cc2bf9e0c27edc3d0c1dcf3b01c6edbc3f4a6d264afcb6e7bd36eca705fd03`。

## 1. 需求背景與目標

修復空決議清單造成的測試保護誤拒。

## 2. 現況調查與證據

Harness 7.0.3 在核對具名替代證據前呼叫 rows，空清單被拒。

- request.json
- evidence/baseline-app.json
- context.md
- probes/baseline.py
- probes/test_empty_decisions.py
- runner-intake.patch
- ../review12/runner-protection.patch
- ../../../skills/harness/scripts/workspace.py
- ../../../skills/harness/scripts/test_protection.py

## 3. 功能範圍與排除事項

只改測試保護的決議索引、新增回歸測試及同步本機 7.0.4 安裝包。

## 4. 業務規則與不變條件

- **REQ-1**　容許沒有移除決議的替代實測。接受有效的替代證據（SRC-1）
- **REQ-2**　缺件仍然拒絕。每種無效證據都遭拒（SRC-1）
- **REQ-3**　移除仍須有核定。未核定或原話不符一律拒絕，正式對應的核定才可移除（SRC-1）
- **REQ-4**　錯誤格式不能當成空清單。拒絕不合法的決議資料，保留非空決議與通用必填檢查（SRC-1）

### 原話與規則

- RULE-01　SRC-1「請幫我透過 @harness 將額外發現的空決議清單問題也一起修正」→ 接受有效的替代證據　CLAIM-1
- RULE-02　SRC-1「請幫我透過 @harness 將額外發現的空決議清單問題也一起修正」→ 每種無效證據都遭拒　CLAIM-2
- RULE-03　SRC-1「請幫我透過 @harness 將額外發現的空決議清單問題也一起修正」→ 未核定或原話不符一律拒絕，正式對應的核定才可移除　CLAIM-3
- RULE-04　SRC-1「請幫我透過 @harness 將額外發現的空決議清單問題也一起修正」→ 拒絕不合法的決議資料，保留非空決議與通用必填檢查　CLAIM-4

### 修正空決議清單造成的替代實測誤拒｜統一領域語言

工作快照基準　2dbf34ce51b812031bd470efa9bde32f8d48e1d7723198774bb4a32df3ae851f

業務核定 0 / 0 項。技術對照 1 項。原文及各層實際名稱保留供追溯。

本次修正工作流程內部對清單與審查收據的核對，沒有新增業務名詞、API 或資料欄位。

#### 業務定義

| 編號 | 上下文 | 標準名稱 | 定義或對應 | 來源 | 核定紀錄 |
|---|---|---|---|---|---|

#### 別名

| 編號 | 上下文 | 標準名稱 | 定義或對應 | 來源 | 核定紀錄 |
|---|---|---|---|---|---|

#### 技術名稱

| 編號 | 上下文 | 標準名稱 | 定義或對應 | 來源 | 核定紀錄 |
|---|---|---|---|---|---|
| TECH-1 | 技術設計 | validate | skills/harness/scripts/test_protection.py function validate | ../../../skills/harness/scripts/test_protection.py def validate( | 技術對照   |


### 可驗證承諾

- **CLAIM-1** （REQ-1）決議為空陣列，具名測試、引文及封存的通過收據一致 → 接受有效的替代證據。禁止 在查驗收據前以 decisions 不可空白 拒絕。驗法 審查有測試保護提示的工作（CASE-01）
- **CLAIM-2** （REQ-2）空決議搭配缺少說明、錯測試、錯引文、失敗結果或缺少收據 → 每種無效證據都遭拒。禁止 空決議讓無效證據過關。驗法 核對具名替代證據與收據（CASE-02）
- **CLAIM-3** （REQ-3）沒有決議或決議缺原始回答、引文或正確依據 → 未核定或原話不符一律拒絕，正式對應的核定才可移除。禁止 跳過移除授權核對。驗法 對照核定回答及 scope 決議（CASE-03）
- **CLAIM-4** （REQ-4）決議欄位遺失、空值、格式錯誤、缺少 ID 或編號重複 → 拒絕不合法的決議資料，保留非空決議與通用必填檢查。禁止 把錯誤輸入視為合法空陣列。驗法 在有測試保護提示時解析決議索引（CASE-04）

## 5. 雙向對帳表

| 需求 | 驗收 | 角色 | 驗證結果 |
|---|---|---|---|
| REQ-1 | AC-1 | reproduce | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS |
| REQ-2, REQ-3, REQ-4 | AC-2 | preserve | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS |

## 6. 系統設計與介面契約

只有合法空陣列建立空索引，其他輸入沿用原有驗證。

## 7. 驗收條件與測試情境

### AC-1 · replacement

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷replacement
- 預期　決議陣列可以是空的，替代證據仍須具名對應且實測通過
- 獨立依據　依原審查情境獨立判斷 決議陣列可以是空的，替代證據仍須具名對應且實測通過。模型參數依序為 has_decision linked passed
- CASE-01 在查驗收據前以 decisions 不可空白 拒絕　`[False, True, True]` → 原行為 False， 預期 `True`

### AC-2 · controls

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷controls
- 預期　合法清單及所選審查路徑的有效憑證缺一不可
- 獨立依據　依原審查情境獨立判斷 合法清單及所選審查路徑的有效憑證缺一不可。模型參數依序為 valid removal backed
- CASE-02 空決議讓無效證據過關　`[True, False, False]` → 預期 `False`
- CASE-03 跳過移除授權核對　`[True, True, False]` → 預期 `False`
- CASE-04 把錯誤輸入視為合法空陣列　`[False, False, True]` → 預期 `False`

## 8. 詰問及決策紀錄

無

### 待決問題

無

## 9. 驗證結果、反例與重跑方式

- ledger · reconcile · **PASS**　需求與驗收雙向連結完整
- AC-1 · z3 · **PASS**　決議陣列可以是空的，替代證據仍須具名對應且實測通過 前提可滿足，否定性質無解
- AC-2 · z3 · **PASS**　合法清單及所選審查路徑的有效憑證缺一不可 前提可滿足，否定性質無解
- AC-1 · hypothesis · **PASS**　reproduce 固定算例 1 組，性質測試 8 次
- AC-2 · hypothesis · **PASS**　preserve 固定算例 3 組，性質測試 8 次
- AC-1 · crosshair · **PASS**　replacement L2 Confirmed over all paths.
- AC-2 · crosshair · **PASS**　controls L11 Confirmed over all paths.
- MUT-1 · mutation · **PASS**　要求替代測試必須另有移除決議，辨認案例 CASE-01
- MUT-2 · mutation · **PASS**　只查清單結構而不核對所選路徑，辨認案例 CASE-02, CASE-03
- FE-1 · contract · **PASS**　僅變更本機驗證命令的內部判定，沒有畫面元件或前端資料欄位。
- BE-1 · contract · **PASS**　修改，核對 0 個欄位，skills/harness/scripts/test_protection.py · validate
- DB-1 · contract · **PASS**　沿用工作歷史及樣本結構，沒有新增或變更資料表、索引及欄位。
- ARCH-CASES · architecture · **PASS**　4 個代表情境，涵蓋各驗收、功能及承諾
- ARCH-C1 · architecture · **PASS**　驗證工具 與 1 個角色或外部系統
- ARCH-C2 · architecture · **PASS**　1 個應用程式或資料儲存
- ARCH-C3 · architecture · **PASS**　1 個元件、1 條關係、1 項開發設計
- semantics · semantics · **PASS**　核對 4 條規則，0 組固定探索

[完整執行紀錄](verification/results.json) · [失敗與反例](verification/counterexamples.json) · [需求與驗收帳](verification/ledger.json)

在專案根目錄執行以下指令。若已移除專用環境，請用 Python 3.11～3.14 取代指令開頭的直譯器路徑，由啟動程式重建環境。修改需求、程式來源、驗收或模型後應重新驗證。

```sh
python -I -B .harness/cache/empty-decisions-704/scripts/bootstrap.py --timeout 90 .harness/specs/empty-decisions
```

## 10. 驗證限制、風險與結論

布林模型描述驗證規則。收據、回答與欄位型別另用真實檔案和產品驗證。

本版必要驗收均取得範圍內有效證據。產品實作仍須依本文件驗收。
