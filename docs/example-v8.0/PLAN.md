# 會員資料維護｜開發計畫

**正式計畫**　工作代號 member-demo　類型 feature　計畫審查 PASS

內容版本 `0f3f3ff37abe134fea11e2f8ae93660274360fc55172ac580d5aab556911e065`

## 1. 目標及成功條件

讓會員儲存最多 100 字的顯示名稱，拒絕時保留舊值。

- 使用者　會員與負責個人資料的開發團隊
- 成功條件　原本只能儲存 50 字，修改後可儲存 1 至 100 字。拒絕時原值不變。

## 2. 需求與範圍

會員顯示名稱必填，最多 100 字。未授權、空值或超長時拒絕且不能改變資料。

- 納入　兩位會員、單次修改、靜態表單、POST 與新建 SQLite。常用中英數、半形與全形空格。
- 排除　會員新增、身分驗證系統、動態表單與初值載入、實體庫部署及完整 Unicode 正規化。

### 現況與影響

profile.html、update_profile 與 members.display_name 的現況上限均為 50 字。

本機範例沿 sample/profile.html 的 displayName 追至 sample/member.py 的 update_profile，最後寫入 sample/schema.sql 的 members.display_name。現有表單、處理器與 CHECK 上限均為 50。基準測試使用記憶體 SQLite。

## 3. 使用情境與預期結果

| 功能 | 前提 | 操作 | 預期結果 | 案例 |
| --- | --- | --- | --- | --- |
| 修改會員名稱 | 會員 1 為小明，會員 2 為小美 | 小明送出 51 字 | 成功，完整保留 51 字 | CASE-03 |
| 修改會員名稱 | 會員 1 為小明，會員 2 為小美 | 小美開啟會員資料 → 輸入 100 字 → 按下儲存 | 成功，只有小美變為完整的 100 字名稱 | CASE-04 |
| 修改會員名稱 | 會員 1 為小明，會員 2 為小美 | 小明送出 101 字 | 回傳 422，兩人名稱不變 | CASE-05 |
| 修改會員名稱 | 會員 1 為小明，會員 2 為小美 | 未授權者送出 51 字 | 回傳 403，兩人名稱不變 | CASE-07 |
| 拒絕空白名稱 | 會員 1 為小明，會員 2 為小美 | 小明開啟會員資料 → 輸入全形空格 → 按下儲存 | 顯示 INVALID_NAME，零寫入且原值不變 | CASE-15 |
| 會員資料維護 | 會員 1 原名小明，已授權 | 寫入小林後 SQLite 觸發例外 | 交易結束且兩人原名不變 | CASE-13 |

## 4. C1 系統情境

讓會員修改本人的顯示名稱，拒絕無權限或無效的請求並保留原值。

箭頭由發起端指向接收端。以下描述預期設計，實作結果另見同版追溯報告。

~~~mermaid
flowchart LR
  n0["使用者 · 會員"]
  n1["系統 · 會員資料維護"]
  n0 -->|"修改本人顯示名稱"| n1
~~~

| 發起端 | 互動 | 接收端 | 關係與依據 |
| --- | --- | --- | --- |
| 使用者 · 會員 | 修改本人顯示名稱 | 系統 · 會員資料維護 | LINK-1 · CLAIM-7 |

- 會員　編輯本人的顯示名稱並送出。

## 5. C2 容器與資料流

~~~mermaid
flowchart LR
  n0["使用者 · 會員"]
  subgraph scope["會員資料維護"]
    n1["容器 · 會員應用程式（HTML、Python）"]
    n2["容器 · 會員資料庫（SQLite）"]
  end
  n0 -->|"輸入顯示名稱 · 瀏覽器表單"| n1
  n1 -->|"依會員編號寫入名稱並提交或回滾 · SQLite 交易"| n2
~~~

