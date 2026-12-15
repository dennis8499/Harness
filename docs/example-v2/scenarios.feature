# revision b9b4c28e9349459316440c1eeb2aa3158086cb71f61b9f5782b09a41d133e34d
Feature: 兩倉調撥

  @REQ-1 @REQ-2 @AC-1 @CASE-01
  Scenario: CASE-01　足額時全數移轉
    Given A 倉有 5 件庫存且 B 倉有 1 件
    And 輸入 JSON [5,1,3]
    When 申請調撥 3 件
    Then A 倉剩餘 2 件、B 倉有 4 件，合計仍為 6 件
    And 預期 JSON [2,4]

  @REQ-1 @REQ-2 @AC-1 @CASE-02
  Scenario: CASE-02　剛好足額時可清空來源倉
    Given A 倉有 3 件庫存且 B 倉有 1 件
    And 輸入 JSON [3,1,3]
    When 申請調撥 3 件
    Then A 倉剩餘 0 件、B 倉有 4 件，合計仍為 4 件
    And 預期 JSON [0,4]

  @REQ-1 @REQ-2 @AC-1 @CASE-03
  Scenario: CASE-03　不足時兩倉維持原值
    Given A 倉有 2 件庫存且 B 倉有 1 件
    And 輸入 JSON [2,1,3]
    When 申請調撥 3 件
    Then 拒絕整筆調撥，兩倉分別保留 2 件及 1 件
    And 預期 JSON [2,1]

  @REQ-1 @REQ-2 @AC-1 @CASE-04
  Scenario: CASE-04　目的倉為空仍可正常調撥
    Given A 倉有 3 件庫存且 B 倉為空
    And 輸入 JSON [3,0,3]
    When 申請由 A 倉調撥 3 件至 B 倉
    Then A 倉剩餘 0 件、B 倉有 3 件，兩倉合計仍為 3 件
    And 預期 JSON [0,3]

  @REQ-1 @REQ-2 @AC-1 @CASE-05
  Scenario: CASE-05　一件也能調撥
    Given A 倉有 5 件庫存且 B 倉有 1 件
    And 輸入 JSON [5,1,1]
    When 申請調撥 1 件
    Then A 倉剩餘 4 件、B 倉有 2 件，合計仍為 6 件
    And 預期 JSON [4,2]
