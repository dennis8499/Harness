# 修正開工授權、改前基準和驗證證據的十四項誤判｜後端開發文件

**正式版**　計畫審查 PASS　規格驗證 VERIFIED

內容版本 `83cf2cd73a83bf0041f85034843a3e04c5c63613994220942e4e9f277f27017d`

[統一領域語言](GLOSSARY.md) · [開發計畫](PLAN.md) · [需求快照](request.json) · [情境](scenarios.json) · [驗證結果](verification/results.json) · [反例](verification/counterexamples.json)

[本版審查紀錄](reviews/17b153dd7a7686be8edcee61e43840ef86bdf8b564cb0058ab1425b025cec6e8.json)

## BE-1　等待核准或禁止開工（修改）

核對整句，分開處理條件、文件目的和直接動作。

契約核對 **PASS**　修改，核對 0 個欄位，skills/harness/scripts/intake.py · implementation_instruction

技術名稱　TECH-1

- 位置　app / skills/harness/scripts/intake.py · implementation_instruction
- 現況 SHA-256　318355a89cf82bb4c09830c16c698895d2ff66d56c0fa29248b6b752e398e5c2

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | intake.py 的 implementation_instruction | CLAIM-1, CLAIM-2, CLAIM-13, CLAIM-15 |
| 請求與 DTO | 透過 @harness 來修正登入問題，先等主管核准或禁止開工，針對需求實作方式寫一份計畫或把修正方法列成計畫，請依照規格立即實作、繼續實作或依照計畫完成實作，本次直接要求修正十四個問題或實作核准流程 | CLAIM-1, CLAIM-2, CLAIM-13, CLAIM-15 |
| 回應與 DTO | 拒絕登錄實作授權，停在規劃，拒絕開工，明確指令可登錄，帶先確認仍拒絕，保留授權，問句仍須拒絕 | CLAIM-1, CLAIM-2, CLAIM-13, CLAIM-15 |
| 業務規則 | 核對整句，分開處理條件、文件目的和直接動作。 | CLAIM-1, CLAIM-2, CLAIM-13, CLAIM-15 |
| 權限 | 本機檢查 | 背景 · 本機工作副本，不改作業系統權限。 |
| 錯誤碼 | 避免把有條件的請求當成授權、從名詞片語截取動作、誤拒明確指示、擴大拒絕範圍 | CLAIM-1, CLAIM-2, CLAIM-13, CLAIM-15 |
| 交易範圍 | 沿用同一版證據界限 | 背景 · 保持既有命令交易範圍。 |
| 資料存取 | 不改資料表 | 背景 · 沿用現有證據儲存格式及檔案路徑。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-1, REQ-1, AC-1 | 透過 @harness 來修正登入問題，先等主管核准或禁止開工 → 拒絕登錄實作授權 | 把有條件的請求當成授權 | critical · 檢查完整原話 | CASE-01 | BE-1, TASK-1 | TEST-1 |
| CLAIM-2, REQ-2, AC-1 | 針對需求實作方式寫一份計畫或把修正方法列成計畫 → 停在規劃，拒絕開工 | 從名詞片語截取動作 | critical · 辨認交付目的 | CASE-02 | BE-1, TASK-1 | TEST-1 |
| CLAIM-13, REQ-13, AC-1 | 請依照規格立即實作、繼續實作或依照計畫完成實作 → 明確指令可登錄，帶先確認仍拒絕 | 誤拒明確指示 | standard · 比對動詞與前置條件 | CASE-13 | BE-1, TASK-1 | TEST-1 |
| CLAIM-15, REQ-15, AC-7 | 本次直接要求修正十四個問題或實作核准流程 → 保留授權，問句仍須拒絕 | 擴大拒絕範圍 | standard · 比對明確動作與問句 | CASE-15 | BE-1, TASK-1 | TEST-1 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-1, AC-1, CASE-01, CLAIM-1 | 透過 @harness 來修正登入問題，先等主管核准或禁止開工，檢查完整原話 | 拒絕登錄實作授權　[true,true,false,false] → false | TASK-1 | TEST-1 | MUT-1 |
| REQ-2, AC-1, CASE-02, CLAIM-2 | 針對需求實作方式寫一份計畫或把修正方法列成計畫，辨認交付目的 | 停在規劃，拒絕開工　[true,false,true,false] → false | TASK-1 | TEST-1 | MUT-1 |
| REQ-13, AC-1, CASE-13, CLAIM-13 | 請依照規格立即實作、繼續實作或依照計畫完成實作，比對動詞與前置條件 | 明確指令可登錄，帶先確認仍拒絕　[true,false,false,true] → true | TASK-1 | TEST-1 | MUT-1 |
| REQ-15, AC-7, CASE-15, CLAIM-15 | 本次直接要求修正十四個問題或實作核准流程，比對明確動作與問句 | 保留授權，問句仍須拒絕　[true,false,false] → true | TASK-1 | TEST-1 | MUT-7 |

