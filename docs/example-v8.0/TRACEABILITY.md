<!-- harness-v7 e6b35b3d43deb885b2309226dfca5079eeb08eacee6922da20b0a458520f63f3 -->
# member-demo｜雙向一致性報告

**COMPLETE** · retrospective　此份快照只適用於下列版本。即時結果請執行 trace。

計畫版本 0f3f3ff37abe134fea11e2f8ae93660274360fc55172ac580d5aab556911e065

產品版本 41bad853508249f2271438a34480a2b12ec56fcf8c986ccafbe39f477eee9ff2

[開發計畫](PLAN.md) · [驗收情境](scenarios.json)

- [計畫審查](reviews/c98497df1deb726a09a3773a92160c47c05420699dfe9f9c1e0c8e1523a56a60.json)　independent PASS　隔離環境的合成流程測試，沒有真人核准
- [實作審查](reviews/07ebe5e815d2c8c2c1aa2039060b4b2f9e6ebcf19def371a3c465661db9ce2f7.json)　independent PASS　隔離環境的合成流程測試，沒有真人核准

| 項目 | 完成 | 必要 |
|---|---:|---:|
| 原話審查 | 2 | 2 |
| 實作審查 | 8 | 8 |
| 差異反查 | 6 | 6 |
| 承諾實證 | 8 | 8 |
| 產品反例 | 8 | 8 |
| 代表情境與 C1～C3 | 4 | 4 |
| C4 元件與直接相依 | 6 | 6 |
| 執行期觀測 | 8 | 8 |
| 詞彙核定 | 4 | 4 |
| 決議回歸 | 1 | 1 |

## 待處理事項

無未結項目

## C4 程式碼與實測對照

箭頭標示已核對的入口或直接相依。靜態關係的測試證明可觀察的行為，動態關係另附執行期依據。

### CMP-1　名稱表單

~~~mermaid
flowchart LR
  n0["會員"]
  n2["BE-1 · update_profile"]
  subgraph scope["名稱表單"]
    n1["FE-1 · displayName"]
  end
  n0 -->|"LINK-1"| n1
  n1 -->|"LINK-2"| n2
~~~

**FE-1 · displayName**　member/profile.html L6

displayName 必填，上限 100 字。表單序列化後提交。

承諾　CLAIM-7
差異　CHANGE-a2004dcb2f0a37a8058ced5c

| 關係 | 入口或呼叫位置 | 審查判斷 | 案例與依據 | 實測收據 |
| --- | --- | --- | --- | --- |
| LINK-1 | FE-1 L6 | 以必填名稱輸入框收集顯示名稱 | CLAIM-7 · CASE-04 · 原始碼審查與具名測試 | [TEST-1](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) · accept_profile.Product.test_form |
| LINK-2 | FE-1 L5 | 表單宣告 POST /me/profile，處理器讀取同名欄位 | CLAIM-7 · CASE-04 · 原始碼審查與具名測試 | [TEST-1](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) · accept_profile.Product.test_form |

### CMP-2　名稱更新處理器

~~~mermaid
flowchart LR
  n0["FE-1 · displayName"]
  n2["DB-1 · display_name"]
  subgraph scope["名稱更新處理器"]
    n1["BE-1 · update_profile"]
  end
  n0 -->|"LINK-2"| n1
  n1 -->|"LINK-3"| n2
~~~

**BE-1 · update_profile**　member/member.py L2

update_profile(db, member_id, form) 先判定身分與名稱，再更新本人，回傳狀態和名稱或錯誤碼。

承諾　CLAIM-1、CLAIM-2、CLAIM-3、CLAIM-4、CLAIM-5、CLAIM-6
差異　CHANGE-1fdc015adc83696fcf3a5496

| 關係 | 入口或呼叫位置 | 審查判斷 | 案例與依據 | 實測收據 |
| --- | --- | --- | --- | --- |
| LINK-2 | FE-1 L5 | 表單宣告 POST /me/profile，處理器讀取同名欄位 | CLAIM-7 · CASE-04 · 原始碼審查與具名測試 | [TEST-1](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) · accept_profile.Product.test_form |
| LINK-3 | BE-1 L9 | 以會員主鍵寫入，100 字原文可完整讀回 | CLAIM-4 · CASE-04 · 原始碼審查與具名測試 | [TEST-1](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) · accept_profile.Product.test_api_CASE-04 |

