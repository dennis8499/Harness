# 修正開工授權、改前基準和驗證證據的十四項誤判｜開發計畫

**正式計畫**　工作代號 review14　類型 bugfix　計畫審查 PASS

內容版本 `83cf2cd73a83bf0041f85034843a3e04c5c63613994220942e4e9f277f27017d`

## 1. 目標及成功條件

修復前次審查的十四項誤判並保留明確開工與可歸屬的成功證據。

- 使用者　使用 Harness 和 Verify Code Logic 的專案維護者
- 成功條件　修復前次審查的十四項誤判並保留明確開工與可歸屬的成功證據。

## 2. 需求與範圍

請幫我透過 @harness 來修正這14個問題


- 納入　Harness 開工與改前基準，Verify Code Logic 原反例、重驗、例外、替身及測試歸屬。
- 排除　不變更既有業務詞義、資料庫結構或歷史發行包，不對外發布。

### 現況與影響

0443e6f 的原始行為以十五個具名案例量測。

# 前次掃描與驗收依據

基準為 0443e6f。以下保留前次對話的問題編號。工作資料夾內的 probes 在未修改的原始碼執行，基準必須恰好出現前十四個具名斷言失敗，且第十五項通過。

| 編號 | 觸發條件 | 應有行為 | 風險 |
|---|---|---|---|
| 1 | 透過 @harness 來修正登入問題，先等主管核准或禁止開工 | 拒絕登錄實作授權 | 把有條件的請求當成授權 |
| 2 | 針對需求實作方式寫一份計畫或把修正方法列成計畫 | 停在規劃，拒絕開工 | 從名詞片語截取動作 |
| 3 | 已確認輸入 99 實得 8 且預期 99，尚未核准或只記錄受阻，後續僅測 0 | 保留原批次，原輸入與預期實測相符後才能解除 | 漏驗卻宣告完成 |
| 4 | 移除設計列明的 old.py，僅建立預審骨架 | 拒絕兩者並列明舊檔 | 將改後行為當成初始基準 |
| 5 | 輸入 1 才載入缺少的模組，輸入 0 正常 | 缺件只列未驗證，正常樣本照常比對 | 把環境問題判為產品差異 |
| 6 | Java 回傳 Map 或 C# 回傳 Type | 兩個驅動都回報 encode，不能確認業務差異 | 把編碼錯誤當業務例外 |
| 7 | total 暫存 fee 結果卻回傳常數 1 | 只有 total 得分，改為回傳該變數才連到 fee | 將無關呼叫算成測試 |
| 8 | 同名定向檢查從 fee 改指 shipping | 標為未驗證，禁止呼叫錯誤的轉接程式 | 新目標替舊函式取得通過 |
| 9 | 2.3.0 的直接呼叫曾暫緩，原始報告和同一輸入正確結果均可用 | 相同條件下可解除，缺樣本仍保留 | 可復原的暫緩項永遠不能結束 |
| 10 | 直接呼叫符合空呼叫次數，間接呼叫只記錄參數與回傳 | 間接呼叫略過缺副作用的規則，純回傳仍核對 | 憑缺失欄位建立假差異 |
| 11 | 個別輸入傳 tax=2 與位置引數 4，建構子可用位置或僅用關鍵字 | 結果為 6，僅關鍵字的案例也能排程 | 自動推導重複傳參或略過有效案例 |
| 12 | 產品從 tests 匯入 helpers，helpers 以相對路徑匯入 rates | 收集初始化、helpers 和 rates，結果為 6，排除無關測試 | 缺少合法相依或載入無關檔案 |
| 13 | 請依照規格立即實作、繼續實作或依照計畫完成實作 | 明確指令可登錄，帶先確認仍拒絕 | 誤拒明確指示 |
| 14 | 同一行先後賦值給 unused 與 amount，只斷言 amount | 兩種順序都只認列 total | 同一行的另一函式取得斷言 |
| 15 | 本次直接要求修正十四個問題或實作核准流程 | 保留授權，問句仍須拒絕 | 擴大拒絕範圍 |

## 3. 使用情境與預期結果

| 功能 | 前提 | 操作 | 預期結果 | 案例 |
| --- | --- | --- | --- | --- |
| 修正開工授權、改前基準和驗證證據的十四項誤判 | 透過 @harness 來修正登入問題，先等主管核准或禁止開工 | 檢查完整原話 | 拒絕登錄實作授權 | CASE-01 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 | 針對需求實作方式寫一份計畫或把修正方法列成計畫 | 辨認交付目的 | 停在規劃，拒絕開工 | CASE-02 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 | 已確認輸入 99 實得 8 且預期 99，尚未核准或只記錄受阻，後續僅測 0 | 重算原範圍 | 保留原批次，原輸入與預期實測相符後才能解除 | CASE-03 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 | 移除設計列明的 old.py，僅建立預審骨架 | 嘗試登錄 baseline 及 red | 拒絕兩者並列明舊檔 | CASE-04 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 | 輸入 1 才載入缺少的模組，輸入 0 正常 | 以同一批次跑兩個輸入 | 缺件只列未驗證，正常樣本照常比對 | CASE-05 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 | Java 回傳 Map 或 C# 回傳 Type | 使用原生執行器編碼 | 兩個驅動都回報 encode，不能確認業務差異 | CASE-06 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 | total 暫存 fee 結果卻回傳常數 1 | 核對斷言歸屬 | 只有 total 得分，改為回傳該變數才連到 fee | CASE-07 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 | 同名定向檢查從 fee 改指 shipping | 依核准反例重驗 | 標為未驗證，禁止呼叫錯誤的轉接程式 | CASE-08 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 | 2.3.0 的直接呼叫曾暫緩，原始報告和同一輸入正確結果均可用 | 以原始紀錄還原呼叫後核對 | 相同條件下可解除，缺樣本仍保留 | CASE-09 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 | 直接呼叫符合空呼叫次數，間接呼叫只記錄參數與回傳 | 比較含副作用及純回傳兩種規則 | 間接呼叫略過缺副作用的規則，純回傳仍核對 | CASE-10 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 | 個別輸入傳 tax=2 與位置引數 4，建構子可用位置或僅用關鍵字 | 執行替身案例並查排程 | 結果為 6，僅關鍵字的案例也能排程 | CASE-11 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 | 產品從 tests 匯入 helpers，helpers 以相對路徑匯入 rates | 建立隔離副本執行 4 加 2 | 收集初始化、helpers 和 rates，結果為 6，排除無關測試 | CASE-12 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 | 請依照規格立即實作、繼續實作或依照計畫完成實作 | 比對動詞與前置條件 | 明確指令可登錄，帶先確認仍拒絕 | CASE-13 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 | 同一行先後賦值給 unused 與 amount，只斷言 amount | 交換順序查斷言歸屬 | 兩種順序都只認列 total | CASE-14 |
| 修正開工授權、改前基準和驗證證據的十四項誤判 | 本次直接要求修正十四個問題或實作核准流程 | 比對明確動作與問句 | 保留授權，問句仍須拒絕 | CASE-15 |

