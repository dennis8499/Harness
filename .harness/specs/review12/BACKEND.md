# 修正十二項授權與驗證證據錯誤｜後端開發文件

**正式版**　計畫審查 PASS　規格驗證 VERIFIED

內容版本 `9be88c943eaa660ff43ca86e7bb50aa2ad80f73509fa248487c73cf4c5bcefbb`

[統一領域語言](GLOSSARY.md) · [開發計畫](PLAN.md) · [需求快照](request.json) · [情境](scenarios.json) · [驗證結果](verification/results.json) · [反例](verification/counterexamples.json)

[本版審查紀錄](reviews/cc3c510c887632c45deabc41f263c2629e428f1aeb6b081450f1dfa587ec93cd.json)

## BE-1　拒絕名詞化的實作討論（修改）

辨認明確動詞並排除規劃語意，容許完整 @harness 指定詞。

契約核對 **PASS**　修改，核對 0 個欄位，skills/harness/scripts/intake.py · implementation_instruction

技術名稱　TECH-1

- 位置　app / skills/harness/scripts/intake.py · implementation_instruction
- 現況 SHA-256　921cc99a83ff2822521526cf7ce30515d38438c8a8e9b71306f7585ea969fcaf

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | intake.py 的 implementation_instruction | CLAIM-1, CLAIM-13 |
| 請求與 DTO | 使用者說「請針對需求實作方式提出三點建議」或要求詳細討論，使用者直接要求「請開始實作」 | CLAIM-1, CLAIM-13 |
| 回應與 DTO | 拒絕開工，明確透過 @harness 來修正的指令仍可接受，明確指令及成本估算功能可開工，提出建議不可開工 | CLAIM-1, CLAIM-13 |
| 業務規則 | 辨認明確動詞並排除規劃語意，容許完整 @harness 指定詞。 | CLAIM-1, CLAIM-13 |
| 權限 | 本機檢查 | 背景 · 本機工作副本，不改作業系統權限。 |
| 錯誤碼 | 防止討論被誤作指示、擴大拒絕範圍 | CLAIM-1, CLAIM-13 |
| 交易範圍 | 沿用同一版證據界限 | 背景 · 保持既有命令交易範圍。 |
| 資料存取 | 不改資料表 | 背景 · 沿用現有證據儲存格式及檔案路徑。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-1, REQ-1, AC-1 | 使用者說「請針對需求實作方式提出三點建議」或要求詳細討論 → 拒絕開工，明確透過 @harness 來修正的指令仍可接受 | 討論被誤作指示 | critical · 解析授權原文 | CASE-01 | BE-1, TASK-1 | TEST-1 |
| CLAIM-13, REQ-13, AC-6 | 使用者直接要求「請開始實作」 → 明確指令及成本估算功能可開工，提出建議不可開工 | 擴大拒絕範圍 | standard · 核對授權與討論的差異 | CASE-13 | BE-1, TASK-1 | TEST-1 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-1, AC-1, CASE-01, CLAIM-1 | 使用者說「請針對需求實作方式提出三點建議」或要求詳細討論，解析授權原文 | 拒絕開工，明確透過 @harness 來修正的指令仍可接受　[true,true,false] → false | TASK-1 | TEST-1 | MUT-1 |
| REQ-13, AC-6, CASE-13, CLAIM-13 | 使用者直接要求「請開始實作」，核對授權與討論的差異 | 明確指令及成本估算功能可開工，提出建議不可開工　[true,false,false] → true | TASK-1 | TEST-1 | MUT-6 |

- TEST-1　隔離執行 Harness 具名測試，重驗保留與拒絕條件。。各例符合預期且無跳過

## BE-2　記住失敗的人工檢查（修改）

以既有 CASE、檢查與聲明關聯保留歷史實測義務。

契約核對 **PASS**　修改，核對 0 個欄位，skills/harness/scripts/scope.py · remaining

技術名稱　TECH-2

