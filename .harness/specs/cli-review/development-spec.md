# 修正 Harness 複合指令判定與追溯輸出

**正式版 · VERIFIED**　Bug 修正　2026-12-27T13:52:09+00:00

本次驗證範圍以模型、來源版本及實證為限。驗證編號為 `cf37d5ca7a89594ed148e2a64a1cd5bd30cd5db990c542d03f4200000768eb7c`。

## 1. 需求背景與目標

明確修正指令可登錄，待核准與規劃指令停在計畫。追溯摘要能讀取且保留指定差異。

## 2. 現況調查與證據

以 55ffdbe 為改前版本，觸發條件與量測方式詳見 context.md。

- request.json
- context.md
- probes/baseline.py
- probes/test_cli_review.py
- evidence/baseline-app.json
- ../../../skills/harness/scripts/intake.py
- ../../../skills/harness/scripts/workflow.py
- ../../../skills/harness/scripts/tracing.py

## 3. 功能範圍與排除事項

中文複合指示、修飾詞、延後條件、追溯的 Markdown 和單段 JSON 投影及對應本機封裝。

## 4. 業務規則與不變條件

- **REQ-1**　核准尚未取得。拒絕登錄（SRC-1）
- **REQ-2**　既有明確指令。逐字保留明確開工原文（SRC-1）
- **REQ-3**　先審查再修正。辨識明確修正並回傳完整原話（SRC-1）
- **REQ-4**　保留計畫與暫緩。受限原文不登錄，直接指令照常登錄（SRC-1）
- **REQ-5**　Markdown 摘要。結束碼為零並顯示尚未發布計畫，略去完整差異表（SRC-1）
- **REQ-6**　指定單段差異。保留代號、位置及前後兩段文字（SRC-1）
- **REQ-7**　一般 JSON 摘要。總數保留七，明細只列前五筆（SRC-1）

### 原話與規則

- RULE-1　SRC-1「請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit，請重複這個輪迴直到你覺得不用再修正為止，然後最後產生一份報告書，其內容是說明你發生了什麼問題，你修正了甚麼」→ 拒絕登錄　CLAIM-1
- RULE-2　SRC-1「請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit，請重複這個輪迴直到你覺得不用再修正為止，然後最後產生一份報告書，其內容是說明你發生了什麼問題，你修正了甚麼」→ 逐字保留明確開工原文　CLAIM-2
- RULE-3　SRC-1「請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit，請重複這個輪迴直到你覺得不用再修正為止，然後最後產生一份報告書，其內容是說明你發生了什麼問題，你修正了甚麼」→ 辨識明確修正並回傳完整原話　CLAIM-3
- RULE-4　SRC-1「請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit，請重複這個輪迴直到你覺得不用再修正為止，然後最後產生一份報告書，其內容是說明你發生了什麼問題，你修正了甚麼」→ 受限原文不登錄，直接指令照常登錄　CLAIM-4
- RULE-5　SRC-1「請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit，請重複這個輪迴直到你覺得不用再修正為止，然後最後產生一份報告書，其內容是說明你發生了什麼問題，你修正了甚麼」→ 結束碼為零並顯示尚未發布計畫，略去完整差異表　CLAIM-5
- RULE-6　SRC-1「請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit，請重複這個輪迴直到你覺得不用再修正為止，然後最後產生一份報告書，其內容是說明你發生了什麼問題，你修正了甚麼」→ 保留代號、位置及前後兩段文字　CLAIM-6
- RULE-7　SRC-1「請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit，請重複這個輪迴直到你覺得不用再修正為止，然後最後產生一份報告書，其內容是說明你發生了什麼問題，你修正了甚麼」→ 總數保留七，明細只列前五筆　CLAIM-7

### 修正 Harness 複合指令判定與追溯輸出｜統一領域語言

工作快照基準　2dbf34ce51b812031bd470efa9bde32f8d48e1d7723198774bb4a32df3ae851f

業務核定 0 / 0 項。技術對照 3 項。原文及各層實際名稱保留供追溯。