## 4. C1 系統情境

核對開工、測試及交付證據，保留未解差異。

箭頭由發起端指向接收端。以下描述預期設計，實作結果另見同版追溯報告。

~~~mermaid
flowchart LR
  n0["使用者 · 專案維護者"]
  n1["系統 · 驗證工具"]
  n0 -->|"取得工作關卡結果與缺口"| n1
  n0 -->|"取得迭代驗證與增量取樣結果與缺口"| n1
  n0 -->|"取得測試證據結果與缺口"| n1
  n0 -->|"取得替身與執行觀測結果與缺口"| n1
~~~

| 發起端 | 互動 | 接收端 | 關係與依據 |
| --- | --- | --- | --- |
| 使用者 · 專案維護者 | 取得工作關卡結果與缺口 | 系統 · 驗證工具 | LINK-1 · CLAIM-1、CLAIM-13、CLAIM-15、CLAIM-2、CLAIM-4 |
| 使用者 · 專案維護者 | 取得迭代驗證與增量取樣結果與缺口 | 系統 · 驗證工具 | LINK-2 · CLAIM-3、CLAIM-8、CLAIM-9 |
| 使用者 · 專案維護者 | 取得測試證據結果與缺口 | 系統 · 驗證工具 | LINK-3 · CLAIM-14、CLAIM-7 |
| 使用者 · 專案維護者 | 取得替身與執行觀測結果與缺口 | 系統 · 驗證工具 | LINK-4 · CLAIM-10、CLAIM-11、CLAIM-12、CLAIM-5、CLAIM-6 |

- 專案維護者　提供指令和驗證規格，查核回報。

## 5. C2 容器與資料流

~~~mermaid
flowchart LR
  n0["使用者 · 專案維護者"]
  subgraph scope["驗證工具"]
    n1["容器 · Harness（Python 3.11#8211;3.14）"]
    n2["容器 · Verify Code Logic（Python 3.11#8211;3.14）"]
  end
  n0 -->|"核對工作關卡 · 本機 Python 工作流程"| n1
  n0 -->|"核對迭代驗證與增量取樣 · 本機 Python 工作流程"| n2
  n0 -->|"核對測試證據 · 本機 Python 工作流程"| n2
  n0 -->|"核對替身與執行觀測 · 本機 Python 工作流程"| n2
~~~

| 發起端 | 互動 | 接收端 | 關係與依據 |
| --- | --- | --- | --- |
| 使用者 · 專案維護者 | 核對工作關卡 · 本機 Python 工作流程 | 容器 · Harness（Python 3.11–3.14） | LINK-1 · CLAIM-1、CLAIM-13、CLAIM-15、CLAIM-2、CLAIM-4 |
| 使用者 · 專案維護者 | 核對迭代驗證與增量取樣 · 本機 Python 工作流程 | 容器 · Verify Code Logic（Python 3.11–3.14） | LINK-2 · CLAIM-3、CLAIM-8、CLAIM-9 |
| 使用者 · 專案維護者 | 核對測試證據 · 本機 Python 工作流程 | 容器 · Verify Code Logic（Python 3.11–3.14） | LINK-3 · CLAIM-14、CLAIM-7 |
| 使用者 · 專案維護者 | 核對替身與執行觀測 · 本機 Python 工作流程 | 容器 · Verify Code Logic（Python 3.11–3.14） | LINK-4 · CLAIM-10、CLAIM-11、CLAIM-12、CLAIM-5、CLAIM-6 |

| 容器 | 技術 | 責任 |
| --- | --- | --- |
| Harness | Python 3.11–3.14 | 管理本機規劃及驗收憑證 |
| Verify Code Logic | Python 3.11–3.14 | 處理分析、變異、重播與型別觀測 |

## 6. C3 元件與變更

### Harness

管理本機規劃及驗收憑證

~~~mermaid
flowchart LR
  n0["使用者 · 專案維護者"]
  subgraph scope["Harness"]
    n1["元件 · 工作關卡"]
  end
  n0 -->|"核對工作關卡 · 本機 Python 工作流程"| n1
~~~

| 發起端 | 互動 | 接收端 | 關係與依據 |
| --- | --- | --- | --- |
| 使用者 · 專案維護者 | 核對工作關卡 · 本機 Python 工作流程 | 元件 · 工作關卡 | LINK-1 · CLAIM-1、CLAIM-13、CLAIM-15、CLAIM-2、CLAIM-4 |

**CMP-1　工作關卡**　工作關卡的版本及一致性判斷

| 設計 | 位置 | 變更或保留依據 | 任務 | 代表案例 | 驗收與測試 |
| --- | --- | --- | --- | --- | --- |
| [BE-1](BACKEND.md) · 修改 | app/skills/harness/scripts/intake.py · implementation_instruction | 核對整句，分開處理條件、文件目的和直接動作。 | TASK-1 | CASE-01、CASE-02、CASE-13、CASE-15 | AC-1、AC-7、TEST-1 |
| [BE-2](BACKEND.md) · 修改 | app/skills/harness/scripts/workflow.py · _workflow | 把移除位置與設計主路徑都納入改前檢查，僅允許原有的新檔骨架。 | TASK-1 | CASE-04 | AC-3、TEST-1 |

### Verify Code Logic

處理分析、變異、重播與型別觀測

~~~mermaid
flowchart LR
  n0["使用者 · 專案維護者"]
  subgraph scope["Verify Code Logic"]
    n1["元件 · 迭代驗證與增量取樣"]
    n2["元件 · 測試證據"]
    n3["元件 · 替身與執行觀測"]
  end
  n0 -->|"核對迭代驗證與增量取樣 · 本機 Python 工作流程"| n1
  n0 -->|"核對測試證據 · 本機 Python 工作流程"| n2
  n0 -->|"核對替身與執行觀測 · 本機 Python 工作流程"| n3