### CMP-3　會員名稱儲存規則

~~~mermaid
flowchart LR
  n0["BE-1 · update_profile"]
  subgraph scope["會員名稱儲存規則"]
    n1["DB-1 · display_name"]
  end
  n0 -->|"LINK-3"| n1
~~~

**DB-1 · display_name**　member/schema.sql L3

members.display_name 為非空 VARCHAR(100)，以 CHECK 限制長度與純空格輸入。

承諾　CLAIM-8
差異　CHANGE-1ef4063f6dd6502f82e24102

| 關係 | 入口或呼叫位置 | 審查判斷 | 案例與依據 | 實測收據 |
| --- | --- | --- | --- | --- |
| LINK-3 | BE-1 L9 | 以會員主鍵寫入，100 字原文可完整讀回 | CLAIM-4 · CASE-04 · 原始碼審查與具名測試 | [TEST-1](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) · accept_profile.Product.test_api_CASE-04 |


## 使用者功能地圖

| 功能與 CASE | 前提與使用者操作 | 預期結果 | 本版觀測 | 檢查收據 | 需求與承諾 |
|---|---|---|---|---|---|
| 修改會員名稱 · CASE-01 | 會員 1 為小明，會員 2 為小美 → 小明送出 1 字 | 成功，寫入一次 | 具名測試通過 2/2，未指定讀值 | [TEST-1 PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) | REQ-1、REQ-2、AC-1、CLAIM-1、CLAIM-4、CLAIM-5、CLAIM-8 |
| 修改會員名稱 · CASE-02 | 會員 1 為小明，會員 2 為小美 → 小明送出 50 字 | 成功，寫入一次 | 具名測試通過 2/2，未指定讀值 | [TEST-1 PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) | REQ-1、REQ-2、AC-1、CLAIM-1、CLAIM-4、CLAIM-5、CLAIM-8 |
| 修改會員名稱 · CASE-03 | 會員 1 為小明，會員 2 為小美 → 小明送出 51 字 | 成功，完整保留 51 字 | 具名測試通過 2/2，未指定讀值 | [TEST-1 PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) | REQ-1、REQ-2、AC-1、CLAIM-1、CLAIM-4、CLAIM-5、CLAIM-8 |
| 修改會員名稱 · CASE-04 | 會員 1 為小明，會員 2 為小美 → 小美開啟會員資料 → 輸入 100 字 → 按下儲存 | 成功，只有小美變為完整的 100 字名稱 | 具名測試通過 5/5、TEST-1 API 狀態 200 PASS、TEST-1 API 回傳字數 100 PASS、TEST-1 SQLite 回讀與輸入完全相同 True PASS、TEST-1 表單 HTML 字數上限 100 PASS | [TEST-1 PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) | REQ-1、REQ-2、AC-1、CLAIM-1、CLAIM-4、CLAIM-5、CLAIM-7、CLAIM-8 |
| 修改會員名稱 · CASE-05 | 會員 1 為小明，會員 2 為小美 → 小明送出 101 字 | 回傳 422，兩人名稱不變 | 具名測試通過 3/3，未指定讀值 | [TEST-1 PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) | REQ-1、REQ-2、AC-1、CLAIM-2、CLAIM-8 |
| 修改會員名稱 · CASE-06 | 會員 1 為小明，會員 2 為小美 → 小明送出空字串 | 回傳 422，兩人名稱不變 | 具名測試通過 2/2，未指定讀值 | [TEST-1 PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) | REQ-1、REQ-2、AC-1、CLAIM-2、CLAIM-8 |
| 修改會員名稱 · CASE-07 | 會員 1 為小明，會員 2 為小美 → 未授權者送出 51 字 | 回傳 403，兩人名稱不變 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) | REQ-2、AC-1、CLAIM-3 |
| 修改會員名稱 · CASE-08 | 會員 1 為小明，會員 2 為小美 → 小明送出空表單 | 回傳 422，兩人名稱均不變 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) | REQ-2、AC-1、CLAIM-2 |
| 修改會員名稱 · CASE-09 | 會員 1 為小明，會員 2 為小美 → 小明送出 null | 回傳 422，兩人名稱均不變 | 具名測試通過 2/2，未指定讀值 | [TEST-1 PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) | REQ-1、REQ-2、AC-1、CLAIM-2、CLAIM-8 |
| 修改會員名稱 · CASE-10 | 會員 1 為小明，會員 2 為小美 → 小明送出整數 42 | 回傳 422，兩人名稱均不變 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) | REQ-2、AC-1、CLAIM-2 |
| 修改會員名稱 · CASE-11 | 會員 1 為小明，會員 2 為小美 → 無權限且送出空字串 | 回傳 403，兩人名稱均不變 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) | REQ-2、AC-1、CLAIM-3 |
| 修改會員名稱 · CASE-12 | 會員 1 為小明，會員 2 為小美 → 無權限且送出 101 字 | 回傳 403，兩人名稱均不變 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) | REQ-2、AC-1、CLAIM-3 |
| 修改會員名稱 · CASE-14 | 會員 1 為小明，會員 2 為小美 → 小明送出 ' ' | 拒絕，零寫入 | 具名測試通過 2/2，未指定讀值 | [TEST-1 PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) | REQ-1、REQ-2、AC-1、CLAIM-2、CLAIM-8 |
| 拒絕空白名稱 · CASE-15 | 會員 1 為小明，會員 2 為小美 → 小明開啟會員資料 → 輸入全形空格 → 按下儲存 | 顯示 INVALID_NAME，零寫入且原值不變 | 具名測試通過 2/2、TEST-1 API 狀態 422 PASS、TEST-1 錯誤訊息 INVALID_NAME PASS、TEST-1 SQLite 寫入次數 0 PASS、TEST-1 兩筆原值均未變更 True PASS | [TEST-1 PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) | REQ-1、REQ-2、AC-1、CLAIM-2、CLAIM-8 |
| 修改會員名稱 · CASE-16 | 會員 1 為小明，會員 2 為小美 → 小明送出 ' 林 ' | 原文完整寫入 | 具名測試通過 2/2，未指定讀值 | [TEST-1 PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) | REQ-1、REQ-2、AC-1、CLAIM-1、CLAIM-4、CLAIM-5、CLAIM-8 |
| 修改會員名稱 · CASE-17 | 會員 1 為小明，會員 2 為小美 → 小明送出 '李林' | 原文完整寫入 | 具名測試通過 2/2，未指定讀值 | [TEST-1 PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) | REQ-1、REQ-2、AC-1、CLAIM-1、CLAIM-4、CLAIM-5、CLAIM-8 |
| 修改會員名稱 · CASE-18 | 會員 1 為小明，會員 2 為小美 → 小明送出 '李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李' | 原文完整寫入 | 具名測試通過 2/2，未指定讀值 | [TEST-1 PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) | REQ-1、REQ-2、AC-1、CLAIM-1、CLAIM-4、CLAIM-5、CLAIM-8 |
| 修改會員名稱 · CASE-19 | 會員 1 為小明，會員 2 為小美 → 小明送出 ' \\u3000' | 拒絕，零寫入 | 具名測試通過 2/2，未指定讀值 | [TEST-1 PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) | REQ-1、REQ-2、AC-1、CLAIM-2、CLAIM-8 |
| 會員資料維護 · CASE-13 | 會員 1 原名小明，已授權 → 寫入小林後 SQLite 觸發例外 | 交易結束且兩人原名不變 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) | REQ-3、AC-2、CLAIM-6 |

