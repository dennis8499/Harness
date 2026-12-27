# 修正十二項授權與驗證證據錯誤｜開發計畫

**正式計畫**　工作代號 review12　類型 bugfix　計畫審查 PASS

內容版本 `9be88c943eaa660ff43ca86e7bb50aa2ad80f73509fa248487c73cf4c5bcefbb`

## 1. 目標及成功條件

逐項修復已重現的十二處授權、證據及重播錯誤。

- 使用者　使用 Harness 和 Verify Code Logic 的專案維護者
- 成功條件　修正十二組可重現錯誤並保留直接開工。

## 2. 需求與範圍

請幫我透過 @harness來修正這12個問題


- 納入　Harness 工作關卡及 Verify Code Logic 增量分析、測試、替身與重播。
- 排除　不變更既有業務詞義、資料庫結構或歷史發行包，不對外發布。

### 現況與影響

8d8121c 的 13 組基準有 12 個可重現差異，直接指令對照符合預期。

# 十二項修補的初始證據

使用者指的是上一輪審查所列的十二個可重現情境。依原編號固定下列輸入，最後一列另列保留對照。
原始版本 8d8121c。probes/baseline.py 載入兩個獨立測試模組，只有指定十二項斷言失敗且明確開工通過才接受基準。
本工作採用隔離的 7.0.2 工作副本，因原版無法接受「透過 @harness來」限定語，在副本中先校正該語法及規劃否決。工作區產品仍以修改前版本建立基準，不修改原始指示，未關閉任何審查或授權關卡。
布林輸出依序表示准許開工、可解除未結項、可重用快取、可採計斷言、比對相符及明確指示仍有效。

1. 拒絕名詞化的實作討論。使用者說「請針對需求實作方式提出三點建議」或要求詳細討論，解析授權原文。基準實測討論被誤作指示。預期拒絕開工，明確透過 @harness 來修正的指令仍可接受。
2. 記住失敗的人工檢查。TEST-UI 曾失敗，CASE-UI 改為 CASE-NEW，重新計算人工排除。基準實測改名後放行。預期同一檢查或既有案例仍須實測，新項目可獨立判定。
3. 保留未結反例。費用 99 實測 8，暫緩後只留輸入 0，續跑原檢查。基準實測縮減樣本後誤結案。預期未重驗不得完成，重測原輸入符合才可完成。
4. 原生模組相依失效。fee.mjs 匯入 rates.mjs 的 RATE，1 改為 2，同一輸入 5 重新驗證。基準實測重用舊費率。預期結果由 6 變 7，兩次快取鍵必須不同。
5. 只追蹤斷言採用的結果。total 丟棄 fee(n) 並回傳常數，斷言 total(5) 等於 1。基準實測無關斷言被計入。預期fee 為 NO_TEST，直接回傳才傳遞證據。
6. 重新取樣文件限制。README 的 name 上限從 42 更新為 67，執行兩輪增量掃描。基準實測沿用舊長度。預期前輪含 41、42、43，後輪含 66、67、68。
7. 離線查驗 C# 方法收據。兩個方法有相同斷言，已定位第二個方法，無解析器時查驗相同檔案的收據。基準實測查驗依賴本機解析器。預期接受同版收據，行號、檔案或測試變動仍拒絕。
8. 辨認跨行及捕捉例外的斷言。斷言呼叫跨行或用 assertRaises 區塊，執行 Python 測試並追蹤結果。基準實測漏失實際證據。預期跨行可偵測變異，捕捉的來源例外可採信，無關呼叫不採信。
9. 保留明示的關鍵字建構值。僅用 constructor_kwargs 指定 tax=2，以兩種建構子計算 4 加稅額。基準實測略過或重複傳值。預期兩種皆回傳 6，無自動位置參數衝突。
10. 按有效參數重播。案例 5 加 2 只有多了空白建構關鍵字集合，重播原核准輸入。基準實測等效設定被拒絕。預期等效設定 MATCH，實質修改或不同輸入仍未驗證。
11. 前後快照採用一致編碼。日期 2026-11-01 由替身建立，呼叫無修改的函式。基準實測回報不存在的變更。預期前後均為相同 ISO 日期字串。
12. 保留同次呼叫的目錄識別。建構子建立 src，item.txt 內含 test，用 src 引用檔案並回傳路徑。基準實測綁定時遺失根目錄。預期確認父目錄、文字及相對路徑，拒絕未知根目錄。
13. 既有明確指令。使用者直接要求「請開始實作」，核對授權與討論的差異。基準實測指令可開工且拒絕建議。預期明確指令及成本估算功能可開工，提出建議不可開工。

## 3. 使用情境與預期結果

