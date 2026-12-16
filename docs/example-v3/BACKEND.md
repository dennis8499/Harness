# 會員資料維護｜後端開發文件

**正式版**　計畫審查 PASS　規格驗證 VERIFIED

內容版本 `08f0d77f44cdce0fd0b42336c1858022db74ab7384e30a8f0b20cabdc3469ab8`

[開發計畫](PLAN.md) · [需求快照](request.json) · [情境](scenarios.json) · [驗證結果](verification/results.json) · [反例](verification/counterexamples.json)

[本版審查紀錄](reviews/f321ef880c0084ce91da0675490291de113f639e0de0a7a6eb43e0bb4ef4c8d3.json)

## BE-1　會員名稱更新處理器（修改）

保留既有身分檢查，放寬名稱長度。

契約核對 **PASS**　修改，核對 1 個欄位，member.py · update_profile

- 位置　member / member.py · update_profile
- 現況 SHA-256　b6fb97fc2872ba12eda7af444cc3d96d482f11a80ef1b4a46df62ec4d342b79d

| 項目 | 設計與操作 |
|---|---|
| 公開介面與方法 | POST /me/profile → update_profile(db, member_id, form) |
| 請求與 DTO | application/x-www-form-urlencoded，表單 DTO 為 displayName 字串。 |
| 回應與 DTO | 200 與完整名稱字串，拒絕時回傳狀態與錯誤碼。 |
| 業務規則 | 先核對身分，再拒絕缺值、非字串與長度超出範圍的輸入。保留原文。 |
| 權限 | 只採用伺服器提供的已驗證會員識別碼，限本人。 |
| 錯誤碼 | 403 FORBIDDEN，422 INVALID_NAME。拒絕時保留既有名稱。 |
| 交易範圍 | 驗證完成後開啟單次更新交易，成功提交，例外回滾。 |
| 資料存取 | 以會員主鍵定位，將 displayName 完整寫入 members.display_name。 |

| 欄位 | 邏輯型別 | 必填 | 限制 |
|---|---|---|---|
| displayName | string | 是 | 最短 1、最長 100 |

### 欄位對照

| 驗收 | 語意 | 依據 | 各層位置 | 轉換 |
|---|---|---|---|---|
| AC-1 | 顯示名稱 | REQ-1 必填且最多 100 字 | FE-1.displayName ↔ BE-1.displayName ↔ DB-1.display_name | 原值 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-1, REQ-2, AC-1, CASE-01 | 會員 1 為小明，會員 2 為小美，小明送出 1 字 | 成功，寫入一次　[1,1] → [200,1,1,1] | TASK-1, TASK-2, TASK-3 | TEST-1 | — |
| REQ-1, REQ-2, AC-1, CASE-02 | 會員 1 為小明，會員 2 為小美，小明送出 50 字 | 成功，寫入一次　[1,50] → [200,1,1,50] | TASK-1, TASK-2, TASK-3 | TEST-1 | — |
| REQ-1, REQ-2, AC-1, CASE-03 | 會員 1 為小明，會員 2 為小美，小明送出 51 字 | 成功，完整保留 51 字　[1,51] → [200,1,1,51] | TASK-1, TASK-2, TASK-3 | TEST-1 | MUT-1, MUT-9 |
| REQ-1, REQ-2, AC-1, CASE-04 | 會員 1 為小明，會員 2 為小美，小美送出 100 字 | 成功，只有小美變為完整的 100 字名稱　[2,100] → [200,1,2,100] | TASK-1, TASK-2, TASK-3 | TEST-1 | MUT-1, MUT-2, MUT-7, MUT-9 |
| REQ-1, REQ-2, AC-1, CASE-05 | 會員 1 為小明，會員 2 為小美，小明送出 101 字 | 回傳 422，兩人名稱不變　[1,101] → [422,0,0,0] | TASK-1, TASK-2, TASK-3 | TEST-1 | MUT-5 |
| REQ-1, REQ-2, AC-1, CASE-06 | 會員 1 為小明，會員 2 為小美，小明送出空字串 | 回傳 422，兩人名稱不變　[1,0] → [422,0,0,0] | TASK-1, TASK-2, TASK-3 | TEST-1 | MUT-4 |
| REQ-1, REQ-2, AC-1, CASE-07 | 會員 1 為小明，會員 2 為小美，未授權者送出 51 字 | 回傳 403，兩人名稱不變　[0,51] → [403,0,0,0] | TASK-1, TASK-2, TASK-3 | TEST-1 | MUT-3 |
| REQ-1, REQ-2, AC-1, CASE-08 | 會員 1 為小明，會員 2 為小美，小明送出空表單 | 回傳 422，兩人名稱均不變　[1,-1] → [422,0,0,0] | TASK-1, TASK-2, TASK-3 | TEST-1 | MUT-6 |
| REQ-1, REQ-2, AC-1, CASE-09 | 會員 1 為小明，會員 2 為小美，小明送出 null | 回傳 422，兩人名稱均不變　[1,-2] → [422,0,0,0] | TASK-1, TASK-2, TASK-3 | TEST-1 | MUT-6 |
| REQ-1, REQ-2, AC-1, CASE-10 | 會員 1 為小明，會員 2 為小美，小明送出整數 42 | 回傳 422，兩人名稱均不變　[1,-3] → [422,0,0,0] | TASK-1, TASK-2, TASK-3 | TEST-1 | MUT-6 |
| REQ-1, REQ-2, AC-1, CASE-11 | 會員 1 為小明，會員 2 為小美，無權限且送出空字串 | 回傳 403，兩人名稱均不變　[0,0] → [403,0,0,0] | TASK-1, TASK-2, TASK-3 | TEST-1 | MUT-8 |
| REQ-1, REQ-2, AC-1, CASE-12 | 會員 1 為小明，會員 2 為小美，無權限且送出 101 字 | 回傳 403，兩人名稱均不變　[0,101] → [403,0,0,0] | TASK-1, TASK-2, TASK-3 | TEST-1 | MUT-8 |

- TEST-1　accept_profile.py 核對 form method/action、按鈕、欄名、required、maxlength，經處理器依 12 例核對完整回應、寫入次數和兩位會員的資料。直接檢查 SQLite 宣告、NOT NULL、合法值完整回讀及 NULL、空字串、101 字被拒，並重跑更新後的 3 項基準測試。23 項全部通過且無跳過，逐例核對執行結果

## 驗證範圍

模型引數為 [會員代碼, 長度]。0 表示未授權，1、2 分別為小明、小美。長度 -1、-2、-3 分別模擬缺鍵、null、整數 42。輸出為 [HTTP 狀態, 寫入次數, 更新的會員代碼, 寫入長度]，未寫入時末兩值為 0。完整回應與資料列由產品測試核對。未涵蓋真實瀏覽器互動、實體庫遷移、補充平面字元與並行。

本版以需求與固定的現況證據為依據。產品行為仍須在實作後依 CASE 實測。