~~~

| 發起端 | 互動 | 接收端 | 關係與依據 |
| --- | --- | --- | --- |
| 使用者 · 專案維護者 | 核對迭代驗證與增量取樣 · 本機 Python 工作流程 | 元件 · 迭代驗證與增量取樣 | LINK-2 · CLAIM-3、CLAIM-8、CLAIM-9 |
| 使用者 · 專案維護者 | 核對測試證據 · 本機 Python 工作流程 | 元件 · 測試證據 | LINK-3 · CLAIM-14、CLAIM-7 |
| 使用者 · 專案維護者 | 核對替身與執行觀測 · 本機 Python 工作流程 | 元件 · 替身與執行觀測 | LINK-4 · CLAIM-10、CLAIM-11、CLAIM-12、CLAIM-5、CLAIM-6 |

**CMP-2　迭代驗證與增量取樣**　迭代驗證與增量取樣的版本及一致性判斷

| 設計 | 位置 | 變更或保留依據 | 任務 | 代表案例 | 驗收與測試 |
| --- | --- | --- | --- | --- | --- |
| [BE-3](BACKEND.md) · 修改 | app/skills/verify-code-logic/scripts/workflow_cycle.py · plan_cycle | 保留待核准群組，核對原輸入，從舊報告復原暫緩反例。 | TASK-2 | CASE-03、CASE-09 | AC-2、AC-6、TEST-2 |
| [BE-7](BACKEND.md) · 修改 | app/skills/verify-code-logic/scripts/targeted.py · verify | 先核對目標識別碼及來源，再交給原介面重驗。 | TASK-2 | CASE-08 | AC-2、TEST-2 |

**CMP-3　測試證據**　測試證據的版本及一致性判斷

| 設計 | 位置 | 變更或保留依據 | 任務 | 代表案例 | 驗收與測試 |
| --- | --- | --- | --- | --- | --- |
| [BE-6](BACKEND.md) · 修改 | app/skills/verify-code-logic/scripts/mutants.py · assertion_locals | 追蹤回傳值進入斷言的路徑，以行列位置區分賦值。 | TASK-2 | CASE-07、CASE-14 | AC-5、TEST-2 |

**CMP-4　替身與執行觀測**　替身與執行觀測的版本及一致性判斷

| 設計 | 位置 | 變更或保留依據 | 任務 | 代表案例 | 驗收與測試 |
| --- | --- | --- | --- | --- | --- |
| [BE-4](BACKEND.md) · 修改 | app/skills/verify-code-logic/scripts/native/driver.py · reset | 每個案例分開處理依賴錯誤及真正的產品例外。 | TASK-2 | CASE-05 | AC-4、TEST-2 |
| [BE-5](BACKEND.md) · 修改 | app/skills/verify-code-logic/scripts/instrument.py · trace_source | 在 Java 和 C# 驅動程式保留失敗階段。 | TASK-2 | CASE-06 | AC-4、TEST-2 |
| [BE-8](BACKEND.md) · 修改 | app/skills/verify-code-logic/scripts/measure.py · child_observations | 只比較有完整觀測的規則，未測副作用不歸入差異或通過。 | TASK-2 | CASE-10 | AC-4、TEST-2 |
| [BE-9](BACKEND.md) · 修改 | app/skills/verify-code-logic/scripts/executor.py · python_config | 替換推導的位置引數，保留顯式混合傳參。 | TASK-2 | CASE-11 | AC-6、TEST-2 |
| [BE-10](BACKEND.md) · 修改 | app/skills/verify-code-logic/scripts/environment.py · support_files | 從實際匯入追至套件初始化及間接模組，保持測試分類。 | TASK-2 | CASE-12 | AC-6、TEST-2 |
| [BE-11](BACKEND.md) · 修改 | app/skills/verify-code-logic/scripts/paths.py · seed | 只讓帶有建構參數的可執行案例進入排程，無設定的入口保持未實測。 | TASK-2 | CASE-11 | AC-6、TEST-2 |

## 7. 介面與資料契約

先找出命令或證據所指向的具體對象，確認條件完整，再判定授權或驗證結果。

保留 CLI、unittest、工作紀錄及既有封裝格式。

### 現況依據與影響範圍

- 原始依據　[request.json](<request.json>)
- 原始依據　[evidence/baseline-app.json](<evidence/baseline-app.json>)
- 原始依據　[context.md](<context.md>)
- 原始依據　[probes/baseline.py](<probes/baseline.py>)
- 原始依據　[probes/test_grant_history.py](<probes/test_grant_history.py>)
- 原始依據　[probes/test_verification_history.py](<probes/test_verification_history.py>)
- 原始依據　[../../../skills/harness/scripts/intake.py](<../../../skills/harness/scripts/intake.py>)
- 原始依據　[../../../skills/harness/scripts/workflow.py](<../../../skills/harness/scripts/workflow.py>)
- 原始依據　[../../../skills/verify-code-logic/scripts/workflow_cycle.py](<../../../skills/verify-code-logic/scripts/workflow_cycle.py>)
- 原始依據　[../../../skills/verify-code-logic/scripts/native/driver.py](<../../../skills/verify-code-logic/scripts/native/driver.py>)
- 原始依據　[../../../skills/verify-code-logic/scripts/instrument.py](<../../../skills/verify-code-logic/scripts/instrument.py>)
- 原始依據　[../../../skills/verify-code-logic/scripts/mutants.py](<../../../skills/verify-code-logic/scripts/mutants.py>)
- 原始依據　[../../../skills/verify-code-logic/scripts/targeted.py](<../../../skills/verify-code-logic/scripts/targeted.py>)
- 原始依據　[../../../skills/verify-code-logic/scripts/measure.py](<../../../skills/verify-code-logic/scripts/measure.py>)
- 原始依據　[../../../skills/verify-code-logic/scripts/executor.py](<../../../skills/verify-code-logic/scripts/executor.py>)
- 原始依據　[../../../skills/verify-code-logic/scripts/environment.py](<../../../skills/verify-code-logic/scripts/environment.py>)
- 原始依據　[../../../skills/verify-code-logic/scripts/paths.py](<../../../skills/verify-code-logic/scripts/paths.py>)
- app（.，修改及驗證）　本機 CLI、工作紀錄與驗證測試

### 規則與不變條件

