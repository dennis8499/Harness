# revision a3cc2bf9e0c27edc3d0c1dcf3b01c6edbc3f4a6d264afcb6e7bd36eca705fd03
Feature: 修正空決議清單造成的替代實測誤拒

  @REQ-1 @AC-1 @CLAIM-1 @RULE-01 @CASE-01
  Scenario: CASE-01　容許沒有移除決議的替代實測
    Given 決議為空陣列，具名測試、引文及封存的通過收據一致
    And 輸入 JSON [false,true,true]
    And 舊版觀測 JSON false
    When 審查有測試保護提示的工作
    Then 接受有效的替代證據
    And 預期 JSON true
    And 禁止 CLAIM-1 在查驗收據前以 decisions 不可空白 拒絕

  @REQ-2 @AC-2 @CLAIM-2 @RULE-02 @CASE-02
  Scenario: CASE-02　缺件仍然拒絕
    Given 空決議搭配缺少說明、錯測試、錯引文、失敗結果或缺少收據
    And 輸入 JSON [true,false,false]
    When 核對具名替代證據與收據
    Then 每種無效證據都遭拒
    And 預期 JSON false
    And 禁止 CLAIM-2 空決議讓無效證據過關

  @REQ-3 @AC-2 @CLAIM-3 @RULE-03 @CASE-03
  Scenario: CASE-03　移除仍須有核定
    Given 沒有決議或決議缺原始回答、引文或正確依據
    And 輸入 JSON [true,true,false]
    When 對照核定回答及 scope 決議
    Then 未核定或原話不符一律拒絕，正式對應的核定才可移除
    And 預期 JSON false
    And 禁止 CLAIM-3 跳過移除授權核對

  @REQ-4 @AC-2 @CLAIM-4 @RULE-04 @CASE-04
  Scenario: CASE-04　錯誤格式不能當成空清單
    Given 決議欄位遺失、空值、格式錯誤、缺少 ID 或編號重複
    And 輸入 JSON [false,false,true]
    When 在有測試保護提示時解析決議索引
    Then 拒絕不合法的決議資料，保留非空決議與通用必填檢查
    And 預期 JSON false
    And 禁止 CLAIM-4 把錯誤輸入視為合法空陣列
