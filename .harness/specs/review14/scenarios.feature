# revision 83cf2cd73a83bf0041f85034843a3e04c5c63613994220942e4e9f277f27017d
Feature: 修正開工授權、改前基準和驗證證據的十四項誤判

  @REQ-1 @AC-1 @CLAIM-1 @RULE-01 @CASE-01
  Scenario: CASE-01　等待核准或禁止開工
    Given 透過 @harness 來修正登入問題，先等主管核准或禁止開工
    And 輸入 JSON [true,true,false,false]
    And 舊版觀測 JSON true
    When 檢查完整原話
    Then 拒絕登錄實作授權
    And 預期 JSON false
    And 禁止 CLAIM-1 把有條件的請求當成授權

  @REQ-2 @AC-1 @CLAIM-2 @RULE-02 @CASE-02
  Scenario: CASE-02　要求文件
    Given 針對需求實作方式寫一份計畫或把修正方法列成計畫
    And 輸入 JSON [true,false,true,false]
    And 舊版觀測 JSON true
    When 辨認交付目的
    Then 停在規劃，拒絕開工
    And 預期 JSON false
    And 禁止 CLAIM-2 從名詞片語截取動作

  @REQ-13 @AC-1 @CLAIM-13 @RULE-13 @CASE-13
  Scenario: CASE-13　修飾詞相容
    Given 請依照規格立即實作、繼續實作或依照計畫完成實作
    And 輸入 JSON [true,false,false,true]
    And 舊版觀測 JSON false
    When 比對動詞與前置條件
    Then 明確指令可登錄，帶先確認仍拒絕
    And 預期 JSON true
    And 禁止 CLAIM-13 誤拒明確指示

  @REQ-3 @AC-2 @CLAIM-3 @RULE-03 @CASE-03
  Scenario: CASE-03　原反例消失
    Given 已確認輸入 99 實得 8 且預期 99，尚未核准或只記錄受阻，後續僅測 0
    And 輸入 JSON [true,false,true]
    And 舊版觀測 JSON true
    When 重算原範圍
    Then 保留原批次，原輸入與預期實測相符後才能解除
    And 預期 JSON false
    And 禁止 CLAIM-3 漏驗卻宣告完成

  @REQ-8 @AC-2 @CLAIM-8 @RULE-08 @CASE-08
  Scenario: CASE-08　介面重新對應
    Given 同名定向檢查從 fee 改指 shipping
    And 輸入 JSON [false,true,true]
    And 舊版觀測 JSON true
    When 依核准反例重驗
    Then 標為未驗證，禁止呼叫錯誤的轉接程式
    And 預期 JSON false
    And 禁止 CLAIM-8 新目標替舊函式取得通過

  @REQ-4 @AC-3 @CLAIM-4 @RULE-04 @CASE-04
  Scenario: CASE-04　舊檔已移除
    Given 移除設計列明的 old.py，僅建立預審骨架
    And 輸入 JSON [true,true]
    And 舊版觀測 JSON true
    When 嘗試登錄 baseline 及 red
    Then 拒絕兩者並列明舊檔
    And 預期 JSON false
    And 禁止 CLAIM-4 將改後行為當成初始基準

  @REQ-5 @AC-4 @CLAIM-5 @RULE-05 @CASE-05
  Scenario: CASE-05　執行中缺件
    Given 輸入 1 才載入缺少的模組，輸入 0 正常
    And 輸入 JSON [true,false,true]
    And 舊版觀測 JSON true
    When 以同一批次跑兩個輸入
    Then 缺件只列未驗證，正常樣本照常比對
    And 預期 JSON false
    And 禁止 CLAIM-5 把環境問題判為產品差異

  @REQ-6 @AC-4 @CLAIM-6 @RULE-06 @CASE-06
  Scenario: CASE-06　回傳值無法編碼
    Given Java 回傳 Map 或 C# 回傳 Type
    And 輸入 JSON [true,true,false]
    And 舊版觀測 JSON true
    When 使用原生執行器編碼
    Then 兩個驅動都回報 encode，不能確認業務差異
    And 預期 JSON false
    And 禁止 CLAIM-6 把編碼錯誤當業務例外

  @REQ-10 @AC-4 @CLAIM-10 @RULE-10 @CASE-10
  Scenario: CASE-10　間接觀測不完整
    Given 直接呼叫符合空呼叫次數，間接呼叫只記錄參數與回傳
    And 輸入 JSON [false,true,true]
    And 舊版觀測 JSON true
    When 比較含副作用及純回傳兩種規則
    Then 間接呼叫略過缺副作用的規則，純回傳仍核對
    And 預期 JSON false
    And 禁止 CLAIM-10 憑缺失欄位建立假差異

  @REQ-7 @AC-5 @CLAIM-7 @RULE-07 @CASE-07
  Scenario: CASE-07　內層回傳值未用
    Given total 暫存 fee 結果卻回傳常數 1
    And 輸入 JSON [true,false,true]
    And 舊版觀測 JSON true
    When 核對斷言歸屬
    Then 只有 total 得分，改為回傳該變數才連到 fee
    And 預期 JSON false
    And 禁止 CLAIM-7 將無關呼叫算成測試

  @REQ-14 @AC-5 @CLAIM-14 @RULE-14 @CASE-14
  Scenario: CASE-14　同行多次賦值
    Given 同一行先後賦值給 unused 與 amount，只斷言 amount
    And 輸入 JSON [true,false,true]
    And 舊版觀測 JSON true
    When 交換順序查斷言歸屬
    Then 兩種順序都只認列 total
    And 預期 JSON false
    And 禁止 CLAIM-14 同一行的另一函式取得斷言

  @REQ-9 @AC-6 @CLAIM-9 @RULE-09 @CASE-09
  Scenario: CASE-09　升級暫緩反例
    Given 2.3.0 的直接呼叫曾暫緩，原始報告和同一輸入正確結果均可用
    And 輸入 JSON [true,true,false]
    And 舊版觀測 JSON false
    When 以原始紀錄還原呼叫後核對
    Then 相同條件下可解除，缺樣本仍保留
    And 預期 JSON true
    And 禁止 CLAIM-9 可復原的暫緩項永遠不能結束

  @REQ-11 @AC-6 @CLAIM-11 @RULE-11 @CASE-11
  Scenario: CASE-11　建構參數覆寫
    Given 個別輸入傳 tax=2 與位置引數 4，建構子可用位置或僅用關鍵字
    And 輸入 JSON [true,false,true]
    And 舊版觀測 JSON false
    When 執行替身案例並查排程
    Then 結果為 6，僅關鍵字的案例也能排程
    And 預期 JSON true
    And 禁止 CLAIM-11 自動推導重複傳參或略過有效案例

  @REQ-12 @AC-6 @CLAIM-12 @RULE-12 @CASE-12
  Scenario: CASE-12　測試支援相依
    Given 產品從 tests 匯入 helpers，helpers 以相對路徑匯入 rates
    And 輸入 JSON [true,false,false]
    And 舊版觀測 JSON false
    When 建立隔離副本執行 4 加 2
    Then 收集初始化、helpers 和 rates，結果為 6，排除無關測試
    And 預期 JSON true
    And 禁止 CLAIM-12 缺少合法相依或載入無關檔案

  @REQ-15 @AC-7 @CLAIM-15 @RULE-15 @CASE-15
  Scenario: CASE-15　直接指令保留
    Given 本次直接要求修正十四個問題或實作核准流程
    And 輸入 JSON [true,false,false]
    When 比對明確動作與問句
    Then 保留授權，問句仍須拒絕
    And 預期 JSON true
    And 禁止 CLAIM-15 擴大拒絕範圍