- **REQ-1**　等待核准或禁止開工。拒絕登錄實作授權（SRC-1）　
- **REQ-2**　要求文件。停在規劃，拒絕開工（SRC-1）　
- **REQ-3**　原反例消失。保留原批次，原輸入與預期實測相符後才能解除（SRC-1）　
- **REQ-4**　舊檔已移除。拒絕兩者並列明舊檔（SRC-1）　
- **REQ-5**　執行中缺件。缺件只列未驗證，正常樣本照常比對（SRC-1）　
- **REQ-6**　回傳值無法編碼。兩個驅動都回報 encode，不能確認業務差異（SRC-1）　
- **REQ-7**　內層回傳值未用。只有 total 得分，改為回傳該變數才連到 fee（SRC-1）　
- **REQ-8**　介面重新對應。標為未驗證，禁止呼叫錯誤的轉接程式（SRC-1）　
- **REQ-9**　升級暫緩反例。相同條件下可解除，缺樣本仍保留（SRC-1）　
- **REQ-10**　間接觀測不完整。間接呼叫略過缺副作用的規則，純回傳仍核對（SRC-1）　
- **REQ-11**　建構參數覆寫。結果為 6，僅關鍵字的案例也能排程（SRC-1）　
- **REQ-12**　測試支援相依。收集初始化、helpers 和 rates，結果為 6，排除無關測試（SRC-1）　
- **REQ-13**　修飾詞相容。明確指令可登錄，帶先確認仍拒絕（SRC-1）　
- **REQ-14**　同行多次賦值。兩種順序都只認列 total（SRC-1）　
- **REQ-15**　直接指令保留。保留授權，問句仍須拒絕（SRC-1）　

### 三層開發文件

[前端](FRONTEND.md) · [後端](BACKEND.md) · [資料表](DB-TABLES.md) · [需求快照](request.json)

- FE-1　PASS　僅變更本機驗證命令的內部判定，沒有畫面元件或前端資料欄位。
- BE-1　PASS　修改，核對 0 個欄位，skills/harness/scripts/intake.py · implementation_instruction
- BE-2　PASS　修改，核對 0 個欄位，skills/harness/scripts/workflow.py · _workflow
- BE-3　PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/workflow_cycle.py · plan_cycle
- BE-4　PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/native/driver.py · reset
- BE-5　PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/instrument.py · trace_source
- BE-6　PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/mutants.py · assertion_locals
- BE-7　PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/targeted.py · verify
- BE-8　PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/measure.py · child_observations
- BE-9　PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/executor.py · python_config
- BE-10　PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/environment.py · support_files
- BE-11　PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/paths.py · seed
- DB-1　PASS　沿用工作歷史及樣本結構，沒有新增或變更資料表、索引及欄位。

## 8. 開發順序與交付

### TASK-1　先以原始產品重現，再修復 Harness 及建立本機修補包。

- 修改　app　skills/harness/scripts/intake.py, skills/harness/scripts/workflow.py, skills/harness/tests/test_grant_history.py, vscode-extension/README.md, vscode-extension/package.json, README.md, skills/harness/agents/openai.yaml, skills/harness/SKILL.md, docs/ci-gate-v7.0.yml, dist/SHA256SUMS.txt, dist/harness-workflow-7.0.6.vsix, dist/harness-skill-7.0.6.zip, dist/harness-example-7.0.6.zip, .github/workflows/harness-70.yml, docs/replay-v7.0.json
- 前置任務　無
- 交付　Harness 原始碼、具名回歸及版本化安裝包。（AC-1, AC-3, AC-7）

### TASK-2　先以原始產品重現，再修復 Verify Code Logic 及建立本機修補包。

- 修改　app　skills/verify-code-logic/scripts/workflow_cycle.py, skills/verify-code-logic/scripts/native/driver.py, skills/verify-code-logic/scripts/instrument.py, skills/verify-code-logic/scripts/mutants.py, skills/verify-code-logic/scripts/targeted.py, skills/verify-code-logic/scripts/measure.py, skills/verify-code-logic/scripts/executor.py, skills/verify-code-logic/scripts/environment.py, skills/verify-code-logic/scripts/paths.py, tests/verify_code_logic/test_verification_history.py, tests/verify_code_logic/package_skill.py, docs/verify-code-logic.md, dist/verify-code-logic-2.3.3.zip, dist/verify-code-logic-2.3.3.sha256
- 前置任務　無
- 交付　Verify Code Logic 原始碼、具名回歸及版本化安裝包。（AC-2, AC-4, AC-5, AC-6）

## 9. 產品驗收

### AC-1　直接行動即使帶修飾詞，也必須沒有暫緩和文件目的

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷 grant
- 獨立依據　依前次審查的獨立條件與禁止事項判定。直接行動即使帶修飾詞，也必須沒有暫緩和文件目的。參數順序為 direct hold document qualified
- 基準　evidence/baseline-app.json　
- [True, True, False, False] → 原值 True，預期 False
- [True, False, True, False] → 原值 True，預期 False
- [True, False, False, True] → 原值 False，預期 True

### AC-2　必須同一目標、重播原樣本且結果符合才能解除

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷 resolved
- 獨立依據　依前次審查的獨立條件與禁止事項判定。必須同一目標、重播原樣本且結果符合才能解除。參數順序為 same_target sampled matches
- 基準　evidence/baseline-app.json　
- [True, False, True] → 原值 True，預期 False
- [False, True, True] → 原值 True，預期 False

### AC-3　設計檔與移除路徑均須符合開工基準

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷 pristine
- 獨立依據　依前次審查的獨立條件與禁止事項判定。設計檔與移除路徑均須符合開工基準。參數順序為 primary_clean removed_changed
- 基準　evidence/baseline-app.json　
- [True, True] → 原值 True，預期 False

### AC-4　觀測完整、相依可用且可編碼才具備比對資格

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷 comparable
- 獨立依據　依前次審查的獨立條件與禁止事項判定。觀測完整、相依可用且可編碼才具備比對資格。參數順序為 observed dependency encodable
- 基準　evidence/baseline-app.json　
- [True, False, True] → 原值 True，預期 False
- [True, True, False] → 原值 True，預期 False
- [False, True, True] → 原值 True，預期 False

### AC-5　斷言必須實際使用對應呼叫結果

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷 asserted
- 獨立依據　依前次審查的獨立條件與禁止事項判定。斷言必須實際使用對應呼叫結果。參數順序為 called consumed nearby
- 基準　evidence/baseline-app.json　
- [True, False, True] → 原值 True，預期 False
- [True, False, True] → 原值 True，預期 False

