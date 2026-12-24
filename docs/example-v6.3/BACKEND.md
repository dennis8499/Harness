# 會員資料維護｜後端開發文件

**正式版**　計畫審查 PASS　規格驗證 VERIFIED

內容版本 `e9cb38b11172d8f0fefec96f5dc1ddd158f7243bbf01abcd10ad5f472bab09f6`

[統一領域語言](GLOSSARY.md) · [開發計畫](PLAN.md) · [需求快照](request.json) · [情境](scenarios.json) · [驗證結果](verification/results.json) · [反例](verification/counterexamples.json)

[本版審查紀錄](reviews/c7a577dcf01122737a05908b559b5ba28def3d1b97aef6a29c1d559bf2f3f121.json)

## BE-1　會員名稱更新處理器（修改）

保留既有身分檢查，放寬名稱長度。

契約核對 **PASS**　修改，核對 1 個欄位，member.py · update_profile

技術名稱　TECH-002、TECH-005、TECH-006

- 位置　member / member.py · update_profile
- 現況 SHA-256　b6fb97fc2872ba12eda7af444cc3d96d482f11a80ef1b4a46df62ec4d342b79d

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | POST /me/profile → update_profile(db, member_id, form) | CLAIM-1, CLAIM-2, CLAIM-3 |
| 請求與 DTO | application/x-www-form-urlencoded，表單 DTO 為 displayName 字串。 | CLAIM-1, CLAIM-2 |
| 回應與 DTO | 200 與完整名稱字串，拒絕時回傳狀態與錯誤碼。 | CLAIM-1, CLAIM-2, CLAIM-3 |
| 業務規則 | 先核對身分，再拒絕缺值、非字串、純半形或全形空格及長度不符的輸入。保留原文。 | CLAIM-1, CLAIM-2, CLAIM-3 |
| 權限 | 只採用伺服器提供的已驗證會員識別碼，限本人。 | CLAIM-3, CLAIM-4 |
| 錯誤碼 | 403 FORBIDDEN，422 INVALID_NAME。拒絕時保留既有名稱。 | CLAIM-2, CLAIM-3 |
| 交易範圍 | 驗證完成後開啟單次更新交易，成功提交，例外回滾。 | CLAIM-5, CLAIM-6 |
| 資料存取 | 以會員主鍵定位，將 displayName 完整寫入 members.display_name。 | CLAIM-1, CLAIM-4 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-1, TERM-001, TERM-002, TERM-003, REQ-1, AC-1 | 本人送出合法名稱 → 200 且回傳完整名稱 | 截斷或改寫 | write · 比對完整回應及寫入值 | CASE-01, CASE-02, CASE-03, CASE-04, CASE-16, CASE-17, CASE-18 | BE-1, TASK-1, TASK-2 | TEST-1 |
| CLAIM-2, TERM-001, TERM-002, TERM-003, REQ-2, AC-1 | 已授權但缺鍵、非字串、空值、純半形或全形空格或過長 → 422 INVALID_NAME，兩筆不變 | 任何寫入 | write · 比對回應、異動數及兩筆資料 | CASE-05, CASE-06, CASE-08, CASE-09, CASE-10, CASE-14, CASE-15, CASE-19 | BE-1, TASK-2 | TEST-1 |
| CLAIM-3, TERM-001, TERM-002, TERM-003, REQ-2, AC-1 | 未授權，包含空值或超長 → 403 FORBIDDEN，兩筆不變 | 先驗長度或寫入 | access · 比對身分優先、回應與異動數 | CASE-07, CASE-11, CASE-12 | BE-1, TASK-2 | TEST-1 |
| CLAIM-4, TERM-001, TERM-002, TERM-003, REQ-1, AC-1 | 合法異動 → 只修改本人一筆 | 修改其他會員 | write · 核對兩位會員名稱與累計寫入差 | CASE-01, CASE-02, CASE-03, CASE-04, CASE-16, CASE-17, CASE-18 | BE-1, TASK-2 | TEST-1 |
| CLAIM-5, TERM-001, TERM-002, TERM-003, REQ-1, AC-1 | 完成更新 → 提交交易 | 交易懸置 | transaction · 檢查交易狀態及資料 | CASE-01, CASE-02, CASE-03, CASE-04, CASE-16, CASE-17, CASE-18 | BE-1, TASK-2 | TEST-1 |
| CLAIM-6, TERM-003, REQ-3, AC-2 | 更新後觸發例外 → 回滾且交易結束 | 任何名稱異動 | transaction · AFTER UPDATE 觸發 RAISE(FAIL)，驗證資料與交易狀態 | CASE-13 | BE-1, TASK-2 | TEST-1 |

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
| REQ-1, AC-1, CASE-01, CLAIM-1, CLAIM-4, CLAIM-5 | 會員 1 為小明，會員 2 為小美，小明送出 1 字 | 成功，寫入一次　[1,"林"] → [200,1,1,1] | TASK-1, TASK-2 | TEST-1 | — |
| REQ-1, AC-1, CASE-02, CLAIM-1, CLAIM-4, CLAIM-5 | 會員 1 為小明，會員 2 為小美，小明送出 50 字 | 成功，寫入一次　[1,"李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李Z"] → [200,1,1,50] | TASK-1, TASK-2 | TEST-1 | — |
| REQ-1, AC-1, CASE-03, CLAIM-1, CLAIM-4, CLAIM-5 | 會員 1 為小明，會員 2 為小美，小明送出 51 字 | 成功，完整保留 51 字　[1,"李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李aZ"] → [200,1,1,51] | TASK-1, TASK-2 | TEST-1 | MUT-1, MUT-9 |
| REQ-1, AC-1, CASE-04, CLAIM-1, CLAIM-4, CLAIM-5 | 會員 1 為小明，會員 2 為小美，小美送出 100 字 | 成功，只有小美變為完整的 100 字名稱　[2,"李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7Z"] → [200,1,2,100] | TASK-1, TASK-2 | TEST-1 | MUT-1, MUT-2, MUT-7, MUT-9 |
| REQ-2, AC-1, CASE-05, CLAIM-2 | 會員 1 為小明，會員 2 為小美，小明送出 101 字 | 回傳 422，兩人名稱不變　[1,"李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李Z"] → [422,0,0,0] | TASK-2 | TEST-1 | MUT-5 |
| REQ-2, AC-1, CASE-06, CLAIM-2 | 會員 1 為小明，會員 2 為小美，小明送出空字串 | 回傳 422，兩人名稱不變　[1,""] → [422,0,0,0] | TASK-2 | TEST-1 | MUT-4 |
| REQ-2, AC-1, CASE-07, CLAIM-3 | 會員 1 為小明，會員 2 為小美，未授權者送出 51 字 | 回傳 403，兩人名稱不變　[0,"李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李aZ"] → [403,0,0,0] | TASK-2 | TEST-1 | MUT-3 |
| REQ-2, AC-1, CASE-08, CLAIM-2 | 會員 1 為小明，會員 2 為小美，小明送出空表單 | 回傳 422，兩人名稱均不變　[1,-1] → [422,0,0,0] | TASK-2 | TEST-1 | MUT-6 |
| REQ-2, AC-1, CASE-09, CLAIM-2 | 會員 1 為小明，會員 2 為小美，小明送出 null | 回傳 422，兩人名稱均不變　[1,null] → [422,0,0,0] | TASK-2 | TEST-1 | MUT-6 |
| REQ-2, AC-1, CASE-10, CLAIM-2 | 會員 1 為小明，會員 2 為小美，小明送出整數 42 | 回傳 422，兩人名稱均不變　[1,42] → [422,0,0,0] | TASK-2 | TEST-1 | MUT-6 |
| REQ-2, AC-1, CASE-11, CLAIM-3 | 會員 1 為小明，會員 2 為小美，無權限且送出空字串 | 回傳 403，兩人名稱均不變　[0,""] → [403,0,0,0] | TASK-2 | TEST-1 | MUT-8 |
| REQ-2, AC-1, CASE-12, CLAIM-3 | 會員 1 為小明，會員 2 為小美，無權限且送出 101 字 | 回傳 403，兩人名稱均不變　[0,"李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李Z"] → [403,0,0,0] | TASK-2 | TEST-1 | MUT-8 |
| REQ-2, AC-1, CASE-14, CLAIM-2 | 會員 1 為小明，會員 2 為小美，小明送出 ' ' | 拒絕，零寫入　[1," "] → [422,0,0,0] | TASK-2 | TEST-1 | MUT-11 |
| REQ-2, AC-1, CASE-15, CLAIM-2 | 會員 1 為小明，會員 2 為小美，小明送出 '\\u3000' | 顯示 INVALID_NAME，零寫入且原值不變　[1,"　"] → [422,0,0,0] | TASK-2 | TEST-1 | MUT-11 |
| REQ-1, AC-1, CASE-16, CLAIM-1, CLAIM-4, CLAIM-5 | 會員 1 為小明，會員 2 為小美，小明送出 ' 林 ' | 原文完整寫入　[1," 林 "] → [200,1,1,3] | TASK-1, TASK-2 | TEST-1 | — |
| REQ-1, AC-1, CASE-17, CLAIM-1, CLAIM-4, CLAIM-5 | 會員 1 為小明，會員 2 為小美，小明送出 '李林' | 原文完整寫入　[1,"李林"] → [200,1,1,2] | TASK-1, TASK-2 | TEST-1 | — |
| REQ-1, AC-1, CASE-18, CLAIM-1, CLAIM-4, CLAIM-5 | 會員 1 為小明，會員 2 為小美，小明送出 '李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李' | 原文完整寫入　[1,"李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李"] → [200,1,1,99] | TASK-1, TASK-2 | TEST-1 | MUT-1, MUT-9 |
| REQ-2, AC-1, CASE-19, CLAIM-2 | 會員 1 為小明，會員 2 為小美，小明送出 ' \\u3000' | 拒絕，零寫入　[1," 　"] → [422,0,0,0] | TASK-2 | TEST-1 | MUT-11 |
| REQ-3, AC-2, CASE-13, CLAIM-6 | 會員 1 原名小明，已授權，寫入小林後 SQLite 觸發例外 | 交易結束且兩人原名不變　[1,2,true] → 1 | TASK-2 | TEST-1 | MUT-10 |

- TEST-1　核對表單、18 項 API、13 項 SQL、回滾及三項基準。。36 項具名測試及關鍵反例全數通過。

## 驗證範圍

輸入為會員代碼及名稱原值。0 未授權，1 小明，2 小美。-1 模擬缺鍵。回傳狀態、寫入次數、目標會員與長度。名稱全文由產品測試核對。未涵蓋瀏覽器互動、舊庫遷移、補充平面及並行。

本版以需求與固定的現況證據為依據。產品行為仍須在實作後依 CASE 實測。