## 靜態檢查

掃描 4 個檔案，結果 PASS。

## 統一領域語言

[工作詞彙表](GLOSSARY.md)

- TERM-001　顯示名稱 → CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4, CLAIM-5, CLAIM-7, CLAIM-8
- TERM-002　會員 → CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4, CLAIM-5, CLAIM-7, CLAIM-8
- TERM-003　更新會員資料 → CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4, CLAIM-5, CLAIM-6, CLAIM-7, CLAIM-8
- ALIAS-001　暱稱 → CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4, CLAIM-5, CLAIM-7, CLAIM-8
- TECH-001　displayName → CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4, CLAIM-5, CLAIM-7, CLAIM-8
- TECH-002　displayName → CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4, CLAIM-5, CLAIM-7, CLAIM-8
- TECH-003　display_name → CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4, CLAIM-5, CLAIM-7, CLAIM-8
- TECH-004　members → CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4, CLAIM-5, CLAIM-7, CLAIM-8
- TECH-005　POST /me/profile → CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4, CLAIM-5, CLAIM-6, CLAIM-7, CLAIM-8
- TECH-006　update_profile → CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4, CLAIM-5, CLAIM-6, CLAIM-7, CLAIM-8

## 語意規則與探索

- RULE-01 · SRC-1　會員顯示名稱必填 → CLAIM-1, CLAIM-2, CLAIM-7, CLAIM-8
- RULE-02 · SRC-1　最多 100 字 → CLAIM-1, CLAIM-2, CLAIM-4, CLAIM-5, CLAIM-7, CLAIM-8
- RULE-03 · SRC-2　空值或超長時拒絕 → CLAIM-2, CLAIM-8
- RULE-04 · SRC-2　未授權 → CLAIM-3
- RULE-05 · SRC-2　不能改變資料 → CLAIM-2, CLAIM-3
- RULE-06 · sample/member.py　with db: → CLAIM-6
- PROBE-01 · missing → CASE-08
- PROBE-02 · null → CASE-09
- PROBE-03 · empty → CASE-06
- PROBE-04 · space → CASE-14
- PROBE-05 · wide → CASE-15
- PROBE-06 · trim → CASE-16
- PROBE-07 · min_length → CASE-01
- PROBE-08 · max_length → CASE-04
- PROBE-09 · access → CASE-11
- PROBE-10 · transaction → CASE-13