### AC-6　依可還原的有效輸入執行，包含舊版紀錄、個別覆寫與間接匯入

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷 available
- 獨立依據　依前次審查的獨立條件與禁止事項判定。依可還原的有效輸入執行，包含舊版紀錄、個別覆寫與間接匯入。參數順序為 recoverable historical global_config
- 基準　evidence/baseline-app.json　
- [True, True, False] → 原值 False，預期 True
- [True, False, True] → 原值 False，預期 True
- [True, False, False] → 原值 False，預期 True

### AC-7　保留直接授權且無暫緩或規劃限制

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷 explicit
- 獨立依據　依前次審查的獨立條件與禁止事項判定。保留直接授權且無暫緩或規劃限制。參數順序為 direct hold document
- 基準　evidence/baseline-app.json　
- [True, False, False] → 預期 True

**TEST-1**　app · 自動 · AC-1, AC-3, AC-7

- 操作　隔離執行 Harness 具名測試，重驗保留與拒絕條件。
- 通過門檻　各例符合預期且無跳過
- 留證　具名 unittest 測試結果、輸出摘要與斷言雜湊
- 執行參數　['{python}', '-I', '-B', '-m', 'unittest', 'discover', '-s', 'skills/harness/tests', '-p', 'test_grant_history.py', '-v']
- CASE-01　test_grant_history.GrantTests.test_hold
- CASE-02　test_grant_history.GrantTests.test_plan
- CASE-04　test_grant_history.GrantTests.test_removed
- CASE-13　test_grant_history.GrantTests.test_qualifiers
- CASE-15　test_grant_history.GrantTests.test_preserve

**TEST-2**　app · 自動 · AC-2, AC-4, AC-5, AC-6

- 操作　隔離執行 Verify Code Logic 具名測試，重驗保留與拒絕條件。
- 通過門檻　各例符合預期且無跳過
- 留證　具名 unittest 測試結果、輸出摘要與斷言雜湊
- 執行參數　['{python}', '-I', '-B', '-m', 'unittest', 'discover', '-s', 'tests/verify_code_logic', '-p', 'test_verification_history.py', '-v']
- CASE-03　test_verification_history.EvidenceTests.test_pending
- CASE-05　test_verification_history.EvidenceTests.test_lazy
- CASE-06　test_verification_history.EvidenceTests.test_encode
- CASE-07　test_verification_history.EvidenceTests.test_ignored
- CASE-08　test_verification_history.EvidenceTests.test_mapping
- CASE-09　test_verification_history.EvidenceTests.test_legacy
- CASE-10　test_verification_history.EvidenceTests.test_nested
- CASE-11　test_verification_history.EvidenceTests.test_keywords
- CASE-12　test_verification_history.EvidenceTests.test_support
- CASE-14　test_verification_history.EvidenceTests.test_same_line

## 10. 風險與復原

誤放行、過期樣本、無效斷言與假反例會讓驗證失真。

回復受影響的原始碼與本機套件至前版，保留工作記錄供重驗。

## 11. 決策及未決事項

沒有額外決議。

## 12. 雙向對帳與規格證據

| 需求 | 驗收 | 角色 | 開發任務 | 產品檢查 | 規格證據 |
|---|---|---|---|---|---|
| REQ-1, REQ-2, REQ-13 | AC-1 | reproduce | TASK-1 | TEST-1 | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-3, REQ-8 | AC-2 | reproduce | TASK-2 | TEST-2 | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-4 | AC-3 | reproduce | TASK-1 | TEST-1 | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-5, REQ-6, REQ-10 | AC-4 | reproduce | TASK-2 | TEST-2 | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-7, REQ-14 | AC-5 | reproduce | TASK-2 | TEST-2 | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-9, REQ-11, REQ-12 | AC-6 | reproduce | TASK-2 | TEST-2 | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-15 | AC-7 | preserve | TASK-1 | TEST-1 | z3 PASS / hypothesis PASS / crosshair PASS |

### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-1, REQ-1, AC-1 | 透過 @harness 來修正登入問題，先等主管核准或禁止開工 → 拒絕登錄實作授權 | 把有條件的請求當成授權 | critical · 檢查完整原話 | CASE-01 | BE-1, TASK-1 | TEST-1 |
| CLAIM-2, REQ-2, AC-1 | 針對需求實作方式寫一份計畫或把修正方法列成計畫 → 停在規劃，拒絕開工 | 從名詞片語截取動作 | critical · 辨認交付目的 | CASE-02 | BE-1, TASK-1 | TEST-1 |
| CLAIM-3, REQ-3, AC-2 | 已確認輸入 99 實得 8 且預期 99，尚未核准或只記錄受阻，後續僅測 0 → 保留原批次，原輸入與預期實測相符後才能解除 | 漏驗卻宣告完成 | critical · 重算原範圍 | CASE-03 | BE-3, TASK-2 | TEST-2 |
| CLAIM-4, REQ-4, AC-3 | 移除設計列明的 old.py，僅建立預審骨架 → 拒絕兩者並列明舊檔 | 將改後行為當成初始基準 | standard · 嘗試登錄 baseline 及 red | CASE-04 | BE-2, TASK-1 | TEST-1 |
| CLAIM-5, REQ-5, AC-4 | 輸入 1 才載入缺少的模組，輸入 0 正常 → 缺件只列未驗證，正常樣本照常比對 | 把環境問題判為產品差異 | standard · 以同一批次跑兩個輸入 | CASE-05 | BE-4, TASK-2 | TEST-2 |
| CLAIM-6, REQ-6, AC-4 | Java 回傳 Map 或 C# 回傳 Type → 兩個驅動都回報 encode，不能確認業務差異 | 把編碼錯誤當業務例外 | standard · 使用原生執行器編碼 | CASE-06 | BE-5, TASK-2 | TEST-2 |
| CLAIM-7, REQ-7, AC-5 | total 暫存 fee 結果卻回傳常數 1 → 只有 total 得分，改為回傳該變數才連到 fee | 將無關呼叫算成測試 | critical · 核對斷言歸屬 | CASE-07 | BE-6, TASK-2 | TEST-2 |
| CLAIM-8, REQ-8, AC-2 | 同名定向檢查從 fee 改指 shipping → 標為未驗證，禁止呼叫錯誤的轉接程式 | 新目標替舊函式取得通過 | critical · 依核准反例重驗 | CASE-08 | BE-7, TASK-2 | TEST-2 |
| CLAIM-9, REQ-9, AC-6 | 2.3.0 的直接呼叫曾暫緩，原始報告和同一輸入正確結果均可用 → 相同條件下可解除，缺樣本仍保留 | 可復原的暫緩項永遠不能結束 | standard · 以原始紀錄還原呼叫後核對 | CASE-09 | BE-3, TASK-2 | TEST-2 |
| CLAIM-10, REQ-10, AC-4 | 直接呼叫符合空呼叫次數，間接呼叫只記錄參數與回傳 → 間接呼叫略過缺副作用的規則，純回傳仍核對 | 憑缺失欄位建立假差異 | standard · 比較含副作用及純回傳兩種規則 | CASE-10 | BE-8, TASK-2 | TEST-2 |
| CLAIM-11, REQ-11, AC-6 | 個別輸入傳 tax=2 與位置引數 4，建構子可用位置或僅用關鍵字 → 結果為 6，僅關鍵字的案例也能排程 | 自動推導重複傳參或略過有效案例 | standard · 執行替身案例並查排程 | CASE-11 | BE-9, BE-11, TASK-2 | TEST-2 |
| CLAIM-12, REQ-12, AC-6 | 產品從 tests 匯入 helpers，helpers 以相對路徑匯入 rates → 收集初始化、helpers 和 rates，結果為 6，排除無關測試 | 缺少合法相依或載入無關檔案 | standard · 建立隔離副本執行 4 加 2 | CASE-12 | BE-10, TASK-2 | TEST-2 |
| CLAIM-13, REQ-13, AC-1 | 請依照規格立即實作、繼續實作或依照計畫完成實作 → 明確指令可登錄，帶先確認仍拒絕 | 誤拒明確指示 | standard · 比對動詞與前置條件 | CASE-13 | BE-1, TASK-1 | TEST-1 |
| CLAIM-14, REQ-14, AC-5 | 同一行先後賦值給 unused 與 amount，只斷言 amount → 兩種順序都只認列 total | 同一行的另一函式取得斷言 | standard · 交換順序查斷言歸屬 | CASE-14 | BE-6, TASK-2 | TEST-2 |
| CLAIM-15, REQ-15, AC-7 | 本次直接要求修正十四個問題或實作核准流程 → 保留授權，問句仍須拒絕 | 擴大拒絕範圍 | standard · 比對明確動作與問句 | CASE-15 | BE-1, TASK-1 | TEST-1 |


