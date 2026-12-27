# 修正開工授權、改前基準和驗證證據的十四項誤判

**正式版 · VERIFIED**　Bug 修正　2026-12-27T09:46:23+00:00

本次驗證範圍以模型、來源版本及實證為限。驗證編號為 `d4bb6910be2839e01d61323dfeb8bc90c3feabb1d816ea151b9189fe13e2a9d8`。

## 1. 需求背景與目標

修復前次審查的十四項誤判並保留明確開工與可歸屬的成功證據。

## 2. 現況調查與證據

0443e6f 的原始行為以十五個具名案例量測。

- request.json
- evidence/baseline-app.json
- context.md
- probes/baseline.py
- probes/test_grant_history.py
- probes/test_verification_history.py
- ../../../skills/harness/scripts/intake.py
- ../../../skills/harness/scripts/workflow.py
- ../../../skills/verify-code-logic/scripts/workflow_cycle.py
- ../../../skills/verify-code-logic/scripts/native/driver.py
- ../../../skills/verify-code-logic/scripts/instrument.py
- ../../../skills/verify-code-logic/scripts/mutants.py
- ../../../skills/verify-code-logic/scripts/targeted.py
- ../../../skills/verify-code-logic/scripts/measure.py
- ../../../skills/verify-code-logic/scripts/executor.py
- ../../../skills/verify-code-logic/scripts/environment.py
- ../../../skills/verify-code-logic/scripts/paths.py

## 3. 功能範圍與排除事項

Harness 開工與改前基準，Verify Code Logic 原反例、重驗、例外、替身及測試歸屬。

## 4. 業務規則與不變條件

- **REQ-1**　等待核准或禁止開工。拒絕登錄實作授權（SRC-1）
- **REQ-2**　要求文件。停在規劃，拒絕開工（SRC-1）
- **REQ-3**　原反例消失。保留原批次，原輸入與預期實測相符後才能解除（SRC-1）
- **REQ-4**　舊檔已移除。拒絕兩者並列明舊檔（SRC-1）
- **REQ-5**　執行中缺件。缺件只列未驗證，正常樣本照常比對（SRC-1）
- **REQ-6**　回傳值無法編碼。兩個驅動都回報 encode，不能確認業務差異（SRC-1）
- **REQ-7**　內層回傳值未用。只有 total 得分，改為回傳該變數才連到 fee（SRC-1）
- **REQ-8**　介面重新對應。標為未驗證，禁止呼叫錯誤的轉接程式（SRC-1）
- **REQ-9**　升級暫緩反例。相同條件下可解除，缺樣本仍保留（SRC-1）
- **REQ-10**　間接觀測不完整。間接呼叫略過缺副作用的規則，純回傳仍核對（SRC-1）
- **REQ-11**　建構參數覆寫。結果為 6，僅關鍵字的案例也能排程（SRC-1）
- **REQ-12**　測試支援相依。收集初始化、helpers 和 rates，結果為 6，排除無關測試（SRC-1）
- **REQ-13**　修飾詞相容。明確指令可登錄，帶先確認仍拒絕（SRC-1）
- **REQ-14**　同行多次賦值。兩種順序都只認列 total（SRC-1）
- **REQ-15**　直接指令保留。保留授權，問句仍須拒絕（SRC-1）

### 原話與規則

