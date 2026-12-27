# 修正十二項授權與驗證證據錯誤

**正式版 · VERIFIED**　Bug 修正　2026-12-27T08:10:42+00:00

本次驗證範圍以模型、來源版本及實證為限。驗證編號為 `d6794894b7deb855cb5268af7afae82edecd107a97dd10f020221884bd66f7b2`。

## 1. 需求背景與目標

逐項修復已重現的十二處授權、證據及重播錯誤。

## 2. 現況調查與證據

8d8121c 的 13 組基準有 12 個可重現差異，直接指令對照符合預期。

- request.json
- evidence/baseline-app.json
- context.md
- probes/baseline.py
- probes/test_evidence_flow.py
- probes/test_evidence_gate.py
- ../../../skills/harness/scripts/intake.py
- ../../../skills/harness/scripts/scope.py
- ../../../skills/verify-code-logic/scripts/workflow_cycle.py
- ../../../skills/verify-code-logic/scripts/complete.py
- ../../../skills/verify-code-logic/scripts/mutants.py
- ../../../skills/harness/scripts/challenges.py
- ../../../skills/verify-code-logic/scripts/contracts.py
- ../../../skills/verify-code-logic/scripts/targeted.py
- ../../../skills/verify-code-logic/scripts/native/driver.py

## 3. 功能範圍與排除事項

Harness 工作關卡及 Verify Code Logic 增量分析、測試、替身與重播。

## 4. 業務規則與不變條件

- **REQ-1**　拒絕名詞化的實作討論。拒絕開工，明確透過 @harness 來修正的指令仍可接受（SRC-1）
- **REQ-2**　記住失敗的人工檢查。同一檢查或既有案例仍須實測，新項目可獨立判定（SRC-1）
- **REQ-3**　保留未結反例。未重驗不得完成，重測原輸入符合才可完成（SRC-1）
- **REQ-4**　原生模組相依失效。結果由 6 變 7，兩次快取鍵必須不同（SRC-1）
- **REQ-5**　只追蹤斷言採用的結果。fee 為 NO_TEST，直接回傳才傳遞證據（SRC-1）
- **REQ-6**　重新取樣文件限制。前輪含 41、42、43，後輪含 66、67、68（SRC-1）
- **REQ-7**　離線查驗 C# 方法收據。接受同版收據，行號、檔案或測試變動仍拒絕（SRC-1）
- **REQ-8**　辨認跨行及捕捉例外的斷言。跨行可偵測變異，捕捉的來源例外可採信，無關呼叫不採信（SRC-1）
- **REQ-9**　保留明示的關鍵字建構值。兩種皆回傳 6，無自動位置參數衝突（SRC-1）
- **REQ-10**　按有效參數重播。等效設定 MATCH，實質修改或不同輸入仍未驗證（SRC-1）
- **REQ-11**　前後快照採用一致編碼。前後均為相同 ISO 日期字串（SRC-1）
- **REQ-12**　保留同次呼叫的目錄識別。確認父目錄、文字及相對路徑，拒絕未知根目錄（SRC-1）
- **REQ-13**　既有明確指令。明確指令及成本估算功能可開工，提出建議不可開工（SRC-1）

### 原話與規則

