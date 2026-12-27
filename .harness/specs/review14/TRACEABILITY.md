<!-- harness-v7 9b1709592be7429774322ac0dd7972b66ff2d5e99ff67d348c156be914d48f03 -->
# review14｜雙向一致性報告

**COMPLETE** · retrospective　此份快照只適用於下列版本。即時結果請執行 trace。

計畫版本 83cf2cd73a83bf0041f85034843a3e04c5c63613994220942e4e9f277f27017d

產品版本 8075a889bda1849143897e41c291e0857e92e2e76c37da24129a32d7fa064bd9

[開發計畫](PLAN.md) · [驗收情境](scenarios.json)

- [計畫審查](reviews/17b153dd7a7686be8edcee61e43840ef86bdf8b564cb0058ab1425b025cec6e8.json)　independent PASS　
- [實作審查](reviews/0aac5ddacb750e433ea54356b2720b42ed9166f0568bcf58261f532b0dbfb7e0.json)　independent PASS　

| 項目 | 完成 | 必要 |
|---|---:|---:|
| 原話審查 | 1 | 1 |
| 實作審查 | 15 | 15 |
| 差異反查 | 77 | 77 |
| 承諾實證 | 15 | 15 |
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
    n2["BE-2 · _workflow"]
  end
  n0 -->|"LINK-1"| n1
~~~

**BE-1 · implementation_instruction**　app/skills/harness/scripts/intake.py L305

workflow.py 第 516 行傳入來源與原話。第 341 行接收參照語後修飾詞，第 385 至 403 行查核核准條件、禁止用語及文件目的，最後仍以 deferred 保護問句。

承諾　CLAIM-1、CLAIM-13、CLAIM-15、CLAIM-2
差異　CHANGE-a358b1811570f7eb0df524ef、CHANGE-1b8c8bea884918abb2a1db6d、CHANGE-c5ef2887913bd76616e6e7f4、CHANGE-27338121b1f1969b77b10bb0

**BE-2 · _workflow**　app/skills/harness/scripts/workflow.py L312

_workflow 先從設計項取移除位置，與本次變動集合比對。新檔清單、原始不存在及骨架摘要須同時成立，才豁免主路徑。

承諾　CLAIM-4
差異　CHANGE-ccede9ce469d4a2c12f05c7b

| 關係 | 入口或呼叫位置 | 審查判斷 | 案例與依據 | 實測收據 |
| --- | --- | --- | --- | --- |
| LINK-1 | BE-1 L305 | 維護者送入含待核准條件的完整命令。test_hold 直接進入原話檢查，五種後綴均無法取得授權。 | CLAIM-1 · CASE-01 · 原始碼審查與具名測試 | [TEST-1](evidence/94f3c9bd1c9073c8ad8426c5460d0ab34a5f540bdd73a1f9d31b0a9b932df1ad.json) · test_grant_history.GrantTests.test_hold |

### CMP-2　迭代驗證與增量取樣

~~~mermaid
flowchart LR
  n0["專案維護者"]
  subgraph scope["迭代驗證與增量取樣"]
    n1["BE-3 · plan_cycle"]
    n2["BE-7 · verify"]
  end
  n0 -->|"LINK-2"| n1
~~~

**BE-3 · plan_cycle**　app/skills/verify-code-logic/scripts/workflow_cycle.py L119

command 先經 upgrade_approvals 還原，再由 plan_cycle 合併未決及暫緩批次。matched 對連結檢查比對套件、檢查和原輸入。直接呼叫則核對變體並排除 source 和非產品結果。

承諾　CLAIM-3、CLAIM-9
差異　CHANGE-a0d1471a75bee14e23f444db、CHANGE-ebe61fd2497934b3adcb4550、CHANGE-cc44a0bbf4bdad791794b078、CHANGE-67c31276ee72fde5e0f5f711、CHANGE-2ee26783a8d86d70087e4abb、CHANGE-a53a2cb8f3b076257f5060a4

**BE-7 · verify**　app/skills/verify-code-logic/scripts/targeted.py L238

verify 第 264 行將目前函式表交給 adapter。第 212 至 218 行以 unique 逐一核對新舊目標，查驗原始檔與函式行區間後才能進入 observe。

承諾　CLAIM-8
差異　CHANGE-938a90e772ed61d9ac2ff857、CHANGE-eadae0174a7f4ff5a3fac951、CHANGE-3b1fa1b1c187815db56aa072

| 關係 | 入口或呼叫位置 | 審查判斷 | 案例與依據 | 實測收據 |
| --- | --- | --- | --- | --- |
| LINK-2 | BE-3 L119 | 迭代工作流程重算時，test_pending 驗證未決批次未因新樣本只剩 0 而消失，且原期望復現才解除。 | CLAIM-3 · CASE-03 · 原始碼審查與具名測試 | [TEST-2](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json) · test_verification_history.EvidenceTests.test_pending |

### CMP-3　測試證據

~~~mermaid
flowchart LR
  n0["專案維護者"]
  subgraph scope["測試證據"]
    n1["BE-6 · assertion_locals"]
  end
  n0 -->|"LINK-3"| n1
~~~

**BE-6 · assertion_locals**　app/skills/verify-code-logic/scripts/mutants.py L35

suite 第 313 至 315 行為測試及產品建立 assertion_locals 資料。TEST_PY 以 local_sites 確認實際讀寫，Observed.propagate 在賦值處停止，直接回傳變數或讀入斷言才續傳。

承諾　CLAIM-14、CLAIM-7
差異　CHANGE-9c950f0fa36de00e56c0633e、CHANGE-68d4f3b94c405ff1875abd0c、CHANGE-469c5abf9c20f1c6bfe1addb、CHANGE-fcaac050a8ce6c2bc24b0bd3、CHANGE-17657c8be6b5d3b9c91cc8e2、CHANGE-caa5ac37ed17416cce8446f7、CHANGE-6a902d756ca4e69ebd111a4b、CHANGE-f6cdc9c4d25e17bf4a89a39f、CHANGE-87aec648e2f37a0cb1e8e371、CHANGE-918eff9e602b58ca6df3fb22、CHANGE-afe9a6cab91e8b4ccfc83ba2、CHANGE-38f508ff6de39535fa353d25、CHANGE-359ec88f0eba63cc0f10a4df、CHANGE-ca06364bff917c544031d0b1、CHANGE-7c646711933f4738c2d78daf、CHANGE-1b701b4492fe3385b37c4d3a、CHANGE-a4eb67fb34f09d7497800438、CHANGE-17b2c30767cfad94720e4507

| 關係 | 入口或呼叫位置 | 審查判斷 | 案例與依據 | 實測收據 |
| --- | --- | --- | --- | --- |
| LINK-3 | BE-6 L35 | 檢查測試來源時，test_ignored 經 suite 執行原生 unittest，常數回傳只認列外層，變數回傳才認列被呼叫者。 | CLAIM-7 · CASE-07 · 原始碼審查與具名測試 | [TEST-2](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json) · test_verification_history.EvidenceTests.test_ignored |

### CMP-4　替身與執行觀測

~~~mermaid
flowchart LR
  n0["專案維護者"]
  subgraph scope["替身與執行觀測"]
    n1["BE-4 · reset"]
    n2["BE-5 · trace_source"]
    n3["BE-8 · child_observations"]
    n4["BE-9 · python_config"]
    n5["BE-10 · support_files"]
    n6["BE-11 · seed"]
  end
  n0 -->|"LINK-4"| n3