## 決議與回歸案例

- DEC-01 · 　拒絕純空格，保留合法名稱原文。 → CASE-14 PASS

## CLAIM-1　200 且回傳完整名稱

本人送出合法名稱。禁止 截斷或改寫。

風險 write　驗法 比對完整回應及寫入值

SRC-1 → REQ-1 → AC-1 → BE-1 → TASK-1, TASK-2

對應差異　CHANGE-1fdc015adc83696fcf3a5496, CHANGE-5b0e5daa27d1031691be84f1

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-01 · TEST-1 · accept_profile.Product.test_api_CASE-01 | 成功回應且寫入一次 | member/accept_profile.py L88 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-02 · TEST-1 · accept_profile.Product.test_api_CASE-02 | 成功回應且寫入一次 | member/accept_profile.py L88 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-03 · TEST-1 · accept_profile.Product.test_api_CASE-03 | 成功回應且寫入一次 | member/accept_profile.py L88 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-04 · TEST-1 · accept_profile.Product.test_api_CASE-04 | 成功回應且寫入一次 | member/accept_profile.py L88 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-16 · TEST-1 · accept_profile.Product.test_api_CASE-16 | 成功回應且寫入一次 | member/accept_profile.py L88 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-17 · TEST-1 · accept_profile.Product.test_api_CASE-17 | 成功回應且寫入一次 | member/accept_profile.py L88 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-18 · TEST-1 · accept_profile.Product.test_api_CASE-18 | 成功回應且寫入一次 | member/accept_profile.py L88 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-01 · TEST-1 · accept_profile.Product.test_api_CASE-01 | 成功回應保留完整名稱 | member/accept_profile.py L92 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-02 · TEST-1 · accept_profile.Product.test_api_CASE-02 | 成功回應保留完整名稱 | member/accept_profile.py L92 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-03 · TEST-1 · accept_profile.Product.test_api_CASE-03 | 成功回應保留完整名稱 | member/accept_profile.py L92 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-04 · TEST-1 · accept_profile.Product.test_api_CASE-04 | 成功回應保留完整名稱 | member/accept_profile.py L92 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-16 · TEST-1 · accept_profile.Product.test_api_CASE-16 | 成功回應保留完整名稱 | member/accept_profile.py L92 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-17 · TEST-1 · accept_profile.Product.test_api_CASE-17 | 成功回應保留完整名稱 | member/accept_profile.py L92 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-18 · TEST-1 · accept_profile.Product.test_api_CASE-18 | 成功回應保留完整名稱 | member/accept_profile.py L92 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-04 · TEST-1 · test_current.Profile.test_api | 新上界 | member/test_current.py L19 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |

- FAULT-1　[PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json)　member.py → accept_profile.Product.test_api_CASE-04　預期失敗訊息「name truncated」

## CLAIM-2　422 INVALID_NAME，兩筆不變

已授權但缺鍵、非字串、空值、純半形或全形空格或過長。禁止 任何寫入。

風險 write　驗法 比對回應、異動數及兩筆資料

SRC-2 → REQ-2 → AC-1 → BE-1 → TASK-2

對應差異　CHANGE-1fdc015adc83696fcf3a5496

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-05 · TEST-1 · accept_profile.Product.test_api_CASE-05 | 422 且零寫入 | member/accept_profile.py L88 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-06 · TEST-1 · accept_profile.Product.test_api_CASE-06 | 422 且零寫入 | member/accept_profile.py L88 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-08 · TEST-1 · accept_profile.Product.test_api_CASE-08 | 422 且零寫入 | member/accept_profile.py L88 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-09 · TEST-1 · accept_profile.Product.test_api_CASE-09 | 422 且零寫入 | member/accept_profile.py L88 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-10 · TEST-1 · accept_profile.Product.test_api_CASE-10 | 422 且零寫入 | member/accept_profile.py L88 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-14 · TEST-1 · accept_profile.Product.test_api_CASE-14 | 422 且零寫入 | member/accept_profile.py L88 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-15 · TEST-1 · accept_profile.Product.test_api_CASE-15 | 422 且零寫入 | member/accept_profile.py L88 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-19 · TEST-1 · accept_profile.Product.test_api_CASE-19 | 422 且零寫入 | member/accept_profile.py L88 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-05 · TEST-1 · accept_profile.Product.test_api_CASE-05 | 兩筆保留 | member/accept_profile.py L95 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-06 · TEST-1 · accept_profile.Product.test_api_CASE-06 | 兩筆保留 | member/accept_profile.py L95 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-08 · TEST-1 · accept_profile.Product.test_api_CASE-08 | 兩筆保留 | member/accept_profile.py L95 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-09 · TEST-1 · accept_profile.Product.test_api_CASE-09 | 兩筆保留 | member/accept_profile.py L95 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-10 · TEST-1 · accept_profile.Product.test_api_CASE-10 | 兩筆保留 | member/accept_profile.py L95 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-14 · TEST-1 · accept_profile.Product.test_api_CASE-14 | 兩筆保留 | member/accept_profile.py L95 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-15 · TEST-1 · accept_profile.Product.test_api_CASE-15 | 兩筆保留 | member/accept_profile.py L95 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-19 · TEST-1 · accept_profile.Product.test_api_CASE-19 | 兩筆保留 | member/accept_profile.py L95 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-05 · TEST-1 · accept_profile.Product.test_api_CASE-05 | 錯誤碼 | member/accept_profile.py L94 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-06 · TEST-1 · accept_profile.Product.test_api_CASE-06 | 錯誤碼 | member/accept_profile.py L94 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-08 · TEST-1 · accept_profile.Product.test_api_CASE-08 | 錯誤碼 | member/accept_profile.py L94 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-09 · TEST-1 · accept_profile.Product.test_api_CASE-09 | 錯誤碼 | member/accept_profile.py L94 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-10 · TEST-1 · accept_profile.Product.test_api_CASE-10 | 錯誤碼 | member/accept_profile.py L94 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-14 · TEST-1 · accept_profile.Product.test_api_CASE-14 | 錯誤碼 | member/accept_profile.py L94 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-15 · TEST-1 · accept_profile.Product.test_api_CASE-15 | 錯誤碼 | member/accept_profile.py L94 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-19 · TEST-1 · accept_profile.Product.test_api_CASE-19 | 錯誤碼 | member/accept_profile.py L94 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |

- FAULT-2　[PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json)　member.py → accept_profile.Product.test_api_CASE-05　預期失敗訊息「wrong status or writes」

- FAULT-7　[PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json)　member.py → accept_profile.Product.test_api_CASE-14　預期失敗訊息「wrong status or writes」