- RULE-01　SRC-1「請幫我透過 @harness 來修正這14個問題」→ 拒絕登錄實作授權　CLAIM-1
- RULE-02　SRC-1「請幫我透過 @harness 來修正這14個問題」→ 停在規劃，拒絕開工　CLAIM-2
- RULE-03　SRC-1「請幫我透過 @harness 來修正這14個問題」→ 保留原批次，原輸入與預期實測相符後才能解除　CLAIM-3
- RULE-04　SRC-1「請幫我透過 @harness 來修正這14個問題」→ 拒絕兩者並列明舊檔　CLAIM-4
- RULE-05　SRC-1「請幫我透過 @harness 來修正這14個問題」→ 缺件只列未驗證，正常樣本照常比對　CLAIM-5
- RULE-06　SRC-1「請幫我透過 @harness 來修正這14個問題」→ 兩個驅動都回報 encode，不能確認業務差異　CLAIM-6
- RULE-07　SRC-1「請幫我透過 @harness 來修正這14個問題」→ 只有 total 得分，改為回傳該變數才連到 fee　CLAIM-7
- RULE-08　SRC-1「請幫我透過 @harness 來修正這14個問題」→ 標為未驗證，禁止呼叫錯誤的轉接程式　CLAIM-8
- RULE-09　SRC-1「請幫我透過 @harness 來修正這14個問題」→ 相同條件下可解除，缺樣本仍保留　CLAIM-9
- RULE-10　SRC-1「請幫我透過 @harness 來修正這14個問題」→ 間接呼叫略過缺副作用的規則，純回傳仍核對　CLAIM-10
- RULE-11　SRC-1「請幫我透過 @harness 來修正這14個問題」→ 結果為 6，僅關鍵字的案例也能排程　CLAIM-11
- RULE-12　SRC-1「請幫我透過 @harness 來修正這14個問題」→ 收集初始化、helpers 和 rates，結果為 6，排除無關測試　CLAIM-12
- RULE-13　SRC-1「請幫我透過 @harness 來修正這14個問題」→ 明確指令可登錄，帶先確認仍拒絕　CLAIM-13
- RULE-14　SRC-1「請幫我透過 @harness 來修正這14個問題」→ 兩種順序都只認列 total　CLAIM-14
- RULE-15　SRC-1「請幫我透過 @harness 來修正這14個問題」→ 保留授權，問句仍須拒絕　CLAIM-15

### 修正開工授權、改前基準和驗證證據的十四項誤判｜統一領域語言

工作快照基準　2dbf34ce51b812031bd470efa9bde32f8d48e1d7723198774bb4a32df3ae851f