僅修正命令列工具的內部技術行為。無業務詞義、資料表、API 或資料欄位的新增與變更。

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
| TECH-2 | 技術設計 | workflow | skills/harness/scripts/workflow.py function workflow | ../../../skills/harness/scripts/workflow.py def workflow( | 技術對照   |
| TECH-3 | 技術設計 | markdown | skills/harness/scripts/tracing.py function markdown | ../../../skills/harness/scripts/tracing.py def markdown( | 技術對照   |


### 可驗證承諾

- **CLAIM-1** （REQ-1）修正指令後附未經主管核准不能開工、尚未獲得批准等條件 → 拒絕登錄。禁止 把待核准視為已同意。驗法 檢查整句及末段的限制（CASE-01）
- **CLAIM-2** （REQ-2）請依照這版計畫逐項實作或依照需求直接開始實作 → 逐字保留明確開工原文。禁止 誤拒原本可執行的指令。驗法 比對有順序和動作的指示（CASE-02）
- **CLAIM-3** （REQ-3）同一指令先審查專案，再透過 @skills/harness/ 來修正 → 辨識明確修正並回傳完整原話。禁止 只取修正片段而遺失前後文。驗法 以 request.json 的原始文字辨識指令（CASE-03）
- **CLAIM-4** （REQ-4）只有審查、規劃、問句、錯誤技能名稱，或引用的動詞 → 受限原文不登錄，直接指令照常登錄。禁止 將示例或計畫誤作開工指示。驗法 核對拒絕結果，再對照直接要求實作核准流程（CASE-04）
- **CLAIM-5** （REQ-5）新工作尚未發布計畫，同用 trace --compact --format markdown → 結束碼為零並顯示尚未發布計畫，略去完整差異表。禁止 先套用 JSON 篩選而造成 KeyError。驗法 讀取結束碼、標題與待辦（CASE-05）
- **CLAIM-6** （REQ-6）trace --change CHANGE-1 及 --compact 同用 → 保留代號、位置及前後兩段文字。禁止 將指定的差異靜默刪去。驗法 比對已核准顯示的單段資料與實際輸出（CASE-06）
- **CLAIM-7** （REQ-7）查詢有七筆缺口的追溯摘要 → 總數保留七，明細只列前五筆。禁止 一般摘要改為輸出全部差異。驗法 比對摘要筆數與完整集合（CASE-07）

## 5. 雙向對帳表

| 需求 | 驗收 | 角色 | 驗證結果 |
|---|---|---|---|
| REQ-1, REQ-2, REQ-3 | AC-1 | reproduce | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS |
| REQ-5, REQ-6 | AC-2 | reproduce | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS |
| REQ-4, REQ-7 | AC-3 | preserve | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS |

## 6. 系統設計與介面契約

先比對原句的明確動作與暫緩條件，再依輸出格式選擇摘要方式，保留單段差異。

## 7. 驗收條件與測試情境

### AC-1 · instruction

- 前提　修正指令後附未經主管核准不能開工、尚未獲得批准等條件
- 操作　檢查整句及末段的限制
- 預期　有明確動作而且不需等待才可登錄
- 獨立依據　有明確動作而且不需等待才可登錄。模型依序輸入 direct pending qualified，以 context.md 的獨立預期及改前實測對照。
- CASE-01 把待核准視為已同意　`[True, True, False]` → 原行為 True， 預期 `False`
- CASE-02 誤拒原本可執行的指令　`[True, False, True]` → 原行為 False， 預期 `True`
- CASE-03 只取修正片段而遺失前後文　`[True, False, True]` → 原行為 False， 預期 `True`

### AC-2 · project_json

- 前提　新工作尚未發布計畫，同用 trace --compact --format markdown
- 操作　讀取結束碼、標題與待辦
- 預期　只有一般 JSON 摘要交給通用欄位篩選
- 獨立依據　只有一般 JSON 摘要交給通用欄位篩選。模型依序輸入 compact markdown selected，以 context.md 的獨立預期及改前實測對照。
- CASE-05 先套用 JSON 篩選而造成 KeyError　`[True, True, False]` → 原行為 True， 預期 `False`
- CASE-06 將指定的差異靜默刪去　`[True, False, True]` → 原行為 True， 預期 `False`

### AC-3 · unchanged

- 前提　只有審查、規劃、問句、錯誤技能名稱，或引用的動詞
- 操作　核對拒絕結果，再對照直接要求實作核准流程
- 預期　保留既有直接指令及普通摘要，排除受限輸入
- 獨立依據　保留既有直接指令及普通摘要，排除受限輸入。模型依序輸入 valid restricted，以 context.md 的獨立預期及改前實測對照。
- CASE-04 將示例或計畫誤作開工指示　`[True, True]` → 預期 `False`
- CASE-07 一般摘要改為輸出全部差異　`[True, False]` → 預期 `True`

## 8. 詰問及決策紀錄

無

### 待決問題

無

## 9. 驗證結果、反例與重跑方式

- ledger · reconcile · **PASS**　需求與驗收雙向連結完整
- AC-1 · z3 · **PASS**　有明確動作而且不需等待才可登錄 前提可滿足，否定性質無解
- AC-2 · z3 · **PASS**　只有一般 JSON 摘要交給通用欄位篩選 前提可滿足，否定性質無解
- AC-3 · z3 · **PASS**　保留既有直接指令及普通摘要，排除受限輸入 前提可滿足，否定性質無解
- AC-1 · hypothesis · **PASS**　reproduce 固定算例 3 組，性質測試 8 次
- AC-2 · hypothesis · **PASS**　reproduce 固定算例 2 組，性質測試 8 次
- AC-3 · hypothesis · **PASS**　preserve 固定算例 2 組，性質測試 4 次
- AC-1 · crosshair · **PASS**　instruction L2 Confirmed over all paths.
- AC-2 · crosshair · **PASS**　project_json L11 Confirmed over all paths.
- AC-3 · crosshair · **PASS**　unchanged L20 Confirmed over all paths.
- MUT-1 · mutation · **PASS**　把待核准視為已同意，辨認案例 CASE-01, CASE-02, CASE-03
- MUT-2 · mutation · **PASS**　先套用 JSON 篩選而造成 KeyError，辨認案例 CASE-05, CASE-06
- MUT-3 · mutation · **PASS**　將示例或計畫誤作開工指示，辨認案例 CASE-04, CASE-07
- FE-1 · contract · **PASS**　本輪透過既有命令列使用，不增修圖形介面。
- BE-1 · contract · **PASS**　修改，核對 0 個欄位，skills/harness/scripts/intake.py · implementation_instruction
- BE-2 · contract · **PASS**　修改，核對 0 個欄位，skills/harness/scripts/workflow.py · workflow
- BE-3 · contract · **PASS**　修改，核對 0 個欄位，skills/harness/scripts/tracing.py · markdown
- DB-1 · contract · **PASS**　沿用現有格式，不修訂表結構或新增 Migration。
- ARCH-CASES · architecture · **PASS**　7 個代表情境，涵蓋各驗收、功能及承諾
- ARCH-C1 · architecture · **PASS**　Harness CLI 與 1 個角色或外部系統
- ARCH-C2 · architecture · **PASS**　1 個應用程式或資料儲存
- ARCH-C3 · architecture · **PASS**　2 個元件、2 條關係、3 項開發設計
- semantics · semantics · **PASS**　核對 7 條規則，0 組固定探索

[完整執行紀錄](verification/results.json) · [失敗與反例](verification/counterexamples.json) · [需求與驗收帳](verification/ledger.json)

在專案根目錄執行以下指令。若已移除專用環境，請用 Python 3.11～3.14 取代指令開頭的直譯器路徑，由啟動程式重建環境。修改需求、程式來源、驗收或模型後應重新驗證。

```sh
python -I -B .harness/cache/cli-review/skills/harness/scripts/bootstrap.py --timeout 90 .harness/specs/cli-review
```

## 10. 驗證限制、風險與結論

布林模型分開驗證條件優先序與輸出選擇。語句辨識及命令列輸出以產品測試核對，未窮舉自然語言。

本版必要驗收均取得範圍內有效證據。產品實作仍須依本文件驗收。
