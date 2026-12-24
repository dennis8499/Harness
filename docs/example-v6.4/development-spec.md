# 會員資料維護

**正式版 · VERIFIED**　新功能　2026-12-24T12:57:37+00:00

本次驗證範圍以模型、來源版本及實證為限。驗證編號為 `9189f321a71000dc5397a91cdcd2e7cccb11cc5ce0b265ecdbe25cdb21774029`。

## 1. 需求背景與目標

讓會員儲存最多 100 字的顯示名稱，拒絕時保留舊值。

## 2. 現況調查與證據

profile.html、update_profile 與 members.display_name 的現況上限均為 50 字。

- request.json
- sample/profile.html
- sample/member.py
- sample/schema.sql
- sample/test_current.py
- sample/accept_profile.py
- sample/decision.txt

## 3. 功能範圍與排除事項

兩位會員、單次修改、靜態表單、POST 與新建 SQLite。常用中英數、半形與全形空格。

## 4. 業務規則與不變條件

- **REQ-1**　顯示名稱須有可見字元，含首尾空格的原文 1 到 100 字均可儲存。（會員需求第一句）
- **REQ-2**　未授權、缺鍵、非字串、空值、純半形或全形空格、過長均拒絕且零寫入。（會員需求第二句）
- **REQ-3**　保留既有交易語意，例外時還原原值。（sample/member.py）

### 原話與規則

- RULE-01　SRC-1「會員顯示名稱必填」→ 必須提供有效值　CLAIM-1, CLAIM-2, CLAIM-7, CLAIM-8
- RULE-02　SRC-1「最多 100 字」→ 只更新本人並提交　CLAIM-1, CLAIM-2, CLAIM-4, CLAIM-5, CLAIM-7, CLAIM-8
- RULE-03　SRC-2「空值或超長時拒絕」→ 拒絕並回覆 422　CLAIM-2, CLAIM-8
- RULE-04　SRC-2「未授權」→ 先拒絕　CLAIM-3
- RULE-05　SRC-2「不能改變資料」→ 原值不變　CLAIM-2, CLAIM-3
- RULE-06　sample/member.py「with db:」→ 交易回滾　CLAIM-6

### 會員資料維護｜統一領域語言

工作快照基準　6f442ebca95c78852ec46644ba6ebfff123cb38dec32c2f0b7ca5e59fd139d29

已確認 10 / 10 項。原文及各層實際名稱保留供追溯。

#### 業務定義

| 編號 | 上下文 | 標準名稱 | 定義或對應 | 來源 | 核定紀錄 |
|---|---|---|---|---|---|
| TERM-001 | 會員管理 | 顯示名稱 | 英文名「Display Name」。會員資料頁顯示並允許本人修改的名稱。不可混用「登入帳號、真實姓名」。 | 專案詞彙表 | 沿用 合成練習 Q-UL-TERM-001-9a5d4537 |
| TERM-002 | 會員管理 | 會員 | 英文名「Member」。持有可登入帳戶並擁有個人資料的人。 | 專案詞彙表 | 沿用 合成練習 Q-UL-TERM-002-3e1ff098 |
| TERM-003 | 會員管理 | 更新會員資料 | 英文名「Update Profile」。核對身分及欄位後，以單一交易更新登入者的資料。 | 專案詞彙表 | 沿用 合成練習 Q-UL-TERM-003-aa325a43 |

#### 別名

| 編號 | 上下文 | 標準名稱 | 定義或對應 | 來源 | 核定紀錄 |
|---|---|---|---|---|---|
| ALIAS-001 | 會員管理 | 顯示名稱 | 暱稱 → TERM-001 | 專案詞彙表 | 沿用 合成練習 Q-UL-ALIAS-001-1138fa85 |

#### 技術名稱

| 編號 | 上下文 | 標準名稱 | 定義或對應 | 來源 | 核定紀錄 |
|---|---|---|---|---|---|
| TECH-001 | 會員管理 | 顯示名稱 | 會員資料表單 field displayName → TERM-001 | 專案詞彙表 | 沿用 合成練習 Q-UL-TECH-001-85cea836 |
| TECH-002 | 會員管理 | 顯示名稱 | 更新資料請求 field displayName → TERM-001 | 專案詞彙表 | 沿用 合成練習 Q-UL-TECH-002-5ef4afd5 |
| TECH-003 | 會員管理 | 顯示名稱 | members field display_name → TERM-001 | 專案詞彙表 | 沿用 合成練習 Q-UL-TECH-003-d384459b |
| TECH-004 | 會員管理 | 會員 | 會員資料庫 table members → TERM-002 | 專案詞彙表 | 沿用 合成練習 Q-UL-TECH-004-a4012663 |
| TECH-005 | 會員管理 | 更新會員資料 | 會員服務 api POST /me/profile → TERM-003 | 專案詞彙表 | 沿用 合成練習 Q-UL-TECH-005-1b6bae3f |
| TECH-006 | 會員管理 | 更新會員資料 | member.py function update_profile → TERM-003 | 專案詞彙表 | 沿用 合成練習 Q-UL-TECH-006-d62d40da |


### 可驗證承諾