| 發起端 | 互動 | 接收端 | 關係與依據 |
| --- | --- | --- | --- |
| 使用者 · 會員 | 輸入顯示名稱 · 瀏覽器表單 | 容器 · 會員應用程式（HTML、Python） | LINK-1 · CLAIM-7 |
| 容器 · 會員應用程式（HTML、Python） | 依會員編號寫入名稱並提交或回滾 · SQLite 交易 | 容器 · 會員資料庫（SQLite） | LINK-3 · CLAIM-4、CLAIM-5、CLAIM-6、CLAIM-8 |

| 容器 | 技術 | 責任 |
| --- | --- | --- |
| 會員應用程式 | HTML、Python | 提供靜態表單與名稱更新介面，沿用框架核對的身分。 |
| 會員資料庫 | SQLite | 保管會員資料與欄位限制，支援交易回滾。 |

## 6. C3 元件與變更

### 會員應用程式

提供靜態表單與名稱更新介面，沿用框架核對的身分。

~~~mermaid
flowchart LR
  n0["使用者 · 會員"]
  n1["容器 · 會員資料庫（SQLite）"]
  subgraph scope["會員應用程式"]
    n2["元件 · 名稱表單"]
    n3["元件 · 名稱更新處理器"]
  end
  n0 -->|"輸入顯示名稱 · 瀏覽器表單"| n2
  n2 -->|"送出 displayName · POST /me/profile"| n3
  n3 -->|"依會員編號寫入名稱並提交或回滾 · SQLite 交易"| n1
~~~

| 發起端 | 互動 | 接收端 | 關係與依據 |
| --- | --- | --- | --- |
| 使用者 · 會員 | 輸入顯示名稱 · 瀏覽器表單 | 元件 · 名稱表單 | LINK-1 · CLAIM-7 |
| 元件 · 名稱表單 | 送出 displayName · POST /me/profile | 元件 · 名稱更新處理器 | LINK-2 · CLAIM-7、CLAIM-1、CLAIM-2、CLAIM-3 |
| 元件 · 名稱更新處理器 | 依會員編號寫入名稱並提交或回滾 · SQLite 交易 | 容器 · 會員資料庫（SQLite） | LINK-3 · CLAIM-4、CLAIM-5、CLAIM-6、CLAIM-8 |

**CMP-1　名稱表單**　要求必填，允許輸入最多 100 字。

| 設計 | 位置 | 變更或保留依據 | 任務 | 代表案例 | 驗收與測試 |
| --- | --- | --- | --- | --- | --- |
| [FE-1](FRONTEND.md) · 修改 | member/profile.html · displayName | 解除現有表單 50 字限制，與會員需求一致。 | TASK-3 | CASE-04 | AC-1、TEST-1 |

**CMP-2　名稱更新處理器**　先核對身分，再驗證原文。成功只更新本人，拒絕時不寫入，例外時回滾。

| 設計 | 位置 | 變更或保留依據 | 任務 | 代表案例 | 驗收與測試 |
| --- | --- | --- | --- | --- | --- |
| [BE-1](BACKEND.md) · 修改 | member/member.py · update_profile | 保留既有身分檢查，放寬名稱長度。 | TASK-2 | CASE-03、CASE-04、CASE-05、CASE-07、CASE-15、CASE-13 | AC-1、AC-2、TEST-1 |

### 會員資料庫

保管會員資料與欄位限制，支援交易回滾。

~~~mermaid
flowchart LR
  n0["容器 · 會員應用程式（HTML、Python）"]
  subgraph scope["會員資料庫"]
    n1["元件 · 會員名稱儲存規則"]
  end
  n0 -->|"依會員編號寫入名稱並提交或回滾 · SQLite 交易"| n1
~~~

| 發起端 | 互動 | 接收端 | 關係與依據 |
| --- | --- | --- | --- |
| 容器 · 會員應用程式（HTML、Python） | 依會員編號寫入名稱並提交或回滾 · SQLite 交易 | 元件 · 會員名稱儲存規則 | LINK-3 · CLAIM-4、CLAIM-5、CLAIM-6、CLAIM-8 |

**CMP-3　會員名稱儲存規則**　限制名稱的長度、非空值與有效內容。