- 位置　app / skills/harness/scripts/scope.py · remaining
- 現況 SHA-256　ae6685ac02b973d2e9876abb7b748c51756a41a70da79dce5a24b75a5191739f

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | scope.py 的 remaining | CLAIM-2 |
| 請求與 DTO | TEST-UI 曾失敗，CASE-UI 改為 CASE-NEW | CLAIM-2 |
| 回應與 DTO | 同一檢查或既有案例仍須實測，新項目可獨立判定 | CLAIM-2 |
| 業務規則 | 以既有 CASE、檢查與聲明關聯保留歷史實測義務。 | CLAIM-2 |
| 權限 | 本機檢查 | 背景 · 本機工作副本，不改作業系統權限。 |
| 錯誤碼 | 防止改名後放行 | CLAIM-2 |
| 交易範圍 | 沿用同一版證據界限 | 背景 · 保持既有命令交易範圍。 |
| 資料存取 | 不改資料表 | 背景 · 沿用現有證據儲存格式及檔案路徑。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-2, REQ-2, AC-2 | TEST-UI 曾失敗，CASE-UI 改為 CASE-NEW → 同一檢查或既有案例仍須實測，新項目可獨立判定 | 改名後放行 | critical · 重新計算人工排除 | CASE-02 | BE-2, TASK-1 | TEST-1 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-2, AC-2, CASE-02, CLAIM-2 | TEST-UI 曾失敗，CASE-UI 改為 CASE-NEW，重新計算人工排除 | 同一檢查或既有案例仍須實測，新項目可獨立判定　[true,false,false] → false | TASK-1 | TEST-1 | MUT-2 |

- TEST-1　隔離執行 Harness 具名測試，重驗保留與拒絕條件。。各例符合預期且無跳過

## BE-3　保留未結反例（修改）

按歷史決議保留待查反例，核對實際輸入、期望值及檢查身分才可解除。

契約核對 **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/workflow_cycle.py · plan_cycle

技術名稱　TECH-3

- 位置　app / skills/verify-code-logic/scripts/workflow_cycle.py · plan_cycle
- 現況 SHA-256　337d7eedacb8f8b52dd9309db1d0333e91d49d2827c85281bc8e73eb69410b99

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | workflow_cycle.py 的 plan_cycle | CLAIM-3 |
| 請求與 DTO | 費用 99 實測 8，暫緩後只留輸入 0 | CLAIM-3 |
| 回應與 DTO | 未重驗不得完成，重測原輸入符合才可完成 | CLAIM-3 |
| 業務規則 | 按歷史決議保留待查反例，核對實際輸入、期望值及檢查身分才可解除。 | CLAIM-3 |
| 權限 | 本機檢查 | 背景 · 本機工作副本，不改作業系統權限。 |
| 錯誤碼 | 防止縮減樣本後誤結案 | CLAIM-3 |
| 交易範圍 | 沿用同一版證據界限 | 背景 · 保持既有命令交易範圍。 |
| 資料存取 | 不改資料表 | 背景 · 沿用現有證據儲存格式及檔案路徑。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-3, REQ-3, AC-2 | 費用 99 實測 8，暫緩後只留輸入 0 → 未重驗不得完成，重測原輸入符合才可完成 | 縮減樣本後誤結案 | critical · 續跑原檢查 | CASE-03 | BE-3, TASK-2 | TEST-2 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-3, AC-2, CASE-03, CLAIM-3 | 費用 99 實測 8，暫緩後只留輸入 0，續跑原檢查 | 未重驗不得完成，重測原輸入符合才可完成　[true,false,false] → false | TASK-2 | TEST-2 | MUT-2 |

- TEST-2　隔離執行 Verify Code Logic 具名測試，重驗保留與拒絕條件。。各例符合預期且無跳過

## BE-4　原生模組相依失效（修改）

將 JS 模組圖、文件取樣條件與推論納入快取鍵，無法精確追蹤時保守失效。

契約核對 **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/complete.py · fingerprint

技術名稱　TECH-4

