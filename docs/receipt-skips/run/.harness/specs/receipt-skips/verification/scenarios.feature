# revision d37be2790abca35458928e3bd9ff3f64f4fe825d2d7ab827eb2bd23ffce32f52
Feature: 逐批核對 Harness 收據裡的跳過測試

  @REQ-1 @AC-1 @CLAIM-1 @RULE-1 @PROBE-1 @CASE-01
  Scenario: CASE-01　清空兩批跳過清單
    Given 兩筆真實跳過仍在紀錄中
    And 輸入 JSON [0,2,2,2,0]
    And 舊版觀測 JSON 0
    When 將各批 skipped 設為空陣列後執行 --automated 查驗
    Then 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS
    And 預期 JSON 2
    And 禁止 CLAIM-1 將不符的批次認為通過或印出成功合計

  @REQ-1 @AC-1 @CLAIM-1 @RULE-1 @PROBE-2 @CASE-02
  Scenario: CASE-02　同數量互換清單
    Given 兩批各跳過不同測試
    And 輸入 JSON [2,2,2,2,0]
    And 舊版觀測 JSON 0
    When 交換第二與第三批的清單後執行 --automated 查驗
    Then 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS
    And 預期 JSON 2
    And 禁止 CLAIM-1 將不符的批次認為通過或印出成功合計

  @REQ-1 @AC-1 @CLAIM-1 @RULE-1 @PROBE-3 @CASE-03
  Scenario: CASE-03　結尾漏報
    Given 第二批明細和清單各有一筆
    And 輸入 JSON [2,2,1,0,1]
    And 舊版觀測 JSON 0
    When 只把該批結尾改為 OK後執行 --automated 查驗
    Then 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS
    And 預期 JSON 2
    And 禁止 CLAIM-1 將不符的批次認為通過或印出成功合計

  @REQ-1 @AC-1 @CLAIM-1 @RULE-1 @PROBE-4 @CASE-04
  Scenario: CASE-04　原始明細漏列
    Given 第二批保留跳過統計與清單
    And 輸入 JSON [2,1,2,1,1]
    And 舊版觀測 JSON 0
    When 只將該批跳過明細改成 ok後執行 --automated 查驗
    Then 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS
    And 預期 JSON 2
    And 禁止 CLAIM-1 將不符的批次認為通過或印出成功合計

  @REQ-1 @AC-1 @CLAIM-1 @RULE-1 @PROBE-6 @CASE-07
  Scenario: CASE-07　兩批結尾數字互相抵銷
    Given 第二與第三批各有一筆跳過，清單和原始明細都保留
    And 輸入 JSON [2,2,2,0,2]
    And 舊版觀測 JSON 0
    When 將兩批結尾由 1、1 改成 0、2，再用 --automated 送驗
    Then 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS
    And 預期 JSON 2
    And 禁止 CLAIM-1 將不符的批次認為通過或印出成功合計

  @REQ-1 @AC-1 @CLAIM-1 @RULE-1 @PROBE-7 @CASE-08
  Scenario: CASE-08　只改理由
    Given 第二批原始行仍標示 POSIX permissions
    And 輸入 JSON [2,2,2,1,0]
    And 舊版觀測 JSON 0
    When 只把清單的理由改為 changed reason再送驗
    Then 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS
    And 預期 JSON 2
    And 禁止 CLAIM-1 將不符的批次認為通過或印出成功合計

  @REQ-1 @AC-1 @CLAIM-1 @RULE-1 @PROBE-8 @CASE-09
  Scenario: CASE-09　同批清單順序反轉
    Given 同批兩筆的原始行和結尾正確
    And 輸入 JSON [3,3,3,1,0]
    And 舊版觀測 JSON 0
    When 只反轉 CASE-10 中的兩筆清單再送驗
    Then 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS
    And 預期 JSON 2
    And 禁止 CLAIM-1 將不符的批次認為通過或印出成功合計

  @REQ-2 @AC-2 @CLAIM-2 @RULE-2 @PROBE-1 @PROBE-2 @PROBE-3 @PROBE-4 @PROBE-5 @PROBE-6 @PROBE-7 @CASE-05
  Scenario: CASE-05　原始收據
    Given 五批原始收據完全一致
    And 輸入 JSON [367,2]
    When 不做改動後執行 --automated 查驗
    Then 退出 0，顯示 365 通過及 2 跳過
    And 預期 JSON [365,2]
    And 禁止 CLAIM-2 誤拒合規資料或誤算跳過

  @REQ-2 @AC-2 @CLAIM-2 @RULE-2 @PROBE-5 @CASE-06
  Scenario: CASE-06　零跳過控制組
    Given 從原始資料複製五批
    And 輸入 JSON [367,0]
    When 在副本把兩筆跳過一起改成 ok 並同步清單及結尾後執行 --automated 查驗
    Then 退出 0，顯示 367 通過及 0 跳過
    And 預期 JSON [367,0]
    And 禁止 CLAIM-2 誤拒合規資料或誤算跳過

  @REQ-2 @AC-2 @CLAIM-2 @RULE-2 @PROBE-8 @CASE-10
  Scenario: CASE-10　同批兩筆跳過的對照組
    Given 第二批原本有一筆跳過
    And 輸入 JSON [367,3]
    When 在副本把同批首筆成功改為跳過並依序更新清單與結尾後送驗
    Then 退出 0，顯示 364 通過及 3 跳過
    And 預期 JSON [364,3]
    And 禁止 CLAIM-2 誤拒合規資料或誤算跳過
