<!-- harness-v7 d928852105584295613005548d26b81e637873f6dbe048ac26749de71a73d5a1 -->
# review12｜雙向一致性報告

**COMPLETE** · retrospective　此份快照只適用於下列版本。即時結果請執行 trace。

計畫版本 9be88c943eaa660ff43ca86e7bb50aa2ad80f73509fa248487c73cf4c5bcefbb

產品版本 ee2e86861db756e5a279984effbf2de1a6351da9ec0dbc7af15da7c5c0280041

[開發計畫](PLAN.md) · [驗收情境](scenarios.json)

- [計畫審查](reviews/cc3c510c887632c45deabc41f263c2629e428f1aeb6b081450f1dfa587ec93cd.json)　independent PASS　
- [實作審查](reviews/a3d5d2aa4d8032e3cf5e173007c0d37e7f7cbace7906ceb6c2ce1b0f36eebb9c.json)　independent PASS　

| 項目 | 完成 | 必要 |
|---|---:|---:|
| 原話審查 | 1 | 1 |
| 實作審查 | 13 | 13 |
| 差異反查 | 58 | 58 |
| 承諾實證 | 13 | 13 |
| 產品反例 | 5 | 5 |
| 代表情境與 C1～C3 | 4 | 4 |
| C4 元件與直接相依 | 8 | 8 |
| 執行期觀測 | 0 | 0 |
| 詞彙核定 | 0 | 0 |
| 決議回歸 | 0 | 0 |

## 待處理事項

無未結項目

## C4 程式碼與實測對照

箭頭標示已核對的入口或直接相依。靜態關係的測試證明可觀察的行為，動態關係另附執行期依據。

### CMP-1　工作關卡

~~~mermaid
flowchart LR
  n0["專案維護者"]
  subgraph scope["工作關卡"]
    n1["BE-1 · implementation_instruction"]
    n2["BE-2 · remaining"]
    n3["BE-6 · anchors"]
  end
  n0 -->|"LINK-1"| n1
~~~

**BE-1 · implementation_instruction**　app/skills/harness/scripts/intake.py L305

workflow.py 第 516 行將來源和原話交給 implementation_instruction。檢查完整技能修飾詞、動作與後段規劃語意後才回傳原文，保留原附件及暫緩限制。

承諾　CLAIM-1、CLAIM-13
差異　CHANGE-9270b9b7cfa7f00c3ab65068、CHANGE-5384a26d5df81247b1013c93、CHANGE-9746623a7a6532e7dee227ac

**BE-2 · remaining**　app/skills/harness/scripts/scope.py L37

workflow.py 第 646 行把可豁免項及完整歷程交給 remaining。用 archived 取得各版計畫及人工結果，從檢查、案例與承諾所屬驗收追回應重測的項目。

承諾　CLAIM-2
差異　CHANGE-a6ae322601eca348de7201d9、CHANGE-5dcdb3a060b8783594a034e3

**BE-6 · anchors**　app/skills/harness/scripts/challenges.py L67

measure 經 anchors 首次定位方法，delivery 查驗時改走 confirm 的 saved 路徑。對原始檔、引文位置、方法、測試與承諾重算後核對整筆收據。

承諾　CLAIM-7
差異　CHANGE-95eb3504061a346abff6fa29、CHANGE-99163186d3fb1ee8686688d8、CHANGE-f03c4a2ccb7e7544ec7e87c0、CHANGE-7cd14e92126d82cd946bb737

| 關係 | 入口或呼叫位置 | 審查判斷 | 案例與依據 | 實測收據 |
| --- | --- | --- | --- | --- |
| LINK-1 | BE-1 L305 | 維護者的原話由授權命令交給此入口。test_planning 直接核對提建議及實際修正兩種輸入，收據顯示拒絕邊界成立。 | CLAIM-1 · CASE-01 · 原始碼審查與具名測試 | [TEST-1](evidence/bc775646bc8679eb671560cfb8b04489200ccdabd93bdf94d288eeb0d7b6e86a.json) · test_evidence_gate.GateEvidence.test_planning |

### CMP-2　迭代驗證與增量取樣

~~~mermaid
flowchart LR
  n0["專案維護者"]
  subgraph scope["迭代驗證與增量取樣"]
    n1["BE-3 · plan_cycle"]
    n2["BE-4 · fingerprint"]
  end
  n0 -->|"LINK-2"| n1
~~~

**BE-3 · plan_cycle**　app/skills/verify-code-logic/scripts/workflow_cycle.py L118

command 第 617 行呼叫 plan_cycle。先用 batches 取得本輪差異，再用 matched 查核未重現的暫緩反例。未解決就把原群組留給 approve 並阻止 complete。

承諾　CLAIM-3
差異　CHANGE-c330e8a08d7fe4f3899d0994、CHANGE-18c6a43bf92c3f998bc28145、CHANGE-2acd45004fdea147f807091e、CHANGE-a2c5fbcf325216c42a96be27

**BE-4 · fingerprint**　app/skills/verify-code-logic/scripts/complete.py L145

init_db 第 231 行在 reuse 前取得 fingerprint。相依清單涵蓋 JS 產品檔及可達函式之取樣設定，故不同費率或文件邊界不會命中原樣本。

承諾　CLAIM-4、CLAIM-6
差異　CHANGE-65d3bfa9f7cac786cd19db99、CHANGE-862eb182b4fb5bf118ba14b9、CHANGE-6ab85edd854a916dc3d27d6b、CHANGE-805c68f978a01341d4a1e337

| 關係 | 入口或呼叫位置 | 審查判斷 | 案例與依據 | 實測收據 |
| --- | --- | --- | --- | --- |
| LINK-2 | BE-3 L118 | 維護者續跑迭代時由 command 送入當輪檔案及歷史決議。test_deferred 在該入口核對保留舊群組與正確重驗後解除的兩條路徑。 | CLAIM-3 · CASE-03 · 原始碼審查與具名測試 | [TEST-2](evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json) · test_evidence_flow.EvidenceFlow.test_deferred |

### CMP-3　測試證據

~~~mermaid
flowchart LR
  n0["專案維護者"]
  subgraph scope["測試證據"]
    n1["BE-5 · assertion_locals"]
  end
  n0 -->|"LINK-3"| n1
~~~

**BE-5 · assertion_locals**　app/skills/verify-code-logic/scripts/mutants.py L35