- 位置　app / skills/verify-code-logic/scripts/complete.py · fingerprint
- 現況 SHA-256　dc001a568f5a63e8432a0021134f1e439b5d506667fd6e3661901ddff3a8d381

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | complete.py 的 fingerprint | CLAIM-4, CLAIM-6 |
| 請求與 DTO | fee.mjs 匯入 rates.mjs 的 RATE，1 改為 2，README 的 name 上限從 42 更新為 67 | CLAIM-4, CLAIM-6 |
| 回應與 DTO | 結果由 6 變 7，兩次快取鍵必須不同，前輪含 41、42、43，後輪含 66、67、68 | CLAIM-4, CLAIM-6 |
| 業務規則 | 將 JS 模組圖、文件取樣條件與推論納入快取鍵，無法精確追蹤時保守失效。 | CLAIM-4, CLAIM-6 |
| 權限 | 本機檢查 | 背景 · 本機工作副本，不改作業系統權限。 |
| 錯誤碼 | 防止重用舊費率、沿用舊長度 | CLAIM-4, CLAIM-6 |
| 交易範圍 | 沿用同一版證據界限 | 背景 · 保持既有命令交易範圍。 |
| 資料存取 | 不改資料表 | 背景 · 沿用現有證據儲存格式及檔案路徑。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-4, REQ-4, AC-3 | fee.mjs 匯入 rates.mjs 的 RATE，1 改為 2 → 結果由 6 變 7，兩次快取鍵必須不同 | 重用舊費率 | critical · 同一輸入 5 重新驗證 | CASE-04 | BE-4, TASK-2 | TEST-2 |
| CLAIM-6, REQ-6, AC-3 | README 的 name 上限從 42 更新為 67 → 前輪含 41、42、43，後輪含 66、67、68 | 沿用舊長度 | standard · 執行兩輪增量掃描 | CASE-06 | BE-4, TASK-2 | TEST-2 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-4, AC-3, CASE-04, CLAIM-4 | fee.mjs 匯入 rates.mjs 的 RATE，1 改為 2，同一輸入 5 重新驗證 | 結果由 6 變 7，兩次快取鍵必須不同　[true,false,true] → false | TASK-2 | TEST-2 | MUT-3 |
| REQ-6, AC-3, CASE-06, CLAIM-6 | README 的 name 上限從 42 更新為 67，執行兩輪增量掃描 | 前輪含 41、42、43，後輪含 66、67、68　[true,true,false] → false | TASK-2 | TEST-2 | MUT-3 |

- TEST-2　隔離執行 Verify Code Logic 具名測試，重驗保留與拒絕條件。。各例符合預期且無跳過

## BE-5　只追蹤斷言採用的結果（修改）

依實際執行的運算元、呼叫結果用途及例外歸屬採計測試。

契約核對 **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/mutants.py · assertion_locals

技術名稱　TECH-5

- 位置　app / skills/verify-code-logic/scripts/mutants.py · assertion_locals
- 現況 SHA-256　9ee350058a0ed6abaec7856d6e259237e39e45ba92db1a84bfa61c79859b76a1

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | mutants.py 的 assertion_locals | CLAIM-5, CLAIM-8 |
| 請求與 DTO | total 丟棄 fee(n) 並回傳常數，斷言呼叫跨行或用 assertRaises 區塊 | CLAIM-5, CLAIM-8 |
| 回應與 DTO | fee 為 NO_TEST，直接回傳才傳遞證據，跨行可偵測變異，捕捉的來源例外可採信，無關呼叫不採信 | CLAIM-5, CLAIM-8 |
| 業務規則 | 依實際執行的運算元、呼叫結果用途及例外歸屬採計測試。 | CLAIM-5, CLAIM-8 |
| 權限 | 本機檢查 | 背景 · 本機工作副本，不改作業系統權限。 |
| 錯誤碼 | 防止無關斷言被計入、漏失實際證據 | CLAIM-5, CLAIM-8 |
| 交易範圍 | 沿用同一版證據界限 | 背景 · 保持既有命令交易範圍。 |
| 資料存取 | 不改資料表 | 背景 · 沿用現有證據儲存格式及檔案路徑。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-5, REQ-5, AC-4 | total 丟棄 fee(n) 並回傳常數 → fee 為 NO_TEST，直接回傳才傳遞證據 | 無關斷言被計入 | critical · 斷言 total(5) 等於 1 | CASE-05 | BE-5, TASK-2 | TEST-2 |
| CLAIM-8, REQ-8, AC-4 | 斷言呼叫跨行或用 assertRaises 區塊 → 跨行可偵測變異，捕捉的來源例外可採信，無關呼叫不採信 | 漏失實際證據 | standard · 執行 Python 測試並追蹤結果 | CASE-08 | BE-5, TASK-2 | TEST-2 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-5, AC-4, CASE-05, CLAIM-5 | total 丟棄 fee(n) 並回傳常數，斷言 total(5) 等於 1 | fee 為 NO_TEST，直接回傳才傳遞證據　[true,false,true] → false | TASK-2 | TEST-2 | MUT-4 |
| REQ-8, AC-4, CASE-08, CLAIM-8 | 斷言呼叫跨行或用 assertRaises 區塊，執行 Python 測試並追蹤結果 | 跨行可偵測變異，捕捉的來源例外可採信，無關呼叫不採信　[true,true,false] → true | TASK-2 | TEST-2 | MUT-4 |

- TEST-2　隔離執行 Verify Code Logic 具名測試，重驗保留與拒絕條件。。各例符合預期且無跳過

## BE-6　離線查驗 C# 方法收據（修改）