- TEST-1　隔離執行 Harness 具名測試，重驗保留與拒絕條件。。各例符合預期且無跳過

## BE-2　舊檔已移除（修改）

把移除位置與設計主路徑都納入改前檢查，僅允許原有的新檔骨架。

契約核對 **PASS**　修改，核對 0 個欄位，skills/harness/scripts/workflow.py · _workflow

技術名稱　TECH-2

- 位置　app / skills/harness/scripts/workflow.py · _workflow
- 現況 SHA-256　10f4ee9ac638b7142df79d120008ad152cf20876902d2157951b3941aff09a82

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | workflow.py 的 _workflow | CLAIM-4 |
| 請求與 DTO | 移除設計列明的 old.py，僅建立預審骨架 | CLAIM-4 |
| 回應與 DTO | 拒絕兩者並列明舊檔 | CLAIM-4 |
| 業務規則 | 把移除位置與設計主路徑都納入改前檢查，僅允許原有的新檔骨架。 | CLAIM-4 |
| 權限 | 本機檢查 | 背景 · 本機工作副本，不改作業系統權限。 |
| 錯誤碼 | 避免將改後行為當成初始基準 | CLAIM-4 |
| 交易範圍 | 沿用同一版證據界限 | 背景 · 保持既有命令交易範圍。 |
| 資料存取 | 不改資料表 | 背景 · 沿用現有證據儲存格式及檔案路徑。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-4, REQ-4, AC-3 | 移除設計列明的 old.py，僅建立預審骨架 → 拒絕兩者並列明舊檔 | 將改後行為當成初始基準 | standard · 嘗試登錄 baseline 及 red | CASE-04 | BE-2, TASK-1 | TEST-1 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-4, AC-3, CASE-04, CLAIM-4 | 移除設計列明的 old.py，僅建立預審骨架，嘗試登錄 baseline 及 red | 拒絕兩者並列明舊檔　[true,true] → false | TASK-1 | TEST-1 | MUT-3 |

- TEST-1　隔離執行 Harness 具名測試，重驗保留與拒絕條件。。各例符合預期且無跳過

## BE-3　原反例消失（修改）

保留待核准群組，核對原輸入，從舊報告復原暫緩反例。

契約核對 **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/workflow_cycle.py · plan_cycle

技術名稱　TECH-3