- RULE-01　SRC-1「請幫我透過 @harness來修正這12個問題」→ 拒絕開工，明確透過 @harness 來修正的指令仍可接受　CLAIM-1
- RULE-02　SRC-1「請幫我透過 @harness來修正這12個問題」→ 同一檢查或既有案例仍須實測，新項目可獨立判定　CLAIM-2
- RULE-03　SRC-1「請幫我透過 @harness來修正這12個問題」→ 未重驗不得完成，重測原輸入符合才可完成　CLAIM-3
- RULE-04　SRC-1「請幫我透過 @harness來修正這12個問題」→ 結果由 6 變 7，兩次快取鍵必須不同　CLAIM-4
- RULE-05　SRC-1「請幫我透過 @harness來修正這12個問題」→ fee 為 NO_TEST，直接回傳才傳遞證據　CLAIM-5
- RULE-06　SRC-1「請幫我透過 @harness來修正這12個問題」→ 前輪含 41、42、43，後輪含 66、67、68　CLAIM-6
- RULE-07　SRC-1「請幫我透過 @harness來修正這12個問題」→ 接受同版收據，行號、檔案或測試變動仍拒絕　CLAIM-7
- RULE-08　SRC-1「請幫我透過 @harness來修正這12個問題」→ 跨行可偵測變異，捕捉的來源例外可採信，無關呼叫不採信　CLAIM-8
- RULE-09　SRC-1「請幫我透過 @harness來修正這12個問題」→ 兩種皆回傳 6，無自動位置參數衝突　CLAIM-9
- RULE-10　SRC-1「請幫我透過 @harness來修正這12個問題」→ 等效設定 MATCH，實質修改或不同輸入仍未驗證　CLAIM-10
- RULE-11　SRC-1「請幫我透過 @harness來修正這12個問題」→ 前後均為相同 ISO 日期字串　CLAIM-11
- RULE-12　SRC-1「請幫我透過 @harness來修正這12個問題」→ 確認父目錄、文字及相對路徑，拒絕未知根目錄　CLAIM-12
- RULE-13　SRC-1「請幫我透過 @harness來修正這12個問題」→ 明確指令及成本估算功能可開工，提出建議不可開工　CLAIM-13

### 修正十二項授權與驗證證據錯誤｜統一領域語言

工作快照基準　2dbf34ce51b812031bd470efa9bde32f8d48e1d7723198774bb4a32df3ae851f

業務核定 0 / 0 項。技術對照 9 項。原文及各層實際名稱保留供追溯。

本次工作僅修正工具內部的證據判定與測試替身，不新增業務名詞、API 或持久化欄位。

#### 業務定義

| 編號 | 上下文 | 標準名稱 | 定義或對應 | 來源 | 核定紀錄 |
|---|---|---|---|---|---|

#### 別名

| 編號 | 上下文 | 標準名稱 | 定義或對應 | 來源 | 核定紀錄 |
|---|---|---|---|---|---|

#### 技術名稱