產生證據時解析 C#，查驗時使用同一測試及原始碼雜湊、方法、引文與行號。

契約核對 **PASS**　修改，核對 0 個欄位，skills/harness/scripts/challenges.py · anchors

技術名稱　TECH-6

- 位置　app / skills/harness/scripts/challenges.py · anchors
- 現況 SHA-256　42c75fbe834b454641393fa958f3503ac341e1c470b062aa5b44e890b6ce0ad7

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | challenges.py 的 anchors | CLAIM-7 |
| 請求與 DTO | 兩個方法有相同斷言，已定位第二個方法 | CLAIM-7 |
| 回應與 DTO | 接受同版收據，行號、檔案或測試變動仍拒絕 | CLAIM-7 |
| 業務規則 | 產生證據時解析 C#，查驗時使用同一測試及原始碼雜湊、方法、引文與行號。 | CLAIM-7 |
| 權限 | 本機檢查 | 背景 · 本機工作副本，不改作業系統權限。 |
| 錯誤碼 | 防止查驗依賴本機解析器 | CLAIM-7 |
| 交易範圍 | 沿用同一版證據界限 | 背景 · 保持既有命令交易範圍。 |
| 資料存取 | 不改資料表 | 背景 · 沿用現有證據儲存格式及檔案路徑。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-7, REQ-7, AC-5 | 兩個方法有相同斷言，已定位第二個方法 → 接受同版收據，行號、檔案或測試變動仍拒絕 | 查驗依賴本機解析器 | standard · 無解析器時查驗相同檔案的收據 | CASE-07 | BE-6, TASK-1 | TEST-1 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-7, AC-5, CASE-07, CLAIM-7 | 兩個方法有相同斷言，已定位第二個方法，無解析器時查驗相同檔案的收據 | 接受同版收據，行號、檔案或測試變動仍拒絕　[true,false,false] → true | TASK-1 | TEST-1 | MUT-5 |

- TEST-1　隔離執行 Harness 具名測試，重驗保留與拒絕條件。。各例符合預期且無跳過

## BE-7　保留明示的關鍵字建構值（修改）

明示建構關鍵字時，避免採用衝突的推導位置參數。

契約核對 **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/contracts.py · discover

技術名稱　TECH-7

- 位置　app / skills/verify-code-logic/scripts/contracts.py · discover
- 現況 SHA-256　87a598986f840b4d5b80956781b754e78a6a3705be10b5ca6f7fbac69441ffc1

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | contracts.py 的 discover | CLAIM-9 |
| 請求與 DTO | 僅用 constructor_kwargs 指定 tax=2 | CLAIM-9 |
| 回應與 DTO | 兩種皆回傳 6，無自動位置參數衝突 | CLAIM-9 |
| 業務規則 | 明示建構關鍵字時，避免採用衝突的推導位置參數。 | CLAIM-9 |
| 權限 | 本機檢查 | 背景 · 本機工作副本，不改作業系統權限。 |
| 錯誤碼 | 防止略過或重複傳值 | CLAIM-9 |
| 交易範圍 | 沿用同一版證據界限 | 背景 · 保持既有命令交易範圍。 |
| 資料存取 | 不改資料表 | 背景 · 沿用現有證據儲存格式及檔案路徑。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-9, REQ-9, AC-5 | 僅用 constructor_kwargs 指定 tax=2 → 兩種皆回傳 6，無自動位置參數衝突 | 略過或重複傳值 | standard · 以兩種建構子計算 4 加稅額 | CASE-09 | BE-7, TASK-2 | TEST-2 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-9, AC-5, CASE-09, CLAIM-9 | 僅用 constructor_kwargs 指定 tax=2，以兩種建構子計算 4 加稅額 | 兩種皆回傳 6，無自動位置參數衝突　[true,false,false] → true | TASK-2 | TEST-2 | MUT-5 |

- TEST-2　隔離執行 Verify Code Logic 具名測試，重驗保留與拒絕條件。。各例符合預期且無跳過

## BE-8　按有效參數重播（修改）

比對有效引數、原始輸入與核定替身，只有語意等價時可換用現版識別碼。

契約核對 **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/targeted.py · direct

技術名稱　TECH-8