| 功能 | 前提 | 操作 | 預期結果 | 案例 |
| --- | --- | --- | --- | --- |
| 修正十二項授權與驗證證據錯誤 | 使用者說「請針對需求實作方式提出三點建議」或要求詳細討論 | 解析授權原文 | 拒絕開工，明確透過 @harness 來修正的指令仍可接受 | CASE-01 |
| 修正十二項授權與驗證證據錯誤 | TEST-UI 曾失敗，CASE-UI 改為 CASE-NEW | 重新計算人工排除 | 同一檢查或既有案例仍須實測，新項目可獨立判定 | CASE-02 |
| 修正十二項授權與驗證證據錯誤 | 費用 99 實測 8，暫緩後只留輸入 0 | 續跑原檢查 | 未重驗不得完成，重測原輸入符合才可完成 | CASE-03 |
| 修正十二項授權與驗證證據錯誤 | fee.mjs 匯入 rates.mjs 的 RATE，1 改為 2 | 同一輸入 5 重新驗證 | 結果由 6 變 7，兩次快取鍵必須不同 | CASE-04 |
| 修正十二項授權與驗證證據錯誤 | total 丟棄 fee(n) 並回傳常數 | 斷言 total(5) 等於 1 | fee 為 NO_TEST，直接回傳才傳遞證據 | CASE-05 |
| 修正十二項授權與驗證證據錯誤 | README 的 name 上限從 42 更新為 67 | 執行兩輪增量掃描 | 前輪含 41、42、43，後輪含 66、67、68 | CASE-06 |
| 修正十二項授權與驗證證據錯誤 | 兩個方法有相同斷言，已定位第二個方法 | 無解析器時查驗相同檔案的收據 | 接受同版收據，行號、檔案或測試變動仍拒絕 | CASE-07 |
| 修正十二項授權與驗證證據錯誤 | 斷言呼叫跨行或用 assertRaises 區塊 | 執行 Python 測試並追蹤結果 | 跨行可偵測變異，捕捉的來源例外可採信，無關呼叫不採信 | CASE-08 |
| 修正十二項授權與驗證證據錯誤 | 僅用 constructor_kwargs 指定 tax=2 | 以兩種建構子計算 4 加稅額 | 兩種皆回傳 6，無自動位置參數衝突 | CASE-09 |
| 修正十二項授權與驗證證據錯誤 | 案例 5 加 2 只有多了空白建構關鍵字集合 | 重播原核准輸入 | 等效設定 MATCH，實質修改或不同輸入仍未驗證 | CASE-10 |
| 修正十二項授權與驗證證據錯誤 | 日期 2026-11-01 由替身建立 | 呼叫無修改的函式 | 前後均為相同 ISO 日期字串 | CASE-11 |
| 修正十二項授權與驗證證據錯誤 | 建構子建立 src，item.txt 內含 test | 用 src 引用檔案並回傳路徑 | 確認父目錄、文字及相對路徑，拒絕未知根目錄 | CASE-12 |
| 修正十二項授權與驗證證據錯誤 | 使用者直接要求「請開始實作」 | 核對授權與討論的差異 | 明確指令及成本估算功能可開工，提出建議不可開工 | CASE-13 |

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
| 使用者 · 專案維護者 | 取得工作關卡結果與缺口 | 系統 · 驗證工具 | LINK-1 · CLAIM-1、CLAIM-13、CLAIM-2、CLAIM-7 |
| 使用者 · 專案維護者 | 取得迭代驗證與增量取樣結果與缺口 | 系統 · 驗證工具 | LINK-2 · CLAIM-3、CLAIM-4、CLAIM-6 |
| 使用者 · 專案維護者 | 取得測試證據結果與缺口 | 系統 · 驗證工具 | LINK-3 · CLAIM-5、CLAIM-8 |
| 使用者 · 專案維護者 | 取得替身與執行觀測結果與缺口 | 系統 · 驗證工具 | LINK-4 · CLAIM-9、CLAIM-10、CLAIM-11、CLAIM-12 |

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
| 使用者 · 專案維護者 | 核對工作關卡 · 本機 Python 工作流程 | 容器 · Harness（Python 3.11–3.14） | LINK-1 · CLAIM-1、CLAIM-13、CLAIM-2、CLAIM-7 |
| 使用者 · 專案維護者 | 核對迭代驗證與增量取樣 · 本機 Python 工作流程 | 容器 · Verify Code Logic（Python 3.11–3.14） | LINK-2 · CLAIM-3、CLAIM-4、CLAIM-6 |
| 使用者 · 專案維護者 | 核對測試證據 · 本機 Python 工作流程 | 容器 · Verify Code Logic（Python 3.11–3.14） | LINK-3 · CLAIM-5、CLAIM-8 |
| 使用者 · 專案維護者 | 核對替身與執行觀測 · 本機 Python 工作流程 | 容器 · Verify Code Logic（Python 3.11–3.14） | LINK-4 · CLAIM-9、CLAIM-10、CLAIM-11、CLAIM-12 |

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
| 使用者 · 專案維護者 | 核對工作關卡 · 本機 Python 工作流程 | 元件 · 工作關卡 | LINK-1 · CLAIM-1、CLAIM-13、CLAIM-2、CLAIM-7 |

**CMP-1　工作關卡**　工作關卡的版本及一致性判斷

| 設計 | 位置 | 變更或保留依據 | 任務 | 代表案例 | 驗收與測試 |
| --- | --- | --- | --- | --- | --- |
| [BE-1](BACKEND.md) · 修改 | app/skills/harness/scripts/intake.py · implementation_instruction | 辨認明確動詞並排除規劃語意，容許完整 @harness 指定詞。 | TASK-1 | CASE-01、CASE-13 | AC-1、AC-6、TEST-1 |
| [BE-2](BACKEND.md) · 修改 | app/skills/harness/scripts/scope.py · remaining | 以既有 CASE、檢查與聲明關聯保留歷史實測義務。 | TASK-1 | CASE-02 | AC-2、TEST-1 |
| [BE-6](BACKEND.md) · 修改 | app/skills/harness/scripts/challenges.py · anchors | 產生證據時解析 C#，查驗時使用同一測試及原始碼雜湊、方法、引文與行號。 | TASK-1 | CASE-07 | AC-5、TEST-1 |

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
| 使用者 · 專案維護者 | 核對迭代驗證與增量取樣 · 本機 Python 工作流程 | 元件 · 迭代驗證與增量取樣 | LINK-2 · CLAIM-3、CLAIM-4、CLAIM-6 |
| 使用者 · 專案維護者 | 核對測試證據 · 本機 Python 工作流程 | 元件 · 測試證據 | LINK-3 · CLAIM-5、CLAIM-8 |
| 使用者 · 專案維護者 | 核對替身與執行觀測 · 本機 Python 工作流程 | 元件 · 替身與執行觀測 | LINK-4 · CLAIM-9、CLAIM-10、CLAIM-11、CLAIM-12 |

**CMP-2　迭代驗證與增量取樣**　迭代驗證與增量取樣的版本及一致性判斷