- 位置　app / skills/verify-code-logic/scripts/workflow_cycle.py · plan_cycle
- 現況 SHA-256　337d7eedacb8f8b52dd9309db1d0333e91d49d2827c85281bc8e73eb69410b99

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | workflow_cycle.py 的 plan_cycle | CLAIM-3, CLAIM-9 |
| 請求與 DTO | 已確認輸入 99 實得 8 且預期 99，尚未核准或只記錄受阻，後續僅測 0，2.3.0 的直接呼叫曾暫緩，原始報告和同一輸入正確結果均可用 | CLAIM-3, CLAIM-9 |
| 回應與 DTO | 保留原批次，原輸入與預期實測相符後才能解除，相同條件下可解除，缺樣本仍保留 | CLAIM-3, CLAIM-9 |
| 業務規則 | 保留待核准群組，核對原輸入，從舊報告復原暫緩反例。 | CLAIM-3, CLAIM-9 |
| 權限 | 本機檢查 | 背景 · 本機工作副本，不改作業系統權限。 |
| 錯誤碼 | 避免漏驗卻宣告完成、可復原的暫緩項永遠不能結束 | CLAIM-3, CLAIM-9 |
| 交易範圍 | 沿用同一版證據界限 | 背景 · 保持既有命令交易範圍。 |
| 資料存取 | 不改資料表 | 背景 · 沿用現有證據儲存格式及檔案路徑。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-3, REQ-3, AC-2 | 已確認輸入 99 實得 8 且預期 99，尚未核准或只記錄受阻，後續僅測 0 → 保留原批次，原輸入與預期實測相符後才能解除 | 漏驗卻宣告完成 | critical · 重算原範圍 | CASE-03 | BE-3, TASK-2 | TEST-2 |
| CLAIM-9, REQ-9, AC-6 | 2.3.0 的直接呼叫曾暫緩，原始報告和同一輸入正確結果均可用 → 相同條件下可解除，缺樣本仍保留 | 可復原的暫緩項永遠不能結束 | standard · 以原始紀錄還原呼叫後核對 | CASE-09 | BE-3, TASK-2 | TEST-2 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-3, AC-2, CASE-03, CLAIM-3 | 已確認輸入 99 實得 8 且預期 99，尚未核准或只記錄受阻，後續僅測 0，重算原範圍 | 保留原批次，原輸入與預期實測相符後才能解除　[true,false,true] → false | TASK-2 | TEST-2 | MUT-2 |
| REQ-9, AC-6, CASE-09, CLAIM-9 | 2.3.0 的直接呼叫曾暫緩，原始報告和同一輸入正確結果均可用，以原始紀錄還原呼叫後核對 | 相同條件下可解除，缺樣本仍保留　[true,true,false] → true | TASK-2 | TEST-2 | MUT-6 |

- TEST-2　隔離執行 Verify Code Logic 具名測試，重驗保留與拒絕條件。。各例符合預期且無跳過

## BE-4　執行中缺件（修改）

每個案例分開處理依賴錯誤及真正的產品例外。

契約核對 **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/native/driver.py · reset

技術名稱　TECH-4

- 位置　app / skills/verify-code-logic/scripts/native/driver.py · reset
- 現況 SHA-256　6446f21a0fae1b8b389f212365737d0df44d4177fa36177715b18d5a5481872d

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | driver.py 的 reset | CLAIM-5 |
| 請求與 DTO | 輸入 1 才載入缺少的模組，輸入 0 正常 | CLAIM-5 |
| 回應與 DTO | 缺件只列未驗證，正常樣本照常比對 | CLAIM-5 |
| 業務規則 | 每個案例分開處理依賴錯誤及真正的產品例外。 | CLAIM-5 |
| 權限 | 本機檢查 | 背景 · 本機工作副本，不改作業系統權限。 |
| 錯誤碼 | 避免把環境問題判為產品差異 | CLAIM-5 |
| 交易範圍 | 沿用同一版證據界限 | 背景 · 保持既有命令交易範圍。 |
| 資料存取 | 不改資料表 | 背景 · 沿用現有證據儲存格式及檔案路徑。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-5, REQ-5, AC-4 | 輸入 1 才載入缺少的模組，輸入 0 正常 → 缺件只列未驗證，正常樣本照常比對 | 把環境問題判為產品差異 | standard · 以同一批次跑兩個輸入 | CASE-05 | BE-4, TASK-2 | TEST-2 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-5, AC-4, CASE-05, CLAIM-5 | 輸入 1 才載入缺少的模組，輸入 0 正常，以同一批次跑兩個輸入 | 缺件只列未驗證，正常樣本照常比對　[true,false,true] → false | TASK-2 | TEST-2 | MUT-4 |