- 位置　app / skills/verify-code-logic/scripts/targeted.py · direct
- 現況 SHA-256　0dde985d9c576b8cc2b2604bcdad938d6ee4b33c23dd12cc90cbad13fb7e9acc

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | targeted.py 的 direct | CLAIM-10 |
| 請求與 DTO | 案例 5 加 2 只有多了空白建構關鍵字集合 | CLAIM-10 |
| 回應與 DTO | 等效設定 MATCH，實質修改或不同輸入仍未驗證 | CLAIM-10 |
| 業務規則 | 比對有效引數、原始輸入與核定替身，只有語意等價時可換用現版識別碼。 | CLAIM-10 |
| 權限 | 本機檢查 | 背景 · 本機工作副本，不改作業系統權限。 |
| 錯誤碼 | 防止等效設定被拒絕 | CLAIM-10 |
| 交易範圍 | 沿用同一版證據界限 | 背景 · 保持既有命令交易範圍。 |
| 資料存取 | 不改資料表 | 背景 · 沿用現有證據儲存格式及檔案路徑。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-10, REQ-10, AC-5 | 案例 5 加 2 只有多了空白建構關鍵字集合 → 等效設定 MATCH，實質修改或不同輸入仍未驗證 | 等效設定被拒絕 | standard · 重播原核准輸入 | CASE-10 | BE-8, TASK-2 | TEST-2 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-10, AC-5, CASE-10, CLAIM-10 | 案例 5 加 2 只有多了空白建構關鍵字集合，重播原核准輸入 | 等效設定 MATCH，實質修改或不同輸入仍未驗證　[true,false,false] → true | TASK-2 | TEST-2 | MUT-5 |

- TEST-2　隔離執行 Verify Code Logic 具名測試，重驗保留與拒絕條件。。各例符合預期且無跳過

## BE-9　前後快照採用一致編碼（修改）

在建構完成後保留本案例檔案樹，將前後快照套用相同的實體值編碼。

契約核對 **PASS**　修改，核對 0 個欄位，skills/verify-code-logic/scripts/native/driver.py · reset

技術名稱　TECH-9

- 位置　app / skills/verify-code-logic/scripts/native/driver.py · reset
- 現況 SHA-256　6446f21a0fae1b8b389f212365737d0df44d4177fa36177715b18d5a5481872d

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | native/driver.py 的 reset | CLAIM-11, CLAIM-12 |
| 請求與 DTO | 日期 2026-11-01 由替身建立，建構子建立 src，item.txt 內含 test | CLAIM-11, CLAIM-12 |
| 回應與 DTO | 前後均為相同 ISO 日期字串，確認父目錄、文字及相對路徑，拒絕未知根目錄 | CLAIM-11, CLAIM-12 |
| 業務規則 | 在建構完成後保留本案例檔案樹，將前後快照套用相同的實體值編碼。 | CLAIM-11, CLAIM-12 |
| 權限 | 本機檢查 | 背景 · 本機工作副本，不改作業系統權限。 |
| 錯誤碼 | 防止回報不存在的變更、綁定時遺失根目錄 | CLAIM-11, CLAIM-12 |
| 交易範圍 | 沿用同一版證據界限 | 背景 · 保持既有命令交易範圍。 |
| 資料存取 | 不改資料表 | 背景 · 沿用現有證據儲存格式及檔案路徑。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-11, REQ-11, AC-5 | 日期 2026-11-01 由替身建立 → 前後均為相同 ISO 日期字串 | 回報不存在的變更 | standard · 呼叫無修改的函式 | CASE-11 | BE-9, TASK-2 | TEST-2 |
| CLAIM-12, REQ-12, AC-5 | 建構子建立 src，item.txt 內含 test → 確認父目錄、文字及相對路徑，拒絕未知根目錄 | 綁定時遺失根目錄 | standard · 用 src 引用檔案並回傳路徑 | CASE-12 | BE-9, TASK-2 | TEST-2 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-11, AC-5, CASE-11, CLAIM-11 | 日期 2026-11-01 由替身建立，呼叫無修改的函式 | 前後均為相同 ISO 日期字串　[true,false,false] → true | TASK-2 | TEST-2 | MUT-5 |
| REQ-12, AC-5, CASE-12, CLAIM-12 | 建構子建立 src，item.txt 內含 test，用 src 引用檔案並回傳路徑 | 確認父目錄、文字及相對路徑，拒絕未知根目錄　[true,false,false] → true | TASK-2 | TEST-2 | MUT-5 |

- TEST-2　隔離執行 Verify Code Logic 具名測試，重驗保留與拒絕條件。。各例符合預期且無跳過

## 驗證範圍

布林模型只驗證資格規則。自然語言、AST、檔案、SQLite 及實際呼叫須以具名產品測試覆核。

本版以需求與固定的現況證據為依據。產品行為仍須在實作後依 CASE 實測。