| 設計 | 位置 | 變更或保留依據 | 任務 | 代表案例 | 驗收與測試 |
| --- | --- | --- | --- | --- | --- |
| [DB-1](DB-TABLES.md) · 修改 | member/schema.sql · display_name | 同步擴充 SQLite 的欄寬宣告與 CHECK，避免合法名稱寫入失敗。 | TASK-1 | CASE-03、CASE-04、CASE-05、CASE-15 | AC-1、TEST-1 |

## 7. 介面與資料契約

表單送出 displayName。後端先檢查身分，再驗證長度。成功時只更新登入者的一列資料。

POST /me/profile 接受表單 displayName，回應 200、403 或 422。

### 現況依據與影響範圍

- 原始依據　[request.json](<request.json>)
- 原始依據　[sample/profile.html](<sample/profile.html>)
- 原始依據　[sample/member.py](<sample/member.py>)
- 原始依據　[sample/schema.sql](<sample/schema.sql>)
- 原始依據　[sample/test_current.py](<sample/test_current.py>)
- 原始依據　[sample/accept_profile.py](<sample/accept_profile.py>)
- 原始依據　[sample/decision.txt](<sample/decision.txt>)
- member（.harness/specs/member-demo/sample，修改及驗證）　範例頁面、會員處理器、SQLite 資料表及回歸測試

### 規則與不變條件

- **REQ-1**　顯示名稱須有可見字元，含首尾空格的原文 1 到 100 字均可儲存。（會員需求第一句）　TERM-001, TERM-002, TERM-003
- **REQ-2**　未授權、缺鍵、非字串、空值、純半形或全形空格、過長均拒絕且零寫入。（會員需求第二句）　TERM-001, TERM-002, TERM-003
- **REQ-3**　保留既有交易語意，例外時還原原值。（sample/member.py）　TERM-003

### 三層開發文件

[前端](FRONTEND.md) · [後端](BACKEND.md) · [資料表](DB-TABLES.md) · [需求快照](request.json)

- FE-1　PASS　修改，核對 1 個欄位，profile.html · displayName
- BE-1　PASS　修改，核對 1 個欄位，member.py · update_profile
- DB-1　PASS　修改，核對 1 個欄位，schema.sql · display_name

## 8. 開發順序與交付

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

## 9. 產品驗收

### AC-1　授權且長度合規時只更新自己，其他資料不變。拒絕時不寫入。

- 前提　會員 1 為小明，會員 2 為小美
- 操作　送出名稱異動
- 獨立依據　長度以原文計。依範例決議，純半形或全形空格等同空值，有其他字元則完整保留。先檢查身分。
- [1, '林'] → 預期 [200, 1, 1, 1]
- [1, '李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李Z'] → 預期 [200, 1, 1, 50]
- [1, '李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李aZ'] → 預期 [200, 1, 1, 51]
- [2, '李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7Z'] → 預期 [200, 1, 2, 100]
- [1, '李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李Z'] → 預期 [422, 0, 0, 0]
- [1, ''] → 預期 [422, 0, 0, 0]
- [0, '李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李aZ'] → 預期 [403, 0, 0, 0]
- [1, -1] → 預期 [422, 0, 0, 0]
- [1, None] → 預期 [422, 0, 0, 0]
- [1, 42] → 預期 [422, 0, 0, 0]
- [0, ''] → 預期 [403, 0, 0, 0]
- [0, '李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李Z'] → 預期 [403, 0, 0, 0]
- [1, ' '] → 預期 [422, 0, 0, 0]
- [1, '\u3000'] → 預期 [422, 0, 0, 0]
- [1, ' 林 '] → 預期 [200, 1, 1, 3]
- [1, '李林'] → 預期 [200, 1, 1, 2]
- [1, '李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李'] → 預期 [200, 1, 1, 99]
- [1, ' \u3000'] → 預期 [422, 0, 0, 0]

### AC-2　交易結束且兩人原名不變

- 前提　會員 1 原名小明，已授權
- 操作　寫入小林後 SQLite 觸發例外
- 獨立依據　現行 with db 交易及拒絕保留原值的規則。模型以不同代碼代表新舊名稱。
- [1, 2, True] → 預期 1