- TEST-2　隔離執行 Verify Code Logic 具名測試，重驗保留與拒絕條件。。各例符合預期且無跳過

## BE-5　回傳值無法編碼（修改）

在 Java 和 C# 驅動程式保留失敗階段。

契約核對 **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/instrument.py · trace_source

技術名稱　TECH-5

- 位置　app / skills/verify-code-logic/scripts/instrument.py · trace_source
- 現況 SHA-256　e03fc395107627311455197a844864ad4c8f4c5ab5cabb52144e3b87be17bebe

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | instrument.py 的 trace_source | CLAIM-6 |
| 請求與 DTO | Java 回傳 Map 或 C# 回傳 Type | CLAIM-6 |
| 回應與 DTO | 兩個驅動都回報 encode，不能確認業務差異 | CLAIM-6 |
| 業務規則 | 在 Java 和 C# 驅動程式保留失敗階段。 | CLAIM-6 |
| 權限 | 本機檢查 | 背景 · 本機工作副本，不改作業系統權限。 |
| 錯誤碼 | 避免把編碼錯誤當業務例外 | CLAIM-6 |
| 交易範圍 | 沿用同一版證據界限 | 背景 · 保持既有命令交易範圍。 |
| 資料存取 | 不改資料表 | 背景 · 沿用現有證據儲存格式及檔案路徑。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-6, REQ-6, AC-4 | Java 回傳 Map 或 C# 回傳 Type → 兩個驅動都回報 encode，不能確認業務差異 | 把編碼錯誤當業務例外 | standard · 使用原生執行器編碼 | CASE-06 | BE-5, TASK-2 | TEST-2 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-6, AC-4, CASE-06, CLAIM-6 | Java 回傳 Map 或 C# 回傳 Type，使用原生執行器編碼 | 兩個驅動都回報 encode，不能確認業務差異　[true,true,false] → false | TASK-2 | TEST-2 | MUT-4 |

- TEST-2　隔離執行 Verify Code Logic 具名測試，重驗保留與拒絕條件。。各例符合預期且無跳過

## BE-6　內層回傳值未用（修改）

追蹤回傳值進入斷言的路徑，以行列位置區分賦值。

契約核對 **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/mutants.py · assertion_locals

技術名稱　TECH-6

- 位置　app / skills/verify-code-logic/scripts/mutants.py · assertion_locals
- 現況 SHA-256　9ee350058a0ed6abaec7856d6e259237e39e45ba92db1a84bfa61c79859b76a1

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | mutants.py 的 assertion_locals | CLAIM-7, CLAIM-14 |
| 請求與 DTO | total 暫存 fee 結果卻回傳常數 1，同一行先後賦值給 unused 與 amount，只斷言 amount | CLAIM-7, CLAIM-14 |
| 回應與 DTO | 只有 total 得分，改為回傳該變數才連到 fee，兩種順序都只認列 total | CLAIM-7, CLAIM-14 |
| 業務規則 | 追蹤回傳值進入斷言的路徑，以行列位置區分賦值。 | CLAIM-7, CLAIM-14 |
| 權限 | 本機檢查 | 背景 · 本機工作副本，不改作業系統權限。 |
| 錯誤碼 | 避免將無關呼叫算成測試、同一行的另一函式取得斷言 | CLAIM-7, CLAIM-14 |
| 交易範圍 | 沿用同一版證據界限 | 背景 · 保持既有命令交易範圍。 |
| 資料存取 | 不改資料表 | 背景 · 沿用現有證據儲存格式及檔案路徑。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-7, REQ-7, AC-5 | total 暫存 fee 結果卻回傳常數 1 → 只有 total 得分，改為回傳該變數才連到 fee | 將無關呼叫算成測試 | critical · 核對斷言歸屬 | CASE-07 | BE-6, TASK-2 | TEST-2 |
| CLAIM-14, REQ-14, AC-5 | 同一行先後賦值給 unused 與 amount，只斷言 amount → 兩種順序都只認列 total | 同一行的另一函式取得斷言 | standard · 交換順序查斷言歸屬 | CASE-14 | BE-6, TASK-2 | TEST-2 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-7, AC-5, CASE-07, CLAIM-7 | total 暫存 fee 結果卻回傳常數 1，核對斷言歸屬 | 只有 total 得分，改為回傳該變數才連到 fee　[true,false,true] → false | TASK-2 | TEST-2 | MUT-5 |
| REQ-14, AC-5, CASE-14, CLAIM-14 | 同一行先後賦值給 unused 與 amount，只斷言 amount，交換順序查斷言歸屬 | 兩種順序都只認列 total　[true,false,true] → false | TASK-2 | TEST-2 | MUT-5 |