~~~

**BE-4 · reset**　app/skills/verify-code-logic/scripts/native/driver.py L359

reset 位於原生 Python 驅動，負責呼叫前的追蹤初始化。實際異動在同檔第 450 至 453 行，逐筆捕捉具名稱的 ImportError 並輸出 environment 給 measure.run_batch。

承諾　CLAIM-5
差異　CHANGE-a96ccdbae242b4f45fe72b37

**BE-5 · trace_source**　app/skills/verify-code-logic/scripts/instrument.py L272

trace_source 是插樁檔的定位符號。executor.stage 使用同檔的 CS_TRACE 與 JAVA_TRACE。第 127 行在 C# 保留 stage，第 161 至 175 行標記 Java 反射、建構、呼叫及輸出轉換。

承諾　CLAIM-6
差異　CHANGE-8ec47a19c8b15fe44eb654aa、CHANGE-c1a9c27768fc052e826b28d2、CHANGE-d0a0eedc5a6bee64a980b87a、CHANGE-3791790cedb7a464eea07a54、CHANGE-6d5ea107eb5e05a9d294c032、CHANGE-19d6bbe5a71894423cb12840

**BE-8 · child_observations**　app/skills/verify-code-logic/scripts/measure.py L88

results 透過 child_observations 重建平衡子呼叫。第 118 行呼叫 compare 時指定 nested，對缺效果的符合回傳記錄部分觀測，純回傳仍可命中。另核對 dispatch_one 接收 seed 已排入的建構變體。

承諾　CLAIM-10
差異　CHANGE-9c3e9049fcbc9c6c08ccf850、CHANGE-f557134c56bb76ea68fb3222、CHANGE-35c1bceb54cf4b42cf073aa5、CHANGE-b12104e0fcf1585e566bcb4b、CHANGE-db50b40a9b25ae95d85a9ebd

**BE-9 · python_config**　app/skills/verify-code-logic/scripts/executor.py L230

executor.stage 第 332 行取變體後呼叫 python_config。第 244 行只在個案傳入關鍵字且頂層未明示 constructor 時移除推導值，之後套用個案設定。

承諾　CLAIM-11
差異　CHANGE-27563b7a75527b04dac6be7b

**BE-10 · support_files**　app/skills/verify-code-logic/scripts/environment.py L106

environment.plan 第 292 行讀 support_files，從產品與已知支援檔出發，以 AST 展開絕對與相對匯入，遇到已收集檔不重複排入。executor.stage 依清單複製。

承諾　CLAIM-12
差異　CHANGE-6cc3c9fd3047c0f4bb92cc48、CHANGE-23af67fcb47fcdca1d82e1a7、CHANGE-29cebd4d955afab312e67c7a、CHANGE-62277022a3b7d727b94032c5、CHANGE-9d7d85cf50e41d58f6ac0000

**BE-11 · seed**　app/skills/verify-code-logic/scripts/paths.py L32

paths.quantum 第 140 行把完整案例交給 seed。建構缺口和案例明示參數同時成立才將間接入口排為待執行，measure.dispatch_one 處理變體，取得有效結果後再清除該建構缺口。

承諾　CLAIM-11
差異　CHANGE-9f24e1793309f05263ae6e3d

| 關係 | 入口或呼叫位置 | 審查判斷 | 案例與依據 | 實測收據 |
| --- | --- | --- | --- | --- |
| LINK-4 | BE-8 L88 | 維護者檢查子呼叫時，test_nested 讀回實際追蹤。空效果欄位不會成為假差異，新增純回傳規則仍可匹配。 | CLAIM-10 · CASE-10 · 原始碼審查與具名測試 | [TEST-2](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json) · test_verification_history.EvidenceTests.test_nested |


## 使用者功能地圖

| 功能與 CASE | 前提與使用者操作 | 預期結果 | 本版觀測 | 檢查收據 | 需求與承諾 |
|---|---|---|---|---|---|
| 修正開工授權、改前基準和驗證證據的十四項誤判 · CASE-01 | 透過 @harness 來修正登入問題，先等主管核准或禁止開工 → 檢查完整原話 | 拒絕登錄實作授權 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/94f3c9bd1c9073c8ad8426c5460d0ab34a5f540bdd73a1f9d31b0a9b932df1ad.json) | REQ-1、AC-1、CLAIM-1 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 · CASE-02 | 針對需求實作方式寫一份計畫或把修正方法列成計畫 → 辨認交付目的 | 停在規劃，拒絕開工 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/94f3c9bd1c9073c8ad8426c5460d0ab34a5f540bdd73a1f9d31b0a9b932df1ad.json) | REQ-2、AC-1、CLAIM-2 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 · CASE-13 | 請依照規格立即實作、繼續實作或依照計畫完成實作 → 比對動詞與前置條件 | 明確指令可登錄，帶先確認仍拒絕 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/94f3c9bd1c9073c8ad8426c5460d0ab34a5f540bdd73a1f9d31b0a9b932df1ad.json) | REQ-13、AC-1、CLAIM-13 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 · CASE-03 | 已確認輸入 99 實得 8 且預期 99，尚未核准或只記錄受阻，後續僅測 0 → 重算原範圍 | 保留原批次，原輸入與預期實測相符後才能解除 | 具名測試通過 1/1，未指定讀值 | [TEST-2 PASS](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json) | REQ-3、AC-2、CLAIM-3 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 · CASE-08 | 同名定向檢查從 fee 改指 shipping → 依核准反例重驗 | 標為未驗證，禁止呼叫錯誤的轉接程式 | 具名測試通過 1/1，未指定讀值 | [TEST-2 PASS](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json) | REQ-8、AC-2、CLAIM-8 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 · CASE-04 | 移除設計列明的 old.py，僅建立預審骨架 → 嘗試登錄 baseline 及 red | 拒絕兩者並列明舊檔 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/94f3c9bd1c9073c8ad8426c5460d0ab34a5f540bdd73a1f9d31b0a9b932df1ad.json) | REQ-4、AC-3、CLAIM-4 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 · CASE-05 | 輸入 1 才載入缺少的模組，輸入 0 正常 → 以同一批次跑兩個輸入 | 缺件只列未驗證，正常樣本照常比對 | 具名測試通過 1/1，未指定讀值 | [TEST-2 PASS](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json) | REQ-5、AC-4、CLAIM-5 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 · CASE-06 | Java 回傳 Map 或 C# 回傳 Type → 使用原生執行器編碼 | 兩個驅動都回報 encode，不能確認業務差異 | 具名測試通過 1/1，未指定讀值 | [TEST-2 PASS](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json) | REQ-6、AC-4、CLAIM-6 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 · CASE-10 | 直接呼叫符合空呼叫次數，間接呼叫只記錄參數與回傳 → 比較含副作用及純回傳兩種規則 | 間接呼叫略過缺副作用的規則，純回傳仍核對 | 具名測試通過 1/1，未指定讀值 | [TEST-2 PASS](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json) | REQ-10、AC-4、CLAIM-10 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 · CASE-07 | total 暫存 fee 結果卻回傳常數 1 → 核對斷言歸屬 | 只有 total 得分，改為回傳該變數才連到 fee | 具名測試通過 1/1，未指定讀值 | [TEST-2 PASS](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json) | REQ-7、AC-5、CLAIM-7 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 · CASE-14 | 同一行先後賦值給 unused 與 amount，只斷言 amount → 交換順序查斷言歸屬 | 兩種順序都只認列 total | 具名測試通過 1/1，未指定讀值 | [TEST-2 PASS](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json) | REQ-14、AC-5、CLAIM-14 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 · CASE-09 | 2.3.0 的直接呼叫曾暫緩，原始報告和同一輸入正確結果均可用 → 以原始紀錄還原呼叫後核對 | 相同條件下可解除，缺樣本仍保留 | 具名測試通過 1/1，未指定讀值 | [TEST-2 PASS](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json) | REQ-9、AC-6、CLAIM-9 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 · CASE-11 | 個別輸入傳 tax=2 與位置引數 4，建構子可用位置或僅用關鍵字 → 執行替身案例並查排程 | 結果為 6，僅關鍵字的案例也能排程 | 具名測試通過 1/1，未指定讀值 | [TEST-2 PASS](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json) | REQ-11、AC-6、CLAIM-11 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 · CASE-12 | 產品從 tests 匯入 helpers，helpers 以相對路徑匯入 rates → 建立隔離副本執行 4 加 2 | 收集初始化、helpers 和 rates，結果為 6，排除無關測試 | 具名測試通過 1/1，未指定讀值 | [TEST-2 PASS](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json) | REQ-12、AC-6、CLAIM-12 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 · CASE-15 | 本次直接要求修正十四個問題或實作核准流程 → 比對明確動作與問句 | 保留授權，問句仍須拒絕 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/94f3c9bd1c9073c8ad8426c5460d0ab34a5f540bdd73a1f9d31b0a9b932df1ad.json) | REQ-15、AC-7、CLAIM-15 |

