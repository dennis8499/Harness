# revision 0f3f3ff37abe134fea11e2f8ae93660274360fc55172ac580d5aab556911e065
Feature: 會員資料維護

  @TERM-001 @TERM-002 @TERM-003 @REQ-1 @REQ-2 @AC-1 @CLAIM-1 @CLAIM-4 @CLAIM-5 @CLAIM-8 @RULE-01 @RULE-02 @RULE-03 @PROBE-01 @PROBE-02 @PROBE-03 @PROBE-04 @PROBE-05 @PROBE-06 @PROBE-07 @CASE-01
  Scenario: CASE-01　檢查風險「最短合法值被拒」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [1,"林"]
    When 小明送出 1 字
    Then 成功，寫入一次
    And 預期 JSON [200,1,1,1]
    And 禁止 CLAIM-1 截斷或改寫
    And 禁止 CLAIM-4 修改其他會員
    And 禁止 CLAIM-5 交易懸置
    And 禁止 CLAIM-8 寫入不合規值或截斷

  @TERM-001 @TERM-002 @TERM-003 @REQ-1 @REQ-2 @AC-1 @CLAIM-1 @CLAIM-4 @CLAIM-5 @CLAIM-8 @RULE-01 @RULE-02 @RULE-03 @CASE-02
  Scenario: CASE-02　檢查風險「舊上界回歸」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [1,"李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李Z"]
    When 小明送出 50 字
    Then 成功，寫入一次
    And 預期 JSON [200,1,1,50]
    And 禁止 CLAIM-1 截斷或改寫
    And 禁止 CLAIM-4 修改其他會員
    And 禁止 CLAIM-5 交易懸置
    And 禁止 CLAIM-8 寫入不合規值或截斷

  @TERM-001 @TERM-002 @TERM-003 @REQ-1 @REQ-2 @AC-1 @CLAIM-1 @CLAIM-4 @CLAIM-5 @CLAIM-8 @RULE-01 @RULE-02 @RULE-03 @CASE-03
  Scenario: CASE-03　檢查風險「仍受舊欄寬限制」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [1,"李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李aZ"]
    When 小明送出 51 字
    Then 成功，完整保留 51 字
    And 預期 JSON [200,1,1,51]
    And 禁止 CLAIM-1 截斷或改寫
    And 禁止 CLAIM-4 修改其他會員
    And 禁止 CLAIM-5 交易懸置
    And 禁止 CLAIM-8 寫入不合規值或截斷

  @TERM-001 @TERM-002 @TERM-003 @REQ-1 @REQ-2 @AC-1 @CLAIM-1 @CLAIM-4 @CLAIM-5 @CLAIM-7 @CLAIM-8 @RULE-01 @RULE-02 @RULE-03 @PROBE-08 @CASE-04
  Scenario: CASE-04　檢查風險「上界誤判」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [2,"李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7Z"]
    When 小美開啟會員資料
    And 輸入 100 字
    And 按下儲存
    And 操作條件 小美送出 100 字
    Then 成功，只有小美變為完整的 100 字名稱
    And 預期 JSON [200,1,2,100]
    And 禁止 CLAIM-1 截斷或改寫
    And 禁止 CLAIM-4 修改其他會員
    And 禁止 CLAIM-5 交易懸置
    And 禁止 CLAIM-7 停用或錯誤的欄名及送出目標
    And 禁止 CLAIM-8 寫入不合規值或截斷

  @TERM-001 @TERM-002 @TERM-003 @REQ-1 @REQ-2 @AC-1 @CLAIM-2 @CLAIM-8 @RULE-01 @RULE-02 @RULE-03 @RULE-05 @PROBE-08 @CASE-05
  Scenario: CASE-05　檢查風險「超長被截斷」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [1,"李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李Z"]
    When 小明送出 101 字
    Then 回傳 422，兩人名稱不變
    And 預期 JSON [422,0,0,0]
    And 禁止 CLAIM-2 任何寫入
    And 禁止 CLAIM-8 寫入不合規值或截斷

  @TERM-001 @TERM-002 @TERM-003 @REQ-1 @REQ-2 @AC-1 @CLAIM-2 @CLAIM-8 @RULE-01 @RULE-02 @RULE-03 @RULE-05 @PROBE-03 @PROBE-07 @PROBE-09 @CASE-06
  Scenario: CASE-06　檢查風險「空字串被接受」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [1,""]
    When 小明送出空字串
    Then 回傳 422，兩人名稱不變
    And 預期 JSON [422,0,0,0]
    And 禁止 CLAIM-2 任何寫入
    And 禁止 CLAIM-8 寫入不合規值或截斷

  @TERM-001 @TERM-002 @TERM-003 @REQ-2 @AC-1 @CLAIM-3 @RULE-04 @RULE-05 @CASE-07
  Scenario: CASE-07　檢查風險「拒絕仍寫入」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [0,"李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李aZ"]
    When 未授權者送出 51 字
    Then 回傳 403，兩人名稱不變
    And 預期 JSON [403,0,0,0]
    And 禁止 CLAIM-3 先驗長度或寫入

  @TERM-001 @TERM-002 @TERM-003 @REQ-2 @AC-1 @CLAIM-2 @RULE-01 @RULE-02 @RULE-03 @RULE-05 @PROBE-01 @CASE-08
  Scenario: CASE-08　檢查風險「缺鍵被轉為字串」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [1,-1]
    When 小明送出空表單
    Then 回傳 422，兩人名稱均不變
    And 預期 JSON [422,0,0,0]
    And 禁止 CLAIM-2 任何寫入

  @TERM-001 @TERM-002 @TERM-003 @REQ-1 @REQ-2 @AC-1 @CLAIM-2 @CLAIM-8 @RULE-01 @RULE-02 @RULE-03 @RULE-05 @PROBE-02 @CASE-09
  Scenario: CASE-09　檢查風險「null 被接受」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [1,null]
    When 小明送出 null
    Then 回傳 422，兩人名稱均不變
    And 預期 JSON [422,0,0,0]
    And 禁止 CLAIM-2 任何寫入
    And 禁止 CLAIM-8 寫入不合規值或截斷

  @TERM-001 @TERM-002 @TERM-003 @REQ-2 @AC-1 @CLAIM-2 @RULE-01 @RULE-02 @RULE-03 @RULE-05 @CASE-10
  Scenario: CASE-10　檢查風險「整數被轉為字串」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [1,42]
    When 小明送出整數 42
    Then 回傳 422，兩人名稱均不變
    And 預期 JSON [422,0,0,0]
    And 禁止 CLAIM-2 任何寫入

  @TERM-001 @TERM-002 @TERM-003 @REQ-2 @AC-1 @CLAIM-3 @RULE-04 @RULE-05 @PROBE-09 @CASE-11
  Scenario: CASE-11　檢查風險「先檢查空值」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [0,""]
    When 無權限且送出空字串
    Then 回傳 403，兩人名稱均不變
    And 預期 JSON [403,0,0,0]
    And 禁止 CLAIM-3 先驗長度或寫入

  @TERM-001 @TERM-002 @TERM-003 @REQ-2 @AC-1 @CLAIM-3 @RULE-04 @RULE-05 @CASE-12
  Scenario: CASE-12　檢查風險「權限檢查被長度錯誤蓋過」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [0,"李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李a7李Z"]
    When 無權限且送出 101 字
    Then 回傳 403，兩人名稱均不變
    And 預期 JSON [403,0,0,0]
    And 禁止 CLAIM-3 先驗長度或寫入

  @TERM-001 @TERM-002 @TERM-003 @REQ-1 @REQ-2 @AC-1 @CLAIM-2 @CLAIM-8 @RULE-01 @RULE-02 @RULE-03 @RULE-05 @PROBE-04 @DEC-01 @CASE-14
  Scenario: CASE-14　檢查風險「半形空格被視為可見名稱」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [1," "]
    When 小明送出 ' '
    Then 拒絕，零寫入
    And 預期 JSON [422,0,0,0]
    And 禁止 CLAIM-2 任何寫入
    And 禁止 CLAIM-8 寫入不合規值或截斷

  @TERM-001 @TERM-002 @TERM-003 @REQ-1 @REQ-2 @AC-1 @CLAIM-2 @CLAIM-8 @RULE-01 @RULE-02 @RULE-03 @RULE-05 @PROBE-05 @CASE-15
  Scenario: CASE-15　檢查風險「全形空格未拒絕」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [1,"　"]
    When 小明開啟會員資料
    And 輸入全形空格
    And 按下儲存
    And 操作條件 小明送出 '\u3000'
    Then 顯示 INVALID_NAME，零寫入且原值不變
    And 預期 JSON [422,0,0,0]
    And 禁止 CLAIM-2 任何寫入
    And 禁止 CLAIM-8 寫入不合規值或截斷

  @TERM-001 @TERM-002 @TERM-003 @REQ-1 @REQ-2 @AC-1 @CLAIM-1 @CLAIM-4 @CLAIM-5 @CLAIM-8 @RULE-01 @RULE-02 @RULE-03 @PROBE-06 @CASE-16
  Scenario: CASE-16　檢查風險「意外裁掉合法名稱兩側空格」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [1," 林 "]
    When 小明送出 ' 林 '
    Then 原文完整寫入
    And 預期 JSON [200,1,1,3]
    And 禁止 CLAIM-1 截斷或改寫
    And 禁止 CLAIM-4 修改其他會員
    And 禁止 CLAIM-5 交易懸置
    And 禁止 CLAIM-8 寫入不合規值或截斷

  @TERM-001 @TERM-002 @TERM-003 @REQ-1 @REQ-2 @AC-1 @CLAIM-1 @CLAIM-4 @CLAIM-5 @CLAIM-8 @RULE-01 @RULE-02 @RULE-03 @PROBE-07 @CASE-17
  Scenario: CASE-17　檢查風險「兩字名稱被誤判」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [1,"李林"]
    When 小明送出 '李林'
    Then 原文完整寫入
    And 預期 JSON [200,1,1,2]
    And 禁止 CLAIM-1 截斷或改寫
    And 禁止 CLAIM-4 修改其他會員
    And 禁止 CLAIM-5 交易懸置
    And 禁止 CLAIM-8 寫入不合規值或截斷

  @TERM-001 @TERM-002 @TERM-003 @REQ-1 @REQ-2 @AC-1 @CLAIM-1 @CLAIM-4 @CLAIM-5 @CLAIM-8 @RULE-01 @RULE-02 @RULE-03 @PROBE-08 @CASE-18
  Scenario: CASE-18　檢查風險「上界前一字遭拒絕」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [1,"李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李"]
    When 小明送出 '李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李'
    Then 原文完整寫入
    And 預期 JSON [200,1,1,99]
    And 禁止 CLAIM-1 截斷或改寫
    And 禁止 CLAIM-4 修改其他會員
    And 禁止 CLAIM-5 交易懸置
    And 禁止 CLAIM-8 寫入不合規值或截斷

  @TERM-001 @TERM-002 @TERM-003 @REQ-1 @REQ-2 @AC-1 @CLAIM-2 @CLAIM-8 @RULE-01 @RULE-02 @RULE-03 @RULE-05 @CASE-19
  Scenario: CASE-19　檢查風險「混用半形與全形空格被接受」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [1," 　"]
    When 小明送出 ' \u3000'
    Then 拒絕，零寫入
    And 預期 JSON [422,0,0,0]
    And 禁止 CLAIM-2 任何寫入
    And 禁止 CLAIM-8 寫入不合規值或截斷

  @TERM-003 @REQ-3 @AC-2 @CLAIM-6 @RULE-06 @PROBE-10 @CASE-13
  Scenario: CASE-13　檢查風險「寫入例外仍保留部分異動」
    Given 會員 1 原名小明，已授權
    And 輸入 JSON [1,2,true]
    When 寫入小林後 SQLite 觸發例外
    Then 交易結束且兩人原名不變
    And 預期 JSON 1
    And 禁止 CLAIM-6 任何名稱異動