### 原話逐段對照

| 來源 | 原文 | 對應需求、排除決議或待決問題 |
|---|---|---|
| SRC-1 · 1 · 輸入文字 L1 | 請幫我透過 @harness 來修正這14個問題  | REQ-1, REQ-2, REQ-3, REQ-4, REQ-5, REQ-6, REQ-7, REQ-8, REQ-9, REQ-10, REQ-11, REQ-12, REQ-13, REQ-14, REQ-15 |

### 規則、探索與決議

- RULE-01　　請幫我透過 @harness 來修正這14個問題 → 拒絕登錄實作授權（CLAIM-1）
- RULE-02　　請幫我透過 @harness 來修正這14個問題 → 停在規劃，拒絕開工（CLAIM-2）
- RULE-03　　請幫我透過 @harness 來修正這14個問題 → 保留原批次，原輸入與預期實測相符後才能解除（CLAIM-3）
- RULE-04　　請幫我透過 @harness 來修正這14個問題 → 拒絕兩者並列明舊檔（CLAIM-4）
- RULE-05　　請幫我透過 @harness 來修正這14個問題 → 缺件只列未驗證，正常樣本照常比對（CLAIM-5）
- RULE-06　　請幫我透過 @harness 來修正這14個問題 → 兩個驅動都回報 encode，不能確認業務差異（CLAIM-6）
- RULE-07　　請幫我透過 @harness 來修正這14個問題 → 只有 total 得分，改為回傳該變數才連到 fee（CLAIM-7）
- RULE-08　　請幫我透過 @harness 來修正這14個問題 → 標為未驗證，禁止呼叫錯誤的轉接程式（CLAIM-8）
- RULE-09　　請幫我透過 @harness 來修正這14個問題 → 相同條件下可解除，缺樣本仍保留（CLAIM-9）
- RULE-10　　請幫我透過 @harness 來修正這14個問題 → 間接呼叫略過缺副作用的規則，純回傳仍核對（CLAIM-10）
- RULE-11　　請幫我透過 @harness 來修正這14個問題 → 結果為 6，僅關鍵字的案例也能排程（CLAIM-11）
- RULE-12　　請幫我透過 @harness 來修正這14個問題 → 收集初始化、helpers 和 rates，結果為 6，排除無關測試（CLAIM-12）
- RULE-13　　請幫我透過 @harness 來修正這14個問題 → 明確指令可登錄，帶先確認仍拒絕（CLAIM-13）
- RULE-14　　請幫我透過 @harness 來修正這14個問題 → 兩種順序都只認列 total（CLAIM-14）
- RULE-15　　請幫我透過 @harness 來修正這14個問題 → 保留授權，問句仍須拒絕（CLAIM-15）

### 開工基準

- app · local　分離執行兩套測試，逐一確認十四項舊版失敗與一項正常對照。　with 14 expected regressions / Measured 15 cases，2026-12-27T09:44:25.488053+00:00　版本 `e9787568df608410f0c72fdfbd0d22f7cd9444defa633435d7dd2f4e169946d6`　[基準證據](<evidence/c99f4873dee7b04dd167731d0c82b5e35feb6042aa77697d7cde9333e45c2e52.json>)

### BDD／TDD 情境

[結構化算例](scenarios.json) · [Gherkin](scenarios.feature)