- TEST-2　隔離執行 Verify Code Logic 具名測試，重驗保留與拒絕條件。。各例符合預期且無跳過

## BE-7　介面重新對應（修改）

先核對目標識別碼及來源，再交給原介面重驗。

契約核對 **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/targeted.py · verify

技術名稱　TECH-7

- 位置　app / skills/verify-code-logic/scripts/targeted.py · verify
- 現況 SHA-256　0dde985d9c576b8cc2b2604bcdad938d6ee4b33c23dd12cc90cbad13fb7e9acc

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | targeted.py 的 verify | CLAIM-8 |
| 請求與 DTO | 同名定向檢查從 fee 改指 shipping | CLAIM-8 |
| 回應與 DTO | 標為未驗證，禁止呼叫錯誤的轉接程式 | CLAIM-8 |
| 業務規則 | 先核對目標識別碼及來源，再交給原介面重驗。 | CLAIM-8 |
| 權限 | 本機檢查 | 背景 · 本機工作副本，不改作業系統權限。 |
| 錯誤碼 | 避免新目標替舊函式取得通過 | CLAIM-8 |
| 交易範圍 | 沿用同一版證據界限 | 背景 · 保持既有命令交易範圍。 |
| 資料存取 | 不改資料表 | 背景 · 沿用現有證據儲存格式及檔案路徑。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-8, REQ-8, AC-2 | 同名定向檢查從 fee 改指 shipping → 標為未驗證，禁止呼叫錯誤的轉接程式 | 新目標替舊函式取得通過 | critical · 依核准反例重驗 | CASE-08 | BE-7, TASK-2 | TEST-2 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-8, AC-2, CASE-08, CLAIM-8 | 同名定向檢查從 fee 改指 shipping，依核准反例重驗 | 標為未驗證，禁止呼叫錯誤的轉接程式　[false,true,true] → false | TASK-2 | TEST-2 | MUT-2 |

- TEST-2　隔離執行 Verify Code Logic 具名測試，重驗保留與拒絕條件。。各例符合預期且無跳過

## BE-8　間接觀測不完整（修改）

只比較有完整觀測的規則，未測副作用不歸入差異或通過。

契約核對 **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/measure.py · child_observations

技術名稱　TECH-8