**TEST-1**　member · 自動 · AC-1, AC-2

- 操作　核對表單、18 項 API、13 項 SQL、回滾及三項基準。
- 通過門檻　36 項具名測試及關鍵反例全數通過。
- 留證　逐案實測、斷言與八組產品反例。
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
- CASE-14　accept_profile.Product.test_api_CASE-14, accept_profile.Product.test_sql_CASE-14
- CASE-15　accept_profile.Product.test_api_CASE-15, accept_profile.Product.test_sql_CASE-15
- CASE-16　accept_profile.Product.test_api_CASE-16, accept_profile.Product.test_sql_CASE-16
- CASE-17　accept_profile.Product.test_api_CASE-17, accept_profile.Product.test_sql_CASE-17
- CASE-18　accept_profile.Product.test_api_CASE-18, accept_profile.Product.test_sql_CASE-18
- CASE-19　accept_profile.Product.test_api_CASE-19, accept_profile.Product.test_sql_CASE-19

## 10. 風險與復原

若先放寬 API，舊資料表的 CHECK 仍會拒絕長名稱。

先限制入口，對超過 50 字的既有資料逐筆決定處置，禁止自動截斷。

## 11. 決策及未決事項

- DEC-01　拒絕純空格，保留合法名稱原文。　CASE-14

## 12. 雙向對帳與規格證據

| 需求 | 驗收 | 角色 | 開發任務 | 產品檢查 | 規格證據 |
|---|---|---|---|---|---|
| REQ-1, REQ-2 | AC-1 | target | TASK-1, TASK-2, TASK-3 | TEST-1 | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-3 | AC-2 | target | TASK-2 | TEST-1 | z3 PASS / hypothesis PASS / crosshair PASS |

### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-1, TERM-001, TERM-002, TERM-003, REQ-1, AC-1 | 本人送出合法名稱 → 200 且回傳完整名稱 | 截斷或改寫 | write · 比對完整回應及寫入值 | CASE-01, CASE-02, CASE-03, CASE-04, CASE-16, CASE-17, CASE-18 | BE-1, TASK-1, TASK-2 | TEST-1 |
| CLAIM-2, TERM-001, TERM-002, TERM-003, REQ-2, AC-1 | 已授權但缺鍵、非字串、空值、純半形或全形空格或過長 → 422 INVALID_NAME，兩筆不變 | 任何寫入 | write · 比對回應、異動數及兩筆資料 | CASE-05, CASE-06, CASE-08, CASE-09, CASE-10, CASE-14, CASE-15, CASE-19 | BE-1, TASK-2 | TEST-1 |
| CLAIM-3, TERM-001, TERM-002, TERM-003, REQ-2, AC-1 | 未授權，包含空值或超長 → 403 FORBIDDEN，兩筆不變 | 先驗長度或寫入 | access · 比對身分優先、回應與異動數 | CASE-07, CASE-11, CASE-12 | BE-1, TASK-2 | TEST-1 |
| CLAIM-4, TERM-001, TERM-002, TERM-003, REQ-1, AC-1 | 合法異動 → 只修改本人一筆 | 修改其他會員 | write · 核對兩位會員名稱與累計寫入差 | CASE-01, CASE-02, CASE-03, CASE-04, CASE-16, CASE-17, CASE-18 | BE-1, TASK-2 | TEST-1 |
| CLAIM-5, TERM-001, TERM-002, TERM-003, REQ-1, AC-1 | 完成更新 → 提交交易 | 交易懸置 | transaction · 檢查交易狀態及資料 | CASE-01, CASE-02, CASE-03, CASE-04, CASE-16, CASE-17, CASE-18 | BE-1, TASK-2 | TEST-1 |
| CLAIM-6, TERM-003, REQ-3, AC-2 | 更新後觸發例外 → 回滾且交易結束 | 任何名稱異動 | transaction · AFTER UPDATE 觸發 RAISE(FAIL)，驗證資料與交易狀態 | CASE-13 | BE-1, TASK-2 | TEST-1 |
| CLAIM-7, TERM-001, TERM-002, TERM-003, REQ-1, AC-1 | 靜態表單編輯名稱 → 可操作、必填、上限 100，POST /me/profile | 停用或錯誤的欄名及送出目標 | standard · 解析表單控制項及屬性 | CASE-04 | FE-1, TASK-1, TASK-3 | TEST-1 |
| CLAIM-8, TERM-001, TERM-002, TERM-003, REQ-1, REQ-2, AC-1 | 直接寫入資料表 → NOT NULL，長度 1 至 100 且不得只有半形或全形空格 | 寫入不合規值或截斷 | write · 核對宣告、合法值回讀及錯誤時原值 | CASE-01, CASE-02, CASE-03, CASE-04, CASE-05, CASE-06, CASE-09, CASE-14, CASE-15, CASE-16, CASE-17, CASE-18, CASE-19 | DB-1, TASK-1 | TEST-1 |