| CASE | 需求／AC | 風險與情境 | 輸入 JSON | 預期 JSON／觀測 | 能辨認的錯誤 | 任務 | 產品檢查 |
|---|---|---|---|---|---|---|---|
| CASE-01 | REQ-1, AC-1, CLAIM-1 | 修正開工授權、改前基準和驗證證據的十四項誤判 ／ 把有條件的請求當成授權 ／ 透過 @harness 來修正登入問題，先等主管核准或禁止開工 ／ 檢查完整原話 ／ 拒絕登錄實作授權 | [true,true,false,false] | false | MUT-1 | TASK-1 | TEST-1 |
| CASE-02 | REQ-2, AC-1, CLAIM-2 | 修正開工授權、改前基準和驗證證據的十四項誤判 ／ 從名詞片語截取動作 ／ 針對需求實作方式寫一份計畫或把修正方法列成計畫 ／ 辨認交付目的 ／ 停在規劃，拒絕開工 | [true,false,true,false] | false | MUT-1 | TASK-1 | TEST-1 |
| CASE-13 | REQ-13, AC-1, CLAIM-13 | 修正開工授權、改前基準和驗證證據的十四項誤判 ／ 誤拒明確指示 ／ 請依照規格立即實作、繼續實作或依照計畫完成實作 ／ 比對動詞與前置條件 ／ 明確指令可登錄，帶先確認仍拒絕 | [true,false,false,true] | true | MUT-1 | TASK-1 | TEST-1 |
| CASE-03 | REQ-3, AC-2, CLAIM-3 | 修正開工授權、改前基準和驗證證據的十四項誤判 ／ 漏驗卻宣告完成 ／ 已確認輸入 99 實得 8 且預期 99，尚未核准或只記錄受阻，後續僅測 0 ／ 重算原範圍 ／ 保留原批次，原輸入與預期實測相符後才能解除 | [true,false,true] | false | MUT-2 | TASK-2 | TEST-2 |
| CASE-08 | REQ-8, AC-2, CLAIM-8 | 修正開工授權、改前基準和驗證證據的十四項誤判 ／ 新目標替舊函式取得通過 ／ 同名定向檢查從 fee 改指 shipping ／ 依核准反例重驗 ／ 標為未驗證，禁止呼叫錯誤的轉接程式 | [false,true,true] | false | MUT-2 | TASK-2 | TEST-2 |
| CASE-04 | REQ-4, AC-3, CLAIM-4 | 修正開工授權、改前基準和驗證證據的十四項誤判 ／ 將改後行為當成初始基準 ／ 移除設計列明的 old.py，僅建立預審骨架 ／ 嘗試登錄 baseline 及 red ／ 拒絕兩者並列明舊檔 | [true,true] | false | MUT-3 | TASK-1 | TEST-1 |
| CASE-05 | REQ-5, AC-4, CLAIM-5 | 修正開工授權、改前基準和驗證證據的十四項誤判 ／ 把環境問題判為產品差異 ／ 輸入 1 才載入缺少的模組，輸入 0 正常 ／ 以同一批次跑兩個輸入 ／ 缺件只列未驗證，正常樣本照常比對 | [true,false,true] | false | MUT-4 | TASK-2 | TEST-2 |
| CASE-06 | REQ-6, AC-4, CLAIM-6 | 修正開工授權、改前基準和驗證證據的十四項誤判 ／ 把編碼錯誤當業務例外 ／ Java 回傳 Map 或 C# 回傳 Type ／ 使用原生執行器編碼 ／ 兩個驅動都回報 encode，不能確認業務差異 | [true,true,false] | false | MUT-4 | TASK-2 | TEST-2 |
| CASE-10 | REQ-10, AC-4, CLAIM-10 | 修正開工授權、改前基準和驗證證據的十四項誤判 ／ 憑缺失欄位建立假差異 ／ 直接呼叫符合空呼叫次數，間接呼叫只記錄參數與回傳 ／ 比較含副作用及純回傳兩種規則 ／ 間接呼叫略過缺副作用的規則，純回傳仍核對 | [false,true,true] | false | MUT-4 | TASK-2 | TEST-2 |
| CASE-07 | REQ-7, AC-5, CLAIM-7 | 修正開工授權、改前基準和驗證證據的十四項誤判 ／ 將無關呼叫算成測試 ／ total 暫存 fee 結果卻回傳常數 1 ／ 核對斷言歸屬 ／ 只有 total 得分，改為回傳該變數才連到 fee | [true,false,true] | false | MUT-5 | TASK-2 | TEST-2 |
| CASE-14 | REQ-14, AC-5, CLAIM-14 | 修正開工授權、改前基準和驗證證據的十四項誤判 ／ 同一行的另一函式取得斷言 ／ 同一行先後賦值給 unused 與 amount，只斷言 amount ／ 交換順序查斷言歸屬 ／ 兩種順序都只認列 total | [true,false,true] | false | MUT-5 | TASK-2 | TEST-2 |
| CASE-09 | REQ-9, AC-6, CLAIM-9 | 修正開工授權、改前基準和驗證證據的十四項誤判 ／ 可復原的暫緩項永遠不能結束 ／ 2.3.0 的直接呼叫曾暫緩，原始報告和同一輸入正確結果均可用 ／ 以原始紀錄還原呼叫後核對 ／ 相同條件下可解除，缺樣本仍保留 | [true,true,false] | true | MUT-6 | TASK-2 | TEST-2 |
| CASE-11 | REQ-11, AC-6, CLAIM-11 | 修正開工授權、改前基準和驗證證據的十四項誤判 ／ 自動推導重複傳參或略過有效案例 ／ 個別輸入傳 tax=2 與位置引數 4，建構子可用位置或僅用關鍵字 ／ 執行替身案例並查排程 ／ 結果為 6，僅關鍵字的案例也能排程 | [true,false,true] | true | MUT-6 | TASK-2 | TEST-2 |
| CASE-12 | REQ-12, AC-6, CLAIM-12 | 修正開工授權、改前基準和驗證證據的十四項誤判 ／ 缺少合法相依或載入無關檔案 ／ 產品從 tests 匯入 helpers，helpers 以相對路徑匯入 rates ／ 建立隔離副本執行 4 加 2 ／ 收集初始化、helpers 和 rates，結果為 6，排除無關測試 | [true,false,false] | true | MUT-6 | TASK-2 | TEST-2 |
| CASE-15 | REQ-15, AC-7, CLAIM-15 | 修正開工授權、改前基準和驗證證據的十四項誤判 ／ 擴大拒絕範圍 ／ 本次直接要求修正十四個問題或實作核准流程 ／ 比對明確動作與問句 ／ 保留授權，問句仍須拒絕 | [true,false,false] | true | MUT-7 | TASK-1 | TEST-1 |
### 模型驗證與限制

規格工具回報 **VERIFIED**。產品驗收另依實際版本判定。

布林模型只驗證資格規則。自然語言、AST、檔案、SQLite 及實際呼叫須以具名產品測試覆核。

