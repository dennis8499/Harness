# 會員資料維護｜開發計畫

**正式計畫**　工作代號 member-demo　類型 feature　計畫審查 PASS

內容版本 `9a26a7a67654352270d3dd95de41d076412f9edc2dc8ade5cfdeebd34be1015d`

## 1. 目標及成功條件

讓會員儲存最多 100 字的顯示名稱，拒絕時保留舊值。

- 使用者　會員與負責個人資料的開發團隊
- 成功條件　原本只能儲存 50 字，修改後可儲存 1 至 100 字。拒絕時原值不變。

## 2. 需求與範圍

會員顯示名稱必填，最多 100 字。未授權、空值或超長時拒絕且不能改變資料。

- 納入　兩位現有會員的單次修改，靜態表單、POST 處理器及新建 SQLite 表，限常用中英數 BMP 字元。
- 排除　會員新增、身分驗證系統、動態表單與初值載入、實體庫部署及完整 Unicode 正規化。

## 3. 現況與影響

profile.html、update_profile 與 members.display_name 的現況上限均為 50 字。

本機範例沿 sample/profile.html 的 displayName 追至 sample/member.py 的 update_profile，最後寫入 sample/schema.sql 的 members.display_name。現有表單、處理器與 CHECK 上限均為 50。基準測試使用記憶體 SQLite。

- 原始依據　[request.json](<request.json>)
- 原始依據　[sample/profile.html](<sample/profile.html>)
- 原始依據　[sample/member.py](<sample/member.py>)
- 原始依據　[sample/schema.sql](<sample/schema.sql>)
- 原始依據　[sample/test_current.py](<sample/test_current.py>)
- 原始依據　[sample/accept_profile.py](<sample/accept_profile.py>)
- member（docs/specs/member-demo/sample，修改及驗證）　範例頁面、會員處理器、SQLite 資料表及回歸測試

## 4. 規則與不變條件

- **REQ-1**　顯示名稱必填，1 到 100 字均可儲存。（會員需求第一句）
- **REQ-2**　未授權、缺鍵、非字串、空值或過長時拒絕，兩筆資料均不改變。（會員需求第二句）
- **REQ-3**　保留既有交易語意，例外時還原原值。（sample/member.py）

## 5. 雙向對帳

| 需求 | 驗收 | 角色 | 開發任務 | 產品檢查 | 規格證據 |
|---|---|---|---|---|---|
| REQ-1, REQ-2 | AC-1 | target | TASK-1, TASK-2, TASK-3 | TEST-1 | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-3 | AC-2 | target | TASK-2 | TEST-1 | z3 PASS / hypothesis PASS / crosshair PASS |

### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-1, REQ-1, AC-1 | 本人送出合法名稱 → 200 且回傳完整名稱 | 截斷或改寫 | write · 比對完整回應及寫入值 | CASE-01, CASE-02, CASE-03, CASE-04 | BE-1, TASK-1, TASK-2 | TEST-1 |
| CLAIM-2, REQ-2, AC-1 | 已授權但缺鍵、非字串、空白長度或過長 → 422 INVALID_NAME，兩筆不變 | 任何寫入 | write · 比對回應、異動數及兩筆資料 | CASE-05, CASE-06, CASE-08, CASE-09, CASE-10 | BE-1, TASK-2 | TEST-1 |
| CLAIM-3, REQ-2, AC-1 | 未授權，包含空值或超長 → 403 FORBIDDEN，兩筆不變 | 先驗長度或寫入 | access · 比對身分優先、回應與異動數 | CASE-07, CASE-11, CASE-12 | BE-1, TASK-2 | TEST-1 |
| CLAIM-4, REQ-1, AC-1 | 合法異動 → 只修改本人一筆 | 修改其他會員 | write · 核對兩位會員名稱與累計寫入差 | CASE-01, CASE-02, CASE-03, CASE-04 | BE-1, TASK-2 | TEST-1 |
| CLAIM-5, REQ-1, AC-1 | 完成更新 → 提交交易 | 交易懸置 | transaction · 檢查交易狀態及資料 | CASE-01, CASE-02, CASE-03, CASE-04 | BE-1, TASK-2 | TEST-1 |
| CLAIM-6, REQ-3, AC-2 | 更新後觸發例外 → 回滾且交易結束 | 任何名稱異動 | transaction · AFTER UPDATE 觸發 RAISE(FAIL)，驗證資料與交易狀態 | CASE-13 | BE-1, TASK-2 | TEST-1 |
| CLAIM-7, REQ-1, AC-1 | 靜態表單編輯名稱 → 可操作、必填、上限 100，POST /me/profile | 停用或錯誤的欄名及送出目標 | standard · 解析表單控制項及屬性 | CASE-04 | FE-1, TASK-1, TASK-3 | TEST-1 |
| CLAIM-8, REQ-1, REQ-2, AC-1 | 直接寫入資料表 → NOT NULL，僅容許長度 1 至 100 | 寫入不合規值或截斷 | write · 核對宣告、合法值回讀及錯誤時原值 | CASE-01, CASE-02, CASE-03, CASE-04, CASE-05, CASE-06, CASE-09 | DB-1, TASK-1 | TEST-1 |