## CLAIM-3　403 FORBIDDEN，兩筆不變

未授權，包含空值或超長。禁止 先驗長度或寫入。

風險 access　驗法 比對身分優先、回應與異動數

SRC-2 → REQ-2 → AC-1 → BE-1 → TASK-2

對應差異　CHANGE-1fdc015adc83696fcf3a5496

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-07 · TEST-1 · accept_profile.Product.test_api_CASE-07 | 403 且零寫入 | member/accept_profile.py L88 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-11 · TEST-1 · accept_profile.Product.test_api_CASE-11 | 403 且零寫入 | member/accept_profile.py L88 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-12 · TEST-1 · accept_profile.Product.test_api_CASE-12 | 403 且零寫入 | member/accept_profile.py L88 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-07 · TEST-1 · accept_profile.Product.test_api_CASE-07 | 兩筆保留 | member/accept_profile.py L95 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-11 · TEST-1 · accept_profile.Product.test_api_CASE-11 | 兩筆保留 | member/accept_profile.py L95 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-12 · TEST-1 · accept_profile.Product.test_api_CASE-12 | 兩筆保留 | member/accept_profile.py L95 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-07 · TEST-1 · accept_profile.Product.test_api_CASE-07 | 錯誤碼 | member/accept_profile.py L94 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-11 · TEST-1 · accept_profile.Product.test_api_CASE-11 | 錯誤碼 | member/accept_profile.py L94 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-12 · TEST-1 · accept_profile.Product.test_api_CASE-12 | 錯誤碼 | member/accept_profile.py L94 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |

- FAULT-3　[PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json)　member.py → accept_profile.Product.test_api_CASE-07　預期失敗訊息「wrong status or writes」

## CLAIM-4　只修改本人一筆

合法異動。禁止 修改其他會員。

風險 write　驗法 核對兩位會員名稱與累計寫入差

SRC-1 → REQ-1 → AC-1 → BE-1 → TASK-2

對應差異　CHANGE-1fdc015adc83696fcf3a5496

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-01 · TEST-1 · accept_profile.Product.test_api_CASE-01 | 兩筆完整比對 | member/accept_profile.py L95 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-02 · TEST-1 · accept_profile.Product.test_api_CASE-02 | 兩筆完整比對 | member/accept_profile.py L95 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-03 · TEST-1 · accept_profile.Product.test_api_CASE-03 | 兩筆完整比對 | member/accept_profile.py L95 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-04 · TEST-1 · accept_profile.Product.test_api_CASE-04 | 兩筆完整比對 | member/accept_profile.py L95 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-16 · TEST-1 · accept_profile.Product.test_api_CASE-16 | 兩筆完整比對 | member/accept_profile.py L95 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-17 · TEST-1 · accept_profile.Product.test_api_CASE-17 | 兩筆完整比對 | member/accept_profile.py L95 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-18 · TEST-1 · accept_profile.Product.test_api_CASE-18 | 兩筆完整比對 | member/accept_profile.py L95 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |

- FAULT-4　[PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json)　member.py → accept_profile.Product.test_api_CASE-04　預期失敗訊息「wrong member」

## CLAIM-5　提交交易

完成更新。禁止 交易懸置。

風險 transaction　驗法 檢查交易狀態及資料

SRC-1 → REQ-1 → AC-1 → BE-1 → TASK-2

對應差異　CHANGE-1fdc015adc83696fcf3a5496

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-01 · TEST-1 · accept_profile.Product.test_api_CASE-01 | 交易已結束 | member/accept_profile.py L86 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-02 · TEST-1 · accept_profile.Product.test_api_CASE-02 | 交易已結束 | member/accept_profile.py L86 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-03 · TEST-1 · accept_profile.Product.test_api_CASE-03 | 交易已結束 | member/accept_profile.py L86 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-04 · TEST-1 · accept_profile.Product.test_api_CASE-04 | 交易已結束 | member/accept_profile.py L86 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-16 · TEST-1 · accept_profile.Product.test_api_CASE-16 | 交易已結束 | member/accept_profile.py L86 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-17 · TEST-1 · accept_profile.Product.test_api_CASE-17 | 交易已結束 | member/accept_profile.py L86 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-18 · TEST-1 · accept_profile.Product.test_api_CASE-18 | 交易已結束 | member/accept_profile.py L86 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |

- FAULT-5　[PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json)　member.py → accept_profile.Product.test_api_CASE-04　預期失敗訊息「commit missing」

## CLAIM-6　回滾且交易結束

更新後觸發例外。禁止 任何名稱異動。

風險 transaction　驗法 AFTER UPDATE 觸發 RAISE(FAIL)，驗證資料與交易狀態

sample/member.py → REQ-3 → AC-2 → BE-1 → TASK-2

對應差異　CHANGE-1fdc015adc83696fcf3a5496

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-13 · TEST-1 · accept_profile.Product.test_rollback | 回滾並結束 | member/accept_profile.py L49 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |

- FAULT-6　[PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json)　member.py → accept_profile.Product.test_rollback　預期失敗訊息「rollback failed」

## CLAIM-7　可操作、必填、上限 100，POST /me/profile

靜態表單編輯名稱。禁止 停用或錯誤的欄名及送出目標。

風險 standard　驗法 解析表單控制項及屬性

SRC-1 → REQ-1 → AC-1 → FE-1 → TASK-1, TASK-3

對應差異　CHANGE-a2004dcb2f0a37a8058ced5c, CHANGE-538c7dcba204ab09e017ffce

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-04 · TEST-1 · accept_profile.Product.test_form | 必填、名稱與上限 | member/accept_profile.py L63 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-04 · TEST-1 · test_current.Profile.test_form | 更新必填與長度 | member/test_current.py L16 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |

## CLAIM-8　NOT NULL，長度 1 至 100 且不得只有半形或全形空格

直接寫入資料表。禁止 寫入不合規值或截斷。

風險 write　驗法 核對宣告、合法值回讀及錯誤時原值

SRC-1, SRC-2 → REQ-1, REQ-2 → AC-1 → DB-1 → TASK-1

對應差異　CHANGE-1ef4063f6dd6502f82e24102, CHANGE-add3152d1e3f8d6194531c07

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-01 · TEST-1 · accept_profile.Product.test_sql_CASE-01 | 欄位宣告和非空 | member/accept_profile.py L103 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-02 · TEST-1 · accept_profile.Product.test_sql_CASE-02 | 欄位宣告和非空 | member/accept_profile.py L103 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-03 · TEST-1 · accept_profile.Product.test_sql_CASE-03 | 欄位宣告和非空 | member/accept_profile.py L103 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-04 · TEST-1 · accept_profile.Product.test_sql_CASE-04 | 欄位宣告和非空 | member/accept_profile.py L103 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-05 · TEST-1 · accept_profile.Product.test_sql_CASE-05 | 欄位宣告和非空 | member/accept_profile.py L103 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-06 · TEST-1 · accept_profile.Product.test_sql_CASE-06 | 欄位宣告和非空 | member/accept_profile.py L103 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-09 · TEST-1 · accept_profile.Product.test_sql_CASE-09 | 欄位宣告和非空 | member/accept_profile.py L103 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-14 · TEST-1 · accept_profile.Product.test_sql_CASE-14 | 欄位宣告和非空 | member/accept_profile.py L103 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-15 · TEST-1 · accept_profile.Product.test_sql_CASE-15 | 欄位宣告和非空 | member/accept_profile.py L103 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-16 · TEST-1 · accept_profile.Product.test_sql_CASE-16 | 欄位宣告和非空 | member/accept_profile.py L103 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-17 · TEST-1 · accept_profile.Product.test_sql_CASE-17 | 欄位宣告和非空 | member/accept_profile.py L103 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-18 · TEST-1 · accept_profile.Product.test_sql_CASE-18 | 欄位宣告和非空 | member/accept_profile.py L103 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-19 · TEST-1 · accept_profile.Product.test_sql_CASE-19 | 欄位宣告和非空 | member/accept_profile.py L103 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-01 · TEST-1 · accept_profile.Product.test_sql_CASE-01 | 完整回讀與拒絕保留 | member/accept_profile.py L112 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-02 · TEST-1 · accept_profile.Product.test_sql_CASE-02 | 完整回讀與拒絕保留 | member/accept_profile.py L112 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-03 · TEST-1 · accept_profile.Product.test_sql_CASE-03 | 完整回讀與拒絕保留 | member/accept_profile.py L112 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-04 · TEST-1 · accept_profile.Product.test_sql_CASE-04 | 完整回讀與拒絕保留 | member/accept_profile.py L112 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-05 · TEST-1 · accept_profile.Product.test_sql_CASE-05 | 完整回讀與拒絕保留 | member/accept_profile.py L112 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-06 · TEST-1 · accept_profile.Product.test_sql_CASE-06 | 完整回讀與拒絕保留 | member/accept_profile.py L112 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-09 · TEST-1 · accept_profile.Product.test_sql_CASE-09 | 完整回讀與拒絕保留 | member/accept_profile.py L112 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-14 · TEST-1 · accept_profile.Product.test_sql_CASE-14 | 完整回讀與拒絕保留 | member/accept_profile.py L112 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-15 · TEST-1 · accept_profile.Product.test_sql_CASE-15 | 完整回讀與拒絕保留 | member/accept_profile.py L112 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-16 · TEST-1 · accept_profile.Product.test_sql_CASE-16 | 完整回讀與拒絕保留 | member/accept_profile.py L112 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-17 · TEST-1 · accept_profile.Product.test_sql_CASE-17 | 完整回讀與拒絕保留 | member/accept_profile.py L112 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-18 · TEST-1 · accept_profile.Product.test_sql_CASE-18 | 完整回讀與拒絕保留 | member/accept_profile.py L112 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-19 · TEST-1 · accept_profile.Product.test_sql_CASE-19 | 完整回讀與拒絕保留 | member/accept_profile.py L112 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |
| CASE-05 · TEST-1 · test_current.Profile.test_constraint | 拒絕 101 字 | member/test_current.py L24 | [PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json) |