- ledger · reconcile · PASS　需求與驗收雙向連結完整
- AC-1 · z3 · PASS　直接行動即使帶修飾詞，也必須沒有暫緩和文件目的 前提可滿足，否定性質無解
- AC-2 · z3 · PASS　必須同一目標、重播原樣本且結果符合才能解除 前提可滿足，否定性質無解
- AC-3 · z3 · PASS　設計檔與移除路徑均須符合開工基準 前提可滿足，否定性質無解
- AC-4 · z3 · PASS　觀測完整、相依可用且可編碼才具備比對資格 前提可滿足，否定性質無解
- AC-5 · z3 · PASS　斷言必須實際使用對應呼叫結果 前提可滿足，否定性質無解
- AC-6 · z3 · PASS　依可還原的有效輸入執行，包含舊版紀錄、個別覆寫與間接匯入 前提可滿足，否定性質無解
- AC-7 · z3 · PASS　保留直接授權且無暫緩或規劃限制 前提可滿足，否定性質無解
- AC-1 · hypothesis · PASS　reproduce 固定算例 3 組，性質測試 16 次
- AC-2 · hypothesis · PASS　reproduce 固定算例 2 組，性質測試 8 次
- AC-3 · hypothesis · PASS　reproduce 固定算例 1 組，性質測試 4 次
- AC-4 · hypothesis · PASS　reproduce 固定算例 3 組，性質測試 8 次
- AC-5 · hypothesis · PASS　reproduce 固定算例 2 組，性質測試 8 次
- AC-6 · hypothesis · PASS　reproduce 固定算例 3 組，性質測試 8 次
- AC-7 · hypothesis · PASS　preserve 固定算例 1 組，性質測試 8 次
- AC-1 · crosshair · PASS　grant L2 Confirmed over all paths.
- AC-2 · crosshair · PASS　resolved L11 Confirmed over all paths.
- AC-3 · crosshair · PASS　pristine L20 Confirmed over all paths.
- AC-4 · crosshair · PASS　comparable L29 Confirmed over all paths.
- AC-5 · crosshair · PASS　asserted L38 Confirmed over all paths.
- AC-6 · crosshair · PASS　available L47 Confirmed over all paths.
- AC-7 · crosshair · PASS　explicit L56 Confirmed over all paths.
- MUT-1 · mutation · PASS　把有條件的請求當成授權，辨認案例 CASE-01, CASE-02, CASE-13
- MUT-2 · mutation · PASS　漏驗卻宣告完成，辨認案例 CASE-03, CASE-08
- MUT-3 · mutation · PASS　將改後行為當成初始基準，辨認案例 CASE-04
- MUT-4 · mutation · PASS　把環境問題判為產品差異，辨認案例 CASE-05, CASE-06, CASE-10
- MUT-5 · mutation · PASS　將無關呼叫算成測試，辨認案例 CASE-07, CASE-14
- MUT-6 · mutation · PASS　可復原的暫緩項永遠不能結束，辨認案例 CASE-09, CASE-11, CASE-12
- MUT-7 · mutation · PASS　擴大拒絕範圍，辨認案例 CASE-15
- FE-1 · contract · PASS　僅變更本機驗證命令的內部判定，沒有畫面元件或前端資料欄位。
- BE-1 · contract · PASS　修改，核對 0 個欄位，skills/harness/scripts/intake.py · implementation_instruction
- BE-2 · contract · PASS　修改，核對 0 個欄位，skills/harness/scripts/workflow.py · _workflow
- BE-3 · contract · PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/workflow_cycle.py · plan_cycle
- BE-4 · contract · PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/native/driver.py · reset
- BE-5 · contract · PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/instrument.py · trace_source
- BE-6 · contract · PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/mutants.py · assertion_locals
- BE-7 · contract · PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/targeted.py · verify
- BE-8 · contract · PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/measure.py · child_observations
- BE-9 · contract · PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/executor.py · python_config
- BE-10 · contract · PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/environment.py · support_files
- BE-11 · contract · PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/paths.py · seed
- DB-1 · contract · PASS　沿用工作歷史及樣本結構，沒有新增或變更資料表、索引及欄位。
- ARCH-CASES · architecture · PASS　15 個代表情境，涵蓋各驗收、功能及承諾
- ARCH-C1 · architecture · PASS　驗證工具 與 1 個角色或外部系統
- ARCH-C2 · architecture · PASS　2 個應用程式或資料儲存
- ARCH-C3 · architecture · PASS　4 個元件、4 條關係、11 項開發設計
- semantics · semantics · PASS　核對 15 條規則，0 組固定探索

[完整紀錄](verification/results.json) · [反例](verification/counterexamples.json) · [需求與驗收帳](verification/ledger.json)

重跑規格驗證時，在專案根目錄執行下列指令。

~~~sh
python -I -B .harness/cache/review14-runner/scripts/bootstrap.py --timeout 90 .harness/specs/review14
~~~


### 計畫審查與交接

本版審查　PASS

[/root/plan14 的審查紀錄](reviews/17b153dd7a7686be8edcee61e43840ef86bdf8b564cb0058ab1425b025cec6e8.json)　independent　逐列核對十四項修正與一項保留行為，未見阻擋開工的規格缺口。五項高風險都有對應的具名斷言與故障設計。
- 獨立派工　/root/plan14　gpt-6.3-astra / xhigh　
- 從原話推導　先從原話所指的 context.md 和原始探針分辨交付意圖，再追查受阻、改用另一函式、樣本消失與舊版還原後能否結案。以相同值不同來源區分資料流，以缺少依賴、無法編碼和缺少副作用區分觀測資格。逐例核對封存計畫和兩帳、模型結果、Gherkin、三層契約與元件。
- 反例查核　以核准流程作為功能名稱挑戰等待關鍵字，以變更預期為 8 或同名 shipping 回 4 挑戰僅比對結果，以兩次呼叫都回 1 挑戰只看行號。檢查同批正常樣本、缺樣本的舊報告、無關測試檔和關鍵字排程，均有可觀察的區分條件。
- 審查限制　本輪只審計畫。基準收據與 baseline.py 證明具名失敗集合，紅燈仍需核對訊息。布林模型只判斷資格，實作後須驗證真實語句、呼叫、資料庫和原生驅動。C4 應明列 reset 外的逐例例外分支以及 trace_source 同檔的兩種驅動範本。

取得實作指示後，按任務順序開發，保留測試及差異，逐項驗證同一候選版本。所有必要檢查及實作審查通過後才能驗收。

[統一領域語言](GLOSSARY.md) · [上下文](context.md) · [計畫資料](plan.json) · [工作紀錄](progress.jsonl)