### 原話逐段對照

| 來源 | 原文 | 對應需求、排除決議或待決問題 |
|---|---|---|
| SRC-1 · 1 · 輸入文字 L1 | 會員顯示名稱必填，最多 100 字。 | REQ-1 |
| SRC-2 · 1 · 輸入文字 L1 | 未授權、空值或超長時拒絕且不能改變資料。 | REQ-2 |

### 開工基準

- member · local　確認現有表單與 API、SQLite 的 50 字限制　OK / Ran 3 tests，2026-12-18T09:50:34.830718+00:00　版本 `7169621558282ff53d169376d78b042096e420b119bb2d7b1c9aa272f6f07471`　[基準證據](<evidence/96b97d04d465d0511143528c0517876e4d61b944b315cf8aa2db66ba377a3d58.json>)

### BDD／TDD 情境

[結構化算例](scenarios.json) · [Gherkin](scenarios.feature)

| CASE | 需求／AC | 風險與情境 | 輸入 JSON | 預期 JSON／觀測 | 能辨認的錯誤 | 任務 | 產品檢查 |
|---|---|---|---|---|---|---|---|
| CASE-01 | REQ-1, REQ-2, AC-1, CLAIM-1, CLAIM-4, CLAIM-5, CLAIM-8 | 最短合法值被拒 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出 1 字 ／ 成功，寫入一次 | [1,1] | [200,1,1,1] | — | TASK-1, TASK-2 | TEST-1 |
| CASE-02 | REQ-1, REQ-2, AC-1, CLAIM-1, CLAIM-4, CLAIM-5, CLAIM-8 | 舊上界回歸 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出 50 字 ／ 成功，寫入一次 | [1,50] | [200,1,1,50] | — | TASK-1, TASK-2 | TEST-1 |
| CASE-03 | REQ-1, REQ-2, AC-1, CLAIM-1, CLAIM-4, CLAIM-5, CLAIM-8 | 仍受舊欄寬限制 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出 51 字 ／ 成功，完整保留 51 字 | [1,51] | [200,1,1,51] | MUT-1, MUT-9 | TASK-1, TASK-2 | TEST-1 |
| CASE-04 | REQ-1, REQ-2, AC-1, CLAIM-1, CLAIM-4, CLAIM-5, CLAIM-7, CLAIM-8 | 上界誤判 ／ 會員 1 為小明，會員 2 為小美 ／ 小美送出 100 字 ／ 成功，只有小美變為完整的 100 字名稱 | [2,100] | [200,1,2,100] | MUT-1, MUT-2, MUT-7, MUT-9 | TASK-1, TASK-2, TASK-3 | TEST-1 |
| CASE-05 | REQ-1, REQ-2, AC-1, CLAIM-2, CLAIM-8 | 超長被截斷 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出 101 字 ／ 回傳 422，兩人名稱不變 | [1,101] | [422,0,0,0] | MUT-5 | TASK-1, TASK-2 | TEST-1 |
| CASE-06 | REQ-1, REQ-2, AC-1, CLAIM-2, CLAIM-8 | 空字串被接受 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出空字串 ／ 回傳 422，兩人名稱不變 | [1,0] | [422,0,0,0] | MUT-4 | TASK-1, TASK-2 | TEST-1 |
| CASE-07 | REQ-2, AC-1, CLAIM-3 | 拒絕仍寫入 ／ 會員 1 為小明，會員 2 為小美 ／ 未授權者送出 51 字 ／ 回傳 403，兩人名稱不變 | [0,51] | [403,0,0,0] | MUT-3 | TASK-2 | TEST-1 |
| CASE-08 | REQ-2, AC-1, CLAIM-2 | 缺鍵被轉為字串 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出空表單 ／ 回傳 422，兩人名稱均不變 | [1,-1] | [422,0,0,0] | MUT-6 | TASK-2 | TEST-1 |
| CASE-09 | REQ-1, REQ-2, AC-1, CLAIM-2, CLAIM-8 | null 被接受 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出 null ／ 回傳 422，兩人名稱均不變 | [1,-2] | [422,0,0,0] | MUT-6 | TASK-1, TASK-2 | TEST-1 |
| CASE-10 | REQ-2, AC-1, CLAIM-2 | 整數被轉為字串 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出整數 42 ／ 回傳 422，兩人名稱均不變 | [1,-3] | [422,0,0,0] | MUT-6 | TASK-2 | TEST-1 |
| CASE-11 | REQ-2, AC-1, CLAIM-3 | 先檢查空值 ／ 會員 1 為小明，會員 2 為小美 ／ 無權限且送出空字串 ／ 回傳 403，兩人名稱均不變 | [0,0] | [403,0,0,0] | MUT-8 | TASK-2 | TEST-1 |
| CASE-12 | REQ-2, AC-1, CLAIM-3 | 權限檢查被長度錯誤蓋過 ／ 會員 1 為小明，會員 2 為小美 ／ 無權限且送出 101 字 ／ 回傳 403，兩人名稱均不變 | [0,101] | [403,0,0,0] | MUT-8 | TASK-2 | TEST-1 |
| CASE-13 | REQ-3, AC-2, CLAIM-6 | 寫入例外仍保留部分異動 ／ 會員 1 原名小明，已授權 ／ 寫入小林後 SQLite 觸發例外 ／ 交易結束且兩人原名不變 | [1,2,true] | 1 | MUT-10 | TASK-2 | TEST-1 |

