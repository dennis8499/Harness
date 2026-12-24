# 會員資料維護｜前端開發文件

**正式版**　計畫審查 PASS　規格驗證 VERIFIED

內容版本 `e9cb38b11172d8f0fefec96f5dc1ddd158f7243bbf01abcd10ad5f472bab09f6`

[統一領域語言](GLOSSARY.md) · [開發計畫](PLAN.md) · [需求快照](request.json) · [情境](scenarios.json) · [驗證結果](verification/results.json) · [反例](verification/counterexamples.json)

[本版審查紀錄](reviews/c7a577dcf01122737a05908b559b5ba28def3d1b97aef6a29c1d559bf2f3f121.json)

## FE-1　編輯顯示名稱（修改）

解除現有表單 50 字限制，與會員需求一致。

契約核對 **PASS**　修改，核對 1 個欄位，profile.html · displayName

技術名稱　TECH-001、TECH-005

- 位置　member / profile.html · displayName
- 現況 SHA-256　7e65c5eaae63b92c7eb27400bf7890a65b8ebfe0b6a1f8d7019feede03e6642a

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 頁面與元件 | 會員資料頁的顯示名稱輸入框和儲存按鈕 | CLAIM-7 |
| 操作流程 | 輸入顯示名稱，以 HTML 原生必填及長度限制檢查，使用表單按鈕送出。 | CLAIM-7 |
| 畫面狀態 | 靜態輸入可用且必填，未實測動態互動。 | CLAIM-7 |
| 介面串接 | POST /me/profile，表單鍵 displayName。 | CLAIM-7 |
| 錯誤處理 | 原生 required 拒絕空字串。純空格由伺服器回覆 422。 | CLAIM-7 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-7, TERM-001, TERM-002, TERM-003, REQ-1, AC-1 | 靜態表單編輯名稱 → 可操作、必填、上限 100，POST /me/profile | 停用或錯誤的欄名及送出目標 | standard · 解析表單控制項及屬性 | CASE-04 | FE-1, TASK-1, TASK-3 | TEST-1 |

| 欄位 | 邏輯型別 | 必填 | 限制 |
|---|---|---|---|
| displayName | string | 是 | 最短 1、最長 100 |

### 欄位對照

| 驗收 | 語意 | 依據 | 各層位置 | 轉換 |
|---|---|---|---|---|
| AC-1 | TERM-001 顯示名稱 | REQ-1 必填且最多 100 字 | FE-1.displayName ↔ BE-1.displayName ↔ DB-1.display_name | 原值 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-1, AC-1, CASE-04, CLAIM-7 | 會員 1 為小明，會員 2 為小美，小美送出 100 字 | 成功，只有小美變為完整的 100 字名稱　[2,"李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7Z"] → [200,1,2,100] | TASK-1, TASK-3 | TEST-1 | MUT-1, MUT-2, MUT-7, MUT-9 |

- TEST-1　核對表單、18 項 API、13 項 SQL、回滾及三項基準。。36 項具名測試及關鍵反例全數通過。

## 驗證範圍

輸入為會員代碼及名稱原值。0 未授權，1 小明，2 小美。-1 模擬缺鍵。回傳狀態、寫入次數、目標會員與長度。名稱全文由產品測試核對。未涵蓋瀏覽器互動、舊庫遷移、補充平面及並行。

本版以需求與固定的現況證據為依據。產品行為仍須在實作後依 CASE 實測。