suite 第 309 行將 assertion_locals 建立的欄位範圍寫入測試副本。Observed 追蹤有效運算元、例外堆疊與丟棄指令，measure 只從成功測試的證據選擇變異驗證對象。

承諾　CLAIM-5、CLAIM-8
差異　CHANGE-4bc15e8fe9db70694a452383、CHANGE-91014249d1506070f683ee71、CHANGE-03ddd4cfc0e25944e733eb84、CHANGE-00c943c5a58a6bbf39909945、CHANGE-b97ff9689569d1130e144604、CHANGE-3d33697c547c4cb9ab364773、CHANGE-00b0c8ef9d89e6fbe7338171、CHANGE-9f4aeb3a3101d2d11d8f36a3、CHANGE-0dffe749e9399d1e467fad0c、CHANGE-d3c7b060d6d5bbc7a5446481、CHANGE-f32b8828cf95177eadf5e6e6、CHANGE-93597165799622a24a2771e7

| 關係 | 入口或呼叫位置 | 審查判斷 | 案例與依據 | 實測收據 |
| --- | --- | --- | --- | --- |
| LINK-3 | BE-5 L35 | 維護者執行測試掃描，suite 對 Python 測試呼叫此分析函式。test_spanning 的最終追蹤結果能區分跨行實參、訊息和真正的例外來源。 | CLAIM-8 · CASE-08 · 原始碼審查與具名測試 | [TEST-2](evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json) · test_evidence_flow.EvidenceFlow.test_spanning |

### CMP-4　替身與執行觀測

~~~mermaid
flowchart LR
  n0["專案維護者"]
  subgraph scope["替身與執行觀測"]
    n1["BE-7 · discover"]
    n2["BE-8 · direct"]
    n3["BE-9 · reset"]
  end
  n0 -->|"LINK-4"| n2
~~~

**BE-7 · discover**　app/skills/verify-code-logic/scripts/contracts.py L218

discover 先檢查 fixtures 欄位，再以明示建構資訊調整 direct、constructor 和 constructor_kwargs。executor.python_config 將其送往驅動程式實際建立物件。

承諾　CLAIM-9
差異　CHANGE-0cf3670bd2fed7271185579d

**BE-8 · direct**　app/skills/verify-code-logic/scripts/targeted.py L142

verify 遇到直接執行的反例時交由 direct。replay_variant 選擇等效設定，兩次 run_cases 後再比對原核准斷言，缺少有效繫結則停止該例。

承諾　CLAIM-10
差異　CHANGE-bab60f8bf85aceec94582f1c、CHANGE-a4719456649dda5d73141b7d

**BE-9 · reset**　app/skills/verify-code-logic/scripts/native/driver.py L359

驅動迴圈分別在進入案例及完成建構後執行 reset，只清掉追蹤資料。目錄索引每例初始化一次，實體參數在綁定後與呼叫後各以 compact 取值。

承諾　CLAIM-11、CLAIM-12
差異　CHANGE-b9e1481c66fa7105ac5688bb、CHANGE-3a00650418baf48b955d869b、CHANGE-46eb035f9f2e34e662a58e33、CHANGE-12b798af927d5870c62b4f44、CHANGE-80ebbf4ed38b18a49fa8c537

| 關係 | 入口或呼叫位置 | 審查判斷 | 案例與依據 | 實測收據 |
| --- | --- | --- | --- | --- |
| LINK-4 | BE-8 L142 | 維護者重驗已核准的呼叫時，由 direct 使用原參數和等效分派鍵。test_variant 直接檢查同等空欄位及不同輸入的結果。 | CLAIM-10 · CASE-10 · 原始碼審查與具名測試 | [TEST-2](evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json) · test_evidence_flow.EvidenceFlow.test_variant |


## 使用者功能地圖