### 三層開發文件

[前端](FRONTEND.md) · [後端](BACKEND.md) · [資料表](DB-TABLES.md) · [需求快照](request.json)

- FE-1　PASS　修改，核對 1 個欄位，profile.html · displayName
- BE-1　PASS　修改，核對 1 個欄位，member.py · update_profile
- DB-1　PASS　修改，核對 1 個欄位，schema.sql · display_name

## 6. 架構與介面

表單送出 displayName。後端先檢查身分，再驗證長度。成功時只更新登入者的一列資料。

POST /me/profile 接受表單 displayName，回應 200、403 或 422。

## 7. 開發順序與交付

### TASK-1　以兩名會員固定拒絕和本人更新案例，先確認新案例失敗，再擴充 VARCHAR 與 CHECK，更新 test_current 邊界。

- 修改　member　schema.sql, test_current.py
- 前置任務　無
- 交付　可容納完整名稱的 SQLite 結構與測試（AC-1）

### TASK-2　更新名稱驗證

- 修改　member　member.py
- 前置任務　TASK-1
- 交付　支援新上限的會員處理器（AC-1, AC-2）

### TASK-3　設定靜態表單 maxlength 為 100，保留必填、欄位名稱與送出介面。

- 修改　member　profile.html
- 前置任務　TASK-2
- 交付　可儲存長名稱的表單（AC-1）

## 8. 模型驗證與限制