### 原話逐段對照

| 來源 | 原文 | 對應需求、排除決議或待決問題 |
|---|---|---|
| SRC-1 · 1 · 輸入文字 L1 | 會員顯示名稱必填，最多 100 字。 | REQ-1 |
| SRC-2 · 1 · 輸入文字 L1 | 未授權、空值或超長時拒絕且不能改變資料。 | REQ-2 |

### 規則、探索與決議

- RULE-01　TERM-001, TERM-002, TERM-003　會員顯示名稱必填 → 必須提供有效值（CLAIM-1, CLAIM-2, CLAIM-7, CLAIM-8）
- RULE-02　TERM-001, TERM-002, TERM-003　最多 100 字 → 只更新本人並提交（CLAIM-1, CLAIM-2, CLAIM-4, CLAIM-5, CLAIM-7, CLAIM-8）
- RULE-03　TERM-001, TERM-002, TERM-003　空值或超長時拒絕 → 拒絕並回覆 422（CLAIM-2, CLAIM-8）
- RULE-04　TERM-001, TERM-002, TERM-003　未授權 → 先拒絕（CLAIM-3）
- RULE-05　TERM-001, TERM-002, TERM-003　不能改變資料 → 原值不變（CLAIM-2, CLAIM-3）
- RULE-06　TERM-003　with db: → 交易回滾（CLAIM-6）
- PROBE-01　missing → CASE-08　對照 CASE-01
- PROBE-02　null → CASE-09　對照 CASE-01
- PROBE-03　empty → CASE-06　對照 CASE-01
- PROBE-04　space → CASE-14　對照 CASE-01
- PROBE-05　wide → CASE-15　對照 CASE-01
- PROBE-06　trim → CASE-16　對照 CASE-01
- PROBE-07　min_length → CASE-01　對照 CASE-06
- PROBE-08　max_length → CASE-04　對照 CASE-05
- PROBE-09　access → CASE-11　對照 CASE-06
- PROBE-10　transaction → CASE-13　對照 —
- DEC-01　拒絕純空格，保留合法名稱原文。 → CASE-14

### 開工基準

- member · local　確認現有表單與 API、SQLite 的 50 字限制　OK / Ran 3 tests，2026-12-28T12:23:14.274375+00:00　版本 `4727b9efd714c5e7c9eccbb5116308accf686ce5eb615f1d6f588b779d81f0fe`　[基準證據](<evidence/ae7c184194b40400b6df20994129224b2f8231ee8681102ffd387a13bfcffe71.json>)

### BDD／TDD 情境

[結構化算例](scenarios.json) · [Gherkin](scenarios.feature)