## 靜態檢查

掃描 29 個檔案，結果 PASS。

## 統一領域語言

[工作詞彙表](GLOSSARY.md)

- TECH-1　implementation_instruction → 
- TECH-2　_workflow → 
- TECH-3　plan_cycle → 
- TECH-4　reset → 
- TECH-5　trace_source → 
- TECH-6　assertion_locals → 
- TECH-7　verify → 
- TECH-8　child_observations → 
- TECH-9　python_config → 
- TECH-10　support_files → 
- TECH-11　seed → 

## 語意規則與探索

- RULE-01 · SRC-1　請幫我透過 @harness 來修正這14個問題 → CLAIM-1
- RULE-02 · SRC-1　請幫我透過 @harness 來修正這14個問題 → CLAIM-2
- RULE-03 · SRC-1　請幫我透過 @harness 來修正這14個問題 → CLAIM-3
- RULE-04 · SRC-1　請幫我透過 @harness 來修正這14個問題 → CLAIM-4
- RULE-05 · SRC-1　請幫我透過 @harness 來修正這14個問題 → CLAIM-5
- RULE-06 · SRC-1　請幫我透過 @harness 來修正這14個問題 → CLAIM-6
- RULE-07 · SRC-1　請幫我透過 @harness 來修正這14個問題 → CLAIM-7
- RULE-08 · SRC-1　請幫我透過 @harness 來修正這14個問題 → CLAIM-8
- RULE-09 · SRC-1　請幫我透過 @harness 來修正這14個問題 → CLAIM-9
- RULE-10 · SRC-1　請幫我透過 @harness 來修正這14個問題 → CLAIM-10
- RULE-11 · SRC-1　請幫我透過 @harness 來修正這14個問題 → CLAIM-11
- RULE-12 · SRC-1　請幫我透過 @harness 來修正這14個問題 → CLAIM-12
- RULE-13 · SRC-1　請幫我透過 @harness 來修正這14個問題 → CLAIM-13
- RULE-14 · SRC-1　請幫我透過 @harness 來修正這14個問題 → CLAIM-14
- RULE-15 · SRC-1　請幫我透過 @harness 來修正這14個問題 → CLAIM-15

## 決議與回歸案例


## CLAIM-1　拒絕登錄實作授權

透過 @harness 來修正登入問題，先等主管核准或禁止開工。禁止 把有條件的請求當成授權。

風險 critical　驗法 檢查完整原話

SRC-1 → REQ-1 → AC-1 → BE-1 → TASK-1

對應差異　CHANGE-1b8c8bea884918abb2a1db6d, CHANGE-c5ef2887913bd76616e6e7f4, CHANGE-27338121b1f1969b77b10bb0, CHANGE-0f7dee252fac151cf65d4582

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-01 · TEST-1 · test_grant_history.GrantTests.test_hold | 拒絕登錄實作授權 | app/skills/harness/tests/test_grant_history.py L19 | [PASS](evidence/94f3c9bd1c9073c8ad8426c5460d0ab34a5f540bdd73a1f9d31b0a9b932df1ad.json) |

- FAULT-1　[PASS](evidence/94f3c9bd1c9073c8ad8426c5460d0ab34a5f540bdd73a1f9d31b0a9b932df1ad.json)　skills/harness/scripts/intake.py → test_grant_history.GrantTests.test_hold　預期失敗訊息「approval condition ignored」

## CLAIM-2　停在規劃，拒絕開工

針對需求實作方式寫一份計畫或把修正方法列成計畫。禁止 從名詞片語截取動作。

風險 critical　驗法 辨認交付目的

SRC-1 → REQ-2 → AC-1 → BE-1 → TASK-1

對應差異　CHANGE-27338121b1f1969b77b10bb0, CHANGE-0f7dee252fac151cf65d4582

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-02 · TEST-1 · test_grant_history.GrantTests.test_plan | 停在規劃，拒絕開工 | app/skills/harness/tests/test_grant_history.py L24 | [PASS](evidence/94f3c9bd1c9073c8ad8426c5460d0ab34a5f540bdd73a1f9d31b0a9b932df1ad.json) |

- FAULT-2　[PASS](evidence/94f3c9bd1c9073c8ad8426c5460d0ab34a5f540bdd73a1f9d31b0a9b932df1ad.json)　skills/harness/scripts/intake.py → test_grant_history.GrantTests.test_plan　預期失敗訊息「document request authorized」

## CLAIM-3　保留原批次，原輸入與預期實測相符後才能解除

已確認輸入 99 實得 8 且預期 99，尚未核准或只記錄受阻，後續僅測 0。禁止 漏驗卻宣告完成。

風險 critical　驗法 重算原範圍

SRC-1 → REQ-3 → AC-2 → BE-3 → TASK-2

對應差異　CHANGE-a0d1471a75bee14e23f444db, CHANGE-ebe61fd2497934b3adcb4550, CHANGE-cc44a0bbf4bdad791794b078, CHANGE-67c31276ee72fde5e0f5f711, CHANGE-2ee26783a8d86d70087e4abb, CHANGE-aaa7bca9b3c94c5fefc75d01

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-03 · TEST-2 · test_verification_history.EvidenceTests.test_pending | 保留原批次，原輸入與預期實測相符後才能解除 | app/tests/verify_code_logic/test_verification_history.py L64 | [PASS](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json) |

- FAULT-3　[PASS](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json)　skills/verify-code-logic/scripts/workflow_cycle.py → test_verification_history.EvidenceTests.test_pending　預期失敗訊息「pending witness vanished」

## CLAIM-4　拒絕兩者並列明舊檔