- FAULT-8　[PASS](evidence/676a99221544d1556edc339a4788e4a7dd857666223e03d01cd08764a6702d37.json)　schema.sql → accept_profile.Product.test_sql_CASE-04　預期失敗訊息「wrong column」

## 差異反查

| 編號與位置 | 類別 | 依據 | 理由及影響 |
|---|---|---|---|
| CHANGE-1fdc015adc83696fcf3a5496 · member/member.py -[6, 1] +[6, 1] | behavior | TASK-2, CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4, CLAIM-5, CLAIM-6, BE-1 | 處理器接受一至一百字，拒絕純半形及全形空格。 舊有的 51 字拒絕改為成功。101 字仍須拒絕，身分優先順序、本人更新和交易處理不變。 |
| CHANGE-a2004dcb2f0a37a8058ced5c · member/profile.html -[6, 1] +[6, 1] | behavior | TASK-3, CLAIM-7, FE-1 | 表單 maxlength 與 100 字需求對齊。 保留欄名、必填和 POST 目標，避免表單先擋下合法名稱。 |
| CHANGE-1ef4063f6dd6502f82e24102 · member/schema.sql -[3, 1] +[3, 1] | behavior | TASK-1, CLAIM-8, DB-1 | 同步調整 VARCHAR、CHECK 及純空格約束。 直接 SQL 與處理器接受相同長度，空字串與 NULL 仍不得寫入。 |
| CHANGE-538c7dcba204ab09e017ffce · member/test_current.py -[16, 1] +[16, 1] | test | TASK-1, CLAIM-7, CASE-04 | 更新原有表單斷言的上限。 保留欄名與必填檢查，另由表單解析測試核對操作性。 |
| CHANGE-5b0e5daa27d1031691be84f1 · member/test_current.py -[19, 3] +[19, 3] | test | TASK-1, CLAIM-1, CASE-04 | 將成功、拒絕與回讀值改到 100、101 字的新邊界。 原有 50、51 字由逐案測試保留，回讀仍要比對完整內容。 |
| CHANGE-add3152d1e3f8d6194531c07 · member/test_current.py -[25, 1] +[25, 1] | test | TASK-1, CLAIM-8, CASE-05 | 將資料庫拒絕用例從 51 字移到 101 字。 避免把新規格已允許的長度繼續當作錯誤，仍需觀察 IntegrityError。 |