| CASE | 需求／AC | 風險與情境 | 輸入 JSON | 預期 JSON／觀測 | 能辨認的錯誤 | 任務 | 產品檢查 |
|---|---|---|---|---|---|---|---|
| CASE-01 | REQ-1, REQ-2, AC-1, CLAIM-1, CLAIM-4, CLAIM-5, CLAIM-8 | 修改會員名稱 ／ 最短合法值被拒 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出 1 字 ／ 成功，寫入一次 | [1,"林"] | [200,1,1,1] | — | TASK-1, TASK-2 | TEST-1 |
| CASE-02 | REQ-1, REQ-2, AC-1, CLAIM-1, CLAIM-4, CLAIM-5, CLAIM-8 | 修改會員名稱 ／ 舊上界回歸 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出 50 字 ／ 成功，寫入一次 | [1,"李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李Z"] | [200,1,1,50] | — | TASK-1, TASK-2 | TEST-1 |
| CASE-03 | REQ-1, REQ-2, AC-1, CLAIM-1, CLAIM-4, CLAIM-5, CLAIM-8 | 修改會員名稱 ／ 仍受舊欄寬限制 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出 51 字 ／ 成功，完整保留 51 字 | [1,"李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李aZ"] | [200,1,1,51] | MUT-1, MUT-9 | TASK-1, TASK-2 | TEST-1 |
| CASE-04 | REQ-1, REQ-2, AC-1, CLAIM-1, CLAIM-4, CLAIM-5, CLAIM-7, CLAIM-8 | 修改會員名稱 ／ 上界誤判 ／ 會員 1 為小明，會員 2 為小美 ／ 小美開啟會員資料 → 輸入 100 字 → 按下儲存 ／ 成功，只有小美變為完整的 100 字名稱 | [2,"李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7Z"] | [200,1,2,100] | MUT-1, MUT-2, MUT-7, MUT-9 | TASK-1, TASK-2, TASK-3 | TEST-1 |
| CASE-05 | REQ-1, REQ-2, AC-1, CLAIM-2, CLAIM-8 | 修改會員名稱 ／ 超長被截斷 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出 101 字 ／ 回傳 422，兩人名稱不變 | [1,"李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李Z"] | [422,0,0,0] | MUT-5 | TASK-1, TASK-2 | TEST-1 |
| CASE-06 | REQ-1, REQ-2, AC-1, CLAIM-2, CLAIM-8 | 修改會員名稱 ／ 空字串被接受 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出空字串 ／ 回傳 422，兩人名稱不變 | [1,""] | [422,0,0,0] | MUT-4 | TASK-1, TASK-2 | TEST-1 |
| CASE-07 | REQ-2, AC-1, CLAIM-3 | 修改會員名稱 ／ 拒絕仍寫入 ／ 會員 1 為小明，會員 2 為小美 ／ 未授權者送出 51 字 ／ 回傳 403，兩人名稱不變 | [0,"李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李aZ"] | [403,0,0,0] | MUT-3 | TASK-2 | TEST-1 |
| CASE-08 | REQ-2, AC-1, CLAIM-2 | 修改會員名稱 ／ 缺鍵被轉為字串 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出空表單 ／ 回傳 422，兩人名稱均不變 | [1,-1] | [422,0,0,0] | MUT-6 | TASK-2 | TEST-1 |
| CASE-09 | REQ-1, REQ-2, AC-1, CLAIM-2, CLAIM-8 | 修改會員名稱 ／ null 被接受 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出 null ／ 回傳 422，兩人名稱均不變 | [1,null] | [422,0,0,0] | MUT-6 | TASK-1, TASK-2 | TEST-1 |
| CASE-10 | REQ-2, AC-1, CLAIM-2 | 修改會員名稱 ／ 整數被轉為字串 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出整數 42 ／ 回傳 422，兩人名稱均不變 | [1,42] | [422,0,0,0] | MUT-6 | TASK-2 | TEST-1 |
| CASE-11 | REQ-2, AC-1, CLAIM-3 | 修改會員名稱 ／ 先檢查空值 ／ 會員 1 為小明，會員 2 為小美 ／ 無權限且送出空字串 ／ 回傳 403，兩人名稱均不變 | [0,""] | [403,0,0,0] | MUT-8 | TASK-2 | TEST-1 |
| CASE-12 | REQ-2, AC-1, CLAIM-3 | 修改會員名稱 ／ 權限檢查被長度錯誤蓋過 ／ 會員 1 為小明，會員 2 為小美 ／ 無權限且送出 101 字 ／ 回傳 403，兩人名稱均不變 | [0,"李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李Z"] | [403,0,0,0] | MUT-8 | TASK-2 | TEST-1 |
| CASE-14 | REQ-1, REQ-2, AC-1, CLAIM-2, CLAIM-8 | 修改會員名稱 ／ 半形空格被視為可見名稱 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出 ' ' ／ 拒絕，零寫入 | [1," "] | [422,0,0,0] | MUT-11 | TASK-1, TASK-2 | TEST-1 |
| CASE-15 | REQ-1, REQ-2, AC-1, CLAIM-2, CLAIM-8 | 拒絕空白名稱 ／ 全形空格未拒絕 ／ 會員 1 為小明，會員 2 為小美 ／ 小明開啟會員資料 → 輸入全形空格 → 按下儲存 ／ 顯示 INVALID_NAME，零寫入且原值不變 | [1,"　"] | [422,0,0,0] | MUT-11 | TASK-1, TASK-2 | TEST-1 |
| CASE-16 | REQ-1, REQ-2, AC-1, CLAIM-1, CLAIM-4, CLAIM-5, CLAIM-8 | 修改會員名稱 ／ 意外裁掉合法名稱兩側空格 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出 ' 林 ' ／ 原文完整寫入 | [1," 林 "] | [200,1,1,3] | — | TASK-1, TASK-2 | TEST-1 |
| CASE-17 | REQ-1, REQ-2, AC-1, CLAIM-1, CLAIM-4, CLAIM-5, CLAIM-8 | 修改會員名稱 ／ 兩字名稱被誤判 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出 '李林' ／ 原文完整寫入 | [1,"李林"] | [200,1,1,2] | — | TASK-1, TASK-2 | TEST-1 |
| CASE-18 | REQ-1, REQ-2, AC-1, CLAIM-1, CLAIM-4, CLAIM-5, CLAIM-8 | 修改會員名稱 ／ 上界前一字遭拒絕 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出 '李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李' ／ 原文完整寫入 | [1,"李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李"] | [200,1,1,99] | MUT-1, MUT-9 | TASK-1, TASK-2 | TEST-1 |
| CASE-19 | REQ-1, REQ-2, AC-1, CLAIM-2, CLAIM-8 | 修改會員名稱 ／ 混用半形與全形空格被接受 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出 ' \\u3000' ／ 拒絕，零寫入 | [1," 　"] | [422,0,0,0] | MUT-11 | TASK-1, TASK-2 | TEST-1 |
| CASE-13 | REQ-3, AC-2, CLAIM-6 | 會員資料維護 ／ 寫入例外仍保留部分異動 ／ 會員 1 原名小明，已授權 ／ 寫入小林後 SQLite 觸發例外 ／ 交易結束且兩人原名不變 | [1,2,true] | 1 | MUT-10 | TASK-2 | TEST-1 |
### 模型驗證與限制