規格工具回報 **VERIFIED**。產品驗收另依實際版本判定。

模型引數為 [會員代碼, 長度]。0 表示未授權，1、2 分別為小明、小美。長度 -1、-2、-3 分別模擬缺鍵、null、整數 42。輸出為 [HTTP 狀態, 寫入次數, 更新的會員代碼, 寫入長度]，未寫入時末兩值為 0。完整回應與資料列由產品測試核對。未涵蓋真實瀏覽器互動、實體庫遷移、補充平面字元與並行。

- ledger · reconcile · PASS　需求與驗收雙向連結完整
- FE-1 · contract · PASS　修改，核對 1 個欄位，profile.html · displayName
- BE-1 · contract · PASS　修改，核對 1 個欄位，member.py · update_profile
- DB-1 · contract · PASS　修改，核對 1 個欄位，schema.sql · display_name
- AC-1 · z3 · PASS　frontend 前提可滿足，否定性質無解。frontend拒絕缺值 前提可滿足，否定性質無解。backend 前提可滿足，否定性質無解。backend拒絕缺值 前提可滿足，否定性質無解。database 前提可滿足，否定性質無解。database拒絕缺值 前提可滿足，否定性質無解。拒絕不寫入 前提可滿足，否定性質無解。本人才可修改 前提可滿足，否定性質無解。上界可寫 前提可滿足，否定性質無解。超長不寫 前提可滿足，否定性質無解
- AC-2 · z3 · PASS　回滾保留舊值 前提可滿足，否定性質無解。提交保留新值 前提可滿足，否定性質無解
- AC-1 · hypothesis · PASS　target 固定算例 12 組，性質測試 100 次
- AC-2 · hypothesis · PASS　target 固定算例 1 組，性質測試 100 次
- AC-1 · crosshair · PASS　update L12 Confirmed over all paths. / update L13 Confirmed over all paths.
- AC-2 · crosshair · PASS　rollback L24 Confirmed over all paths.
- MUT-1 · mutation · PASS　仍保留 50 字上限，辨認案例 CASE-03, CASE-04
- MUT-2 · mutation · PASS　拒絕剛好 100 字，辨認案例 CASE-04
- MUT-3 · mutation · PASS　未授權仍寫入，辨認案例 CASE-07
- MUT-4 · mutation · PASS　接受空字串，辨認案例 CASE-06
- MUT-5 · mutation · PASS　超長仍寫入，辨認案例 CASE-05
- MUT-6 · mutation · PASS　把缺鍵、空值或數字轉成字串，辨認案例 CASE-08, CASE-09, CASE-10
- MUT-7 · mutation · PASS　固定寫入會員 1，辨認案例 CASE-04
- MUT-8 · mutation · PASS　權限檢查晚於長度拒絕，辨認案例 CASE-11, CASE-12
- MUT-9 · mutation · PASS　只儲存合法名稱的前 50 字，辨認案例 CASE-03, CASE-04
- MUT-10 · mutation · PASS　錯誤時提交新值，辨認案例 CASE-13

[完整紀錄](verification/results.json) · [反例](verification/counterexamples.json) · [需求與驗收帳](verification/ledger.json)

重跑規格驗證時，在專案根目錄執行下列指令。

~~~sh
python -I -B .agents/skills/harness/scripts/bootstrap.py --timeout 90 docs/specs/member-demo
~~~

## 9. 產品驗收

### AC-1　授權且長度合規時只更新自己，其他資料不變。拒絕時不寫入。

- 前提　會員 1 為小明，會員 2 為小美
- 操作　送出名稱異動
- 獨立依據　需求指定閉區間 1 至 100。依現有處理器先核對身分、再核對字串型別與長度。依據已驗證的會員代碼定位資料列。
- [1, 1] → 預期 [200, 1, 1, 1]
- [1, 50] → 預期 [200, 1, 1, 50]
- [1, 51] → 預期 [200, 1, 1, 51]
- [2, 100] → 預期 [200, 1, 2, 100]
- [1, 101] → 預期 [422, 0, 0, 0]
- [1, 0] → 預期 [422, 0, 0, 0]
- [0, 51] → 預期 [403, 0, 0, 0]
- [1, -1] → 預期 [422, 0, 0, 0]
- [1, -2] → 預期 [422, 0, 0, 0]
- [1, -3] → 預期 [422, 0, 0, 0]
- [0, 0] → 預期 [403, 0, 0, 0]
- [0, 101] → 預期 [403, 0, 0, 0]