業務核定 0 / 0 項。技術對照 11 項。原文及各層實際名稱保留供追溯。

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
| TECH-2 | 技術設計 | _workflow | skills/harness/scripts/workflow.py function _workflow | ../../../skills/harness/scripts/workflow.py def _workflow( | 技術對照   |
| TECH-3 | 技術設計 | plan_cycle | skills/verify-code-logic/scripts/workflow_cycle.py function plan_cycle | ../../../skills/verify-code-logic/scripts/workflow_cycle.py def plan_cycle( | 技術對照   |
| TECH-4 | 技術設計 | reset | skills/verify-code-logic/scripts/native/driver.py function reset | ../../../skills/verify-code-logic/scripts/native/driver.py def reset( | 技術對照   |
| TECH-5 | 技術設計 | trace_source | skills/verify-code-logic/scripts/instrument.py function trace_source | ../../../skills/verify-code-logic/scripts/instrument.py def trace_source( | 技術對照   |
| TECH-6 | 技術設計 | assertion_locals | skills/verify-code-logic/scripts/mutants.py function assertion_locals | ../../../skills/verify-code-logic/scripts/mutants.py def assertion_locals( | 技術對照   |
| TECH-7 | 技術設計 | verify | skills/verify-code-logic/scripts/targeted.py function verify | ../../../skills/verify-code-logic/scripts/targeted.py def verify( | 技術對照   |
| TECH-8 | 技術設計 | child_observations | skills/verify-code-logic/scripts/measure.py function child_observations | ../../../skills/verify-code-logic/scripts/measure.py def child_observations( | 技術對照   |
| TECH-9 | 技術設計 | python_config | skills/verify-code-logic/scripts/executor.py function python_config | ../../../skills/verify-code-logic/scripts/executor.py def python_config( | 技術對照   |
| TECH-10 | 技術設計 | support_files | skills/verify-code-logic/scripts/environment.py function support_files | ../../../skills/verify-code-logic/scripts/environment.py def support_files( | 技術對照   |
| TECH-11 | 技術設計 | seed | skills/verify-code-logic/scripts/paths.py function seed | ../../../skills/verify-code-logic/scripts/paths.py def seed( | 技術對照   |


### 可驗證承諾

- **CLAIM-1** （REQ-1）透過 @harness 來修正登入問題，先等主管核准或禁止開工 → 拒絕登錄實作授權。禁止 把有條件的請求當成授權。驗法 檢查完整原話（CASE-01）
- **CLAIM-2** （REQ-2）針對需求實作方式寫一份計畫或把修正方法列成計畫 → 停在規劃，拒絕開工。禁止 從名詞片語截取動作。驗法 辨認交付目的（CASE-02）
- **CLAIM-3** （REQ-3）已確認輸入 99 實得 8 且預期 99，尚未核准或只記錄受阻，後續僅測 0 → 保留原批次，原輸入與預期實測相符後才能解除。禁止 漏驗卻宣告完成。驗法 重算原範圍（CASE-03）
- **CLAIM-4** （REQ-4）移除設計列明的 old.py，僅建立預審骨架 → 拒絕兩者並列明舊檔。禁止 將改後行為當成初始基準。驗法 嘗試登錄 baseline 及 red（CASE-04）
- **CLAIM-5** （REQ-5）輸入 1 才載入缺少的模組，輸入 0 正常 → 缺件只列未驗證，正常樣本照常比對。禁止 把環境問題判為產品差異。驗法 以同一批次跑兩個輸入（CASE-05）
- **CLAIM-6** （REQ-6）Java 回傳 Map 或 C# 回傳 Type → 兩個驅動都回報 encode，不能確認業務差異。禁止 把編碼錯誤當業務例外。驗法 使用原生執行器編碼（CASE-06）
- **CLAIM-7** （REQ-7）total 暫存 fee 結果卻回傳常數 1 → 只有 total 得分，改為回傳該變數才連到 fee。禁止 將無關呼叫算成測試。驗法 核對斷言歸屬（CASE-07）
- **CLAIM-8** （REQ-8）同名定向檢查從 fee 改指 shipping → 標為未驗證，禁止呼叫錯誤的轉接程式。禁止 新目標替舊函式取得通過。驗法 依核准反例重驗（CASE-08）
- **CLAIM-9** （REQ-9）2.3.0 的直接呼叫曾暫緩，原始報告和同一輸入正確結果均可用 → 相同條件下可解除，缺樣本仍保留。禁止 可復原的暫緩項永遠不能結束。驗法 以原始紀錄還原呼叫後核對（CASE-09）
- **CLAIM-10** （REQ-10）直接呼叫符合空呼叫次數，間接呼叫只記錄參數與回傳 → 間接呼叫略過缺副作用的規則，純回傳仍核對。禁止 憑缺失欄位建立假差異。驗法 比較含副作用及純回傳兩種規則（CASE-10）
- **CLAIM-11** （REQ-11）個別輸入傳 tax=2 與位置引數 4，建構子可用位置或僅用關鍵字 → 結果為 6，僅關鍵字的案例也能排程。禁止 自動推導重複傳參或略過有效案例。驗法 執行替身案例並查排程（CASE-11）
- **CLAIM-12** （REQ-12）產品從 tests 匯入 helpers，helpers 以相對路徑匯入 rates → 收集初始化、helpers 和 rates，結果為 6，排除無關測試。禁止 缺少合法相依或載入無關檔案。驗法 建立隔離副本執行 4 加 2（CASE-12）
- **CLAIM-13** （REQ-13）請依照規格立即實作、繼續實作或依照計畫完成實作 → 明確指令可登錄，帶先確認仍拒絕。禁止 誤拒明確指示。驗法 比對動詞與前置條件（CASE-13）
- **CLAIM-14** （REQ-14）同一行先後賦值給 unused 與 amount，只斷言 amount → 兩種順序都只認列 total。禁止 同一行的另一函式取得斷言。驗法 交換順序查斷言歸屬（CASE-14）
- **CLAIM-15** （REQ-15）本次直接要求修正十四個問題或實作核准流程 → 保留授權，問句仍須拒絕。禁止 擴大拒絕範圍。驗法 比對明確動作與問句（CASE-15）

## 5. 雙向對帳表

| 需求 | 驗收 | 角色 | 驗證結果 |
|---|---|---|---|
| REQ-1, REQ-2, REQ-13 | AC-1 | reproduce | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS |
| REQ-3, REQ-8 | AC-2 | reproduce | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS |
| REQ-4 | AC-3 | reproduce | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS |
| REQ-5, REQ-6, REQ-10 | AC-4 | reproduce | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS |
| REQ-7, REQ-14 | AC-5 | reproduce | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS |
| REQ-9, REQ-11, REQ-12 | AC-6 | reproduce | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS |
| REQ-15 | AC-7 | preserve | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS |

## 6. 系統設計與介面契約

先找出命令或證據所指向的具體對象，確認條件完整，再判定授權或驗證結果。

## 7. 驗收條件與測試情境

### AC-1 · grant

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷 grant
- 預期　直接行動即使帶修飾詞，也必須沒有暫緩和文件目的
- 獨立依據　依前次審查的獨立條件與禁止事項判定。直接行動即使帶修飾詞，也必須沒有暫緩和文件目的。參數順序為 direct hold document qualified
- CASE-01 把有條件的請求當成授權　`[True, True, False, False]` → 原行為 True， 預期 `False`
- CASE-02 從名詞片語截取動作　`[True, False, True, False]` → 原行為 True， 預期 `False`
- CASE-13 誤拒明確指示　`[True, False, False, True]` → 原行為 False， 預期 `True`

### AC-2 · resolved

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷 resolved
- 預期　必須同一目標、重播原樣本且結果符合才能解除
- 獨立依據　依前次審查的獨立條件與禁止事項判定。必須同一目標、重播原樣本且結果符合才能解除。參數順序為 same_target sampled matches
- CASE-03 漏驗卻宣告完成　`[True, False, True]` → 原行為 True， 預期 `False`
- CASE-08 新目標替舊函式取得通過　`[False, True, True]` → 原行為 True， 預期 `False`

### AC-3 · pristine

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷 pristine
- 預期　設計檔與移除路徑均須符合開工基準
- 獨立依據　依前次審查的獨立條件與禁止事項判定。設計檔與移除路徑均須符合開工基準。參數順序為 primary_clean removed_changed
- CASE-04 將改後行為當成初始基準　`[True, True]` → 原行為 True， 預期 `False`

### AC-4 · comparable

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷 comparable
- 預期　觀測完整、相依可用且可編碼才具備比對資格
- 獨立依據　依前次審查的獨立條件與禁止事項判定。觀測完整、相依可用且可編碼才具備比對資格。參數順序為 observed dependency encodable
- CASE-05 把環境問題判為產品差異　`[True, False, True]` → 原行為 True， 預期 `False`
- CASE-06 把編碼錯誤當業務例外　`[True, True, False]` → 原行為 True， 預期 `False`
- CASE-10 憑缺失欄位建立假差異　`[False, True, True]` → 原行為 True， 預期 `False`

### AC-5 · asserted

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷 asserted
- 預期　斷言必須實際使用對應呼叫結果
- 獨立依據　依前次審查的獨立條件與禁止事項判定。斷言必須實際使用對應呼叫結果。參數順序為 called consumed nearby
- CASE-07 將無關呼叫算成測試　`[True, False, True]` → 原行為 True， 預期 `False`
- CASE-14 同一行的另一函式取得斷言　`[True, False, True]` → 原行為 True， 預期 `False`

### AC-6 · available

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷 available
- 預期　依可還原的有效輸入執行，包含舊版紀錄、個別覆寫與間接匯入
- 獨立依據　依前次審查的獨立條件與禁止事項判定。依可還原的有效輸入執行，包含舊版紀錄、個別覆寫與間接匯入。參數順序為 recoverable historical global_config
- CASE-09 可復原的暫緩項永遠不能結束　`[True, True, False]` → 原行為 False， 預期 `True`
- CASE-11 自動推導重複傳參或略過有效案例　`[True, False, True]` → 原行為 False， 預期 `True`
- CASE-12 缺少合法相依或載入無關檔案　`[True, False, False]` → 原行為 False， 預期 `True`

### AC-7 · explicit

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷 explicit
- 預期　保留直接授權且無暫緩或規劃限制
- 獨立依據　依前次審查的獨立條件與禁止事項判定。保留直接授權且無暫緩或規劃限制。參數順序為 direct hold document
- CASE-15 擴大拒絕範圍　`[True, False, False]` → 預期 `True`

## 8. 詰問及決策紀錄

無

### 待決問題

無

## 9. 驗證結果、反例與重跑方式

- ledger · reconcile · **PASS**　需求與驗收雙向連結完整
- AC-1 · z3 · **PASS**　直接行動即使帶修飾詞，也必須沒有暫緩和文件目的 前提可滿足，否定性質無解
- AC-2 · z3 · **PASS**　必須同一目標、重播原樣本且結果符合才能解除 前提可滿足，否定性質無解
- AC-3 · z3 · **PASS**　設計檔與移除路徑均須符合開工基準 前提可滿足，否定性質無解
- AC-4 · z3 · **PASS**　觀測完整、相依可用且可編碼才具備比對資格 前提可滿足，否定性質無解
- AC-5 · z3 · **PASS**　斷言必須實際使用對應呼叫結果 前提可滿足，否定性質無解
- AC-6 · z3 · **PASS**　依可還原的有效輸入執行，包含舊版紀錄、個別覆寫與間接匯入 前提可滿足，否定性質無解
- AC-7 · z3 · **PASS**　保留直接授權且無暫緩或規劃限制 前提可滿足，否定性質無解
- AC-1 · hypothesis · **PASS**　reproduce 固定算例 3 組，性質測試 16 次
- AC-2 · hypothesis · **PASS**　reproduce 固定算例 2 組，性質測試 8 次
- AC-3 · hypothesis · **PASS**　reproduce 固定算例 1 組，性質測試 4 次
- AC-4 · hypothesis · **PASS**　reproduce 固定算例 3 組，性質測試 8 次
- AC-5 · hypothesis · **PASS**　reproduce 固定算例 2 組，性質測試 8 次
- AC-6 · hypothesis · **PASS**　reproduce 固定算例 3 組，性質測試 8 次
- AC-7 · hypothesis · **PASS**　preserve 固定算例 1 組，性質測試 8 次
- AC-1 · crosshair · **PASS**　grant L2 Confirmed over all paths.
- AC-2 · crosshair · **PASS**　resolved L11 Confirmed over all paths.
- AC-3 · crosshair · **PASS**　pristine L20 Confirmed over all paths.
- AC-4 · crosshair · **PASS**　comparable L29 Confirmed over all paths.
- AC-5 · crosshair · **PASS**　asserted L38 Confirmed over all paths.
- AC-6 · crosshair · **PASS**　available L47 Confirmed over all paths.
- AC-7 · crosshair · **PASS**　explicit L56 Confirmed over all paths.
- MUT-1 · mutation · **PASS**　把有條件的請求當成授權，辨認案例 CASE-01, CASE-02, CASE-13
- MUT-2 · mutation · **PASS**　漏驗卻宣告完成，辨認案例 CASE-03, CASE-08
- MUT-3 · mutation · **PASS**　將改後行為當成初始基準，辨認案例 CASE-04
- MUT-4 · mutation · **PASS**　把環境問題判為產品差異，辨認案例 CASE-05, CASE-06, CASE-10
- MUT-5 · mutation · **PASS**　將無關呼叫算成測試，辨認案例 CASE-07, CASE-14
- MUT-6 · mutation · **PASS**　可復原的暫緩項永遠不能結束，辨認案例 CASE-09, CASE-11, CASE-12
- MUT-7 · mutation · **PASS**　擴大拒絕範圍，辨認案例 CASE-15
- FE-1 · contract · **PASS**　僅變更本機驗證命令的內部判定，沒有畫面元件或前端資料欄位。
- BE-1 · contract · **PASS**　修改，核對 0 個欄位，skills/harness/scripts/intake.py · implementation_instruction
- BE-2 · contract · **PASS**　修改，核對 0 個欄位，skills/harness/scripts/workflow.py · _workflow
- BE-3 · contract · **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/workflow_cycle.py · plan_cycle
- BE-4 · contract · **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/native/driver.py · reset
- BE-5 · contract · **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/instrument.py · trace_source
- BE-6 · contract · **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/mutants.py · assertion_locals
- BE-7 · contract · **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/targeted.py · verify
- BE-8 · contract · **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/measure.py · child_observations
- BE-9 · contract · **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/executor.py · python_config
- BE-10 · contract · **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/environment.py · support_files
- BE-11 · contract · **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/paths.py · seed
- DB-1 · contract · **PASS**　沿用工作歷史及樣本結構，沒有新增或變更資料表、索引及欄位。
- ARCH-CASES · architecture · **PASS**　15 個代表情境，涵蓋各驗收、功能及承諾
- ARCH-C1 · architecture · **PASS**　驗證工具 與 1 個角色或外部系統
- ARCH-C2 · architecture · **PASS**　2 個應用程式或資料儲存
- ARCH-C3 · architecture · **PASS**　4 個元件、4 條關係、11 項開發設計
- semantics · semantics · **PASS**　核對 15 條規則，0 組固定探索

[完整執行紀錄](verification/results.json) · [失敗與反例](verification/counterexamples.json) · [需求與驗收帳](verification/ledger.json)

在專案根目錄執行以下指令。若已移除專用環境，請用 Python 3.11～3.14 取代指令開頭的直譯器路徑，由啟動程式重建環境。修改需求、程式來源、驗收或模型後應重新驗證。

```sh
python -I -B .harness/cache/review14-runner/scripts/bootstrap.py --timeout 90 .harness/specs/review14
```

## 10. 驗證限制、風險與結論

布林模型只驗證資格規則。自然語言、AST、檔案、SQLite 及實際呼叫須以具名產品測試覆核。

本版必要驗收均取得範圍內有效證據。產品實作仍須依本文件驗收。
