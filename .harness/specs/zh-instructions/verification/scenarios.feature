# revision b7d22d4d75eaa700122decf0844e8d252d5a1628ce98531469505f44bc5361de
Feature: 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令

  @REQ-1 @AC-1 @CLAIM-1 @RULE-01 @CASE-01
  Scenario: CASE-01　原始需求保留完整語句
    Given 本次直接輸入「請幫我透過 @harness 將中文指令語序辨識的問題也一起修正」
    And 輸入 JSON [false,true,false,true]
    And 舊版觀測 JSON false
    When 由 request.json 的直接輸入段落辨識指令
    Then 逐字回傳原話，保留原始來源，不允許傳入替代引文
    And 預期 JSON true
    And 禁止 CLAIM-1 漏判原始指令或改寫原句

  @REQ-2 @AC-1 @CLAIM-2 @RULE-02 @CASE-02
  Scenario: CASE-02　後續回覆與相同語序
    Given 上次回覆「請幫我透過 @harness 將額外發現的空決議清單問題也一起修正」及直接修正變體
    And 輸入 JSON [false,false,true,true]
    And 舊版觀測 JSON false
    When 由 reply 傳入完整原句，覆核將或把、問題、也一起或一併及修正動詞的順序
    Then 明確請求可辨識，保留原有空白、大小寫與句末標點
    And 預期 JSON true
    And 禁止 CLAIM-2 只接受一條固定字串或只支援一種來源

  @REQ-3 @AC-2 @CLAIM-3 @RULE-03 @CASE-03
  Scenario: CASE-03　保留意圖限制
    Given 相同語句帶有疑問、否定、討論、計畫書或暫緩限制
    And 輸入 JSON [true,true,true]
    When 檢查問題名稱、後續文字和整段原始語意
    Then 拒絕開工，保留原本的規劃終點
    And 預期 JSON false
    And 禁止 CLAIM-3 把問句、前置評估或否定文字當作直接開工指令

  @REQ-4 @AC-2 @CLAIM-4 @RULE-04 @CASE-04
  Scenario: CASE-04　隔離來源及標記
    Given 輸入有相近的技能名稱、路徑後綴、引文、行內程式碼、附件或不完整指令
    And 輸入 JSON [false,true,false]
    When 分別檢查正文與引用資料，核對完整技能標記和動詞
    Then 上述輸入不產生開工指示
    And 預期 JSON false
    And 禁止 CLAIM-4 借用附件、片段或其他技能的文字授權

  @REQ-5 @AC-2 @CLAIM-5 @RULE-05 @CASE-05
  Scenario: CASE-05　舊句型維持相容
    Given 先前直接要求「請幫我透過 @harness來修正這12個問題」及既有中英文開工語句
    And 輸入 JSON [true,true,false]
    When 逐句比對既有動詞在前的請求及不明確的反例
    Then 有效指令逐字保留，只有開始執行或詢問時仍拒絕
    And 預期 JSON true
    And 禁止 CLAIM-5 修正語序時改變既有指令的判斷

  @REQ-6 @AC-3 @CLAIM-6 @RULE-06 @CASE-06
  Scenario: CASE-06　拒絕舊捷徑誤收的規劃文字
    Given 直接輸入「請把計畫書中的問題修好」
    And 輸入 JSON [true,true,false]
    And 舊版觀測 JSON true
    When 從回覆讀取舊句型，覆核問題所在的文件與限制
    Then 不登錄計畫書修訂、評估或暫緩文字為實作指令
    And 預期 JSON false
    And 禁止 CLAIM-6 舊的請把修好捷徑略過意圖限制

  @REQ-7 @AC-3 @CLAIM-7 @RULE-07 @CASE-07
  Scenario: CASE-07　拒絕引用修正動詞的舊捷徑
    Given 使用者只是要求把「登入問題修好」列為待討論事項
    And 輸入 JSON [true,false,true]
    And 舊版觀測 JSON true
    When 檢查被引用的動詞與後續實際要求
    Then 拒絕把引號內的修好或用作範例的句段當成開工指令
    And 預期 JSON false
    And 禁止 CLAIM-7 從引文中取得開工授權