| 設計 | 位置 | 變更或保留依據 | 任務 | 代表案例 | 驗收與測試 |
| --- | --- | --- | --- | --- | --- |
| [BE-3](BACKEND.md) · 修改 | app/skills/verify-code-logic/scripts/workflow_cycle.py · plan_cycle | 按歷史決議保留待查反例，核對實際輸入、期望值及檢查身分才可解除。 | TASK-2 | CASE-03 | AC-2、TEST-2 |
| [BE-4](BACKEND.md) · 修改 | app/skills/verify-code-logic/scripts/complete.py · fingerprint | 將 JS 模組圖、文件取樣條件與推論納入快取鍵，無法精確追蹤時保守失效。 | TASK-2 | CASE-04、CASE-06 | AC-3、TEST-2 |

**CMP-3　測試證據**　測試證據的版本及一致性判斷

| 設計 | 位置 | 變更或保留依據 | 任務 | 代表案例 | 驗收與測試 |
| --- | --- | --- | --- | --- | --- |
| [BE-5](BACKEND.md) · 修改 | app/skills/verify-code-logic/scripts/mutants.py · assertion_locals | 依實際執行的運算元、呼叫結果用途及例外歸屬採計測試。 | TASK-2 | CASE-05、CASE-08 | AC-4、TEST-2 |

**CMP-4　替身與執行觀測**　替身與執行觀測的版本及一致性判斷

| 設計 | 位置 | 變更或保留依據 | 任務 | 代表案例 | 驗收與測試 |
| --- | --- | --- | --- | --- | --- |
| [BE-7](BACKEND.md) · 修改 | app/skills/verify-code-logic/scripts/contracts.py · discover | 明示建構關鍵字時，避免採用衝突的推導位置參數。 | TASK-2 | CASE-09 | AC-5、TEST-2 |
| [BE-8](BACKEND.md) · 修改 | app/skills/verify-code-logic/scripts/targeted.py · direct | 比對有效引數、原始輸入與核定替身，只有語意等價時可換用現版識別碼。 | TASK-2 | CASE-10 | AC-5、TEST-2 |
| [BE-9](BACKEND.md) · 修改 | app/skills/verify-code-logic/scripts/native/driver.py · reset | 在建構完成後保留本案例檔案樹，將前後快照套用相同的實體值編碼。 | TASK-2 | CASE-11、CASE-12 | AC-5、TEST-2 |

## 7. 介面與資料契約

從執行者提供的實際輸入建立版本身分，依參數語意及觀測結果驗證。

沿用兩個 CLI、unittest 及 Python 驅動的既有協定。

### 現況依據與影響範圍

- 原始依據　[request.json](<request.json>)
- 原始依據　[evidence/baseline-app.json](<evidence/baseline-app.json>)
- 原始依據　[context.md](<context.md>)
- 原始依據　[probes/baseline.py](<probes/baseline.py>)
- 原始依據　[probes/test_evidence_flow.py](<probes/test_evidence_flow.py>)
- 原始依據　[probes/test_evidence_gate.py](<probes/test_evidence_gate.py>)
- 原始依據　[../../../skills/harness/scripts/intake.py](<../../../skills/harness/scripts/intake.py>)
- 原始依據　[../../../skills/harness/scripts/scope.py](<../../../skills/harness/scripts/scope.py>)
- 原始依據　[../../../skills/verify-code-logic/scripts/workflow_cycle.py](<../../../skills/verify-code-logic/scripts/workflow_cycle.py>)
- 原始依據　[../../../skills/verify-code-logic/scripts/complete.py](<../../../skills/verify-code-logic/scripts/complete.py>)
- 原始依據　[../../../skills/verify-code-logic/scripts/mutants.py](<../../../skills/verify-code-logic/scripts/mutants.py>)
- 原始依據　[../../../skills/harness/scripts/challenges.py](<../../../skills/harness/scripts/challenges.py>)
- 原始依據　[../../../skills/verify-code-logic/scripts/contracts.py](<../../../skills/verify-code-logic/scripts/contracts.py>)
- 原始依據　[../../../skills/verify-code-logic/scripts/targeted.py](<../../../skills/verify-code-logic/scripts/targeted.py>)
- 原始依據　[../../../skills/verify-code-logic/scripts/native/driver.py](<../../../skills/verify-code-logic/scripts/native/driver.py>)
- app（.，修改及驗證）　本機 CLI、工作紀錄與驗證測試

### 重新規劃影響

原始開工版本 5b2b1c902eefa0d8c0f203eed7f883eb787f429d1b0d5ebad491351279dbc4df　前次開工版本 9f95f6ed05402b197c5fd39deb08215b34ae5ad08a8a97d948448e2aabbdaf7d
- app 新增範圍　無
- 已在原範圍修改　.github/workflows/harness-70.yml, README.md, dist/SHA256SUMS.txt, dist/harness-example-7.0.3.zip, dist/harness-skill-7.0.3.zip, dist/harness-workflow-7.0.3.vsix, dist/verify-code-logic-2.3.2.sha256, dist/verify-code-logic-2.3.2.zip, docs/ci-gate-v7.0.yml, docs/replay-v7.0.json, docs/verify-code-logic.md, skills/harness/SKILL.md, skills/harness/agents/openai.yaml, skills/harness/scripts/challenges.py, skills/harness/scripts/intake.py, skills/harness/scripts/scope.py, skills/harness/tests/test_evidence_gate.py, skills/verify-code-logic/scripts/complete.py, skills/verify-code-logic/scripts/contracts.py, skills/verify-code-logic/scripts/mutants.py, skills/verify-code-logic/scripts/native/driver.py, skills/verify-code-logic/scripts/targeted.py, skills/verify-code-logic/scripts/workflow_cycle.py, tests/verify_code_logic/package_skill.py, tests/verify_code_logic/test_evidence_flow.py, vscode-extension/README.md, vscode-extension/package.json
- 本版納入的既有差異　無
- 舊快照排除的建置產物共 0 件
- 影響項目　TASK-1, TASK-2, AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, TEST-1, TEST-2

### 規則與不變條件

