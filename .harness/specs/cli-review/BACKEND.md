# 修正 Harness 複合指令判定與追溯輸出｜後端開發文件

**正式版**　計畫審查 PASS　規格驗證 VERIFIED

內容版本 `4200101ff59c187006e3f0b6c4a61c7faab1d61dd38583c868eb48a1c3b76dfa`

[統一領域語言](GLOSSARY.md) · [開發計畫](PLAN.md) · [需求快照](request.json) · [情境](scenarios.json) · [驗證結果](verification/results.json) · [反例](verification/counterexamples.json)

[本版審查紀錄](reviews/7e6b6cb5ba7b91bbf97cfa21119236488328db7a30b6f678664def0742d94d94.json)

## BE-1　指示辨識（修改）

僅接受完整技能名稱與明確修正動作。逐項、逐一、完整及連用的開始修飾詞可辨識。以原話核對未核准、僅規劃與問句。

契約核對 **PASS**　修改，核對 0 個欄位，skills/harness/scripts/intake.py · implementation_instruction

技術名稱　TECH-1

- 位置　app / skills/harness/scripts/intake.py · implementation_instruction
- 現況 SHA-256　2b27a750163cab49b2b673f8af9409451b6f236a6c290c3ae537bb7e0299d177

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | skills/harness/scripts/intake.py 的 implementation_instruction | CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4 |
| 請求與 DTO | 修正指令後附未經主管核准不能開工、尚未獲得批准等條件、請依照這版計畫逐項實作或依照需求直接開始實作、同一指令先審查專案，再透過 @skills/harness/ 來修正、只有審查、規劃、問句、錯誤技能名稱，或引用的動詞 | CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4 |
| 回應與 DTO | 拒絕登錄、逐字保留明確開工原文、辨識明確修正並回傳完整原話、受限原文不登錄，直接指令照常登錄 | CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4 |
| 業務規則 | 僅接受完整技能名稱與明確修正動作。逐項、逐一、完整及連用的開始修飾詞可辨識。以原話核對未核准、僅規劃與問句。 | CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4 |
| 權限 | 本機執行 | 背景 · 本機執行，不變更存取方式。 |
| 錯誤碼 | 避免把待核准視為已同意、誤拒原本可執行的指令、只取修正片段而遺失前後文、將示例或計畫誤作開工指示 | CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4 |
| 交易範圍 | 沿用原命令的操作範圍 | 背景 · 沿用原本的單次命令範圍。 |
| 資料存取 | 保留現有格式 | 背景 · 無新增持久化結構。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-1, REQ-1, AC-1 | 修正指令後附未經主管核准不能開工、尚未獲得批准等條件 → 拒絕登錄 | 把待核准視為已同意 | critical · 檢查整句及末段的限制 | CASE-01 | BE-1, TASK-1 | TEST-1 |
| CLAIM-2, REQ-2, AC-1 | 請依照這版計畫逐項實作或依照需求直接開始實作 → 逐字保留明確開工原文 | 誤拒原本可執行的指令 | standard · 比對有順序和動作的指示 | CASE-02 | BE-1, TASK-1 | TEST-1 |
| CLAIM-3, REQ-3, AC-1 | 同一指令先審查專案，再透過 @skills/harness/ 來修正 → 辨識明確修正並回傳完整原話 | 只取修正片段而遺失前後文 | critical · 以 request.json 的原始文字辨識指令 | CASE-03 | BE-1, TASK-1 | TEST-1 |
| CLAIM-4, REQ-4, AC-3 | 只有審查、規劃、問句、錯誤技能名稱，或引用的動詞 → 受限原文不登錄，直接指令照常登錄 | 將示例或計畫誤作開工指示 | standard · 核對拒絕結果，再對照直接要求實作核准流程 | CASE-04 | BE-1, TASK-1 | TEST-1 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-1, AC-1, CASE-01, CLAIM-1 | 修正指令後附未經主管核准不能開工、尚未獲得批准等條件，檢查整句及末段的限制 | 拒絕登錄　[true,true,false] → false | TASK-1 | TEST-1 | MUT-1 |
| REQ-2, AC-1, CASE-02, CLAIM-2 | 請依照這版計畫逐項實作或依照需求直接開始實作，比對有順序和動作的指示 | 逐字保留明確開工原文　[true,false,true] → true | TASK-1 | TEST-1 | MUT-1 |
| REQ-3, AC-1, CASE-03, CLAIM-3 | 同一指令先審查專案，再透過 @skills/harness/ 來修正，以 request.json 的原始文字辨識指令 | 辨識明確修正並回傳完整原話　[true,false,true] → true | TASK-1 | TEST-1 | MUT-1 |
| REQ-4, AC-3, CASE-04, CLAIM-4 | 只有審查、規劃、問句、錯誤技能名稱，或引用的動詞，核對拒絕結果，再對照直接要求實作核准流程 | 受限原文不登錄，直接指令照常登錄　[true,true] → false | TASK-1 | TEST-1 | MUT-3 |

- TEST-1　以隔離的 unittest 對照各具名測試的斷言與當版結果。。逐例符合預期，沒有跳過或執行錯誤。

## BE-2　命令列投影（修改）

將 Markdown 與單段差異交由專用輸出處理，通用 JSON 摘要仍維持欄位上限。

契約核對 **PASS**　修改，核對 0 個欄位，skills/harness/scripts/workflow.py · workflow

技術名稱　TECH-2