| 功能與 CASE | 前提與使用者操作 | 預期結果 | 本版觀測 | 檢查收據 | 需求與承諾 |
|---|---|---|---|---|---|
| 修正十二項授權與驗證證據錯誤 · CASE-01 | 使用者說「請針對需求實作方式提出三點建議」或要求詳細討論 → 解析授權原文 | 拒絕開工，明確透過 @harness 來修正的指令仍可接受 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/bc775646bc8679eb671560cfb8b04489200ccdabd93bdf94d288eeb0d7b6e86a.json) | REQ-1、AC-1、CLAIM-1 |
| 修正十二項授權與驗證證據錯誤 · CASE-02 | TEST-UI 曾失敗，CASE-UI 改為 CASE-NEW → 重新計算人工排除 | 同一檢查或既有案例仍須實測，新項目可獨立判定 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/bc775646bc8679eb671560cfb8b04489200ccdabd93bdf94d288eeb0d7b6e86a.json) | REQ-2、AC-2、CLAIM-2 |
| 修正十二項授權與驗證證據錯誤 · CASE-03 | 費用 99 實測 8，暫緩後只留輸入 0 → 續跑原檢查 | 未重驗不得完成，重測原輸入符合才可完成 | 具名測試通過 1/1，未指定讀值 | [TEST-2 PASS](evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json) | REQ-3、AC-2、CLAIM-3 |
| 修正十二項授權與驗證證據錯誤 · CASE-04 | fee.mjs 匯入 rates.mjs 的 RATE，1 改為 2 → 同一輸入 5 重新驗證 | 結果由 6 變 7，兩次快取鍵必須不同 | 具名測試通過 1/1，未指定讀值 | [TEST-2 PASS](evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json) | REQ-4、AC-3、CLAIM-4 |
| 修正十二項授權與驗證證據錯誤 · CASE-06 | README 的 name 上限從 42 更新為 67 → 執行兩輪增量掃描 | 前輪含 41、42、43，後輪含 66、67、68 | 具名測試通過 1/1，未指定讀值 | [TEST-2 PASS](evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json) | REQ-6、AC-3、CLAIM-6 |
| 修正十二項授權與驗證證據錯誤 · CASE-05 | total 丟棄 fee(n) 並回傳常數 → 斷言 total(5) 等於 1 | fee 為 NO_TEST，直接回傳才傳遞證據 | 具名測試通過 1/1，未指定讀值 | [TEST-2 PASS](evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json) | REQ-5、AC-4、CLAIM-5 |
| 修正十二項授權與驗證證據錯誤 · CASE-08 | 斷言呼叫跨行或用 assertRaises 區塊 → 執行 Python 測試並追蹤結果 | 跨行可偵測變異，捕捉的來源例外可採信，無關呼叫不採信 | 具名測試通過 1/1，未指定讀值 | [TEST-2 PASS](evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json) | REQ-8、AC-4、CLAIM-8 |
| 修正十二項授權與驗證證據錯誤 · CASE-07 | 兩個方法有相同斷言，已定位第二個方法 → 無解析器時查驗相同檔案的收據 | 接受同版收據，行號、檔案或測試變動仍拒絕 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/bc775646bc8679eb671560cfb8b04489200ccdabd93bdf94d288eeb0d7b6e86a.json) | REQ-7、AC-5、CLAIM-7 |
| 修正十二項授權與驗證證據錯誤 · CASE-09 | 僅用 constructor_kwargs 指定 tax=2 → 以兩種建構子計算 4 加稅額 | 兩種皆回傳 6，無自動位置參數衝突 | 具名測試通過 1/1，未指定讀值 | [TEST-2 PASS](evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json) | REQ-9、AC-5、CLAIM-9 |
| 修正十二項授權與驗證證據錯誤 · CASE-10 | 案例 5 加 2 只有多了空白建構關鍵字集合 → 重播原核准輸入 | 等效設定 MATCH，實質修改或不同輸入仍未驗證 | 具名測試通過 1/1，未指定讀值 | [TEST-2 PASS](evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json) | REQ-10、AC-5、CLAIM-10 |
| 修正十二項授權與驗證證據錯誤 · CASE-11 | 日期 2026-11-01 由替身建立 → 呼叫無修改的函式 | 前後均為相同 ISO 日期字串 | 具名測試通過 1/1，未指定讀值 | [TEST-2 PASS](evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json) | REQ-11、AC-5、CLAIM-11 |
| 修正十二項授權與驗證證據錯誤 · CASE-12 | 建構子建立 src，item.txt 內含 test → 用 src 引用檔案並回傳路徑 | 確認父目錄、文字及相對路徑，拒絕未知根目錄 | 具名測試通過 1/1，未指定讀值 | [TEST-2 PASS](evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json) | REQ-12、AC-5、CLAIM-12 |
| 修正十二項授權與驗證證據錯誤 · CASE-13 | 使用者直接要求「請開始實作」 → 核對授權與討論的差異 | 明確指令及成本估算功能可開工，提出建議不可開工 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/bc775646bc8679eb671560cfb8b04489200ccdabd93bdf94d288eeb0d7b6e86a.json) | REQ-13、AC-6、CLAIM-13 |

## 靜態檢查

掃描 27 個檔案，結果 PASS。

## 統一領域語言

[工作詞彙表](GLOSSARY.md)

- TECH-1　implementation_instruction → 
- TECH-2　remaining → 
- TECH-3　plan_cycle → 
- TECH-4　fingerprint → 
- TECH-5　assertion_locals → 
- TECH-6　anchors → 
- TECH-7　discover → 
- TECH-8　direct → 
- TECH-9　reset → 

## 語意規則與探索

- RULE-01 · SRC-1　請幫我透過 @harness來修正這12個問題 → CLAIM-1
- RULE-02 · SRC-1　請幫我透過 @harness來修正這12個問題 → CLAIM-2
- RULE-03 · SRC-1　請幫我透過 @harness來修正這12個問題 → CLAIM-3
- RULE-04 · SRC-1　請幫我透過 @harness來修正這12個問題 → CLAIM-4
- RULE-05 · SRC-1　請幫我透過 @harness來修正這12個問題 → CLAIM-5
- RULE-06 · SRC-1　請幫我透過 @harness來修正這12個問題 → CLAIM-6
- RULE-07 · SRC-1　請幫我透過 @harness來修正這12個問題 → CLAIM-7
- RULE-08 · SRC-1　請幫我透過 @harness來修正這12個問題 → CLAIM-8
- RULE-09 · SRC-1　請幫我透過 @harness來修正這12個問題 → CLAIM-9
- RULE-10 · SRC-1　請幫我透過 @harness來修正這12個問題 → CLAIM-10
- RULE-11 · SRC-1　請幫我透過 @harness來修正這12個問題 → CLAIM-11
- RULE-12 · SRC-1　請幫我透過 @harness來修正這12個問題 → CLAIM-12
- RULE-13 · SRC-1　請幫我透過 @harness來修正這12個問題 → CLAIM-13

## 決議與回歸案例


## CLAIM-1　拒絕開工，明確透過 @harness 來修正的指令仍可接受

使用者說「請針對需求實作方式提出三點建議」或要求詳細討論。禁止 討論被誤作指示。

風險 critical　驗法 解析授權原文

SRC-1 → REQ-1 → AC-1 → BE-1 → TASK-1

對應差異　CHANGE-9270b9b7cfa7f00c3ab65068, CHANGE-5384a26d5df81247b1013c93, CHANGE-9746623a7a6532e7dee227ac, CHANGE-23c2d9b11810092de3f3a529

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-01 · TEST-1 · test_evidence_gate.GateEvidence.test_planning | 拒絕開工，明確透過 @harness 來修正的指令仍可接受 | app/skills/harness/tests/test_evidence_gate.py L33 | [PASS](evidence/bc775646bc8679eb671560cfb8b04489200ccdabd93bdf94d288eeb0d7b6e86a.json) |

- FAULT-1　[PASS](evidence/bc775646bc8679eb671560cfb8b04489200ccdabd93bdf94d288eeb0d7b6e86a.json)　skills/harness/scripts/intake.py → test_evidence_gate.GateEvidence.test_planning　預期失敗訊息「planning was authorized」

## CLAIM-2　同一檢查或既有案例仍須實測，新項目可獨立判定

TEST-UI 曾失敗，CASE-UI 改為 CASE-NEW。禁止 改名後放行。

風險 critical　驗法 重新計算人工排除

SRC-1 → REQ-2 → AC-2 → BE-2 → TASK-1