| 編號 | 上下文 | 標準名稱 | 定義或對應 | 來源 | 核定紀錄 |
|---|---|---|---|---|---|
| TECH-1 | 技術設計 | implementation_instruction | skills/harness/scripts/intake.py function implementation_instruction | ../../../skills/harness/scripts/intake.py def implementation_instruction( | 技術對照   |
| TECH-2 | 技術設計 | remaining | skills/harness/scripts/scope.py function remaining | ../../../skills/harness/scripts/scope.py def remaining( | 技術對照   |
| TECH-3 | 技術設計 | plan_cycle | skills/verify-code-logic/scripts/workflow_cycle.py function plan_cycle | ../../../skills/verify-code-logic/scripts/workflow_cycle.py def plan_cycle( | 技術對照   |
| TECH-4 | 技術設計 | fingerprint | skills/verify-code-logic/scripts/complete.py function fingerprint | ../../../skills/verify-code-logic/scripts/complete.py def fingerprint( | 技術對照   |
| TECH-5 | 技術設計 | assertion_locals | skills/verify-code-logic/scripts/mutants.py function assertion_locals | ../../../skills/verify-code-logic/scripts/mutants.py def assertion_locals( | 技術對照   |
| TECH-6 | 技術設計 | anchors | skills/harness/scripts/challenges.py function anchors | ../../../skills/harness/scripts/challenges.py def anchors( | 技術對照   |
| TECH-7 | 技術設計 | discover | skills/verify-code-logic/scripts/contracts.py function discover | ../../../skills/verify-code-logic/scripts/contracts.py def discover( | 技術對照   |
| TECH-8 | 技術設計 | direct | skills/verify-code-logic/scripts/targeted.py function direct | ../../../skills/verify-code-logic/scripts/targeted.py def direct( | 技術對照   |
| TECH-9 | 技術設計 | reset | skills/verify-code-logic/scripts/native/driver.py function reset | ../../../skills/verify-code-logic/scripts/native/driver.py def reset( | 技術對照   |


### 可驗證承諾

- **CLAIM-1** （REQ-1）使用者說「請針對需求實作方式提出三點建議」或要求詳細討論 → 拒絕開工，明確透過 @harness 來修正的指令仍可接受。禁止 討論被誤作指示。驗法 解析授權原文（CASE-01）
- **CLAIM-2** （REQ-2）TEST-UI 曾失敗，CASE-UI 改為 CASE-NEW → 同一檢查或既有案例仍須實測，新項目可獨立判定。禁止 改名後放行。驗法 重新計算人工排除（CASE-02）
- **CLAIM-3** （REQ-3）費用 99 實測 8，暫緩後只留輸入 0 → 未重驗不得完成，重測原輸入符合才可完成。禁止 縮減樣本後誤結案。驗法 續跑原檢查（CASE-03）
- **CLAIM-4** （REQ-4）fee.mjs 匯入 rates.mjs 的 RATE，1 改為 2 → 結果由 6 變 7，兩次快取鍵必須不同。禁止 重用舊費率。驗法 同一輸入 5 重新驗證（CASE-04）
- **CLAIM-5** （REQ-5）total 丟棄 fee(n) 並回傳常數 → fee 為 NO_TEST，直接回傳才傳遞證據。禁止 無關斷言被計入。驗法 斷言 total(5) 等於 1（CASE-05）
- **CLAIM-6** （REQ-6）README 的 name 上限從 42 更新為 67 → 前輪含 41、42、43，後輪含 66、67、68。禁止 沿用舊長度。驗法 執行兩輪增量掃描（CASE-06）
- **CLAIM-7** （REQ-7）兩個方法有相同斷言，已定位第二個方法 → 接受同版收據，行號、檔案或測試變動仍拒絕。禁止 查驗依賴本機解析器。驗法 無解析器時查驗相同檔案的收據（CASE-07）
- **CLAIM-8** （REQ-8）斷言呼叫跨行或用 assertRaises 區塊 → 跨行可偵測變異，捕捉的來源例外可採信，無關呼叫不採信。禁止 漏失實際證據。驗法 執行 Python 測試並追蹤結果（CASE-08）
- **CLAIM-9** （REQ-9）僅用 constructor_kwargs 指定 tax=2 → 兩種皆回傳 6，無自動位置參數衝突。禁止 略過或重複傳值。驗法 以兩種建構子計算 4 加稅額（CASE-09）
- **CLAIM-10** （REQ-10）案例 5 加 2 只有多了空白建構關鍵字集合 → 等效設定 MATCH，實質修改或不同輸入仍未驗證。禁止 等效設定被拒絕。驗法 重播原核准輸入（CASE-10）
- **CLAIM-11** （REQ-11）日期 2026-11-01 由替身建立 → 前後均為相同 ISO 日期字串。禁止 回報不存在的變更。驗法 呼叫無修改的函式（CASE-11）
- **CLAIM-12** （REQ-12）建構子建立 src，item.txt 內含 test → 確認父目錄、文字及相對路徑，拒絕未知根目錄。禁止 綁定時遺失根目錄。驗法 用 src 引用檔案並回傳路徑（CASE-12）
- **CLAIM-13** （REQ-13）使用者直接要求「請開始實作」 → 明確指令及成本估算功能可開工，提出建議不可開工。禁止 擴大拒絕範圍。驗法 核對授權與討論的差異（CASE-13）

## 5. 雙向對帳表

| 需求 | 驗收 | 角色 | 驗證結果 |
|---|---|---|---|
| REQ-1 | AC-1 | reproduce | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS |
| REQ-2, REQ-3 | AC-2 | reproduce | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS |
| REQ-4, REQ-6 | AC-3 | reproduce | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS |
| REQ-5, REQ-8 | AC-4 | reproduce | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS |
| REQ-7, REQ-9, REQ-10, REQ-11, REQ-12 | AC-5 | reproduce | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS |
| REQ-13 | AC-6 | preserve | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS |

## 6. 系統設計與介面契約

從執行者提供的實際輸入建立版本身分，依參數語意及觀測結果驗證。

## 7. 驗收條件與測試情境

### AC-1 · authorize

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷authorize
- 預期　只有明確動作且沒有規劃語意或暫緩才授權
- 獨立依據　依原審查情境獨立判斷 只有明確動作且沒有規劃語意或暫緩才授權。模型參數依序為 direct planning veto
- CASE-01 討論被誤作指示　`[True, True, False]` → 原行為 True， 預期 `False`

### AC-2 · clear

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷clear
- 預期　歷史未結項須有同項且成功的重驗才可解除
- 獨立依據　依原審查情境獨立判斷 歷史未結項須有同項且成功的重驗才可解除。模型參數依序為 unresolved replayed matched
- CASE-02 改名後放行　`[True, False, False]` → 原行為 True， 預期 `False`
- CASE-03 縮減樣本後誤結案　`[True, False, False]` → 原行為 True， 預期 `False`

### AC-3 · reuse

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷reuse
- 預期　產品、相依與取樣規格必須全數相同才能重用
- 獨立依據　依原審查情境獨立判斷 產品、相依與取樣規格必須全數相同才能重用。模型參數依序為 source imports limits
- CASE-04 重用舊費率　`[True, False, True]` → 原行為 True， 預期 `False`
- CASE-06 沿用舊長度　`[True, True, False]` → 原行為 True， 預期 `False`

### AC-4 · credit

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷credit
- 預期　斷言需實際消費執行結果或指定例外，行號本身不能作證
- 獨立依據　依原審查情境獨立判斷 斷言需實際消費執行結果或指定例外，行號本身不能作證。模型參數依序為 called used same_line
- CASE-05 無關斷言被計入　`[True, False, True]` → 原行為 True， 預期 `False`
- CASE-08 漏失實際證據　`[True, True, False]` → 原行為 False， 預期 `True`

### AC-5 · equivalent

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷equivalent
- 預期　依呼叫或收據的實質條件比對，表示形式及非必要工具可不同
- 獨立依據　依原審查情境獨立判斷 依呼叫或收據的實質條件比對，表示形式及非必要工具可不同。模型參數依序為 effective nominal changed
- CASE-07 查驗依賴本機解析器　`[True, False, False]` → 原行為 False， 預期 `True`
- CASE-09 略過或重複傳值　`[True, False, False]` → 原行為 False， 預期 `True`
- CASE-10 等效設定被拒絕　`[True, False, False]` → 原行為 False， 預期 `True`
- CASE-11 回報不存在的變更　`[True, False, False]` → 原行為 False， 預期 `True`
- CASE-12 綁定時遺失根目錄　`[True, False, False]` → 原行為 False， 預期 `True`

### AC-6 · explicit

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷explicit
- 預期　保留明確開工且無否定的既有行為
- 獨立依據　依原審查情境獨立判斷 保留明確開工且無否定的既有行為。模型參數依序為 direct planning veto
- CASE-13 擴大拒絕範圍　`[True, False, False]` → 預期 `True`

## 8. 詰問及決策紀錄

無

### 待決問題

無

## 9. 驗證結果、反例與重跑方式

- ledger · reconcile · **PASS**　需求與驗收雙向連結完整
- AC-1 · z3 · **PASS**　只有明確動作且沒有規劃語意或暫緩才授權 前提可滿足，否定性質無解
- AC-2 · z3 · **PASS**　歷史未結項須有同項且成功的重驗才可解除 前提可滿足，否定性質無解
- AC-3 · z3 · **PASS**　產品、相依與取樣規格必須全數相同才能重用 前提可滿足，否定性質無解
- AC-4 · z3 · **PASS**　斷言需實際消費執行結果或指定例外，行號本身不能作證 前提可滿足，否定性質無解
- AC-5 · z3 · **PASS**　依呼叫或收據的實質條件比對，表示形式及非必要工具可不同 前提可滿足，否定性質無解
- AC-6 · z3 · **PASS**　保留明確開工且無否定的既有行為 前提可滿足，否定性質無解
- AC-1 · hypothesis · **PASS**　reproduce 固定算例 1 組，性質測試 8 次
- AC-2 · hypothesis · **PASS**　reproduce 固定算例 2 組，性質測試 8 次
- AC-3 · hypothesis · **PASS**　reproduce 固定算例 2 組，性質測試 8 次
- AC-4 · hypothesis · **PASS**　reproduce 固定算例 2 組，性質測試 8 次
- AC-5 · hypothesis · **PASS**　reproduce 固定算例 5 組，性質測試 8 次
- AC-6 · hypothesis · **PASS**　preserve 固定算例 1 組，性質測試 8 次
- AC-1 · crosshair · **PASS**　authorize L2 Confirmed over all paths.
- AC-2 · crosshair · **PASS**　clear L11 Confirmed over all paths.
- AC-3 · crosshair · **PASS**　reuse L20 Confirmed over all paths.
- AC-4 · crosshair · **PASS**　credit L29 Confirmed over all paths.
- AC-5 · crosshair · **PASS**　equivalent L38 Confirmed over all paths.
- AC-6 · crosshair · **PASS**　explicit L47 Confirmed over all paths.
- MUT-1 · mutation · **PASS**　忽略規劃語意，辨認案例 CASE-01
- MUT-2 · mutation · **PASS**　把缺少重驗視為清除，辨認案例 CASE-02, CASE-03
- MUT-3 · mutation · **PASS**　只看本檔，辨認案例 CASE-04, CASE-06
- MUT-4 · mutation · **PASS**　只看同一行或上層斷言，辨認案例 CASE-05, CASE-08
- MUT-5 · mutation · **PASS**　要求表面形式或舊環境相同，辨認案例 CASE-07, CASE-09, CASE-10, CASE-11, CASE-12
- MUT-6 · mutation · **PASS**　把所有直接動詞都列為討論，辨認案例 CASE-13
- FE-1 · contract · **PASS**　僅變更本機驗證命令的內部判定，沒有畫面元件或前端資料欄位。
- BE-1 · contract · **PASS**　修改，核對 0 個欄位，skills/harness/scripts/intake.py · implementation_instruction
- BE-2 · contract · **PASS**　修改，核對 0 個欄位，skills/harness/scripts/scope.py · remaining
- BE-3 · contract · **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/workflow_cycle.py · plan_cycle
- BE-4 · contract · **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/complete.py · fingerprint
- BE-5 · contract · **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/mutants.py · assertion_locals
- BE-6 · contract · **PASS**　修改，核對 0 個欄位，skills/harness/scripts/challenges.py · anchors
- BE-7 · contract · **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/contracts.py · discover
- BE-8 · contract · **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/targeted.py · direct
- BE-9 · contract · **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/native/driver.py · reset
- DB-1 · contract · **PASS**　沿用工作歷史及樣本結構，沒有新增或變更資料表、索引及欄位。
- ARCH-CASES · architecture · **PASS**　13 個代表情境，涵蓋各驗收、功能及承諾
- ARCH-C1 · architecture · **PASS**　驗證工具 與 1 個角色或外部系統
- ARCH-C2 · architecture · **PASS**　2 個應用程式或資料儲存
- ARCH-C3 · architecture · **PASS**　4 個元件、4 條關係、9 項開發設計
- semantics · semantics · **PASS**　核對 13 條規則，0 組固定探索

[完整執行紀錄](verification/results.json) · [失敗與反例](verification/counterexamples.json) · [需求與驗收帳](verification/ledger.json)

在專案根目錄執行以下指令。若已移除專用環境，請用 Python 3.11～3.14 取代指令開頭的直譯器路徑，由啟動程式重建環境。修改需求、程式來源、驗收或模型後應重新驗證。

```sh
python -I -B .harness/cache/review12-runner/scripts/bootstrap.py --timeout 90 .harness/specs/review12
```

## 10. 驗證限制、風險與結論

布林模型只驗證資格規則。自然語言、AST、檔案、SQLite 及實際呼叫須以具名產品測試覆核。

本版必要驗收均取得範圍內有效證據。產品實作仍須依本文件驗收。