- 位置　app / skills/harness/scripts/workflow.py · workflow
- 現況 SHA-256　dd621caa8d633418d4142b207165386b7c6cca5b3c1b367d1a14c37f584e58f7

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | skills/harness/scripts/workflow.py 的 workflow | CLAIM-5, CLAIM-6, CLAIM-7 |
| 請求與 DTO | 新工作尚未發布計畫，同用 trace --compact --format markdown、trace --change CHANGE-1 及 --compact 同用、查詢有七筆缺口的追溯摘要 | CLAIM-5, CLAIM-6, CLAIM-7 |
| 回應與 DTO | 結束碼為零並顯示尚未發布計畫，略去完整差異表、保留代號、位置及前後兩段文字、總數保留七，明細只列前五筆 | CLAIM-5, CLAIM-6, CLAIM-7 |
| 業務規則 | 將 Markdown 與單段差異交由專用輸出處理，通用 JSON 摘要仍維持欄位上限。 | CLAIM-5, CLAIM-6, CLAIM-7 |
| 權限 | 本機執行 | 背景 · 本機執行，不變更存取方式。 |
| 錯誤碼 | 避免先套用 JSON 篩選而造成 KeyError、將指定的差異靜默刪去、一般摘要改為輸出全部差異 | CLAIM-5, CLAIM-6, CLAIM-7 |
| 交易範圍 | 沿用原命令的操作範圍 | 背景 · 沿用原本的單次命令範圍。 |
| 資料存取 | 保留現有格式 | 背景 · 無新增持久化結構。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-5, REQ-5, AC-2 | 新工作尚未發布計畫，同用 trace --compact --format markdown → 結束碼為零並顯示尚未發布計畫，略去完整差異表 | 先套用 JSON 篩選而造成 KeyError | critical · 讀取結束碼、標題與待辦 | CASE-05 | BE-2, BE-3, TASK-1 | TEST-1 |
| CLAIM-6, REQ-6, AC-2 | trace --change CHANGE-1 及 --compact 同用 → 保留代號、位置及前後兩段文字 | 將指定的差異靜默刪去 | standard · 比對已核准顯示的單段資料與實際輸出 | CASE-06 | BE-2, TASK-1 | TEST-1 |
| CLAIM-7, REQ-7, AC-3 | 查詢有七筆缺口的追溯摘要 → 總數保留七，明細只列前五筆 | 一般摘要改為輸出全部差異 | standard · 比對摘要筆數與完整集合 | CASE-07 | BE-2, TASK-1 | TEST-1 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-5, AC-2, CASE-05, CLAIM-5 | 新工作尚未發布計畫，同用 trace --compact --format markdown，讀取結束碼、標題與待辦 | 結束碼為零並顯示尚未發布計畫，略去完整差異表　[true,true,false] → false | TASK-1 | TEST-1 | MUT-2 |
| REQ-6, AC-2, CASE-06, CLAIM-6 | trace --change CHANGE-1 及 --compact 同用，比對已核准顯示的單段資料與實際輸出 | 保留代號、位置及前後兩段文字　[true,false,true] → false | TASK-1 | TEST-1 | MUT-2 |
| REQ-7, AC-3, CASE-07, CLAIM-7 | 查詢有七筆缺口的追溯摘要，比對摘要筆數與完整集合 | 總數保留七，明細只列前五筆　[true,false] → true | TASK-1 | TEST-1 | MUT-3 |

- TEST-1　以隔離的 unittest 對照各具名測試的斷言與當版結果。。逐例符合預期，沒有跳過或執行錯誤。

## BE-3　追溯呈現（修改）

從完整對帳報告輸出精簡標題、統計與待辦，保留排除說明和完整模式。

契約核對 **PASS**　修改，核對 0 個欄位，skills/harness/scripts/tracing.py · markdown

技術名稱　TECH-3

- 位置　app / skills/harness/scripts/tracing.py · markdown
- 現況 SHA-256　07afa9bb53a6bfa56c3cb937346224e0eede8c91d8e0c8a9c3405bd1641aae82

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | skills/harness/scripts/tracing.py 的 markdown | CLAIM-5 |
| 請求與 DTO | 新工作尚未發布計畫，同用 trace --compact --format markdown | CLAIM-5 |
| 回應與 DTO | 結束碼為零並顯示尚未發布計畫，略去完整差異表 | CLAIM-5 |
| 業務規則 | 從完整對帳報告輸出精簡標題、統計與待辦，保留排除說明和完整模式。 | CLAIM-5 |
| 權限 | 本機執行 | 背景 · 本機執行，不變更存取方式。 |
| 錯誤碼 | 避免先套用 JSON 篩選而造成 KeyError | CLAIM-5 |
| 交易範圍 | 沿用原命令的操作範圍 | 背景 · 沿用原本的單次命令範圍。 |
| 資料存取 | 保留現有格式 | 背景 · 無新增持久化結構。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-5, REQ-5, AC-2 | 新工作尚未發布計畫，同用 trace --compact --format markdown → 結束碼為零並顯示尚未發布計畫，略去完整差異表 | 先套用 JSON 篩選而造成 KeyError | critical · 讀取結束碼、標題與待辦 | CASE-05 | BE-2, BE-3, TASK-1 | TEST-1 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-5, AC-2, CASE-05, CLAIM-5 | 新工作尚未發布計畫，同用 trace --compact --format markdown，讀取結束碼、標題與待辦 | 結束碼為零並顯示尚未發布計畫，略去完整差異表　[true,true,false] → false | TASK-1 | TEST-1 | MUT-2 |

- TEST-1　以隔離的 unittest 對照各具名測試的斷言與當版結果。。逐例符合預期，沒有跳過或執行錯誤。

## 驗證範圍

布林模型分開驗證條件優先序與輸出選擇。語句辨識及命令列輸出以產品測試核對，未窮舉自然語言。

本版以需求與固定的現況證據為依據。產品行為仍須在實作後依 CASE 實測。