- **CLAIM-1** （REQ-1）本人送出合法名稱 → 200 且回傳完整名稱。禁止 截斷或改寫。驗法 比對完整回應及寫入值（CASE-01, CASE-02, CASE-03, CASE-04, CASE-16, CASE-17, CASE-18）
- **CLAIM-2** （REQ-2）已授權但缺鍵、非字串、空值、純半形或全形空格或過長 → 422 INVALID_NAME，兩筆不變。禁止 任何寫入。驗法 比對回應、異動數及兩筆資料（CASE-05, CASE-06, CASE-08, CASE-09, CASE-10, CASE-14, CASE-15, CASE-19）
- **CLAIM-3** （REQ-2）未授權，包含空值或超長 → 403 FORBIDDEN，兩筆不變。禁止 先驗長度或寫入。驗法 比對身分優先、回應與異動數（CASE-07, CASE-11, CASE-12）
- **CLAIM-4** （REQ-1）合法異動 → 只修改本人一筆。禁止 修改其他會員。驗法 核對兩位會員名稱與累計寫入差（CASE-01, CASE-02, CASE-03, CASE-04, CASE-16, CASE-17, CASE-18）
- **CLAIM-5** （REQ-1）完成更新 → 提交交易。禁止 交易懸置。驗法 檢查交易狀態及資料（CASE-01, CASE-02, CASE-03, CASE-04, CASE-16, CASE-17, CASE-18）
- **CLAIM-6** （REQ-3）更新後觸發例外 → 回滾且交易結束。禁止 任何名稱異動。驗法 AFTER UPDATE 觸發 RAISE(FAIL)，驗證資料與交易狀態（CASE-13）
- **CLAIM-7** （REQ-1）靜態表單編輯名稱 → 可操作、必填、上限 100，POST /me/profile。禁止 停用或錯誤的欄名及送出目標。驗法 解析表單控制項及屬性（CASE-04）
- **CLAIM-8** （REQ-1, REQ-2）直接寫入資料表 → NOT NULL，長度 1 至 100 且不得只有半形或全形空格。禁止 寫入不合規值或截斷。驗法 核對宣告、合法值回讀及錯誤時原值（CASE-01, CASE-02, CASE-03, CASE-04, CASE-05, CASE-06, CASE-09, CASE-14, CASE-15, CASE-16, CASE-17, CASE-18, CASE-19）

## 5. 雙向對帳表

| 需求 | 驗收 | 角色 | 驗證結果 |
|---|---|---|---|
| REQ-1, REQ-2 | AC-1 | target | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS / mutation PASS / mutation PASS / mutation PASS / mutation PASS / mutation PASS / mutation PASS / mutation PASS / mutation PASS / mutation PASS |
| REQ-3 | AC-2 | target | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS |

## 6. 系統設計與介面契約

表單送出 displayName。後端先檢查身分，再驗證長度。成功時只更新登入者的一列資料。

## 7. 驗收條件與測試情境

### AC-1 · update

- 前提　會員 1 為小明，會員 2 為小美
- 操作　送出名稱異動
- 預期　授權且長度合規時只更新自己，其他資料不變。拒絕時不寫入。
- 獨立依據　長度以原文計。依範例決議，純半形或全形空格等同空值，有其他字元則完整保留。先檢查身分。
- CASE-01 最短合法值被拒　`[1, '林']` → 預期 `[200, 1, 1, 1]`
- CASE-02 舊上界回歸　`[1, '李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李Z']` → 預期 `[200, 1, 1, 50]`
- CASE-03 仍受舊欄寬限制　`[1, '李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李aZ']` → 預期 `[200, 1, 1, 51]`
- CASE-04 上界誤判　`[2, '李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7Z']` → 預期 `[200, 1, 2, 100]`
- CASE-05 超長被截斷　`[1, '李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李Z']` → 預期 `[422, 0, 0, 0]`
- CASE-06 空字串被接受　`[1, '']` → 預期 `[422, 0, 0, 0]`
- CASE-07 拒絕仍寫入　`[0, '李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李aZ']` → 預期 `[403, 0, 0, 0]`
- CASE-08 缺鍵被轉為字串　`[1, -1]` → 預期 `[422, 0, 0, 0]`
- CASE-09 null 被接受　`[1, None]` → 預期 `[422, 0, 0, 0]`
- CASE-10 整數被轉為字串　`[1, 42]` → 預期 `[422, 0, 0, 0]`
- CASE-11 先檢查空值　`[0, '']` → 預期 `[403, 0, 0, 0]`
- CASE-12 權限檢查被長度錯誤蓋過　`[0, '李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李Z']` → 預期 `[403, 0, 0, 0]`
- CASE-14 半形空格被視為可見名稱　`[1, ' ']` → 預期 `[422, 0, 0, 0]`
- CASE-15 全形空格未拒絕　`[1, '\u3000']` → 預期 `[422, 0, 0, 0]`
- CASE-16 意外裁掉合法名稱兩側空格　`[1, ' 林 ']` → 預期 `[200, 1, 1, 3]`
- CASE-17 兩字名稱被誤判　`[1, '李林']` → 預期 `[200, 1, 1, 2]`
- CASE-18 上界前一字遭拒絕　`[1, '李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李']` → 預期 `[200, 1, 1, 99]`
- CASE-19 混用半形與全形空格被接受　`[1, ' \u3000']` → 預期 `[422, 0, 0, 0]`

