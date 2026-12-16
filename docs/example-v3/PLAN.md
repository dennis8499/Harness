# 會員資料維護｜開發計畫

**正式計畫**　工作代號 member-demo　類型 feature　計畫審查 PASS

內容版本 `08f0d77f44cdce0fd0b42336c1858022db74ab7384e30a8f0b20cabdc3469ab8`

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

## 5. 雙向對帳

| 需求 | 驗收 | 角色 | 開發任務 | 產品檢查 | 規格證據 |
|---|---|---|---|---|---|
| REQ-1, REQ-2 | AC-1 | target | TASK-1, TASK-2, TASK-3 | TEST-1 | z3 PASS / hypothesis PASS / crosshair PASS |

### 原話逐段對照

| 來源 | 原文 | 對應需求、排除決議或待決問題 |
|---|---|---|
| SRC-1 · 1 · 輸入文字 L1 | 會員顯示名稱必填，最多 100 字。 | REQ-1 |
| SRC-2 · 1 · 輸入文字 L1 | 未授權、空值或超長時拒絕且不能改變資料。 | REQ-2 |

### 開工基準

- member · local　確認現有表單與 API、SQLite 的 50 字限制　OK / Ran 3 tests，2026-12-16T09:36:47.876008+00:00　版本 `d8c5af5a7fed16b9cf1b5bcaf7a6d2c1ed82bd66da1014dfe7a43c9062f82763`　[基準證據](<evidence/3af715fc54cd6a59179e0f0ac67950f4380b66e2dcd95ad439f049a8d75d13c2.json>)

### BDD／TDD 情境

[結構化算例](scenarios.json) · [Gherkin](scenarios.feature)

| CASE | 需求／AC | 風險與情境 | 輸入 JSON | 預期 JSON／觀測 | 能辨認的錯誤 | 任務 | 產品檢查 |
|---|---|---|---|---|---|---|---|
| CASE-01 | REQ-1, REQ-2, AC-1 | 最短合法值被拒 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出 1 字 ／ 成功，寫入一次 | [1,1] | [200,1,1,1] | — | TASK-1, TASK-2, TASK-3 | TEST-1 |
| CASE-02 | REQ-1, REQ-2, AC-1 | 舊上界回歸 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出 50 字 ／ 成功，寫入一次 | [1,50] | [200,1,1,50] | — | TASK-1, TASK-2, TASK-3 | TEST-1 |
| CASE-03 | REQ-1, REQ-2, AC-1 | 仍受舊欄寬限制 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出 51 字 ／ 成功，完整保留 51 字 | [1,51] | [200,1,1,51] | MUT-1, MUT-9 | TASK-1, TASK-2, TASK-3 | TEST-1 |
| CASE-04 | REQ-1, REQ-2, AC-1 | 上界誤判 ／ 會員 1 為小明，會員 2 為小美 ／ 小美送出 100 字 ／ 成功，只有小美變為完整的 100 字名稱 | [2,100] | [200,1,2,100] | MUT-1, MUT-2, MUT-7, MUT-9 | TASK-1, TASK-2, TASK-3 | TEST-1 |
| CASE-05 | REQ-1, REQ-2, AC-1 | 超長被截斷 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出 101 字 ／ 回傳 422，兩人名稱不變 | [1,101] | [422,0,0,0] | MUT-5 | TASK-1, TASK-2, TASK-3 | TEST-1 |
| CASE-06 | REQ-1, REQ-2, AC-1 | 空字串被接受 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出空字串 ／ 回傳 422，兩人名稱不變 | [1,0] | [422,0,0,0] | MUT-4 | TASK-1, TASK-2, TASK-3 | TEST-1 |
| CASE-07 | REQ-1, REQ-2, AC-1 | 拒絕仍寫入 ／ 會員 1 為小明，會員 2 為小美 ／ 未授權者送出 51 字 ／ 回傳 403，兩人名稱不變 | [0,51] | [403,0,0,0] | MUT-3 | TASK-1, TASK-2, TASK-3 | TEST-1 |
| CASE-08 | REQ-1, REQ-2, AC-1 | 缺鍵被轉為字串 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出空表單 ／ 回傳 422，兩人名稱均不變 | [1,-1] | [422,0,0,0] | MUT-6 | TASK-1, TASK-2, TASK-3 | TEST-1 |
| CASE-09 | REQ-1, REQ-2, AC-1 | null 被接受 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出 null ／ 回傳 422，兩人名稱均不變 | [1,-2] | [422,0,0,0] | MUT-6 | TASK-1, TASK-2, TASK-3 | TEST-1 |
| CASE-10 | REQ-1, REQ-2, AC-1 | 整數被轉為字串 ／ 會員 1 為小明，會員 2 為小美 ／ 小明送出整數 42 ／ 回傳 422，兩人名稱均不變 | [1,-3] | [422,0,0,0] | MUT-6 | TASK-1, TASK-2, TASK-3 | TEST-1 |
| CASE-11 | REQ-1, REQ-2, AC-1 | 先檢查空值 ／ 會員 1 為小明，會員 2 為小美 ／ 無權限且送出空字串 ／ 回傳 403，兩人名稱均不變 | [0,0] | [403,0,0,0] | MUT-8 | TASK-1, TASK-2, TASK-3 | TEST-1 |
| CASE-12 | REQ-1, REQ-2, AC-1 | 權限檢查被長度錯誤蓋過 ／ 會員 1 為小明，會員 2 為小美 ／ 無權限且送出 101 字 ／ 回傳 403，兩人名稱均不變 | [0,101] | [403,0,0,0] | MUT-8 | TASK-1, TASK-2, TASK-3 | TEST-1 |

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
- 交付　支援新上限的會員處理器（AC-1）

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
- AC-1 · hypothesis · PASS　target 固定算例 12 組，性質測試 100 次
- AC-1 · crosshair · PASS　update L12 Confirmed over all paths. / update L13 Confirmed over all paths.
- MUT-1 · mutation · PASS　仍保留 50 字上限，辨認案例 CASE-03, CASE-04
- MUT-2 · mutation · PASS　拒絕剛好 100 字，辨認案例 CASE-04
- MUT-3 · mutation · PASS　未授權仍寫入，辨認案例 CASE-07
- MUT-4 · mutation · PASS　接受空字串，辨認案例 CASE-06
- MUT-5 · mutation · PASS　超長仍寫入，辨認案例 CASE-05
- MUT-6 · mutation · PASS　把缺鍵、空值或數字轉成字串，辨認案例 CASE-08, CASE-09, CASE-10
- MUT-7 · mutation · PASS　固定寫入會員 1，辨認案例 CASE-04
- MUT-8 · mutation · PASS　權限檢查晚於長度拒絕，辨認案例 CASE-11, CASE-12
- MUT-9 · mutation · PASS　只儲存合法名稱的前 50 字，辨認案例 CASE-03, CASE-04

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