- 位置　app / skills/verify-code-logic/scripts/measure.py · child_observations
- 現況 SHA-256　b07610ee6998d7bc9f33afc5a959b74e491927c8ab3d8c399966d090fd076680

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | measure.py 的 child_observations | CLAIM-10 |
| 請求與 DTO | 直接呼叫符合空呼叫次數，間接呼叫只記錄參數與回傳 | CLAIM-10 |
| 回應與 DTO | 間接呼叫略過缺副作用的規則，純回傳仍核對 | CLAIM-10 |
| 業務規則 | 只比較有完整觀測的規則，未測副作用不歸入差異或通過。 | CLAIM-10 |
| 權限 | 本機檢查 | 背景 · 本機工作副本，不改作業系統權限。 |
| 錯誤碼 | 避免憑缺失欄位建立假差異 | CLAIM-10 |
| 交易範圍 | 沿用同一版證據界限 | 背景 · 保持既有命令交易範圍。 |
| 資料存取 | 不改資料表 | 背景 · 沿用現有證據儲存格式及檔案路徑。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-10, REQ-10, AC-4 | 直接呼叫符合空呼叫次數，間接呼叫只記錄參數與回傳 → 間接呼叫略過缺副作用的規則，純回傳仍核對 | 憑缺失欄位建立假差異 | standard · 比較含副作用及純回傳兩種規則 | CASE-10 | BE-8, TASK-2 | TEST-2 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-10, AC-4, CASE-10, CLAIM-10 | 直接呼叫符合空呼叫次數，間接呼叫只記錄參數與回傳，比較含副作用及純回傳兩種規則 | 間接呼叫略過缺副作用的規則，純回傳仍核對　[false,true,true] → false | TASK-2 | TEST-2 | MUT-4 |

- TEST-2　隔離執行 Verify Code Logic 具名測試，重驗保留與拒絕條件。。各例符合預期且無跳過

## BE-9　建構參數覆寫（修改）

替換推導的位置引數，保留顯式混合傳參。

契約核對 **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/executor.py · python_config

技術名稱　TECH-9

- 位置　app / skills/verify-code-logic/scripts/executor.py · python_config
- 現況 SHA-256　5b9eb8817ed57c08c2382a7b2f51a4112425aadea709b664bbf501f9cf22daed

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | executor.py 的 python_config | CLAIM-11 |
| 請求與 DTO | 個別輸入傳 tax=2 與位置引數 4，建構子可用位置或僅用關鍵字 | CLAIM-11 |
| 回應與 DTO | 結果為 6，僅關鍵字的案例也能排程 | CLAIM-11 |
| 業務規則 | 替換推導的位置引數，保留顯式混合傳參。 | CLAIM-11 |
| 權限 | 本機檢查 | 背景 · 本機工作副本，不改作業系統權限。 |
| 錯誤碼 | 避免自動推導重複傳參或略過有效案例 | CLAIM-11 |
| 交易範圍 | 沿用同一版證據界限 | 背景 · 保持既有命令交易範圍。 |
| 資料存取 | 不改資料表 | 背景 · 沿用現有證據儲存格式及檔案路徑。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-11, REQ-11, AC-6 | 個別輸入傳 tax=2 與位置引數 4，建構子可用位置或僅用關鍵字 → 結果為 6，僅關鍵字的案例也能排程 | 自動推導重複傳參或略過有效案例 | standard · 執行替身案例並查排程 | CASE-11 | BE-9, BE-11, TASK-2 | TEST-2 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-11, AC-6, CASE-11, CLAIM-11 | 個別輸入傳 tax=2 與位置引數 4，建構子可用位置或僅用關鍵字，執行替身案例並查排程 | 結果為 6，僅關鍵字的案例也能排程　[true,false,true] → true | TASK-2 | TEST-2 | MUT-6 |

- TEST-2　隔離執行 Verify Code Logic 具名測試，重驗保留與拒絕條件。。各例符合預期且無跳過

## BE-10　測試支援相依（修改）

從實際匯入追至套件初始化及間接模組，保持測試分類。

契約核對 **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/environment.py · support_files

技術名稱　TECH-10