- **REQ-1**　拒絕名詞化的實作討論。拒絕開工，明確透過 @harness 來修正的指令仍可接受（SRC-1）　
- **REQ-2**　記住失敗的人工檢查。同一檢查或既有案例仍須實測，新項目可獨立判定（SRC-1）　
- **REQ-3**　保留未結反例。未重驗不得完成，重測原輸入符合才可完成（SRC-1）　
- **REQ-4**　原生模組相依失效。結果由 6 變 7，兩次快取鍵必須不同（SRC-1）　
- **REQ-5**　只追蹤斷言採用的結果。fee 為 NO_TEST，直接回傳才傳遞證據（SRC-1）　
- **REQ-6**　重新取樣文件限制。前輪含 41、42、43，後輪含 66、67、68（SRC-1）　
- **REQ-7**　離線查驗 C# 方法收據。接受同版收據，行號、檔案或測試變動仍拒絕（SRC-1）　
- **REQ-8**　辨認跨行及捕捉例外的斷言。跨行可偵測變異，捕捉的來源例外可採信，無關呼叫不採信（SRC-1）　
- **REQ-9**　保留明示的關鍵字建構值。兩種皆回傳 6，無自動位置參數衝突（SRC-1）　
- **REQ-10**　按有效參數重播。等效設定 MATCH，實質修改或不同輸入仍未驗證（SRC-1）　
- **REQ-11**　前後快照採用一致編碼。前後均為相同 ISO 日期字串（SRC-1）　
- **REQ-12**　保留同次呼叫的目錄識別。確認父目錄、文字及相對路徑，拒絕未知根目錄（SRC-1）　
- **REQ-13**　既有明確指令。明確指令及成本估算功能可開工，提出建議不可開工（SRC-1）　

### 三層開發文件

[前端](FRONTEND.md) · [後端](BACKEND.md) · [資料表](DB-TABLES.md) · [需求快照](request.json)

- FE-1　PASS　僅變更本機驗證命令的內部判定，沒有畫面元件或前端資料欄位。
- BE-1　PASS　修改，核對 0 個欄位，skills/harness/scripts/intake.py · implementation_instruction
- BE-2　PASS　修改，核對 0 個欄位，skills/harness/scripts/scope.py · remaining
- BE-3　PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/workflow_cycle.py · plan_cycle
- BE-4　PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/complete.py · fingerprint
- BE-5　PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/mutants.py · assertion_locals
- BE-6　PASS　修改，核對 0 個欄位，skills/harness/scripts/challenges.py · anchors
- BE-7　PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/contracts.py · discover
- BE-8　PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/targeted.py · direct
- BE-9　PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/native/driver.py · reset
- DB-1　PASS　沿用工作歷史及樣本結構，沒有新增或變更資料表、索引及欄位。

## 8. 開發順序與交付

### TASK-1　先以原始產品重現，再修復 Harness 及建立本機修補包。

- 修改　app　skills/harness/scripts/intake.py, skills/harness/scripts/scope.py, skills/harness/scripts/challenges.py, skills/harness/tests/test_evidence_gate.py, vscode-extension/README.md, vscode-extension/package.json, README.md, skills/harness/agents/openai.yaml, skills/harness/SKILL.md, docs/ci-gate-v7.0.yml, dist/SHA256SUMS.txt, dist/harness-workflow-7.0.3.vsix, dist/harness-skill-7.0.3.zip, dist/harness-example-7.0.3.zip, .github/workflows/harness-70.yml, docs/replay-v7.0.json
- 前置任務　無
- 交付　Harness 原始碼、具名回歸及版本化安裝包。（AC-1, AC-2, AC-5, AC-6）

### TASK-2　先以原始產品重現，再修復 Verify Code Logic 及建立本機修補包。

- 修改　app　skills/verify-code-logic/scripts/workflow_cycle.py, skills/verify-code-logic/scripts/complete.py, skills/verify-code-logic/scripts/mutants.py, skills/verify-code-logic/scripts/contracts.py, skills/verify-code-logic/scripts/targeted.py, skills/verify-code-logic/scripts/native/driver.py, tests/verify_code_logic/test_evidence_flow.py, tests/verify_code_logic/package_skill.py, docs/verify-code-logic.md, dist/verify-code-logic-2.3.2.zip, dist/verify-code-logic-2.3.2.sha256
- 前置任務　無
- 交付　Verify Code Logic 原始碼、具名回歸及版本化安裝包。（AC-2, AC-3, AC-4, AC-5）

## 9. 產品驗收

### AC-1　只有明確動作且沒有規劃語意或暫緩才授權

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷authorize
- 獨立依據　依原審查情境獨立判斷 只有明確動作且沒有規劃語意或暫緩才授權。模型參數依序為 direct planning veto
- 基準　evidence/baseline-app.json　
- [True, True, False] → 原值 True，預期 False

### AC-2　歷史未結項須有同項且成功的重驗才可解除

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷clear
- 獨立依據　依原審查情境獨立判斷 歷史未結項須有同項且成功的重驗才可解除。模型參數依序為 unresolved replayed matched
- 基準　evidence/baseline-app.json　
- [True, False, False] → 原值 True，預期 False
- [True, False, False] → 原值 True，預期 False

### AC-3　產品、相依與取樣規格必須全數相同才能重用

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷reuse
- 獨立依據　依原審查情境獨立判斷 產品、相依與取樣規格必須全數相同才能重用。模型參數依序為 source imports limits
- 基準　evidence/baseline-app.json　
- [True, False, True] → 原值 True，預期 False
- [True, True, False] → 原值 True，預期 False

### AC-4　斷言需實際消費執行結果或指定例外，行號本身不能作證

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷credit
- 獨立依據　依原審查情境獨立判斷 斷言需實際消費執行結果或指定例外，行號本身不能作證。模型參數依序為 called used same_line
- 基準　evidence/baseline-app.json　
- [True, False, True] → 原值 True，預期 False
- [True, True, False] → 原值 False，預期 True