對應差異　CHANGE-a6ae322601eca348de7201d9, CHANGE-5dcdb3a060b8783594a034e3, CHANGE-23c2d9b11810092de3f3a529

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-02 · TEST-1 · test_evidence_gate.GateEvidence.test_renamed_case | 同一檢查或既有案例仍須實測，新項目可獨立判定 | app/skills/harness/tests/test_evidence_gate.py L49 | [PASS](evidence/bc775646bc8679eb671560cfb8b04489200ccdabd93bdf94d288eeb0d7b6e86a.json) |

- FAULT-2　[PASS](evidence/bc775646bc8679eb671560cfb8b04489200ccdabd93bdf94d288eeb0d7b6e86a.json)　skills/harness/scripts/scope.py → test_evidence_gate.GateEvidence.test_renamed_case　預期失敗訊息「failed observation was excluded」

## CLAIM-3　未重驗不得完成，重測原輸入符合才可完成

費用 99 實測 8，暫緩後只留輸入 0。禁止 縮減樣本後誤結案。

風險 critical　驗法 續跑原檢查

SRC-1 → REQ-3 → AC-2 → BE-3 → TASK-2

對應差異　CHANGE-c330e8a08d7fe4f3899d0994, CHANGE-18c6a43bf92c3f998bc28145, CHANGE-2acd45004fdea147f807091e, CHANGE-a2c5fbcf325216c42a96be27, CHANGE-74886e1ba32ab8fe363d2a35

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-03 · TEST-2 · test_evidence_flow.EvidenceFlow.test_deferred | 未重驗不得完成，重測原輸入符合才可完成 | app/tests/verify_code_logic/test_evidence_flow.py L44 | [PASS](evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json) |

- FAULT-3　[PASS](evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json)　skills/verify-code-logic/scripts/workflow_cycle.py → test_evidence_flow.EvidenceFlow.test_deferred　預期失敗訊息「deferred difference vanished」

## CLAIM-4　結果由 6 變 7，兩次快取鍵必須不同

fee.mjs 匯入 rates.mjs 的 RATE，1 改為 2。禁止 重用舊費率。

風險 critical　驗法 同一輸入 5 重新驗證

SRC-1 → REQ-4 → AC-3 → BE-4 → TASK-2

對應差異　CHANGE-65d3bfa9f7cac786cd19db99, CHANGE-862eb182b4fb5bf118ba14b9, CHANGE-74886e1ba32ab8fe363d2a35

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-04 · TEST-2 · test_evidence_flow.EvidenceFlow.test_module_dependency | 結果由 6 變 7，兩次快取鍵必須不同 | app/tests/verify_code_logic/test_evidence_flow.py L64 | [PASS](evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json) |

- FAULT-4　[PASS](evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json)　skills/verify-code-logic/scripts/complete.py → test_evidence_flow.EvidenceFlow.test_module_dependency　預期失敗訊息「imported rate absent from cache key」

## CLAIM-5　fee 為 NO_TEST，直接回傳才傳遞證據

total 丟棄 fee(n) 並回傳常數。禁止 無關斷言被計入。

風險 critical　驗法 斷言 total(5) 等於 1

SRC-1 → REQ-5 → AC-4 → BE-5 → TASK-2

對應差異　CHANGE-91014249d1506070f683ee71, CHANGE-b97ff9689569d1130e144604, CHANGE-0dffe749e9399d1e467fad0c, CHANGE-d3c7b060d6d5bbc7a5446481, CHANGE-93597165799622a24a2771e7, CHANGE-74886e1ba32ab8fe363d2a35

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-05 · TEST-2 · test_evidence_flow.EvidenceFlow.test_discarded | fee 為 NO_TEST，直接回傳才傳遞證據 | app/tests/verify_code_logic/test_evidence_flow.py L88 | [PASS](evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json) |

- FAULT-5　[PASS](evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json)　skills/verify-code-logic/scripts/mutants.py → test_evidence_flow.EvidenceFlow.test_discarded　預期失敗訊息「discarded call credited」

## CLAIM-6　前輪含 41、42、43，後輪含 66、67、68

README 的 name 上限從 42 更新為 67。禁止 沿用舊長度。

風險 standard　驗法 執行兩輪增量掃描

SRC-1 → REQ-6 → AC-3 → BE-4 → TASK-2

對應差異　CHANGE-6ab85edd854a916dc3d27d6b, CHANGE-805c68f978a01341d4a1e337, CHANGE-74886e1ba32ab8fe363d2a35

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-06 · TEST-2 · test_evidence_flow.EvidenceFlow.test_document_limits | 前輪含 41、42、43，後輪含 66、67、68 | app/tests/verify_code_logic/test_evidence_flow.py L103 | [PASS](evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json) |

## CLAIM-7　接受同版收據，行號、檔案或測試變動仍拒絕

兩個方法有相同斷言，已定位第二個方法。禁止 查驗依賴本機解析器。

風險 standard　驗法 無解析器時查驗相同檔案的收據

SRC-1 → REQ-7 → AC-5 → BE-6 → TASK-1

對應差異　CHANGE-95eb3504061a346abff6fa29, CHANGE-99163186d3fb1ee8686688d8, CHANGE-f03c4a2ccb7e7544ec7e87c0, CHANGE-7cd14e92126d82cd946bb737, CHANGE-23c2d9b11810092de3f3a529

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-07 · TEST-1 · test_evidence_gate.GateEvidence.test_portable_receipt | 接受同版收據，行號、檔案或測試變動仍拒絕 | app/skills/harness/tests/test_evidence_gate.py L86 | [PASS](evidence/bc775646bc8679eb671560cfb8b04489200ccdabd93bdf94d288eeb0d7b6e86a.json) |

## CLAIM-8　跨行可偵測變異，捕捉的來源例外可採信，無關呼叫不採信

斷言呼叫跨行或用 assertRaises 區塊。禁止 漏失實際證據。

風險 standard　驗法 執行 Python 測試並追蹤結果

SRC-1 → REQ-8 → AC-4 → BE-5 → TASK-2

對應差異　CHANGE-4bc15e8fe9db70694a452383, CHANGE-91014249d1506070f683ee71, CHANGE-03ddd4cfc0e25944e733eb84, CHANGE-00c943c5a58a6bbf39909945, CHANGE-b97ff9689569d1130e144604, CHANGE-3d33697c547c4cb9ab364773, CHANGE-00b0c8ef9d89e6fbe7338171, CHANGE-9f4aeb3a3101d2d11d8f36a3, CHANGE-d3c7b060d6d5bbc7a5446481, CHANGE-f32b8828cf95177eadf5e6e6, CHANGE-93597165799622a24a2771e7, CHANGE-74886e1ba32ab8fe363d2a35

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-08 · TEST-2 · test_evidence_flow.EvidenceFlow.test_spanning | 跨行可偵測變異，捕捉的來源例外可採信，無關呼叫不採信 | app/tests/verify_code_logic/test_evidence_flow.py L108 | [PASS](evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json) |