規格工具回報 **VERIFIED**。產品驗收另依實際版本判定。

輸入為會員代碼及名稱原值。0 未授權，1 小明，2 小美。-1 模擬缺鍵。回傳狀態、寫入次數、目標會員與長度。名稱全文由產品測試核對。未涵蓋瀏覽器互動、舊庫遷移、補充平面及並行。

- ledger · reconcile · PASS　需求與驗收雙向連結完整
- AC-1 · z3 · PASS　frontend 前提可滿足，否定性質無解。frontend拒絕缺值 前提可滿足，否定性質無解。backend 前提可滿足，否定性質無解。backend拒絕缺值 前提可滿足，否定性質無解。database 前提可滿足，否定性質無解。database拒絕缺值 前提可滿足，否定性質無解。拒絕不寫入 前提可滿足，否定性質無解。本人才可修改 前提可滿足，否定性質無解。上界可寫 前提可滿足，否定性質無解。超長不寫 前提可滿足，否定性質無解。空格不寫入 前提可滿足，否定性質無解。同長有效字 前提可滿足，否定性質無解
- AC-2 · z3 · PASS　回滾保留舊值 前提可滿足，否定性質無解。提交保留新值 前提可滿足，否定性質無解
- AC-1 · hypothesis · PASS　target 固定算例 18 組，性質測試 100 次
- AC-2 · hypothesis · PASS　target 固定算例 1 組，性質測試 100 次
- AC-1 · crosshair · PASS　update L19 Confirmed over all paths. / update L20 Confirmed over all paths.
- AC-2 · crosshair · PASS　rollback L31 Confirmed over all paths.
- MUT-1 · mutation · PASS　仍保留 50 字上限，辨認案例 CASE-03, CASE-04, CASE-18
- MUT-2 · mutation · PASS　拒絕剛好 100 字，辨認案例 CASE-04
- MUT-3 · mutation · PASS　未授權仍寫入，辨認案例 CASE-07
- MUT-4 · mutation · PASS　接受空字串，辨認案例 CASE-06
- MUT-5 · mutation · PASS　超長仍寫入，辨認案例 CASE-05
- MUT-6 · mutation · PASS　把缺鍵、空值或數字轉成字串，辨認案例 CASE-08, CASE-09, CASE-10
- MUT-7 · mutation · PASS　固定寫入會員 1，辨認案例 CASE-04
- MUT-8 · mutation · PASS　權限檢查晚於長度拒絕，辨認案例 CASE-11, CASE-12
- MUT-9 · mutation · PASS　只儲存合法名稱的前 50 字，辨認案例 CASE-03, CASE-04, CASE-18
- MUT-11 · mutation · PASS　將純空格當成有效名稱，辨認案例 CASE-14, CASE-15, CASE-19
- MUT-10 · mutation · PASS　錯誤時提交新值，辨認案例 CASE-13
- FE-1 · contract · PASS　修改，核對 1 個欄位，profile.html · displayName
- BE-1 · contract · PASS　修改，核對 1 個欄位，member.py · update_profile
- DB-1 · contract · PASS　修改，核對 1 個欄位，schema.sql · display_name
- ARCH-CASES · architecture · PASS　6 個代表情境，涵蓋各驗收、功能及承諾
- ARCH-C1 · architecture · PASS　會員資料維護 與 1 個角色或外部系統
- ARCH-C2 · architecture · PASS　2 個應用程式或資料儲存
- ARCH-C3 · architecture · PASS　3 個元件、3 條關係、3 項開發設計
- semantics · semantics · PASS　核對 6 條規則，10 組固定探索