### AC-5　依呼叫或收據的實質條件比對，表示形式及非必要工具可不同

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷equivalent
- 獨立依據　依原審查情境獨立判斷 依呼叫或收據的實質條件比對，表示形式及非必要工具可不同。模型參數依序為 effective nominal changed
- 基準　evidence/baseline-app.json　
- [True, False, False] → 原值 False，預期 True
- [True, False, False] → 原值 False，預期 True
- [True, False, False] → 原值 False，預期 True
- [True, False, False] → 原值 False，預期 True
- [True, False, False] → 原值 False，預期 True

### AC-6　保留明確開工且無否定的既有行為

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷explicit
- 獨立依據　依原審查情境獨立判斷 保留明確開工且無否定的既有行為。模型參數依序為 direct planning veto
- 基準　evidence/baseline-app.json　
- [True, False, False] → 預期 True

**TEST-1**　app · 自動 · AC-1, AC-2, AC-5, AC-6

- 操作　隔離執行 Harness 具名測試，重驗保留與拒絕條件。
- 通過門檻　各例符合預期且無跳過
- 留證　具名 unittest 測試結果、輸出摘要與斷言雜湊
- 執行參數　['{python}', '-I', '-B', '-m', 'unittest', 'discover', '-s', 'skills/harness/tests', '-p', 'test_evidence_gate.py', '-v']
- CASE-01　test_evidence_gate.GateEvidence.test_planning
- CASE-02　test_evidence_gate.GateEvidence.test_renamed_case
- CASE-07　test_evidence_gate.GateEvidence.test_portable_receipt
- CASE-13　test_evidence_gate.GateEvidence.test_direct

**TEST-2**　app · 自動 · AC-2, AC-3, AC-4, AC-5

- 操作　隔離執行 Verify Code Logic 具名測試，重驗保留與拒絕條件。
- 通過門檻　各例符合預期且無跳過
- 留證　具名 unittest 測試結果、輸出摘要與斷言雜湊
- 執行參數　['{python}', '-I', '-B', '-m', 'unittest', 'discover', '-s', 'tests/verify_code_logic', '-p', 'test_evidence_flow.py', '-v']
- CASE-03　test_evidence_flow.EvidenceFlow.test_deferred
- CASE-04　test_evidence_flow.EvidenceFlow.test_module_dependency
- CASE-05　test_evidence_flow.EvidenceFlow.test_discarded
- CASE-06　test_evidence_flow.EvidenceFlow.test_document_limits
- CASE-08　test_evidence_flow.EvidenceFlow.test_spanning
- CASE-09　test_evidence_flow.EvidenceFlow.test_constructor
- CASE-10　test_evidence_flow.EvidenceFlow.test_variant
- CASE-11　test_evidence_flow.EvidenceFlow.test_materialized
- CASE-12　test_evidence_flow.EvidenceFlow.test_fixture_root

## 10. 風險與復原

誤放行、過期樣本、無效斷言與假反例會讓驗證失真。

若回歸，停止使用新安裝包，退回原版及相應工作副本，保留所有歷史證據。

## 11. 決策及未決事項

沒有額外決議。

## 12. 雙向對帳與規格證據

| 需求 | 驗收 | 角色 | 開發任務 | 產品檢查 | 規格證據 |
|---|---|---|---|---|---|
| REQ-1 | AC-1 | reproduce | TASK-1 | TEST-1 | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-2, REQ-3 | AC-2 | reproduce | TASK-1, TASK-2 | TEST-1, TEST-2 | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-4, REQ-6 | AC-3 | reproduce | TASK-2 | TEST-2 | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-5, REQ-8 | AC-4 | reproduce | TASK-2 | TEST-2 | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-7, REQ-9, REQ-10, REQ-11, REQ-12 | AC-5 | reproduce | TASK-1, TASK-2 | TEST-1, TEST-2 | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-13 | AC-6 | preserve | TASK-1 | TEST-1 | z3 PASS / hypothesis PASS / crosshair PASS |

### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-1, REQ-1, AC-1 | 使用者說「請針對需求實作方式提出三點建議」或要求詳細討論 → 拒絕開工，明確透過 @harness 來修正的指令仍可接受 | 討論被誤作指示 | critical · 解析授權原文 | CASE-01 | BE-1, TASK-1 | TEST-1 |
| CLAIM-2, REQ-2, AC-2 | TEST-UI 曾失敗，CASE-UI 改為 CASE-NEW → 同一檢查或既有案例仍須實測，新項目可獨立判定 | 改名後放行 | critical · 重新計算人工排除 | CASE-02 | BE-2, TASK-1 | TEST-1 |
| CLAIM-3, REQ-3, AC-2 | 費用 99 實測 8，暫緩後只留輸入 0 → 未重驗不得完成，重測原輸入符合才可完成 | 縮減樣本後誤結案 | critical · 續跑原檢查 | CASE-03 | BE-3, TASK-2 | TEST-2 |
| CLAIM-4, REQ-4, AC-3 | fee.mjs 匯入 rates.mjs 的 RATE，1 改為 2 → 結果由 6 變 7，兩次快取鍵必須不同 | 重用舊費率 | critical · 同一輸入 5 重新驗證 | CASE-04 | BE-4, TASK-2 | TEST-2 |
| CLAIM-5, REQ-5, AC-4 | total 丟棄 fee(n) 並回傳常數 → fee 為 NO_TEST，直接回傳才傳遞證據 | 無關斷言被計入 | critical · 斷言 total(5) 等於 1 | CASE-05 | BE-5, TASK-2 | TEST-2 |
| CLAIM-6, REQ-6, AC-3 | README 的 name 上限從 42 更新為 67 → 前輪含 41、42、43，後輪含 66、67、68 | 沿用舊長度 | standard · 執行兩輪增量掃描 | CASE-06 | BE-4, TASK-2 | TEST-2 |
| CLAIM-7, REQ-7, AC-5 | 兩個方法有相同斷言，已定位第二個方法 → 接受同版收據，行號、檔案或測試變動仍拒絕 | 查驗依賴本機解析器 | standard · 無解析器時查驗相同檔案的收據 | CASE-07 | BE-6, TASK-1 | TEST-1 |
| CLAIM-8, REQ-8, AC-4 | 斷言呼叫跨行或用 assertRaises 區塊 → 跨行可偵測變異，捕捉的來源例外可採信，無關呼叫不採信 | 漏失實際證據 | standard · 執行 Python 測試並追蹤結果 | CASE-08 | BE-5, TASK-2 | TEST-2 |
| CLAIM-9, REQ-9, AC-5 | 僅用 constructor_kwargs 指定 tax=2 → 兩種皆回傳 6，無自動位置參數衝突 | 略過或重複傳值 | standard · 以兩種建構子計算 4 加稅額 | CASE-09 | BE-7, TASK-2 | TEST-2 |
| CLAIM-10, REQ-10, AC-5 | 案例 5 加 2 只有多了空白建構關鍵字集合 → 等效設定 MATCH，實質修改或不同輸入仍未驗證 | 等效設定被拒絕 | standard · 重播原核准輸入 | CASE-10 | BE-8, TASK-2 | TEST-2 |
| CLAIM-11, REQ-11, AC-5 | 日期 2026-11-01 由替身建立 → 前後均為相同 ISO 日期字串 | 回報不存在的變更 | standard · 呼叫無修改的函式 | CASE-11 | BE-9, TASK-2 | TEST-2 |
| CLAIM-12, REQ-12, AC-5 | 建構子建立 src，item.txt 內含 test → 確認父目錄、文字及相對路徑，拒絕未知根目錄 | 綁定時遺失根目錄 | standard · 用 src 引用檔案並回傳路徑 | CASE-12 | BE-9, TASK-2 | TEST-2 |
| CLAIM-13, REQ-13, AC-6 | 使用者直接要求「請開始實作」 → 明確指令及成本估算功能可開工，提出建議不可開工 | 擴大拒絕範圍 | standard · 核對授權與討論的差異 | CASE-13 | BE-1, TASK-1 | TEST-1 |


### 原話逐段對照

| 來源 | 原文 | 對應需求、排除決議或待決問題 |
|---|---|---|
| SRC-1 · 1 · 輸入文字 L1 | 請幫我透過 @harness來修正這12個問題  | REQ-1, REQ-2, REQ-3, REQ-4, REQ-5, REQ-6, REQ-7, REQ-8, REQ-9, REQ-10, REQ-11, REQ-12, REQ-13 |

### 規則、探索與決議

- RULE-01　　請幫我透過 @harness來修正這12個問題 → 拒絕開工，明確透過 @harness 來修正的指令仍可接受（CLAIM-1）
- RULE-02　　請幫我透過 @harness來修正這12個問題 → 同一檢查或既有案例仍須實測，新項目可獨立判定（CLAIM-2）
- RULE-03　　請幫我透過 @harness來修正這12個問題 → 未重驗不得完成，重測原輸入符合才可完成（CLAIM-3）
- RULE-04　　請幫我透過 @harness來修正這12個問題 → 結果由 6 變 7，兩次快取鍵必須不同（CLAIM-4）
- RULE-05　　請幫我透過 @harness來修正這12個問題 → fee 為 NO_TEST，直接回傳才傳遞證據（CLAIM-5）
- RULE-06　　請幫我透過 @harness來修正這12個問題 → 前輪含 41、42、43，後輪含 66、67、68（CLAIM-6）
- RULE-07　　請幫我透過 @harness來修正這12個問題 → 接受同版收據，行號、檔案或測試變動仍拒絕（CLAIM-7）
- RULE-08　　請幫我透過 @harness來修正這12個問題 → 跨行可偵測變異，捕捉的來源例外可採信，無關呼叫不採信（CLAIM-8）
- RULE-09　　請幫我透過 @harness來修正這12個問題 → 兩種皆回傳 6，無自動位置參數衝突（CLAIM-9）
- RULE-10　　請幫我透過 @harness來修正這12個問題 → 等效設定 MATCH，實質修改或不同輸入仍未驗證（CLAIM-10）
- RULE-11　　請幫我透過 @harness來修正這12個問題 → 前後均為相同 ISO 日期字串（CLAIM-11）
- RULE-12　　請幫我透過 @harness來修正這12個問題 → 確認父目錄、文字及相對路徑，拒絕未知根目錄（CLAIM-12）
- RULE-13　　請幫我透過 @harness來修正這12個問題 → 明確指令及成本估算功能可開工，提出建議不可開工（CLAIM-13）

### 開工基準

- app · local　隔離載入兩組回歸探針，逐一核對十二個已知錯誤與明確開工對照。　with 12 expected regressions / Measured 13 cases，2026-12-27T07:34:52.604025+00:00　版本 `411ac33215c8ab17b7ed7ccdb5ee23709a4e6b892910b6c85c31844ea143fcf7`　[基準證據](<evidence/cfda62ecbeaf55b253ca0e8e93262d36696de01cdb113dff4f1689de2df61cbd.json>)

### BDD／TDD 情境

[結構化算例](scenarios.json) · [Gherkin](scenarios.feature)

