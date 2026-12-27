# 修正空決議清單造成的替代實測誤拒｜後端開發文件

**正式版**　計畫審查 PASS　規格驗證 VERIFIED

內容版本 `0d68f0f935318984c6bb02e7be5a7f6bc8dd6e6ca7becaef643a3ff1e62b7fbc`

[統一領域語言](GLOSSARY.md) · [開發計畫](PLAN.md) · [需求快照](request.json) · [情境](scenarios.json) · [驗證結果](verification/results.json) · [反例](verification/counterexamples.json)

[本版審查紀錄](reviews/7cf811ed5bd99ccf558f8114fbd136d73009b3145a2ce5959018357eff0d85bb.json)

## BE-1　容許沒有移除決議的替代實測（修改）

只有明確空陣列可建立空決議索引。非空決議沿用 rows，逐項核對替代實測或已核定移除決議。

契約核對 **PASS**　修改，核對 0 個欄位，skills/harness/scripts/test_protection.py · validate

技術名稱　TECH-1

- 位置　app / skills/harness/scripts/test_protection.py · validate
- 現況 SHA-256　d73f7ce565c25d2d650344b0107881e164fd01c3569cff1c5bcf37a510c13b74

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | test_protection.py 的 validate | CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4 |
| 請求與 DTO | 決議為空陣列，具名測試、引文及封存的通過收據一致，空決議搭配缺少說明、錯測試、錯引文、失敗結果或缺少收據，沒有決議或決議缺原始回答、引文或正確依據，決議欄位遺失、空值、格式錯誤、缺少 ID 或編號重複 | CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4 |
| 回應與 DTO | 接受有效的替代證據，每種無效證據都遭拒，未核定或原話不符一律拒絕，正式對應的核定才可移除，拒絕不合法的決議資料，保留非空決議與通用必填檢查 | CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4 |
| 業務規則 | 只有明確空陣列可建立空決議索引。非空決議沿用 rows，逐項核對替代實測或已核定移除決議。 | CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4 |
| 權限 | 本機檢查 | 背景 · 本機工作副本，不改作業系統權限。 |
| 錯誤碼 | 防止在查驗收據前以 decisions 不可空白 拒絕、空決議讓無效證據過關、跳過移除授權核對、把錯誤輸入視為合法空陣列 | CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4 |
| 交易範圍 | 沿用同一版證據界限 | 背景 · 保持既有命令交易範圍。 |
| 資料存取 | 不改資料表 | 背景 · 沿用現有證據儲存格式及檔案路徑。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-1, REQ-1, AC-1 | 決議為空陣列，具名測試、引文及封存的通過收據一致 → 接受有效的替代證據 | 在查驗收據前以 decisions 不可空白 拒絕 | critical · 審查有測試保護提示的工作 | CASE-01 | BE-1, TASK-1 | TEST-1 |
| CLAIM-2, REQ-2, AC-2 | 空決議搭配缺少說明、錯測試、錯引文、失敗結果或缺少收據 → 每種無效證據都遭拒 | 空決議讓無效證據過關 | critical · 核對具名替代證據與收據 | CASE-02 | BE-1, TASK-1 | TEST-1 |
| CLAIM-3, REQ-3, AC-2 | 沒有決議或決議缺原始回答、引文或正確依據 → 未核定或原話不符一律拒絕，正式對應的核定才可移除 | 跳過移除授權核對 | critical · 對照核定回答及 scope 決議 | CASE-03 | BE-1, TASK-1 | TEST-1 |
| CLAIM-4, REQ-4, AC-2 | 決議欄位遺失、空值、格式錯誤、缺少 ID 或編號重複 → 拒絕不合法的決議資料，保留非空決議與通用必填檢查 | 把錯誤輸入視為合法空陣列 | standard · 在有測試保護提示時解析決議索引 | CASE-04 | BE-1, TASK-1 | TEST-1 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-1, AC-1, CASE-01, CLAIM-1 | 決議為空陣列，具名測試、引文及封存的通過收據一致，審查有測試保護提示的工作 | 接受有效的替代證據　[false,true,true] → true | TASK-1 | TEST-1 | MUT-1 |
| REQ-2, AC-2, CASE-02, CLAIM-2 | 空決議搭配缺少說明、錯測試、錯引文、失敗結果或缺少收據，核對具名替代證據與收據 | 每種無效證據都遭拒　[true,false,false] → false | TASK-1 | TEST-1 | MUT-2 |
| REQ-3, AC-2, CASE-03, CLAIM-3 | 沒有決議或決議缺原始回答、引文或正確依據，對照核定回答及 scope 決議 | 未核定或原話不符一律拒絕，正式對應的核定才可移除　[true,true,false] → false | TASK-1 | TEST-1 | MUT-2 |
| REQ-4, AC-2, CASE-04, CLAIM-4 | 決議欄位遺失、空值、格式錯誤、缺少 ID 或編號重複，在有測試保護提示時解析決議索引 | 拒絕不合法的決議資料，保留非空決議與通用必填檢查　[false,false,true] → false | TASK-1 | TEST-1 | — |

- TEST-1　隔離執行 Harness 具名測試，重驗保留與拒絕條件。。各例符合預期且無跳過

## 驗證範圍

布林模型描述驗證規則。收據、回答與欄位型別另用真實檔案和產品驗證。

本版以需求與固定的現況證據為依據。產品行為仍須在實作後依 CASE 實測。
