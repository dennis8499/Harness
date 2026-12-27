# revision cf37d5ca7a89594ed148e2a64a1cd5bd30cd5db990c542d03f4200000768eb7c
Feature: 修正 Harness 複合指令判定與追溯輸出

  @REQ-1 @AC-1 @CLAIM-1 @RULE-1 @CASE-01
  Scenario: CASE-01　核准尚未取得
    Given 修正指令後附未經主管核准不能開工、尚未獲得批准等條件
    And 輸入 JSON [true,true,false]
    And 舊版觀測 JSON true
    When 檢查整句及末段的限制
    Then 拒絕登錄
    And 預期 JSON false
    And 禁止 CLAIM-1 把待核准視為已同意

  @REQ-2 @AC-1 @CLAIM-2 @RULE-2 @CASE-02
  Scenario: CASE-02　既有明確指令
    Given 請依照這版計畫逐項實作或依照需求直接開始實作
    And 輸入 JSON [true,false,true]
    And 舊版觀測 JSON false
    When 比對有順序和動作的指示
    Then 逐字保留明確開工原文
    And 預期 JSON true
    And 禁止 CLAIM-2 誤拒原本可執行的指令

  @REQ-3 @AC-1 @CLAIM-3 @RULE-3 @CASE-03
  Scenario: CASE-03　先審查再修正
    Given 同一指令先審查專案，再透過 @skills/harness/ 來修正
    And 輸入 JSON [true,false,true]
    And 舊版觀測 JSON false
    When 以 request.json 的原始文字辨識指令
    Then 辨識明確修正並回傳完整原話
    And 預期 JSON true
    And 禁止 CLAIM-3 只取修正片段而遺失前後文

  @REQ-5 @AC-2 @CLAIM-5 @RULE-5 @CASE-05
  Scenario: CASE-05　Markdown 摘要
    Given 新工作尚未發布計畫，同用 trace --compact --format markdown
    And 輸入 JSON [true,true,false]
    And 舊版觀測 JSON true
    When 讀取結束碼、標題與待辦
    Then 結束碼為零並顯示尚未發布計畫，略去完整差異表
    And 預期 JSON false
    And 禁止 CLAIM-5 先套用 JSON 篩選而造成 KeyError

  @REQ-6 @AC-2 @CLAIM-6 @RULE-6 @CASE-06
  Scenario: CASE-06　指定單段差異
    Given trace --change CHANGE-1 及 --compact 同用
    And 輸入 JSON [true,false,true]
    And 舊版觀測 JSON true
    When 比對已核准顯示的單段資料與實際輸出
    Then 保留代號、位置及前後兩段文字
    And 預期 JSON false
    And 禁止 CLAIM-6 將指定的差異靜默刪去

  @REQ-4 @AC-3 @CLAIM-4 @RULE-4 @CASE-04
  Scenario: CASE-04　保留計畫與暫緩
    Given 只有審查、規劃、問句、錯誤技能名稱，或引用的動詞
    And 輸入 JSON [true,true]
    When 核對拒絕結果，再對照直接要求實作核准流程
    Then 受限原文不登錄，直接指令照常登錄
    And 預期 JSON false
    And 禁止 CLAIM-4 將示例或計畫誤作開工指示

  @REQ-7 @AC-3 @CLAIM-7 @RULE-7 @CASE-07
  Scenario: CASE-07　一般 JSON 摘要
    Given 查詢有七筆缺口的追溯摘要
    And 輸入 JSON [true,false]
    When 比對摘要筆數與完整集合
    Then 總數保留七，明細只列前五筆
    And 預期 JSON true
    And 禁止 CLAIM-7 一般摘要改為輸出全部差異
