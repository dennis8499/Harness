# revision 9be88c943eaa660ff43ca86e7bb50aa2ad80f73509fa248487c73cf4c5bcefbb
Feature: 修正十二項授權與驗證證據錯誤

  @REQ-1 @AC-1 @CLAIM-1 @RULE-01 @CASE-01
  Scenario: CASE-01　拒絕名詞化的實作討論
    Given 使用者說「請針對需求實作方式提出三點建議」或要求詳細討論
    And 輸入 JSON [true,true,false]
    And 舊版觀測 JSON true
    When 解析授權原文
    Then 拒絕開工，明確透過 @harness 來修正的指令仍可接受
    And 預期 JSON false
    And 禁止 CLAIM-1 討論被誤作指示

  @REQ-2 @AC-2 @CLAIM-2 @RULE-02 @CASE-02
  Scenario: CASE-02　記住失敗的人工檢查
    Given TEST-UI 曾失敗，CASE-UI 改為 CASE-NEW
    And 輸入 JSON [true,false,false]
    And 舊版觀測 JSON true
    When 重新計算人工排除
    Then 同一檢查或既有案例仍須實測，新項目可獨立判定
    And 預期 JSON false
    And 禁止 CLAIM-2 改名後放行

  @REQ-3 @AC-2 @CLAIM-3 @RULE-03 @CASE-03
  Scenario: CASE-03　保留未結反例
    Given 費用 99 實測 8，暫緩後只留輸入 0
    And 輸入 JSON [true,false,false]
    And 舊版觀測 JSON true
    When 續跑原檢查
    Then 未重驗不得完成，重測原輸入符合才可完成
    And 預期 JSON false
    And 禁止 CLAIM-3 縮減樣本後誤結案

  @REQ-4 @AC-3 @CLAIM-4 @RULE-04 @CASE-04
  Scenario: CASE-04　原生模組相依失效
    Given fee.mjs 匯入 rates.mjs 的 RATE，1 改為 2
    And 輸入 JSON [true,false,true]
    And 舊版觀測 JSON true
    When 同一輸入 5 重新驗證
    Then 結果由 6 變 7，兩次快取鍵必須不同
    And 預期 JSON false
    And 禁止 CLAIM-4 重用舊費率

  @REQ-6 @AC-3 @CLAIM-6 @RULE-06 @CASE-06
  Scenario: CASE-06　重新取樣文件限制
    Given README 的 name 上限從 42 更新為 67
    And 輸入 JSON [true,true,false]
    And 舊版觀測 JSON true
    When 執行兩輪增量掃描
    Then 前輪含 41、42、43，後輪含 66、67、68
    And 預期 JSON false
    And 禁止 CLAIM-6 沿用舊長度

  @REQ-5 @AC-4 @CLAIM-5 @RULE-05 @CASE-05
  Scenario: CASE-05　只追蹤斷言採用的結果
    Given total 丟棄 fee(n) 並回傳常數
    And 輸入 JSON [true,false,true]
    And 舊版觀測 JSON true
    When 斷言 total(5) 等於 1
    Then fee 為 NO_TEST，直接回傳才傳遞證據
    And 預期 JSON false
    And 禁止 CLAIM-5 無關斷言被計入

  @REQ-8 @AC-4 @CLAIM-8 @RULE-08 @CASE-08
  Scenario: CASE-08　辨認跨行及捕捉例外的斷言
    Given 斷言呼叫跨行或用 assertRaises 區塊
    And 輸入 JSON [true,true,false]
    And 舊版觀測 JSON false
    When 執行 Python 測試並追蹤結果
    Then 跨行可偵測變異，捕捉的來源例外可採信，無關呼叫不採信
    And 預期 JSON true
    And 禁止 CLAIM-8 漏失實際證據

  @REQ-7 @AC-5 @CLAIM-7 @RULE-07 @CASE-07
  Scenario: CASE-07　離線查驗 C# 方法收據
    Given 兩個方法有相同斷言，已定位第二個方法
    And 輸入 JSON [true,false,false]
    And 舊版觀測 JSON false
    When 無解析器時查驗相同檔案的收據
    Then 接受同版收據，行號、檔案或測試變動仍拒絕
    And 預期 JSON true
    And 禁止 CLAIM-7 查驗依賴本機解析器

  @REQ-9 @AC-5 @CLAIM-9 @RULE-09 @CASE-09
  Scenario: CASE-09　保留明示的關鍵字建構值
    Given 僅用 constructor_kwargs 指定 tax=2
    And 輸入 JSON [true,false,false]
    And 舊版觀測 JSON false
    When 以兩種建構子計算 4 加稅額
    Then 兩種皆回傳 6，無自動位置參數衝突
    And 預期 JSON true
    And 禁止 CLAIM-9 略過或重複傳值

  @REQ-10 @AC-5 @CLAIM-10 @RULE-10 @CASE-10
  Scenario: CASE-10　按有效參數重播
    Given 案例 5 加 2 只有多了空白建構關鍵字集合
    And 輸入 JSON [true,false,false]
    And 舊版觀測 JSON false
    When 重播原核准輸入
    Then 等效設定 MATCH，實質修改或不同輸入仍未驗證
    And 預期 JSON true
    And 禁止 CLAIM-10 等效設定被拒絕

  @REQ-11 @AC-5 @CLAIM-11 @RULE-11 @CASE-11
  Scenario: CASE-11　前後快照採用一致編碼
    Given 日期 2026-11-01 由替身建立
    And 輸入 JSON [true,false,false]
    And 舊版觀測 JSON false
    When 呼叫無修改的函式
    Then 前後均為相同 ISO 日期字串
    And 預期 JSON true
    And 禁止 CLAIM-11 回報不存在的變更

  @REQ-12 @AC-5 @CLAIM-12 @RULE-12 @CASE-12
  Scenario: CASE-12　保留同次呼叫的目錄識別
    Given 建構子建立 src，item.txt 內含 test
    And 輸入 JSON [true,false,false]
    And 舊版觀測 JSON false
    When 用 src 引用檔案並回傳路徑
    Then 確認父目錄、文字及相對路徑，拒絕未知根目錄
    And 預期 JSON true
    And 禁止 CLAIM-12 綁定時遺失根目錄

  @REQ-13 @AC-6 @CLAIM-13 @RULE-13 @CASE-13
  Scenario: CASE-13　既有明確指令
    Given 使用者直接要求「請開始實作」
    And 輸入 JSON [true,false,false]
    When 核對授權與討論的差異
    Then 明確指令及成本估算功能可開工，提出建議不可開工
    And 預期 JSON true
    And 禁止 CLAIM-13 擴大拒絕範圍