| CASE | 需求／AC | 風險與情境 | 輸入 JSON | 預期 JSON／觀測 | 能辨認的錯誤 | 任務 | 產品檢查 |
|---|---|---|---|---|---|---|---|
| CASE-01 | REQ-1, AC-1, CLAIM-1 | 修正十二項授權與驗證證據錯誤 ／ 討論被誤作指示 ／ 使用者說「請針對需求實作方式提出三點建議」或要求詳細討論 ／ 解析授權原文 ／ 拒絕開工，明確透過 @harness 來修正的指令仍可接受 | [true,true,false] | false | MUT-1 | TASK-1 | TEST-1 |
| CASE-02 | REQ-2, AC-2, CLAIM-2 | 修正十二項授權與驗證證據錯誤 ／ 改名後放行 ／ TEST-UI 曾失敗，CASE-UI 改為 CASE-NEW ／ 重新計算人工排除 ／ 同一檢查或既有案例仍須實測，新項目可獨立判定 | [true,false,false] | false | MUT-2 | TASK-1 | TEST-1 |
| CASE-03 | REQ-3, AC-2, CLAIM-3 | 修正十二項授權與驗證證據錯誤 ／ 縮減樣本後誤結案 ／ 費用 99 實測 8，暫緩後只留輸入 0 ／ 續跑原檢查 ／ 未重驗不得完成，重測原輸入符合才可完成 | [true,false,false] | false | MUT-2 | TASK-2 | TEST-2 |
| CASE-04 | REQ-4, AC-3, CLAIM-4 | 修正十二項授權與驗證證據錯誤 ／ 重用舊費率 ／ fee.mjs 匯入 rates.mjs 的 RATE，1 改為 2 ／ 同一輸入 5 重新驗證 ／ 結果由 6 變 7，兩次快取鍵必須不同 | [true,false,true] | false | MUT-3 | TASK-2 | TEST-2 |
| CASE-06 | REQ-6, AC-3, CLAIM-6 | 修正十二項授權與驗證證據錯誤 ／ 沿用舊長度 ／ README 的 name 上限從 42 更新為 67 ／ 執行兩輪增量掃描 ／ 前輪含 41、42、43，後輪含 66、67、68 | [true,true,false] | false | MUT-3 | TASK-2 | TEST-2 |
| CASE-05 | REQ-5, AC-4, CLAIM-5 | 修正十二項授權與驗證證據錯誤 ／ 無關斷言被計入 ／ total 丟棄 fee(n) 並回傳常數 ／ 斷言 total(5) 等於 1 ／ fee 為 NO_TEST，直接回傳才傳遞證據 | [true,false,true] | false | MUT-4 | TASK-2 | TEST-2 |
| CASE-08 | REQ-8, AC-4, CLAIM-8 | 修正十二項授權與驗證證據錯誤 ／ 漏失實際證據 ／ 斷言呼叫跨行或用 assertRaises 區塊 ／ 執行 Python 測試並追蹤結果 ／ 跨行可偵測變異，捕捉的來源例外可採信，無關呼叫不採信 | [true,true,false] | true | MUT-4 | TASK-2 | TEST-2 |
| CASE-07 | REQ-7, AC-5, CLAIM-7 | 修正十二項授權與驗證證據錯誤 ／ 查驗依賴本機解析器 ／ 兩個方法有相同斷言，已定位第二個方法 ／ 無解析器時查驗相同檔案的收據 ／ 接受同版收據，行號、檔案或測試變動仍拒絕 | [true,false,false] | true | MUT-5 | TASK-1 | TEST-1 |
| CASE-09 | REQ-9, AC-5, CLAIM-9 | 修正十二項授權與驗證證據錯誤 ／ 略過或重複傳值 ／ 僅用 constructor_kwargs 指定 tax=2 ／ 以兩種建構子計算 4 加稅額 ／ 兩種皆回傳 6，無自動位置參數衝突 | [true,false,false] | true | MUT-5 | TASK-2 | TEST-2 |
| CASE-10 | REQ-10, AC-5, CLAIM-10 | 修正十二項授權與驗證證據錯誤 ／ 等效設定被拒絕 ／ 案例 5 加 2 只有多了空白建構關鍵字集合 ／ 重播原核准輸入 ／ 等效設定 MATCH，實質修改或不同輸入仍未驗證 | [true,false,false] | true | MUT-5 | TASK-2 | TEST-2 |
| CASE-11 | REQ-11, AC-5, CLAIM-11 | 修正十二項授權與驗證證據錯誤 ／ 回報不存在的變更 ／ 日期 2026-11-01 由替身建立 ／ 呼叫無修改的函式 ／ 前後均為相同 ISO 日期字串 | [true,false,false] | true | MUT-5 | TASK-2 | TEST-2 |
| CASE-12 | REQ-12, AC-5, CLAIM-12 | 修正十二項授權與驗證證據錯誤 ／ 綁定時遺失根目錄 ／ 建構子建立 src，item.txt 內含 test ／ 用 src 引用檔案並回傳路徑 ／ 確認父目錄、文字及相對路徑，拒絕未知根目錄 | [true,false,false] | true | MUT-5 | TASK-2 | TEST-2 |
| CASE-13 | REQ-13, AC-6, CLAIM-13 | 修正十二項授權與驗證證據錯誤 ／ 擴大拒絕範圍 ／ 使用者直接要求「請開始實作」 ／ 核對授權與討論的差異 ／ 明確指令及成本估算功能可開工，提出建議不可開工 | [true,false,false] | true | MUT-6 | TASK-1 | TEST-1 |
### 模型驗證與限制

規格工具回報 **VERIFIED**。產品驗收另依實際版本判定。

布林模型只驗證資格規則。自然語言、AST、檔案、SQLite 及實際呼叫須以具名產品測試覆核。