- 位置　app / skills/verify-code-logic/scripts/environment.py · support_files
- 現況 SHA-256　bccb44206d5673906266e494bf6e84d049c95cf860f34602b11ce72d2a2ddfb9

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | environment.py 的 support_files | CLAIM-12 |
| 請求與 DTO | 產品從 tests 匯入 helpers，helpers 以相對路徑匯入 rates | CLAIM-12 |
| 回應與 DTO | 收集初始化、helpers 和 rates，結果為 6，排除無關測試 | CLAIM-12 |
| 業務規則 | 從實際匯入追至套件初始化及間接模組，保持測試分類。 | CLAIM-12 |
| 權限 | 本機檢查 | 背景 · 本機工作副本，不改作業系統權限。 |
| 錯誤碼 | 避免缺少合法相依或載入無關檔案 | CLAIM-12 |
| 交易範圍 | 沿用同一版證據界限 | 背景 · 保持既有命令交易範圍。 |
| 資料存取 | 不改資料表 | 背景 · 沿用現有證據儲存格式及檔案路徑。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-12, REQ-12, AC-6 | 產品從 tests 匯入 helpers，helpers 以相對路徑匯入 rates → 收集初始化、helpers 和 rates，結果為 6，排除無關測試 | 缺少合法相依或載入無關檔案 | standard · 建立隔離副本執行 4 加 2 | CASE-12 | BE-10, TASK-2 | TEST-2 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-12, AC-6, CASE-12, CLAIM-12 | 產品從 tests 匯入 helpers，helpers 以相對路徑匯入 rates，建立隔離副本執行 4 加 2 | 收集初始化、helpers 和 rates，結果為 6，排除無關測試　[true,false,false] → true | TASK-2 | TEST-2 | MUT-6 |

- TEST-2　隔離執行 Verify Code Logic 具名測試，重驗保留與拒絕條件。。各例符合預期且無跳過

## BE-11　建構參數覆寫的執行排程（修改）

只讓帶有建構參數的可執行案例進入排程，無設定的入口保持未實測。

契約核對 **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/paths.py · seed

技術名稱　TECH-11

- 位置　app / skills/verify-code-logic/scripts/paths.py · seed
- 現況 SHA-256　885edf0f35dd5a61f409188d58323e2839f8057d11235194b274e9bd5bcb612e

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | paths.py 的 seed | CLAIM-11 |
| 請求與 DTO | 個別輸入傳 tax=2 與位置引數 4，建構子可用位置或僅用關鍵字 | CLAIM-11 |
| 回應與 DTO | 結果為 6，僅關鍵字的案例也能排程 | CLAIM-11 |
| 業務規則 | 只讓帶有建構參數的可執行案例進入排程，無設定的入口保持未實測。 | CLAIM-11 |
| 權限 | 本機檢查 | 背景 · 本機工作副本，不改作業系統權限。 |
| 錯誤碼 | 避免自動推導重複傳參或略過有效案例 | CLAIM-11 |
| 交易範圍 | 沿用同一版證據界限 | 背景 · 保持既有命令交易範圍。 |
| 資料存取 | 不改資料表 | 背景 · 沿用現有證據儲存格式及檔案路徑。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-11, REQ-11, AC-6 | 個別輸入傳 tax=2 與位置引數 4，建構子可用位置或僅用關鍵字 → 結果為 6，僅關鍵字的案例也能排程 | 自動推導重複傳參或略過有效案例 | standard · 執行替身案例並查排程 | CASE-11 | BE-9, BE-11, TASK-2 | TEST-2 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-11, AC-6, CASE-11, CLAIM-11 | 個別輸入傳 tax=2 與位置引數 4，建構子可用位置或僅用關鍵字，執行替身案例並查排程 | 結果為 6，僅關鍵字的案例也能排程　[true,false,true] → true | TASK-2 | TEST-2 | MUT-6 |

- TEST-2　隔離執行 Verify Code Logic 具名測試，重驗保留與拒絕條件。。各例符合預期且無跳過

## 驗證範圍

布林模型只驗證資格規則。自然語言、AST、檔案、SQLite 及實際呼叫須以具名產品測試覆核。

本版以需求與固定的現況證據為依據。產品行為仍須在實作後依 CASE 實測。