### AC-2 · rollback

- 前提　會員 1 原名小明，已授權
- 操作　寫入小林後 SQLite 觸發例外
- 預期　交易結束且兩人原名不變
- 獨立依據　現行 with db 交易及拒絕保留原值的規則。模型以不同代碼代表新舊名稱。
- CASE-13 寫入例外仍保留部分異動　`[1, 2, True]` → 預期 `1`

## 8. 詰問及決策紀錄

- DEC-01　拒絕純空格，保留合法名稱原文。　CASE-14

### 待決問題

無

## 9. 驗證結果、反例與重跑方式

- ledger · reconcile · **PASS**　需求與驗收雙向連結完整
- FE-1 · contract · **PASS**　修改，核對 1 個欄位，profile.html · displayName
- BE-1 · contract · **PASS**　修改，核對 1 個欄位，member.py · update_profile
- DB-1 · contract · **PASS**　修改，核對 1 個欄位，schema.sql · display_name
- ARCH-CASES · architecture · **PASS**　6 個代表情境，涵蓋各驗收、功能及承諾
- ARCH-C1 · architecture · **PASS**　會員資料維護 與 1 個角色或外部系統
- ARCH-C2 · architecture · **PASS**　2 個應用程式或資料儲存
- ARCH-C3 · architecture · **PASS**　3 個元件、3 條關係、3 項開發設計
- AC-1 · z3 · **PASS**　frontend 前提可滿足，否定性質無解。frontend拒絕缺值 前提可滿足，否定性質無解。backend 前提可滿足，否定性質無解。backend拒絕缺值 前提可滿足，否定性質無解。database 前提可滿足，否定性質無解。database拒絕缺值 前提可滿足，否定性質無解。拒絕不寫入 前提可滿足，否定性質無解。本人才可修改 前提可滿足，否定性質無解。上界可寫 前提可滿足，否定性質無解。超長不寫 前提可滿足，否定性質無解。空格不寫入 前提可滿足，否定性質無解。同長有效字 前提可滿足，否定性質無解
- AC-2 · z3 · **PASS**　回滾保留舊值 前提可滿足，否定性質無解。提交保留新值 前提可滿足，否定性質無解
- AC-1 · hypothesis · **PASS**　target 固定算例 18 組，性質測試 100 次
- AC-2 · hypothesis · **PASS**　target 固定算例 1 組，性質測試 100 次
- AC-1 · crosshair · **PASS**　update L19 Confirmed over all paths. / update L20 Confirmed over all paths.
- AC-2 · crosshair · **PASS**　rollback L31 Confirmed over all paths.
- MUT-1 · mutation · **PASS**　仍保留 50 字上限，辨認案例 CASE-03, CASE-04, CASE-18
- MUT-2 · mutation · **PASS**　拒絕剛好 100 字，辨認案例 CASE-04
- MUT-3 · mutation · **PASS**　未授權仍寫入，辨認案例 CASE-07
- MUT-4 · mutation · **PASS**　接受空字串，辨認案例 CASE-06
- MUT-5 · mutation · **PASS**　超長仍寫入，辨認案例 CASE-05
- MUT-6 · mutation · **PASS**　把缺鍵、空值或數字轉成字串，辨認案例 CASE-08, CASE-09, CASE-10
- MUT-7 · mutation · **PASS**　固定寫入會員 1，辨認案例 CASE-04
- MUT-8 · mutation · **PASS**　權限檢查晚於長度拒絕，辨認案例 CASE-11, CASE-12
- MUT-9 · mutation · **PASS**　只儲存合法名稱的前 50 字，辨認案例 CASE-03, CASE-04, CASE-18
- MUT-11 · mutation · **PASS**　將純空格當成有效名稱，辨認案例 CASE-14, CASE-15, CASE-19
- MUT-10 · mutation · **PASS**　錯誤時提交新值，辨認案例 CASE-13
- semantics · semantics · **PASS**　核對 6 條規則，10 組固定探索

[完整執行紀錄](verification/results.json) · [失敗與反例](verification/counterexamples.json) · [需求與驗收帳](verification/ledger.json)

在專案根目錄執行以下指令。若已移除專用環境，請用 Python 3.11～3.14 取代指令開頭的直譯器路徑，由啟動程式重建環境。修改需求、程式來源、驗收或模型後應重新驗證。

```sh
python -I -B .agents/skills/harness/scripts/bootstrap.py --timeout 90 .harness/specs/member-demo
```

## 10. 驗證限制、風險與結論

輸入為會員代碼及名稱原值。0 未授權，1 小明，2 小美。-1 模擬缺鍵。回傳狀態、寫入次數、目標會員與長度。名稱全文由產品測試核對。未涵蓋瀏覽器互動、舊庫遷移、補充平面及並行。

本版必要驗收均取得範圍內有效證據。產品實作仍須依本文件驗收。