## CLAIM-9　兩種皆回傳 6，無自動位置參數衝突

僅用 constructor_kwargs 指定 tax=2。禁止 略過或重複傳值。

風險 standard　驗法 以兩種建構子計算 4 加稅額

SRC-1 → REQ-9 → AC-5 → BE-7 → TASK-2

對應差異　CHANGE-0cf3670bd2fed7271185579d, CHANGE-74886e1ba32ab8fe363d2a35

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-09 · TEST-2 · test_evidence_flow.EvidenceFlow.test_constructor | 兩種皆回傳 6，無自動位置參數衝突 | app/tests/verify_code_logic/test_evidence_flow.py L134 | [PASS](evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json) |

## CLAIM-10　等效設定 MATCH，實質修改或不同輸入仍未驗證

案例 5 加 2 只有多了空白建構關鍵字集合。禁止 等效設定被拒絕。

風險 standard　驗法 重播原核准輸入

SRC-1 → REQ-10 → AC-5 → BE-8 → TASK-2

對應差異　CHANGE-bab60f8bf85aceec94582f1c, CHANGE-a4719456649dda5d73141b7d, CHANGE-74886e1ba32ab8fe363d2a35

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-10 · TEST-2 · test_evidence_flow.EvidenceFlow.test_variant | 等效設定 MATCH，實質修改或不同輸入仍未驗證 | app/tests/verify_code_logic/test_evidence_flow.py L158 | [PASS](evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json) |

## CLAIM-11　前後均為相同 ISO 日期字串

日期 2026-11-01 由替身建立。禁止 回報不存在的變更。

風險 standard　驗法 呼叫無修改的函式

SRC-1 → REQ-11 → AC-5 → BE-9 → TASK-2

對應差異　CHANGE-46eb035f9f2e34e662a58e33, CHANGE-12b798af927d5870c62b4f44, CHANGE-80ebbf4ed38b18a49fa8c537, CHANGE-74886e1ba32ab8fe363d2a35

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-11 · TEST-2 · test_evidence_flow.EvidenceFlow.test_materialized | 前後均為相同 ISO 日期字串 | app/tests/verify_code_logic/test_evidence_flow.py L166 | [PASS](evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json) |

## CLAIM-12　確認父目錄、文字及相對路徑，拒絕未知根目錄

建構子建立 src，item.txt 內含 test。禁止 綁定時遺失根目錄。

風險 standard　驗法 用 src 引用檔案並回傳路徑

SRC-1 → REQ-12 → AC-5 → BE-9 → TASK-2

對應差異　CHANGE-b9e1481c66fa7105ac5688bb, CHANGE-3a00650418baf48b955d869b, CHANGE-74886e1ba32ab8fe363d2a35

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-12 · TEST-2 · test_evidence_flow.EvidenceFlow.test_fixture_root | 確認父目錄、文字及相對路徑，拒絕未知根目錄 | app/tests/verify_code_logic/test_evidence_flow.py L175 | [PASS](evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json) |

## CLAIM-13　明確指令及成本估算功能可開工，提出建議不可開工

使用者直接要求「請開始實作」。禁止 擴大拒絕範圍。

風險 standard　驗法 核對授權與討論的差異

SRC-1 → REQ-13 → AC-6 → BE-1 → TASK-1

對應差異　CHANGE-5384a26d5df81247b1013c93, CHANGE-9746623a7a6532e7dee227ac, CHANGE-23c2d9b11810092de3f3a529

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-13 · TEST-1 · test_evidence_gate.GateEvidence.test_direct | 明確指令及成本估算功能可開工，提出建議不可開工 | app/skills/harness/tests/test_evidence_gate.py L37 | [PASS](evidence/bc775646bc8679eb671560cfb8b04489200ccdabd93bdf94d288eeb0d7b6e86a.json) |

## 差異反查