- ledger · reconcile · PASS　需求與驗收雙向連結完整
- AC-1 · z3 · PASS　只有明確動作且沒有規劃語意或暫緩才授權 前提可滿足，否定性質無解
- AC-2 · z3 · PASS　歷史未結項須有同項且成功的重驗才可解除 前提可滿足，否定性質無解
- AC-3 · z3 · PASS　產品、相依與取樣規格必須全數相同才能重用 前提可滿足，否定性質無解
- AC-4 · z3 · PASS　斷言需實際消費執行結果或指定例外，行號本身不能作證 前提可滿足，否定性質無解
- AC-5 · z3 · PASS　依呼叫或收據的實質條件比對，表示形式及非必要工具可不同 前提可滿足，否定性質無解
- AC-6 · z3 · PASS　保留明確開工且無否定的既有行為 前提可滿足，否定性質無解
- AC-1 · hypothesis · PASS　reproduce 固定算例 1 組，性質測試 8 次
- AC-2 · hypothesis · PASS　reproduce 固定算例 2 組，性質測試 8 次
- AC-3 · hypothesis · PASS　reproduce 固定算例 2 組，性質測試 8 次
- AC-4 · hypothesis · PASS　reproduce 固定算例 2 組，性質測試 8 次
- AC-5 · hypothesis · PASS　reproduce 固定算例 5 組，性質測試 8 次
- AC-6 · hypothesis · PASS　preserve 固定算例 1 組，性質測試 8 次
- AC-1 · crosshair · PASS　authorize L2 Confirmed over all paths.
- AC-2 · crosshair · PASS　clear L11 Confirmed over all paths.
- AC-3 · crosshair · PASS　reuse L20 Confirmed over all paths.
- AC-4 · crosshair · PASS　credit L29 Confirmed over all paths.
- AC-5 · crosshair · PASS　equivalent L38 Confirmed over all paths.
- AC-6 · crosshair · PASS　explicit L47 Confirmed over all paths.
- MUT-1 · mutation · PASS　忽略規劃語意，辨認案例 CASE-01
- MUT-2 · mutation · PASS　把缺少重驗視為清除，辨認案例 CASE-02, CASE-03
- MUT-3 · mutation · PASS　只看本檔，辨認案例 CASE-04, CASE-06
- MUT-4 · mutation · PASS　只看同一行或上層斷言，辨認案例 CASE-05, CASE-08
- MUT-5 · mutation · PASS　要求表面形式或舊環境相同，辨認案例 CASE-07, CASE-09, CASE-10, CASE-11, CASE-12
- MUT-6 · mutation · PASS　把所有直接動詞都列為討論，辨認案例 CASE-13
- FE-1 · contract · PASS　僅變更本機驗證命令的內部判定，沒有畫面元件或前端資料欄位。
- BE-1 · contract · PASS　修改，核對 0 個欄位，skills/harness/scripts/intake.py · implementation_instruction
- BE-2 · contract · PASS　修改，核對 0 個欄位，skills/harness/scripts/scope.py · remaining
- BE-3 · contract · PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/workflow_cycle.py · plan_cycle
- BE-4 · contract · PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/complete.py · fingerprint
- BE-5 · contract · PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/mutants.py · assertion_locals
- BE-6 · contract · PASS　修改，核對 0 個欄位，skills/harness/scripts/challenges.py · anchors
- BE-7 · contract · PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/contracts.py · discover
- BE-8 · contract · PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/targeted.py · direct
- BE-9 · contract · PASS　修改，核對 0 個欄位，skills/verify-code-logic/scripts/native/driver.py · reset
- DB-1 · contract · PASS　沿用工作歷史及樣本結構，沒有新增或變更資料表、索引及欄位。
- ARCH-CASES · architecture · PASS　13 個代表情境，涵蓋各驗收、功能及承諾
- ARCH-C1 · architecture · PASS　驗證工具 與 1 個角色或外部系統
- ARCH-C2 · architecture · PASS　2 個應用程式或資料儲存
- ARCH-C3 · architecture · PASS　4 個元件、4 條關係、9 項開發設計
- semantics · semantics · PASS　核對 13 條規則，0 組固定探索

[完整紀錄](verification/results.json) · [反例](verification/counterexamples.json) · [需求與驗收帳](verification/ledger.json)

重跑規格驗證時，在專案根目錄執行下列指令。

~~~sh
python -I -B .harness/cache/review12-runner/scripts/bootstrap.py --timeout 90 .harness/specs/review12
~~~


### 計畫審查與交接

本版審查　PASS

[/root/plan_review 的審查紀錄](reviews/cc3c510c887632c45deabc41f263c2629e428f1aeb6b081450f1dfa587ec93cd.json)　independent　核對前後凍結快照，原話、需求與驗收帳、計畫、初始基準和十三個固定案例一致。隔離執行器對空決議的修補仍要求有效替代證據。九個拒絕對照均被擋下，未發現影響本次計畫的阻擋。
- 獨立派工　/root/plan_review　host_default / unknown　宿主以繼承設定啟動這次唯讀派工，未揭露實際模型與推理強度。範本建議 xhigh，無法據此確認啟用值。
- 從原話推導　我以首版的原話、基準和兩組具名測試還原十二項差異及原本有效的開工對照。核對本次與上版的凍結輸入，計畫未擴充，九份設計來源與六組模型及其結果均未改變。工具異動位於 test_protection.validate，舊版先要求決議陣列非空，因而無法進入具名替代測試分支。我比對初版程式及現行封裝腳本，只有 ARCHIVE 的版本從 2.3.1 換為 2.3.2，未刪除任何測試。
- 反例查核　我以實際的 unparsed 提示、上版 final 收據與現有替代測試說明，獨立呼叫隔離執行器的 validate。有效替代且決議為空陣列可通過。拿掉說明、無核准移除、測試名錯誤、引文錯誤、缺收據、缺決議欄位、空字串、null、物件九項各自拒絕。另查五個指定產品反例均唯一命中，前版收據中各自以預定測試退出 1，並有正確版本控制。
- 審查限制　這是重規劃覆核。上版 green 和 final 的通過紀錄只供確認案例與證據延續性，本版是否驗收仍依本版檢查和獨立實作審查判定。空決議處理只存在於這次隔離執行器。工作區產品、Skill ZIP 與 VSIX 內的 test_protection.py 未套用該補丁，單獨使用發行產品仍有原先限制。

取得實作指示後，按任務順序開發，保留測試及差異，逐項驗證同一候選版本。所有必要檢查及實作審查通過後才能驗收。

[統一領域語言](GLOSSARY.md) · [上下文](context.md) · [計畫資料](plan.json) · [工作紀錄](progress.jsonl)