**TEST-1**　member · 自動 · AC-1

- 操作　accept_profile.py 核對 form method/action、按鈕、欄名、required、maxlength，經處理器依 12 例核對完整回應、寫入次數和兩位會員的資料。直接檢查 SQLite 宣告、NOT NULL、合法值完整回讀及 NULL、空字串、101 字被拒，並重跑更新後的 3 項基準測試
- 通過門檻　23 項全部通過且無跳過，逐例核對執行結果
- 留證　12 個處理器案例、7 個直接 SQL 案例、1 個表單檢查和 3 個更新後基準案例的測試名稱與結果
- 執行參數　['{python}', '-B', '-m', 'unittest', 'test_current', 'accept_profile', '-v']

## 10. 風險與復原

若先放寬 API，舊資料表的 CHECK 仍會拒絕長名稱。

先限制入口，對超過 50 字的既有資料逐筆決定處置，禁止自動截斷。

## 11. 決策及未決事項

- 依現況保留 403、422 與成功 200 的回應契約。
- 示範範圍限常用中英數 BMP 字元。
- 沿用 sample/member.py 的會員主鍵及身分優先檢查，缺鍵、null 與非字串均無有效名稱。

## 12. 計畫審查與交接

本版審查　PASS

[independent_review 的審查紀錄](reviews/f321ef880c0084ce91da0675490291de113f639e0de0a7a6eb43e0bb4ef4c8d3.json)　independent　PC-1 至 PC-7 均已結案。與上一版逐檔比對，需求、計畫、三層契約、模型及 12 組固定期望均未改變。新增的驗收斷言可辨認未提交交易、同長度名稱遭改寫，以及無法輸入或送出的靜態控制項。版本、來源指紋、基準及交接文件相符，未發現阻擋開工的缺陷。
- 從原話推導　由 request.json 及 sample/member.py 推得未授權優先回 403 FORBIDDEN。已授權但缺鍵、null、非字串、空字串或超過 100 字回 422 INVALID_NAME。拒絕均須零寫入且兩位會員資料不變。有效名稱應回 200 及原文，只提交本人一列。profile.html 的必填欄位和 schema.sql 的非空約束須保留，三層上限由 50 同步放寬至 100。
- 反例查核　重跑三項現況基準均通過。現況執行新版 23 項檢查有 10 項按預期失敗，記憶體模擬放寬三層上限及更新基準後 23 項全過。PC-1 至 PC-4 的轉字串、先驗空值、固定主鍵、移除資料表約束、漏必填及錯誤送出位置均被辨認。PC-5 未提交交易在 CASE-01 至 CASE-04 失敗。PC-6 重複首字在 CASE-02 至 CASE-04 失敗。PC-7 普通按鈕、停用按鈕、停用或唯讀輸入框、隱藏欄位均被表單測試辨認。另獨立核對 912 組模型結果及 9 個錯誤版本的辨認情境與錯值。
- 審查限制　本次為計畫審查。唯讀 status 確認指定版本、規格 VERIFIED 與三層契約 PASS，三引擎依本版凍結報告核對。記憶體模擬用於驗證測試能力，實作後仍須在交付版本執行 TEST-1。範圍限兩位既有會員單次修改、常用中英數 BMP 字元、靜態表單及新建 SQLite 表，未驗真實瀏覽器、實體庫遷移、並行或補充平面字元。

取得實作指示後，按任務順序開發，保留測試及差異，逐項驗證同一候選版本。所有必要檢查及實作審查通過後才能驗收。

[上下文](context.md) · [計畫資料](plan.json) · [工作紀錄](progress.jsonl)