| 編號與位置 | 類別 | 依據 | 理由及影響 |
|---|---|---|---|
| CHANGE-09ef44cba6cfa43fb5873c9a · app/.github/workflows/harness-70.yml -[1, 1] +[1, 1] | technical | TASK-1 | 更新 GitHub 工作流程的顯示版本。 執行記錄標示為 7.0.3。 |
| CHANGE-f2f6fe4a455d8366147b3ee3 · app/README.md -[1, 1] +[1, 1] | technical | TASK-1 | 專案首頁標題對應修補版。 讀者可辨認此版 Harness。 |
| CHANGE-95ed1568f9e82c0faf9990f4 · app/README.md -[5, 1] +[5, 1] | technical | TASK-1 | 首頁連結指向新增的三個封裝。 下載對應 7.0.3，舊驗證紀錄明標為 7.0.2。 |
| CHANGE-09597f9ecb2ecf7f0a99795c · app/dist/SHA256SUMS.txt -[1, 49] +[1, 52] | technical | TASK-1 | 補入 ZIP、範例和 VSIX 的雜湊。 三個新值逐檔核對相符，可獨立驗檔。 |
| CHANGE-04e6edbe189a72aa9b03f374 · app/dist/harness-example-7.0.3.zip -[1, 0] +[1, 0] | technical | TASK-1 | 保留 7.0.3 範例包供重播。 已檢查 152 個封裝項目的完整性及摘要 0dca8846。 |
| CHANGE-cade4264d0de393b457cfb6b · app/dist/harness-skill-7.0.3.zip -[1, 0] +[1, 0] | technical | TASK-1 | 把已審來源封裝為獨立 Harness。 143 個成員可讀，三個修正腳本與來源核對相符，摘要 477ec4b0。 |
| CHANGE-b08d7803eda1a14600019595 · app/dist/harness-workflow-7.0.3.vsix -[1, 0] +[1, 0] | technical | TASK-1 | 新增 VSIX，內含修補後的工作流程。 151 項無 ZIP 錯誤，摘要 4f74f39b 與清單一致。 |
| CHANGE-987bb004a046667d337ecf7c · app/dist/verify-code-logic-2.3.2.sha256 -[1, 0] +[1, 1] | technical | TASK-2 | 為 2.3.2 提供獨立核對檔。 實算 4aa586a7 開頭的完整 SHA-256 與檔名一致。 |
| CHANGE-3b45fcf5d61e0f1ee713bebc · app/dist/verify-code-logic-2.3.2.zip -[1, 0] +[1, 0] | technical | TASK-2 | 封裝 Verify Code Logic 修補版。 74 個成員可讀，六個修正檔與來源相符，package_skill.py --check 亦通過。 |
| CHANGE-356fd56b881fdf1340412cd3 · app/docs/ci-gate-v7.0.yml -[39, 2] +[39, 2] | technical | TASK-1 | 使 CI 範例的下載位址和檢查碼指向同一版本。 摘要符合本機 Skill ZIP，遠端下載需待對外發布。 |
| CHANGE-fc55b4e4c3fbc762222470fd · app/docs/replay-v7.0.json -[2, 1] +[2, 1] | technical | TASK-1 | 重播描述檔與新範例包檔名一致。 驗證工具可定位 7.0.3 範例，未重寫既有觀測。 |
| CHANGE-aec01634478b2ca77abc4d62 · app/docs/verify-code-logic.md -[1, 1] +[1, 1] | technical | TASK-2 | 獨立工具說明標題更新為 2.3.2。 書面版本與安裝包同一。 |
| CHANGE-9112854336fdcc626b58993c · app/docs/verify-code-logic.md -[5, 1] +[5, 1] | technical | TASK-2 | 將安裝包及校驗檔連結切到 2.3.2。 既有 2.3.1 驗證紀錄仍有自己的版本標籤。 |
| CHANGE-abaed5c3178391b9a0275359 · app/skills/harness/SKILL.md -[6, 1] +[6, 1] | technical | TASK-1 | 同步 Skill 文件中的版本標題。 本機與封裝內可辨認 7.0.3。 |
| CHANGE-fe5d16fbbcc5488f0dbe5c15 · app/skills/harness/agents/openai.yaml -[2, 1] +[2, 1] | technical | TASK-1 | 更新清單中顯示名稱的版本字樣。 選取技能時顯示新版。 |
| CHANGE-95eb3504061a346abff6fa29 · app/skills/harness/scripts/challenges.py -[67, 1] +[67, 4] | behavior | TASK-1, CLAIM-7, BE-6 | anchors 新增選填歷史斷言，先驗清單長度和元素型別。 錯誤格式及缺漏在位置比對前即遭拒絕，舊量測呼叫仍可不傳 saved。 |
| CHANGE-99163186d3fb1ee8686688d8 · app/skills/harness/scripts/challenges.py -[69, 1] +[72, 1] | behavior | TASK-1, CLAIM-7, BE-6 | 列舉斷言時保留原順序索引。 每個引文對應同位置的已存列，避免同檔複數測試互相借用。 |
| CHANGE-f03c4a2ccb7e7544ec7e87c0 · app/skills/harness/scripts/challenges.py -[74, 3] +[77, 17] | behavior | TASK-1, CLAIM-7, BE-6 | 已定位的 C# 斷言在同一行查引文，重建檔案、測試、承諾與方法指紋。 無解析器時可確認新收據，調換同引文行號會使方法指紋不符。首次定位及非指定方法仍呼叫 locate。 |
| CHANGE-7cd14e92126d82cd946bb737 · app/skills/harness/scripts/challenges.py -[150, 1] +[167, 2] | behavior | TASK-1, CLAIM-7, BE-6 | confirm 明確要求已存斷言與重建資料完全相同。 查驗才傳入 saved，缺失收據不會改走首度定位，也保留後續反例完整性檢查。 |
| CHANGE-9270b9b7cfa7f00c3ab65068 · app/skills/harness/scripts/intake.py -[335, 0] +[335, 1] | behavior | TASK-1, CLAIM-1, BE-1 | 加入完整的「透過 @harness 來」限定詞。 允許空格和水平定位，@harness-old 不能接上必要的「來」。 |
| CHANGE-5384a26d5df81247b1013c93 · app/skills/harness/scripts/intake.py -[341, 1] +[342, 1] | behavior | TASK-1, CLAIM-1, CLAIM-13, BE-1 | 將可省略的技能限定詞放在禮貌詞和主題之間。 本次直接命令成功辨識，沒有限定詞的「請開始實作」仍用原動作語法。 |
| CHANGE-9746623a7a6532e7dee227ac · app/skills/harness/scripts/intake.py -[362, 1] +[363, 6] | behavior | TASK-1, CLAIM-1, CLAIM-13, BE-1 | 辨認實作方式的討論、建議與實作前置事項，合併既有暫緩否決。 規劃句無法授權，成本估算與成本分析功能仍通過。範圍限本次核對的詞型。 |
| CHANGE-a6ae322601eca348de7201d9 · app/skills/harness/scripts/scope.py -[42, 1] +[42, 12] | behavior | TASK-1, CLAIM-2, BE-2 | 分別保留已觀測的案例、檢查、承諾及驗收代號，按版快取對應表。 每個需用的封存計畫只讀一次，缺少舊計畫時仍可比對既有檢查與案例。 |
| CHANGE-5dcdb3a060b8783594a034e3 · app/skills/harness/scripts/scope.py -[44, 3] +[55, 13] | behavior | TASK-1, CLAIM-2, BE-2 | 按時間讀取 plan 與人工收據，另比對同一承諾在現版所屬的驗收。 即使改名仍要補測，與舊觀測無關的新項目才繼續適用豁免。自動檢查不進入此集合。 |
| CHANGE-23c2d9b11810092de3f3a529 · app/skills/harness/tests/test_evidence_gate.py -[1, 0] +[1, 93] | test | TASK-1, CLAIM-1, CLAIM-2, CLAIM-7, CLAIM-13, CASE-01, CASE-02, CASE-07, CASE-13 | 新增四例 GateEvidence，涵蓋原話、人工歷史、無解析器查驗和正向保留。 固定首輪斷言簽章延用到 final，相較探針還加入逗點、成本分析和歷史承諾更名對照。 |
| CHANGE-65d3bfa9f7cac786cd19db99 · app/skills/verify-code-logic/scripts/complete.py -[23, 0] +[23, 1] | behavior | TASK-2, CLAIM-4, BE-4 | 沿用 frontends.EXT 識別 JS 類副檔名。 依據和前端解析器相同，避免只識別 .js 而漏掉 .mjs。 |
| CHANGE-862eb182b4fb5bf118ba14b9 · app/skills/verify-code-logic/scripts/complete.py -[161, 0] +[162, 5] | behavior | TASK-2, CLAIM-4, BE-4 | 可達集合有 JS 時將所有該語言產品檔納入相依。 費率常數和重新匯出的變更都會讓舊鍵失效，代價是無關 JS 檔也可能引起重算。 |
| CHANGE-6ab85edd854a916dc3d27d6b · app/skills/verify-code-logic/scripts/complete.py -[169, 0] +[175, 2] | behavior | TASK-2, CLAIM-6, BE-4 | 把取樣依據明列為六個欄位，包含文件限制、建議及契約。 文件導出的不同限制可以影響鍵值，原規則、替身及步驟仍保留。 |
| CHANGE-805c68f978a01341d4a1e337 · app/skills/verify-code-logic/scripts/complete.py -[174, 1] +[182, 1] | behavior | TASK-2, CLAIM-6, BE-4 | 對排序後的每個可達函式收集上述欄位參與簽章。 不限入口本身，間接取樣條件變更也不沿用舊結果。指紋格式更新可能觸發首次重算。 |
| CHANGE-0cf3670bd2fed7271185579d · app/skills/verify-code-logic/scripts/contracts.py -[327, 2] +[327, 3] | behavior | TASK-2, CLAIM-9, BE-7 | 只指定非空建構關鍵字也啟用直接呼叫，預設位置值設為空陣列。 避免 tax 重複綁定，已明示的建構位置清單可保留，空關鍵字不會自行解除建構要求。 |
| CHANGE-4bc15e8fe9db70694a452383 · app/skills/verify-code-logic/scripts/mutants.py -[56, 0] +[56, 2] | behavior | TASK-2, CLAIM-8, BE-5 | 對 assertRaises 及 assertRaisesRegex 紀錄例外斷言位置。 追蹤時可以辨識這類檢查的上下文，尚未對區塊內任意呼叫給分。 |
| CHANGE-91014249d1506070f683ee71 · app/skills/verify-code-logic/scripts/mutants.py -[62, 0] +[64, 7] | behavior | TASK-2, CLAIM-5, CLAIM-8, BE-5 | 分開記錄診斷訊息和可檢查實參逐行範圍，另保存所屬斷言首行。 欄位位置可以分辨同列其他呼叫，跨列時也能回填真正斷言。 |
| CHANGE-03ddd4cfc0e25944e733eb84 · app/skills/verify-code-logic/scripts/mutants.py -[63, 5] +[72, 0] | behavior | TASK-2, CLAIM-8, BE-5 | 移除原本只對訊息計算的雙欄範圍，由上一段三欄範圍統一處理。 仍跳過訊息裡的變數讀取，避免訊息被視為受檢實參。 |
| CHANGE-00c943c5a58a6bbf39909945 · app/skills/verify-code-logic/scripts/mutants.py -[72, 1] +[76, 1] | behavior | TASK-2, CLAIM-8, BE-5 | 即使沒有指派結果，也保留實參或例外標記所在的檔案。 只含跨列呼叫或例外區塊的測試可裝上區域追蹤。 |
| CHANGE-23b1104b3faf3d4c7146e01f · app/skills/verify-code-logic/scripts/mutants.py -[77, 0] +[81, 1] | technical | TASK-2 | 在獨立測試腳本內匯入 lru_cache。 子行程可使用快取位移的輔助函式。 |
| CHANGE-b97ff9689569d1130e144604 · app/skills/verify-code-logic/scripts/mutants.py -[99, 0] +[104, 11] | behavior | TASK-2, CLAIM-5, CLAIM-8, BE-5 | 快取 CALL 後立即 POP_TOP 的位移區間，並抽出以程式碼物件定位產品的共用函式。 納入 CPython 行內快取位移，例外與普通呼叫使用相同路徑、首行和函式名稱。 |
| CHANGE-3d33697c547c4cb9ab364773 · app/skills/verify-code-logic/scripts/mutants.py -[149, 0] +[165, 3] | behavior | TASK-2, CLAIM-8, BE-5 | 遇到 unittest 例外上下文離開時轉交捕獲的 traceback。 實際拋錯可以取得斷言歸屬，沒有拋錯的呼叫不會憑進入區塊就獲得信用。 |
| CHANGE-00b0c8ef9d89e6fbe7338171 · app/skills/verify-code-logic/scripts/mutants.py -[158, 1] +[177, 1] | behavior | TASK-2, CLAIM-8, BE-5 | 一般呼叫改由共用 product_keys 查找。 與例外幀使用相同識別方式，未命中的空集合仍直接返回。 |
| CHANGE-9f4aeb3a3101d2d11d8f36a3 · app/skills/verify-code-logic/scripts/mutants.py -[162, 0] +[181, 11] | behavior | TASK-2, CLAIM-8, BE-5 | 往上找登錄的測試框架，只有標記 raises 時才沿 traceback 記錄產品幀。 測試本身另行拋錯時，先前成功返回的費用函式不在例外鏈上。 |
| CHANGE-0dffe749e9399d1e467fad0c · app/skills/verify-code-logic/scripts/mutants.py -[164, 0] +[194, 2] | behavior | TASK-2, CLAIM-5, BE-5 | 向外傳遞斷言前逐層確認呼叫結果是否立即被丟棄。 total 只回傳 1 時不再把外層 assertEqual 算到 fee，直接回傳仍可繼續追蹤。 |
| CHANGE-d3c7b060d6d5bbc7a5446481 · app/skills/verify-code-logic/scripts/mutants.py -[167, 1] +[199, 1] | behavior | TASK-2, CLAIM-5, CLAIM-8, BE-5 | 在測試檔而且有實參或訊息標記時才執行欄位判斷。 同列其他語句不再自動視為實參，跨行內容也能按位置檢查。 |
| CHANGE-f32b8828cf95177eadf5e6e6 · app/skills/verify-code-logic/scripts/mutants.py -[169, 1] +[201, 4] | behavior | TASK-2, CLAIM-8, BE-5 | 以左閉右開欄位範圍排除訊息，無可用位置時停止認列。 跨行 msg 內費用呼叫仍為 NO_TEST，避免額外診斷文字影響證據。 |
| CHANGE-93597165799622a24a2771e7 · app/skills/verify-code-logic/scripts/mutants.py -[171, 3] +[206, 4] | behavior | TASK-2, CLAIM-5, CLAIM-8, BE-5 | 只有執行位置落在實參範圍時才以所屬斷言首行記錄。 跨行變異失敗能對應基準佐證，移除整行無條件採計。 |
| CHANGE-b9e1481c66fa7105ac5688bb · app/skills/verify-code-logic/scripts/native/driver.py -[363, 1] +[363, 0] | behavior | TASK-2, CLAIM-12, BE-9 | 將目錄表清理移出可在案例內多次執行的 reset。 建構後清除追蹤資料不再遺失前面建立的具名目錄。 |
| CHANGE-3a00650418baf48b955d869b · app/skills/verify-code-logic/scripts/native/driver.py -[370, 0] +[369, 2] | behavior | TASK-2, CLAIM-12, BE-9 | 在每個案例起點配置新的 fixture_roots。 關聯限制在同案例，下一例不能使用前例的檔案樹。 |
| CHANGE-46eb035f9f2e34e662a58e33 · app/skills/verify-code-logic/scripts/native/driver.py -[373, 1] +[374, 1] | behavior | TASK-2, CLAIM-11, BE-9 | 先以空狀態表示尚無呼叫前快照。 匯入或建立替身未成功時，不會把原始替身 JSON 誤當作已實體化的參數。 |
| CHANGE-12b798af927d5870c62b4f44 · app/skills/verify-code-logic/scripts/native/driver.py -[377, 0] +[378, 2] | behavior | TASK-2, CLAIM-11, BE-9 | 模組分支無一般參數綁定，單獨保留觀測前值。 啟用 observe 才記錄，模組執行仍有可比較的前值。 |
| CHANGE-80ebbf4ed38b18a49fa8c537 · app/skills/verify-code-logic/scripts/native/driver.py -[431, 0] +[434, 2] | behavior | TASK-2, CLAIM-11, BE-9 | 綁定成功之後、呼叫之前才壓縮實際參數。 日期兩側都走 ISO 編碼，函式執行前已複製值，仍能辨別實際異動。 |
| CHANGE-bab60f8bf85aceec94582f1c · app/skills/verify-code-logic/scripts/targeted.py -[36, 0] +[36, 17] | behavior | TASK-2, CLAIM-10, BE-8 | 為舊 Python 變體依原 args 及有效繫結尋找現版分派碼。 等效空集合可被接受，找不到相同參數或配置時明確拒絕。非變體沿用原判斷。 |
| CHANGE-a4719456649dda5d73141b7d · app/skills/verify-code-logic/scripts/targeted.py -[133, 3] +[150, 1] | behavior | TASK-2, CLAIM-10, BE-8 | 直接重播改用解析出的變體鍵。 參數仍取自 witness，錯誤繫結仍由原本例外分支回報 UNVERIFIED。 |
| CHANGE-c330e8a08d7fe4f3899d0994 · app/skills/verify-code-logic/scripts/workflow_cycle.py -[95, 0] +[95, 2] | behavior | TASK-2, CLAIM-3, BE-3 | 連結檢查除目標外還需相同測試組、檢查編號且三個引擎皆通過。 同名函式的其他檢查或未完成的模型結果不能替原反例消帳。 |
| CHANGE-18c6a43bf92c3f998bc28145 · app/skills/verify-code-logic/scripts/workflow_cycle.py -[97, 0] +[99, 4] | behavior | TASK-2, CLAIM-3, BE-3 | 直接呼叫的舊反例先重建原核准繫結，失敗時回傳未符合。 無法證實同一呼叫時，歷史差異仍保留。 |
| CHANGE-2acd45004fdea147f807091e · app/skills/verify-code-logic/scripts/workflow_cycle.py -[100, 1] +[106, 1] | behavior | TASK-2, CLAIM-3, BE-3 | 掃描樣本時依解析後的有效變體比較。 原始列的格式變動不影響等效反例，仍要求輸入和成功斷言對應。 |
| CHANGE-a2c5fbcf325216c42a96be27 · app/skills/verify-code-logic/scripts/workflow_cycle.py -[190, 0] +[196, 9] | behavior | TASK-2, CLAIM-3, BE-3 | 檢查最新暫緩決議，只有已在本輪列出或原反例全獲重驗才不用補回批次。 只重測 0 仍保留群組並阻止完成，原檢查成功重測 99 後才解除。 |
| CHANGE-2423aae64d81d591fec8bc13 · app/tests/verify_code_logic/package_skill.py -[18, 1] +[18, 1] | technical | TASK-2 | 將封裝工具的 ARCHIVE 目標改為 2.3.2。 舊 2.3.1 加入歷史校驗，新包以本版原始碼作比對。 |
| CHANGE-74886e1ba32ab8fe363d2a35 · app/tests/verify_code_logic/test_evidence_flow.py -[1, 0] +[1, 177] | test | TASK-2, CLAIM-3, CLAIM-4, CLAIM-5, CLAIM-6, CLAIM-8, CLAIM-9, CLAIM-10, CLAIM-11, CLAIM-12, CASE-03, CASE-04, CASE-05, CASE-06, CASE-08, CASE-09, CASE-10, CASE-11, CASE-12 | 新增九例 EvidenceFlow，包含費率增量、取樣邊界、呼叫用途、暫緩重驗、建構及實體值。 原探針保留，另驗修改期望、兩輪 JS 數值及診斷訊息。與所有紅燈、綠燈及最終斷言的原始碼摘要相同。 |
| CHANGE-cba68f872597edc61add24ed · app/vscode-extension/README.md -[1, 1] +[1, 1] | technical | TASK-1 | 同步擴充功能文件標題。 說明顯示 7.0.3。 |
| CHANGE-9436247babdab35cd75f8338 · app/vscode-extension/package.json -[5, 1] +[5, 1] | technical | TASK-1 | VS Code 擴充套件中繼資料使用修補版號。 新 VSIX 被辨識為 7.0.3。 |
