# revision 9a26a7a67654352270d3dd95de41d076412f9edc2dc8ade5cfdeebd34be1015d
Feature: 會員資料維護

  @REQ-1 @REQ-2 @AC-1 @CLAIM-1 @CLAIM-4 @CLAIM-5 @CLAIM-8 @CASE-01
  Scenario: CASE-01　檢查風險「最短合法值被拒」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [1,1]
    When 小明送出 1 字
    Then 成功，寫入一次
    And 預期 JSON [200,1,1,1]

  @REQ-1 @REQ-2 @AC-1 @CLAIM-1 @CLAIM-4 @CLAIM-5 @CLAIM-8 @CASE-02
  Scenario: CASE-02　檢查風險「舊上界回歸」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [1,50]
    When 小明送出 50 字
    Then 成功，寫入一次
    And 預期 JSON [200,1,1,50]

  @REQ-1 @REQ-2 @AC-1 @CLAIM-1 @CLAIM-4 @CLAIM-5 @CLAIM-8 @CASE-03
  Scenario: CASE-03　檢查風險「仍受舊欄寬限制」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [1,51]
    When 小明送出 51 字
    Then 成功，完整保留 51 字
    And 預期 JSON [200,1,1,51]

  @REQ-1 @REQ-2 @AC-1 @CLAIM-1 @CLAIM-4 @CLAIM-5 @CLAIM-7 @CLAIM-8 @CASE-04
  Scenario: CASE-04　檢查風險「上界誤判」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [2,100]
    When 小美送出 100 字
    Then 成功，只有小美變為完整的 100 字名稱
    And 預期 JSON [200,1,2,100]

  @REQ-1 @REQ-2 @AC-1 @CLAIM-2 @CLAIM-8 @CASE-05
  Scenario: CASE-05　檢查風險「超長被截斷」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [1,101]
    When 小明送出 101 字
    Then 回傳 422，兩人名稱不變
    And 預期 JSON [422,0,0,0]

  @REQ-1 @REQ-2 @AC-1 @CLAIM-2 @CLAIM-8 @CASE-06
  Scenario: CASE-06　檢查風險「空字串被接受」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [1,0]
    When 小明送出空字串
    Then 回傳 422，兩人名稱不變
    And 預期 JSON [422,0,0,0]

  @REQ-2 @AC-1 @CLAIM-3 @CASE-07
  Scenario: CASE-07　檢查風險「拒絕仍寫入」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [0,51]
    When 未授權者送出 51 字
    Then 回傳 403，兩人名稱不變
    And 預期 JSON [403,0,0,0]

  @REQ-2 @AC-1 @CLAIM-2 @CASE-08
  Scenario: CASE-08　檢查風險「缺鍵被轉為字串」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [1,-1]
    When 小明送出空表單
    Then 回傳 422，兩人名稱均不變
    And 預期 JSON [422,0,0,0]

  @REQ-1 @REQ-2 @AC-1 @CLAIM-2 @CLAIM-8 @CASE-09
  Scenario: CASE-09　檢查風險「null 被接受」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [1,-2]
    When 小明送出 null
    Then 回傳 422，兩人名稱均不變
    And 預期 JSON [422,0,0,0]

  @REQ-2 @AC-1 @CLAIM-2 @CASE-10
  Scenario: CASE-10　檢查風險「整數被轉為字串」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [1,-3]
    When 小明送出整數 42
    Then 回傳 422，兩人名稱均不變
    And 預期 JSON [422,0,0,0]

  @REQ-2 @AC-1 @CLAIM-3 @CASE-11
  Scenario: CASE-11　檢查風險「先檢查空值」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [0,0]
    When 無權限且送出空字串
    Then 回傳 403，兩人名稱均不變
    And 預期 JSON [403,0,0,0]

  @REQ-2 @AC-1 @CLAIM-3 @CASE-12
  Scenario: CASE-12　檢查風險「權限檢查被長度錯誤蓋過」
    Given 會員 1 為小明，會員 2 為小美
    And 輸入 JSON [0,101]
    When 無權限且送出 101 字
    Then 回傳 403，兩人名稱均不變
    And 預期 JSON [403,0,0,0]

  @REQ-3 @AC-2 @CLAIM-6 @CASE-13
  Scenario: CASE-13　檢查風險「寫入例外仍保留部分異動」
    Given 會員 1 原名小明，已授權
    And 輸入 JSON [1,2,true]
    When 寫入小林後 SQLite 觸發例外
    Then 交易結束且兩人原名不變
    And 預期 JSON 1