移除設計列明的 old.py，僅建立預審骨架。禁止 將改後行為當成初始基準。

風險 standard　驗法 嘗試登錄 baseline 及 red

SRC-1 → REQ-4 → AC-3 → BE-2 → TASK-1

對應差異　CHANGE-ccede9ce469d4a2c12f05c7b, CHANGE-0f7dee252fac151cf65d4582

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-04 · TEST-1 · test_grant_history.GrantTests.test_removed | 拒絕兩者並列明舊檔 | app/skills/harness/tests/test_grant_history.py L39 | [PASS](evidence/94f3c9bd1c9073c8ad8426c5460d0ab34a5f540bdd73a1f9d31b0a9b932df1ad.json) |

## CLAIM-5　缺件只列未驗證，正常樣本照常比對

輸入 1 才載入缺少的模組，輸入 0 正常。禁止 把環境問題判為產品差異。

風險 standard　驗法 以同一批次跑兩個輸入

SRC-1 → REQ-5 → AC-4 → BE-4 → TASK-2

對應差異　CHANGE-a96ccdbae242b4f45fe72b37, CHANGE-aaa7bca9b3c94c5fefc75d01

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-05 · TEST-2 · test_verification_history.EvidenceTests.test_lazy | 缺件只列未驗證，正常樣本照常比對 | app/tests/verify_code_logic/test_verification_history.py L82 | [PASS](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json) |

## CLAIM-6　兩個驅動都回報 encode，不能確認業務差異

Java 回傳 Map 或 C# 回傳 Type。禁止 把編碼錯誤當業務例外。

風險 standard　驗法 使用原生執行器編碼

SRC-1 → REQ-6 → AC-4 → BE-5 → TASK-2

對應差異　CHANGE-8ec47a19c8b15fe44eb654aa, CHANGE-c1a9c27768fc052e826b28d2, CHANGE-d0a0eedc5a6bee64a980b87a, CHANGE-3791790cedb7a464eea07a54, CHANGE-6d5ea107eb5e05a9d294c032, CHANGE-19d6bbe5a71894423cb12840, CHANGE-aaa7bca9b3c94c5fefc75d01

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-06 · TEST-2 · test_verification_history.EvidenceTests.test_encode | 兩個驅動都回報 encode，不能確認業務差異 | app/tests/verify_code_logic/test_verification_history.py L99 | [PASS](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json) |

## CLAIM-7　只有 total 得分，改為回傳該變數才連到 fee

total 暫存 fee 結果卻回傳常數 1。禁止 將無關呼叫算成測試。

風險 critical　驗法 核對斷言歸屬

SRC-1 → REQ-7 → AC-5 → BE-6 → TASK-2

對應差異　CHANGE-9c950f0fa36de00e56c0633e, CHANGE-68d4f3b94c405ff1875abd0c, CHANGE-469c5abf9c20f1c6bfe1addb, CHANGE-17657c8be6b5d3b9c91cc8e2, CHANGE-f6cdc9c4d25e17bf4a89a39f, CHANGE-87aec648e2f37a0cb1e8e371, CHANGE-918eff9e602b58ca6df3fb22, CHANGE-afe9a6cab91e8b4ccfc83ba2, CHANGE-38f508ff6de39535fa353d25, CHANGE-359ec88f0eba63cc0f10a4df, CHANGE-ca06364bff917c544031d0b1, CHANGE-7c646711933f4738c2d78daf, CHANGE-1b701b4492fe3385b37c4d3a, CHANGE-a4eb67fb34f09d7497800438, CHANGE-17b2c30767cfad94720e4507, CHANGE-aaa7bca9b3c94c5fefc75d01

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-07 · TEST-2 · test_verification_history.EvidenceTests.test_ignored | 只有 total 得分，改為回傳該變數才連到 fee | app/tests/verify_code_logic/test_verification_history.py L114 | [PASS](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json) |

- FAULT-7　[PASS](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json)　skills/verify-code-logic/scripts/mutants.py → test_verification_history.EvidenceTests.test_ignored　預期失敗訊息「ignored product result credited」

## CLAIM-8　標為未驗證，禁止呼叫錯誤的轉接程式

同名定向檢查從 fee 改指 shipping。禁止 新目標替舊函式取得通過。

風險 critical　驗法 依核准反例重驗

SRC-1 → REQ-8 → AC-2 → BE-7 → TASK-2

對應差異　CHANGE-938a90e772ed61d9ac2ff857, CHANGE-eadae0174a7f4ff5a3fac951, CHANGE-3b1fa1b1c187815db56aa072, CHANGE-aaa7bca9b3c94c5fefc75d01

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-08 · TEST-2 · test_verification_history.EvidenceTests.test_mapping | 標為未驗證，禁止呼叫錯誤的轉接程式 | app/tests/verify_code_logic/test_verification_history.py L131 | [PASS](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json) |

- FAULT-8　[PASS](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json)　skills/verify-code-logic/scripts/targeted.py → test_verification_history.EvidenceTests.test_mapping　預期失敗訊息「retargeted check accepted」

## CLAIM-9　相同條件下可解除，缺樣本仍保留

2.3.0 的直接呼叫曾暫緩，原始報告和同一輸入正確結果均可用。禁止 可復原的暫緩項永遠不能結束。

風險 standard　驗法 以原始紀錄還原呼叫後核對

SRC-1 → REQ-9 → AC-6 → BE-3 → TASK-2

對應差異　CHANGE-95bd41c5297c4e6a1edbe1ea, CHANGE-327ede3a63bfdd7d3a1bb6d9, CHANGE-a0d1471a75bee14e23f444db, CHANGE-ebe61fd2497934b3adcb4550, CHANGE-cc44a0bbf4bdad791794b078, CHANGE-67c31276ee72fde5e0f5f711, CHANGE-58f412fe6b225f2f3ef1a3a5, CHANGE-a53a2cb8f3b076257f5060a4, CHANGE-7846763fb6b17668105cd7d6, CHANGE-aaa7bca9b3c94c5fefc75d01

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-09 · TEST-2 · test_verification_history.EvidenceTests.test_legacy | 相同條件下可解除，缺樣本仍保留 | app/tests/verify_code_logic/test_verification_history.py L157 | [PASS](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json) |

## CLAIM-10　間接呼叫略過缺副作用的規則，純回傳仍核對

直接呼叫符合空呼叫次數，間接呼叫只記錄參數與回傳。禁止 憑缺失欄位建立假差異。

風險 standard　驗法 比較含副作用及純回傳兩種規則

SRC-1 → REQ-10 → AC-4 → BE-8 → TASK-2

對應差異　CHANGE-9c3e9049fcbc9c6c08ccf850, CHANGE-f557134c56bb76ea68fb3222, CHANGE-35c1bceb54cf4b42cf073aa5, CHANGE-b12104e0fcf1585e566bcb4b, CHANGE-db50b40a9b25ae95d85a9ebd, CHANGE-aaa7bca9b3c94c5fefc75d01

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-10 · TEST-2 · test_verification_history.EvidenceTests.test_nested | 間接呼叫略過缺副作用的規則，純回傳仍核對 | app/tests/verify_code_logic/test_verification_history.py L169 | [PASS](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json) |

## CLAIM-11　結果為 6，僅關鍵字的案例也能排程

個別輸入傳 tax=2 與位置引數 4，建構子可用位置或僅用關鍵字。禁止 自動推導重複傳參或略過有效案例。