[完整紀錄](verification/results.json) · [反例](verification/counterexamples.json) · [需求與驗收帳](verification/ledger.json)

重跑規格驗證時，在專案根目錄執行下列指令。

~~~sh
python -I -B .agents/skills/harness/scripts/bootstrap.py --timeout 90 .harness/specs/member-demo
~~~


### 計畫審查與交接

本版審查　PASS

[QA fixture 的審查紀錄](reviews/c98497df1deb726a09a3773a92160c47c05420699dfe9f9c1e0c8e1523a56a60.json)　independent　合成審查，僅供測試
- 獨立派工　fixture-run-0f3f3ff37abe134fea11e2f8ae93660274360fc55172ac580d5aab556911e065　host_default / host_default　合成測試未派送模型
- 從原話推導　必填和最多 100 字構成閉區間。另從舊版處理器追出身分優先與交易回滾義務。
- 反例查核　分開核對 50、51、100、101 字及無權限伴隨錯誤輸入。另測寫入後例外。
- 審查限制　合成練習只涵蓋靜態 HTML、記憶體 SQLite 與常用 BMP 字元，未操作正式系統。

取得實作指示後，按任務順序開發，保留測試及差異，逐項驗證同一候選版本。所有必要檢查及實作審查通過後才能驗收。

[統一領域語言](GLOSSARY.md) · [上下文](context.md) · [計畫資料](plan.json) · [工作紀錄](progress.jsonl)