### AC-2　交易結束且兩人原名不變

- 前提　會員 1 原名小明，已授權
- 操作　寫入小林後 SQLite 觸發例外
- 獨立依據　現行 with db 交易及拒絕保留原值的規則。模型以不同代碼代表新舊名稱。
- [1, 2, True] → 預期 1

**TEST-1**　member · 自動 · AC-1, AC-2

- 操作　檢查完整表單、12 筆處理器結果及兩人資料、7 筆直接 SQL、寫入後例外回滾及 3 筆更新後的基準。
- 通過門檻　24 項具名測試全數通過，關鍵反例均被指定斷言辨認。
- 留證　逐例測試結果、斷言指紋與 7 組產品反例。
- 執行參數　['{python}', '-B', '-m', 'unittest', 'test_current', 'accept_profile', '-v']
- CASE-01　accept_profile.Product.test_api_CASE-01, accept_profile.Product.test_sql_CASE-01
- CASE-02　accept_profile.Product.test_api_CASE-02, accept_profile.Product.test_sql_CASE-02
- CASE-03　accept_profile.Product.test_api_CASE-03, accept_profile.Product.test_sql_CASE-03
- CASE-04　accept_profile.Product.test_api_CASE-04, accept_profile.Product.test_sql_CASE-04, accept_profile.Product.test_form, test_current.Profile.test_form, test_current.Profile.test_api
- CASE-05　accept_profile.Product.test_api_CASE-05, accept_profile.Product.test_sql_CASE-05, test_current.Profile.test_constraint
- CASE-06　accept_profile.Product.test_api_CASE-06, accept_profile.Product.test_sql_CASE-06
- CASE-07　accept_profile.Product.test_api_CASE-07
- CASE-08　accept_profile.Product.test_api_CASE-08
- CASE-09　accept_profile.Product.test_api_CASE-09, accept_profile.Product.test_sql_CASE-09
- CASE-10　accept_profile.Product.test_api_CASE-10
- CASE-11　accept_profile.Product.test_api_CASE-11
- CASE-12　accept_profile.Product.test_api_CASE-12
- CASE-13　accept_profile.Product.test_rollback

## 10. 風險與復原

若先放寬 API，舊資料表的 CHECK 仍會拒絕長名稱。

先限制入口，對超過 50 字的既有資料逐筆決定處置，禁止自動截斷。

## 11. 決策及未決事項

- 依現況保留 403、422 與成功 200 的回應契約。
- 示範範圍限常用中英數 BMP 字元。
- 沿用 sample/member.py 的會員主鍵及身分優先檢查，缺鍵、null 與非字串均無有效名稱。

## 12. 計畫審查與交接

本版審查　PASS

[QA fixture 的審查紀錄](reviews/eb463463a7785a7378f7a5a7d8ffa18254e28c9bd892c261a73f7a39ad29ffc0.json)　self　合成審查，僅供測試
- 自審原因　隔離環境的合成流程測試，沒有真人核准
- 從原話推導　必填和最多 100 字構成閉區間。另從舊版處理器追出身分優先與交易回滾義務。
- 反例查核　分開核對 50、51、100、101 字及無權限伴隨錯誤輸入。另測寫入後例外。
- 審查限制　合成練習只涵蓋靜態 HTML、記憶體 SQLite 與常用 BMP 字元，未操作正式系統。

取得實作指示後，按任務順序開發，保留測試及差異，逐項驗證同一候選版本。所有必要檢查及實作審查通過後才能驗收。

[上下文](context.md) · [計畫資料](plan.json) · [工作紀錄](progress.jsonl)