風險 standard　驗法 執行替身案例並查排程

SRC-1 → REQ-11 → AC-6 → BE-9, BE-11 → TASK-2

對應差異　CHANGE-27563b7a75527b04dac6be7b, CHANGE-5fd826976204dce22f6a5a30, CHANGE-752e32ecee7c90af2e3d932a, CHANGE-9f24e1793309f05263ae6e3d, CHANGE-aaa7bca9b3c94c5fefc75d01

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-11 · TEST-2 · test_verification_history.EvidenceTests.test_keywords | 結果為 6，僅關鍵字的案例也能排程 | app/tests/verify_code_logic/test_verification_history.py L181 | [PASS](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json) |

## CLAIM-12　收集初始化、helpers 和 rates，結果為 6，排除無關測試

產品從 tests 匯入 helpers，helpers 以相對路徑匯入 rates。禁止 缺少合法相依或載入無關檔案。

風險 standard　驗法 建立隔離副本執行 4 加 2

SRC-1 → REQ-12 → AC-6 → BE-10 → TASK-2

對應差異　CHANGE-6cc3c9fd3047c0f4bb92cc48, CHANGE-23af67fcb47fcdca1d82e1a7, CHANGE-29cebd4d955afab312e67c7a, CHANGE-62277022a3b7d727b94032c5, CHANGE-9d7d85cf50e41d58f6ac0000, CHANGE-aaa7bca9b3c94c5fefc75d01

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-12 · TEST-2 · test_verification_history.EvidenceTests.test_support | 收集初始化、helpers 和 rates，結果為 6，排除無關測試 | app/tests/verify_code_logic/test_verification_history.py L197 | [PASS](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json) |

## CLAIM-13　明確指令可登錄，帶先確認仍拒絕

請依照規格立即實作、繼續實作或依照計畫完成實作。禁止 誤拒明確指示。

風險 standard　驗法 比對動詞與前置條件

SRC-1 → REQ-13 → AC-1 → BE-1 → TASK-1

對應差異　CHANGE-a358b1811570f7eb0df524ef, CHANGE-0f7dee252fac151cf65d4582

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-13 · TEST-1 · test_grant_history.GrantTests.test_qualifiers | 明確指令可登錄，帶先確認仍拒絕 | app/skills/harness/tests/test_grant_history.py L45 | [PASS](evidence/94f3c9bd1c9073c8ad8426c5460d0ab34a5f540bdd73a1f9d31b0a9b932df1ad.json) |

## CLAIM-14　兩種順序都只認列 total

同一行先後賦值給 unused 與 amount，只斷言 amount。禁止 同一行的另一函式取得斷言。

風險 standard　驗法 交換順序查斷言歸屬

SRC-1 → REQ-14 → AC-5 → BE-6 → TASK-2

對應差異　CHANGE-9c950f0fa36de00e56c0633e, CHANGE-68d4f3b94c405ff1875abd0c, CHANGE-469c5abf9c20f1c6bfe1addb, CHANGE-fcaac050a8ce6c2bc24b0bd3, CHANGE-17657c8be6b5d3b9c91cc8e2, CHANGE-caa5ac37ed17416cce8446f7, CHANGE-6a902d756ca4e69ebd111a4b, CHANGE-f6cdc9c4d25e17bf4a89a39f, CHANGE-918eff9e602b58ca6df3fb22, CHANGE-7c646711933f4738c2d78daf, CHANGE-1b701b4492fe3385b37c4d3a, CHANGE-a4eb67fb34f09d7497800438, CHANGE-17b2c30767cfad94720e4507, CHANGE-aaa7bca9b3c94c5fefc75d01

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-14 · TEST-2 · test_verification_history.EvidenceTests.test_same_line | 兩種順序都只認列 total | app/tests/verify_code_logic/test_verification_history.py L204 | [PASS](evidence/42e4c3b9b2977481f784ab9a2b9c04b5d4cb73904bcb55146519a43b22c4e042.json) |

## CLAIM-15　保留授權，問句仍須拒絕

本次直接要求修正十四個問題或實作核准流程。禁止 擴大拒絕範圍。

風險 standard　驗法 比對明確動作與問句

SRC-1 → REQ-15 → AC-7 → BE-1 → TASK-1

對應差異　CHANGE-27338121b1f1969b77b10bb0, CHANGE-0f7dee252fac151cf65d4582

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-15 · TEST-1 · test_grant_history.GrantTests.test_preserve | 保留授權，問句仍須拒絕 | app/skills/harness/tests/test_grant_history.py L49 | [PASS](evidence/94f3c9bd1c9073c8ad8426c5460d0ab34a5f540bdd73a1f9d31b0a9b932df1ad.json) |

## 差異反查

| 編號與位置 | 類別 | 依據 | 理由及影響 |
|---|---|---|---|
| CHANGE-f03658feaab575c325db2a40 · app/.github/workflows/harness-70.yml -[1, 1] +[1, 1] | technical | TASK-1 | 工作流程名稱同步修補版 CI 顯示 7.0.6。 |
| CHANGE-30d1245940059f6280a5b95c · app/README.md -[1, 1] +[1, 1] | technical | TASK-1 | 首頁標題同步發布檔 標題對應 7.0.6。 |
| CHANGE-b09ec641d49f72f4175e1432 · app/README.md -[5, 1] +[5, 1] | technical | TASK-1 | 更新首頁三個下載連結 讀者可取得新範例、技能與 VSIX。 |
| CHANGE-bb4074cd188eaa017841eb61 · app/dist/SHA256SUMS.txt -[1, 58] +[1, 61] | technical | TASK-1 | 列出三個新封裝的 SHA-256 逐檔重算均相符。 |
| CHANGE-e2af199012fdbdc846ecf287 · app/dist/harness-example-7.0.6.zip -[1, 0] +[1, 0] | technical | TASK-1 | 加入範例壓縮包 0f8f221c 開頭的封裝可讀，共 152 項。 |
| CHANGE-c74072fbc0ba5644d75a6a1b · app/dist/harness-skill-7.0.6.zip -[1, 0] +[1, 0] | technical | TASK-1 | 新增獨立 Harness 套件 bfaf1437 開頭的壓縮檔有 146 項。 |
| CHANGE-ddeda4c7ebd26995275895c6 · app/dist/harness-workflow-7.0.6.vsix -[1, 0] +[1, 0] | technical | TASK-1 | 封裝 VS Code 擴充功能 5f119cd1 開頭的 VSIX 包含 154 項。 |
| CHANGE-fd0f7e61c627ccd28391e3c2 · app/dist/verify-code-logic-2.3.3.sha256 -[1, 0] +[1, 1] | technical | TASK-2 | 為驗證工具建立獨立校驗值 核對 a5774e8a 開頭的實際摘要相符。 |
| CHANGE-6174b66a3bf2c53ab0a3611f · app/dist/verify-code-logic-2.3.3.zip -[1, 0] +[1, 0] | technical | TASK-2 | 封裝 Verify Code Logic 2.3.3 壓縮檔可讀，共 74 項。 |
| CHANGE-4cf631bade07545b2bdcd863 · app/docs/ci-gate-v7.0.yml -[39, 2] +[39, 2] | technical | TASK-1 | 同步 CI 範例的下載位置與預期摘要 7.0.6 連結對應本地封裝摘要，遠端下載未測。 |
| CHANGE-11e5975c8eeb80936b815089 · app/docs/replay-v7.0.json -[2, 1] +[2, 1] | technical | TASK-1 | 使重播資料引用本版範例 對應本地可讀取的 7.0.6 檔名。 |
| CHANGE-c62934e60b2cae9ef62601e7 · app/docs/verify-code-logic.md -[1, 1] +[1, 1] | technical | TASK-2 | 同步獨立工具文件名稱 讀者看到 2.3.3。 |
| CHANGE-57c4f5b9b242a90707f7cd11 · app/docs/verify-code-logic.md -[5, 1] +[5, 1] | technical | TASK-2 | 更新安裝及摘要連結 兩個目標檔均可由文件位置找到。 |
| CHANGE-b63ff0d4e621b7250f153bfa · app/skills/harness/SKILL.md -[6, 1] +[6, 1] | technical | TASK-1 | 校正技能文件版號 技能標題為 7.0.6。 |
| CHANGE-6807b89b372069e5e6084615 · app/skills/harness/agents/openai.yaml -[2, 1] +[2, 1] | technical | TASK-1 | 校正技能顯示名稱 使用者可辨認修補版。 |
| CHANGE-a358b1811570f7eb0df524ef · app/skills/harness/scripts/intake.py -[341, 1] +[341, 1] | behavior | TASK-1, CLAIM-13, BE-1 | 補齊參照語與動詞之間的修飾詞 接受立即、繼續、完成等動作，仍經後續否決。 |
| CHANGE-1b8c8bea884918abb2a1db6d · app/skills/harness/scripts/intake.py -[385, 0] +[385, 5] | behavior | TASK-1, CLAIM-1, BE-1 | 辨認等待對象、禁止語句及轉折後的條件 包含但先等主管、須先經主管及不准開工時阻擋授權。 |
| CHANGE-c5ef2887913bd76616e6e7f4 · app/skills/harness/scripts/intake.py -[386, 2] +[391, 1] | behavior | TASK-1, CLAIM-1, BE-1 | 整合核准限制並加入只需等限制詞 避免僅要求規劃的後半句被前段修正動詞蓋過。 |
| CHANGE-27338121b1f1969b77b10bb0 · app/skills/harness/scripts/intake.py -[395, 1] +[399, 5] | behavior | TASK-1, CLAIM-1, CLAIM-2, CLAIM-15, BE-1 | 對照全文限制及尾段文件動詞和名詞 帶量詞或詳細程度的計畫請求留在規劃，核准功能等直接命令維持可授權。 |
| CHANGE-ccede9ce469d4a2c12f05c7b · app/skills/harness/scripts/workflow.py -[586, 6] +[586, 14] | behavior | TASK-1, CLAIM-4, BE-2 | 逐設計層核對主檔與移除路徑 拒絕刪除舊檔後補登初始結果，僅豁免核准新骨架。 |
| CHANGE-0f7dee252fac151cf65d4582 · app/skills/harness/tests/test_grant_history.py -[1, 0] +[1, 52] | test | TASK-1, CLAIM-1, CLAIM-2, CLAIM-4, CLAIM-13, CLAIM-15, CASE-01, CASE-02, CASE-04, CASE-13, CASE-15 | 新增五個授權與改前狀態測試 四項修錯及一項直接指令保留對照可分別定位。 |
| CHANGE-6cc3c9fd3047c0f4bb92cc48 · app/skills/verify-code-logic/scripts/environment.py -[111, 3] +[111, 19] | behavior | TASK-2, CLAIM-12, BE-10 | 建立支援檔的待查清單與父套件展開程序 每個索引內的支援檔只加入一次，包含所需初始化。 |
| CHANGE-23af67fcb47fcdca1d82e1a7 · app/skills/verify-code-logic/scripts/environment.py -[115, 1] +[131, 1] | behavior | TASK-2, CLAIM-12, BE-10 | 調整快速略過條件 位於套件內或已列入的模組即使沒有 tests 字樣仍會解析。 |
| CHANGE-29cebd4d955afab312e67c7a · app/skills/verify-code-logic/scripts/environment.py -[121, 0] +[137, 1] | behavior | TASK-2, CLAIM-12, BE-10 | 辨認由 tests 路徑載入的情境 限制附加的 tests 目錄搜尋。 |
| CHANGE-62277022a3b7d727b94032c5 · app/skills/verify-code-logic/scripts/environment.py -[122, 7] +[139, 11] | behavior | TASK-2, CLAIM-12, BE-10 | 解析 ImportFrom 相對層數和匯入名單 from tests import helpers 與 .rates 可連續展開。 |
| CHANGE-9d7d85cf50e41d58f6ac0000 · app/skills/verify-code-logic/scripts/environment.py -[130, 4] +[151, 5] | behavior | TASK-2, CLAIM-12, BE-10 | 按實際模組及來源目錄檢查候選 只傳出索引命中的支援檔，指定未引用的測試不在名單。 |
| CHANGE-27563b7a75527b04dac6be7b · app/skills/verify-code-logic/scripts/executor.py -[242, 0] +[242, 4] | behavior | TASK-2, CLAIM-11, BE-9 | 在個案套用關鍵字前清理推導位置參數 避免重複提供 tax，顯式的 constructor 仍可組合。 |
| CHANGE-8ec47a19c8b15fe44eb654aa · app/skills/verify-code-logic/scripts/instrument.py -[127, 1] +[127, 1] | behavior | TASK-2, CLAIM-6, BE-5 | C# 來源驅動及組件驅動都傳出 stage Type 序列化錯誤的階段不再遺失。 |
| CHANGE-c1a9c27768fc052e826b28d2 · app/skills/verify-code-logic/scripts/instrument.py -[161, 0] +[161, 1] | behavior | TASK-2, CLAIM-6, BE-5 | Java 反射查找前先標記 binding 可分辨方法解析與業務執行失敗。 |
| CHANGE-d0a0eedc5a6bee64a980b87a · app/skills/verify-code-logic/scripts/instrument.py -[165, 0] +[166, 1] | behavior | TASK-2, CLAIM-6, BE-5 | 建立 Java 物件前切到 constructor 建構故障不會被誤用為方法例外。 |
| CHANGE-3791790cedb7a464eea07a54 · app/skills/verify-code-logic/scripts/instrument.py -[167, 0] +[169, 1] | behavior | TASK-2, CLAIM-6, BE-5 | 反射執行前切換為 call 保留真正的產品例外判定。 |
| CHANGE-6d5ea107eb5e05a9d294c032 · app/skills/verify-code-logic/scripts/instrument.py -[168, 0] +[171, 1] | behavior | TASK-2, CLAIM-6, BE-5 | 取得回傳物件後切至 encode 不支援的 Map 於編碼階段失敗。 |
| CHANGE-19d6bbe5a71894423cb12840 · app/skills/verify-code-logic/scripts/instrument.py -[171, 1] +[175, 1] | behavior | TASK-2, CLAIM-6, BE-5 | 在 Java 錯誤輸出保留階段與類型 分流端可排除非產品結果。 |
| CHANGE-9c3e9049fcbc9c6c08ccf850 · app/skills/verify-code-logic/scripts/measure.py -[34, 1] +[34, 1] | behavior | TASK-2, CLAIM-10, BE-8 | 以僅限關鍵字的 nested 標示觀測範圍 現有直接比較預設不受影響。 |
| CHANGE-f557134c56bb76ea68fb3222 · app/skills/verify-code-logic/scripts/measure.py -[57, 0] +[57, 6] | behavior | TASK-2, CLAIM-10, BE-8 | 辨識間接呼叫缺少效果或錯誤代碼的規則 已知回傳一致但證據不足時不給該規則命中，也不虛構副作用。 |
| CHANGE-35c1bceb54cf4b42cf073aa5 · app/skills/verify-code-logic/scripts/measure.py -[112, 1] +[118, 1] | behavior | TASK-2, CLAIM-10, BE-8 | 子呼叫明示啟用間接比較 仍可對完整回傳做獨立判斷。 |
| CHANGE-5fd826976204dce22f6a5a30 · app/skills/verify-code-logic/scripts/measure.py -[307, 1] +[313, 2] | technical | TASK-2, CLAIM-11 | 串接 BE-11 已排入的建構變體 讓 seed 決定的案例進入 run_batch，普通間接入口仍略過。 |
| CHANGE-752e32ecee7c90af2e3d932a · app/skills/verify-code-logic/scripts/measure.py -[335, 0] +[342, 2] | technical | TASK-2, CLAIM-11 | 同步建構變體的有效觀測狀態 有效變體取得產品結果後清理已解的建構缺口。 |
| CHANGE-b12104e0fcf1585e566bcb4b · app/skills/verify-code-logic/scripts/measure.py -[372, 1] +[381, 1] | behavior | TASK-2, CLAIM-10, BE-8 | 分開間接部分觀測及完全沒有預期的例外 缺錯誤代碼時不重複宣告缺少整條預期。 |
| CHANGE-db50b40a9b25ae95d85a9ebd · app/skills/verify-code-logic/scripts/measure.py -[398, 1] +[407, 3] | behavior | TASK-2, CLAIM-10, BE-8 | 彙整時分開部分觀測與沒有適用規則 未測效果不引起無適用規則的誤報。 |
| CHANGE-9c950f0fa36de00e56c0633e · app/skills/verify-code-logic/scripts/mutants.py -[43, 3] +[43, 1] | behavior | TASK-2, CLAIM-7, CLAIM-14, BE-6 | 賦值辨識從逐行清除改為追蹤有值的指派 避免同行多項寫入共享清除時機。 |
| CHANGE-68d4f3b94c405ff1875abd0c · app/skills/verify-code-logic/scripts/mutants.py -[48, 1] +[46, 6] | behavior | TASK-2, CLAIM-7, CLAIM-14, BE-6 | 保留呼叫欄與接收變數行欄 同一行可區分多個目標，產品暫存也有接收位置。 |
| CHANGE-469c5abf9c20f1c6bfe1addb · app/skills/verify-code-logic/scripts/mutants.py -[76, 1] +[79, 1] | behavior | TASK-2, CLAIM-7, CLAIM-14, BE-6 | 改用多筆 results 決定是否建立追蹤資料 只有結果賦值而未直接斷言的產品函式仍能傳遞來源。 |
| CHANGE-fcaac050a8ce6c2bc24b0bd3 · app/skills/verify-code-logic/scripts/mutants.py -[115, 1] +[118, 1] | behavior | TASK-2, CLAIM-14, BE-6 | 重新命名位址蒐集函式以涵蓋讀寫 同一快取提供寫入及斷言讀取位置。 |
| CHANGE-17657c8be6b5d3b9c91cc8e2 · app/skills/verify-code-logic/scripts/mutants.py -[121, 0] +[124, 9] | behavior | TASK-2, CLAIM-7, CLAIM-14, BE-6 | 記錄 STORE 及 DELETE 等指令的實際變數與位置 同一行覆寫後不再沿用前次來源，兼顧合併指令。 |
| CHANGE-caa5ac37ed17416cce8446f7 · app/skills/verify-code-logic/scripts/mutants.py -[123, 1] +[135, 0] | behavior | TASK-2, CLAIM-14, BE-6 | 將位置讀取前移供寫入及讀取共用 刪去舊位置取值不影響後續欄位匹配。 |
| CHANGE-6a902d756ca4e69ebd111a4b · app/skills/verify-code-logic/scripts/mutants.py -[125, 1] +[136, 0] | behavior | TASK-2, CLAIM-14, BE-6 | 統一解析指令的單一或多個名稱 讀寫指令都由相同名稱序列匹配，避免重複解碼。 |
| CHANGE-f6cdc9c4d25e17bf4a89a39f · app/skills/verify-code-logic/scripts/mutants.py -[155, 6] +[165, 5] | behavior | TASK-2, CLAIM-7, CLAIM-14, BE-6 | 依實際執行的寫入替換來源，僅在測試載入時記分 未執行的行和產品內部讀值無法取得測試證據。 |
| CHANGE-87aec648e2f37a0cb1e8e371 · app/skills/verify-code-logic/scripts/mutants.py -[169, 0] +[178, 4] | behavior | TASK-2, CLAIM-7, BE-6 | 先記錄產品被呼叫，再為該函式設定區域追蹤 有區域綁定的產品仍能把本身交給外層斷言。 |
| CHANGE-918eff9e602b58ca6df3fb22 · app/skills/verify-code-logic/scripts/mutants.py -[171, 1] +[184, 3] | behavior | TASK-2, CLAIM-7, CLAIM-14, BE-6 | 對有綁定的產品與測試建立區域指令表 可辨識內層回傳及測試真正讀取的變數。 |
| CHANGE-afe9a6cab91e8b4ccfc83ba2 · app/skills/verify-code-logic/scripts/mutants.py -[175, 1] +[190, 1] | behavior | TASK-2, CLAIM-7, BE-6 | 保存正規化路徑供區分來源 產品框架毋須在測試索引內，仍可傳遞回傳來源。 |
| CHANGE-38f508ff6de39535fa353d25 · app/skills/verify-code-logic/scripts/mutants.py -[177, 4] +[192, 0] | behavior | TASK-2, CLAIM-7, BE-6 | 刪除移至追蹤開頭的重複產品處理 避免已處理的產品再次沿堆疊傳遞。 |
| CHANGE-359ec88f0eba63cc0f10a4df · app/skills/verify-code-logic/scripts/mutants.py -[184, 1] +[195, 1] | behavior | TASK-2, CLAIM-7, BE-6 | 尋找捕捉例外的外部測試框架時排除產品框架 只有測試端明確期待的例外可成為依據。 |
| CHANGE-ca06364bff917c544031d0b1 · app/skills/verify-code-logic/scripts/mutants.py -[190, 1] +[201, 1] | behavior | TASK-2, CLAIM-7, BE-6 | 在例外證據中還原測試檔路徑 記錄位置仍指向原測試而非產品。 |
| CHANGE-7c646711933f4738c2d78daf · app/skills/verify-code-logic/scripts/mutants.py -[210, 1] +[221, 1] | behavior | TASK-2, CLAIM-7, CLAIM-14, BE-6 | 限制到有結果賦值的受追蹤框架 一般呼叫仍向外尋找真正的斷言。 |
| CHANGE-1b701b4492fe3385b37c4d3a · app/skills/verify-code-logic/scripts/mutants.py -[212, 4] +[223, 7] | behavior | TASK-2, CLAIM-7, CLAIM-14, BE-6 | 以呼叫欄尋找正確接收位置，暫存時停止傳播 忽略值不記分，之後的實際回傳或斷言讀取才連上來源。 |
| CHANGE-a4eb67fb34f09d7497800438 · app/skills/verify-code-logic/scripts/mutants.py -[299, 0] +[313, 3] | behavior | TASK-2, CLAIM-7, CLAIM-14, BE-6 | 從隔離副本讀產品程式建立與測試分開的綁定 產品內層賦值也能辨認，測試仍用本次實際輸入。 |
| CHANGE-17b2c30767cfad94720e4507 · app/skills/verify-code-logic/scripts/mutants.py -[309, 1] +[326, 1] | behavior | TASK-2, CLAIM-7, CLAIM-14, BE-6 | 把兩類綁定一起交給 TEST_PY 執行追蹤可辨別資料來源與真正的測試斷言。 |
| CHANGE-a96ccdbae242b4f45fe72b37 · app/skills/verify-code-logic/scripts/native/driver.py -[450, 2] +[450, 4] | behavior | TASK-2, CLAIM-5, BE-4 | 在每筆原生驅動例外處理中識別有名稱的匯入失敗 缺模組保留診斷且 stage 為 environment，另一輸入可繼續。 |
| CHANGE-9f24e1793309f05263ae6e3d · app/skills/verify-code-logic/scripts/paths.py -[36, 1] +[36, 5] | behavior | TASK-2, CLAIM-11, BE-11 | 判斷帶建構設定且因建構而缺入口的變體 有效個案保留待執行空值，未設定的入口維持間接標記。 |
| CHANGE-95bd41c5297c4e6a1edbe1ea · app/skills/verify-code-logic/scripts/targeted.py -[90, 0] +[90, 4] | technical | TASK-2, CLAIM-9 | 抽取同一 FIX 識別碼函式供舊批次和新批次使用 暫緩及保留流程共用相同計算。 |
| CHANGE-327ede3a63bfdd7d3a1bb6d9 · app/skills/verify-code-logic/scripts/targeted.py -[138, 1] +[142, 1] | technical | TASK-2, CLAIM-9 | 在 retain 改用共用的群組識別函式 新建批次使用同一公式。 |
| CHANGE-938a90e772ed61d9ac2ff857 · app/skills/verify-code-logic/scripts/targeted.py -[202, 1] +[206, 1] | behavior | TASK-2, CLAIM-8, BE-7 | 交給 adapter 本版的函式清單 可在轉接前解析原見證及目前目標。 |
| CHANGE-eadae0174a7f4ff5a3fac951 · app/skills/verify-code-logic/scripts/targeted.py -[208, 0] +[212, 7] | behavior | TASK-2, CLAIM-8, BE-7 | 核對唯一目標及檔名行號歸屬 不符即中止，禁止錯誤的 shipping 派送。 |
| CHANGE-3b1fa1b1c187815db56aa072 · app/skills/verify-code-logic/scripts/targeted.py -[253, 1] +[264, 1] | behavior | TASK-2, CLAIM-8, BE-7 | 在 verify 傳入解析過的 funcs 同一批的所有見證都根據同一版目標檢查。 |
| CHANGE-a0d1471a75bee14e23f444db · app/skills/verify-code-logic/scripts/workflow_cycle.py -[20, 0] +[20, 1] | behavior | TASK-2, CLAIM-3, CLAIM-9, BE-3 | 載入共用產品結果資格判定 直接呼叫的歷史樣本可沿用 measure 對失敗階段的排除。 |
| CHANGE-ebe61fd2497934b3adcb4550 · app/skills/verify-code-logic/scripts/workflow_cycle.py -[104, 1] +[105, 1] | behavior | TASK-2, CLAIM-3, CLAIM-9, BE-3 | 比較前拒絕間接來源與無效結果 只有當版直接樣本才能解除原直接反例，排除初審以 total/0 代答的情況。 |
| CHANGE-cc44a0bbf4bdad791794b078 · app/skills/verify-code-logic/scripts/workflow_cycle.py -[196, 2] +[197, 8] | behavior | TASK-2, CLAIM-3, CLAIM-9, BE-3 | 將還原的暫緩批次對回原 ID 並保留待回覆群組 同一見證不會因新欄位重複建立核准要求。 |
| CHANGE-67c31276ee72fde5e0f5f711 · app/skills/verify-code-logic/scripts/workflow_cycle.py -[199, 4] +[206, 3] | behavior | TASK-2, CLAIM-3, CLAIM-9, BE-3 | 合併未曾決議的群組與最近仍暫緩的群組 縮小抽樣或只記錄受阻不會清除原見證。 |
| CHANGE-2ee26783a8d86d70087e4abb · app/skills/verify-code-logic/scripts/workflow_cycle.py -[205, 0] +[211, 1] | behavior | TASK-2, CLAIM-3, BE-3 | 追加舊批次後更新已存在識別碼集合 避免重複排入同一個尚未解除的群組。 |
| CHANGE-58f412fe6b225f2f3ef1a3a5 · app/skills/verify-code-logic/scripts/workflow_cycle.py -[418, 1] +[425, 1] | technical | TASK-2, CLAIM-9 | 更正文義涵蓋核准和暫緩兩種歷史 說明可還原的兩類紀錄。 |
| CHANGE-a53a2cb8f3b076257f5060a4 · app/skills/verify-code-logic/scripts/workflow_cycle.py -[421, 1] +[428, 1] | behavior | TASK-2, CLAIM-9, BE-3 | 讓缺少舊版直接參數綁定的 defer 也走歷史還原 以原始完整報告恢復目標和呼叫設定。 |
| CHANGE-7846763fb6b17668105cd7d6 · app/skills/verify-code-logic/scripts/workflow_cycle.py -[438, 1] +[445, 1] | technical | TASK-2, CLAIM-9 | 驗證原始批次識別時使用共用算法 避免升級及正常執行公式分歧。 |
| CHANGE-3b0cc8b428a200e950441d37 · app/tests/verify_code_logic/package_skill.py -[18, 1] +[18, 1] | technical | TASK-2 | 更新封裝測試的 ARCHIVE 常數 建立並檢查 2.3.3 版檔案。 |
| CHANGE-aaa7bca9b3c94c5fefc75d01 · app/tests/verify_code_logic/test_verification_history.py -[1, 0] +[1, 206] | test | TASK-2, CLAIM-3, CLAIM-5, CLAIM-6, CLAIM-7, CLAIM-8, CLAIM-9, CLAIM-10, CLAIM-11, CLAIM-12, CLAIM-14, CASE-03, CASE-05, CASE-06, CASE-07, CASE-08, CASE-09, CASE-10, CASE-11, CASE-12, CASE-14 | 新增十個證據歸屬和執行條件的回歸測試 保留失敗定位並加入對照，分開測量批次、驅動、追蹤和隔離執行。 |
| CHANGE-de0228b97b951e8fcf2660b3 · app/vscode-extension/README.md -[1, 1] +[1, 1] | technical | TASK-1 | 同步擴充功能說明版本 顯示 7.0.6。 |
| CHANGE-2d6f30b5ff3a2f55250eac8a · app/vscode-extension/package.json -[5, 1] +[5, 1] | technical | TASK-1 | 更新 VSIX 套件版本宣告 本地封裝對應 7.0.6。 |
