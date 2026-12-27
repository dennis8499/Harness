# 修正空決議清單造成的替代實測誤拒｜開發計畫

**正式計畫**　工作代號 empty-decisions　類型 bugfix　計畫審查 PASS

內容版本 `0d68f0f935318984c6bb02e7be5a7f6bc8dd6e6ca7becaef643a3ff1e62b7fbc`

## 1. 目標及成功條件

修復空決議清單造成的測試保護誤拒。

- 使用者　使用 Harness 的專案維護者
- 成功條件　沒有移除決議也可提供替代實測，保留原本的決議及收據核對。

## 2. 需求與範圍

請幫我透過 @harness 將額外發現的空決議清單問題也一起修正

- 納入　只改測試保護的決議索引、新增回歸測試及同步本機 7.0.4 安裝包。
- 排除　不變更既有業務詞義、資料庫結構或歷史發行包，不對外發布。

### 現況與影響

Harness 7.0.3 在核對具名替代證據前呼叫 rows，空清單被拒。

# 實測對照與驗收依據

本次接續 review12 的額外發現。上版測試保護提示來自 package_skill.py，工作有有效替代測試並且沒有要移除的測試，decision 清單為空。7.0.3 的 test_protection.validate 呼叫 workspace.rows 時先拒絕空清單。對照前次隔離補丁 ../review12/runner-protection.patch。
本次將修正納入正式產品。保留原版套件與上一輪未提交的 12 處修正，使用當前工作區的內容作為基準。觸發點為 workflow.py 的實作審查與驗收複查。不得放寬一般 rows、核定移除條件或篡改既有收據。
原始指令以「將…問題也一起修正」明確要求開工。為保持驗證器固定，從 7.0.3 封裝對應的原始碼建立隔離副本，只補指令語序，見 runner-intake.patch。此副本的 test_protection.py 保留原版，所有情境直接測試工作區產品。
probes/baseline.py 驗證只有第一例在原版以指定原因失敗。模型一的三個欄位依序為有決議、引用吻合及實測通過。模型二依序為格式正確、走移除路徑及該路徑提供有效依據。

1. 容許沒有移除決議的替代實測。決議為空陣列，具名測試、引文及封存的通過收據一致，審查有測試保護提示的工作。基準實測在查驗收據前以 decisions 不可空白 拒絕。預期接受有效的替代證據。
2. 缺件仍然拒絕。空決議搭配缺少說明、錯測試、錯引文、失敗結果或缺少收據，核對具名替代證據與收據。基準實測已能維持正確拒絕及對照。預期每種無效證據都遭拒。
3. 移除仍須有核定。沒有決議或決議缺原始回答、引文或正確依據，對照核定回答及 scope 決議。基準實測已能維持正確拒絕及對照。預期未核定或原話不符一律拒絕，正式對應的核定才可移除。
4. 錯誤格式不能當成空清單。決議欄位遺失、空值、格式錯誤、缺少 ID 或編號重複，在有測試保護提示時解析決議索引。基準實測已能維持正確拒絕及對照。預期拒絕不合法的決議資料，保留非空決議與通用必填檢查。

## 3. 使用情境與預期結果

| 功能 | 前提 | 操作 | 預期結果 | 案例 |
| --- | --- | --- | --- | --- |
| 修正空決議清單造成的替代實測誤拒 | 決議為空陣列，具名測試、引文及封存的通過收據一致 | 審查有測試保護提示的工作 | 接受有效的替代證據 | CASE-01 |
| 修正空決議清單造成的替代實測誤拒 | 空決議搭配缺少說明、錯測試、錯引文、失敗結果或缺少收據 | 核對具名替代證據與收據 | 每種無效證據都遭拒 | CASE-02 |
| 修正空決議清單造成的替代實測誤拒 | 沒有決議或決議缺原始回答、引文或正確依據 | 對照核定回答及 scope 決議 | 未核定或原話不符一律拒絕，正式對應的核定才可移除 | CASE-03 |
| 修正空決議清單造成的替代實測誤拒 | 決議欄位遺失、空值、格式錯誤、缺少 ID 或編號重複 | 在有測試保護提示時解析決議索引 | 拒絕不合法的決議資料，保留非空決議與通用必填檢查 | CASE-04 |

## 4. C1 系統情境

審查測試保護提示對應的決議或替代實測。

箭頭由發起端指向接收端。以下描述預期設計，實作結果另見同版追溯報告。

~~~mermaid
flowchart LR
  n0["使用者 · 專案維護者"]
  n1["系統 · 驗證工具"]
  n0 -->|"取得測試保護審查結果與缺口"| n1
~~~

| 發起端 | 互動 | 接收端 | 關係與依據 |
| --- | --- | --- | --- |
| 使用者 · 專案維護者 | 取得測試保護審查結果與缺口 | 系統 · 驗證工具 | LINK-1 · CLAIM-1、CLAIM-2、CLAIM-3、CLAIM-4 |

- 專案維護者　提供指令和驗證規格，查核回報。

## 5. C2 容器與資料流

~~~mermaid
flowchart LR
  n0["使用者 · 專案維護者"]
  subgraph scope["驗證工具"]
    n1["容器 · Harness（Python 3.11#8211;3.14）"]
  end
  n0 -->|"核對測試保護審查 · 本機 Python 工作流程"| n1
~~~

| 發起端 | 互動 | 接收端 | 關係與依據 |
| --- | --- | --- | --- |
| 使用者 · 專案維護者 | 核對測試保護審查 · 本機 Python 工作流程 | 容器 · Harness（Python 3.11–3.14） | LINK-1 · CLAIM-1、CLAIM-2、CLAIM-3、CLAIM-4 |

| 容器 | 技術 | 責任 |
| --- | --- | --- |
| Harness | Python 3.11–3.14 | 管理本機規劃及驗收憑證 |

## 6. C3 元件與變更

### Harness

管理本機規劃及驗收憑證

~~~mermaid
flowchart LR
  n0["使用者 · 專案維護者"]
  subgraph scope["Harness"]
    n1["元件 · 測試保護審查"]
  end
  n0 -->|"核對測試保護審查 · 本機 Python 工作流程"| n1
~~~

| 發起端 | 互動 | 接收端 | 關係與依據 |
| --- | --- | --- | --- |
| 使用者 · 專案維護者 | 核對測試保護審查 · 本機 Python 工作流程 | 元件 · 測試保護審查 | LINK-1 · CLAIM-1、CLAIM-2、CLAIM-3、CLAIM-4 |

**CMP-1　測試保護審查**　測試保護審查的版本及一致性判斷

| 設計 | 位置 | 變更或保留依據 | 任務 | 代表案例 | 驗收與測試 |
| --- | --- | --- | --- | --- | --- |
| [BE-1](BACKEND.md) · 修改 | app/skills/harness/scripts/test_protection.py · validate | 只有明確空陣列可建立空決議索引。非空決議沿用 rows，逐項核對替代實測或已核定移除決議。 | TASK-1 | CASE-01、CASE-02、CASE-03、CASE-04 | AC-1、AC-2、TEST-1 |

## 7. 介面與資料契約

只有合法空陣列建立空索引，其他輸入沿用原有驗證。

沿用 Harness CLI、審查 JSON 與具名自動測試收據。

### 現況依據與影響範圍

- 原始依據　[request.json](<request.json>)
- 原始依據　[evidence/baseline-app.json](<evidence/baseline-app.json>)
- 原始依據　[context.md](<context.md>)
- 原始依據　[probes/baseline.py](<probes/baseline.py>)
- 原始依據　[probes/test_empty_decisions.py](<probes/test_empty_decisions.py>)
- 原始依據　[runner-intake.patch](<runner-intake.patch>)
- 原始依據　[../review12/runner-protection.patch](<../review12/runner-protection.patch>)
- 原始依據　[../../../skills/harness/scripts/workspace.py](<../../../skills/harness/scripts/workspace.py>)
- 原始依據　[../../../skills/harness/scripts/test_protection.py](<../../../skills/harness/scripts/test_protection.py>)
- app（.，修改及驗證）　測試保護、審查與封裝

### 重新規劃影響

原始開工版本 700a5a167e886155910955699a75abdc1f55d78894408aebdaf4f4e563024f15　前次開工版本 700a5a167e886155910955699a75abdc1f55d78894408aebdaf4f4e563024f15
- app 新增範圍　無
- 已在原範圍修改　.github/workflows/harness-70.yml, README.md, dist/SHA256SUMS.txt, dist/harness-example-7.0.4.zip, dist/harness-skill-7.0.4.zip, dist/harness-workflow-7.0.4.vsix, docs/ci-gate-v7.0.yml, docs/replay-v7.0.json, skills/harness/SKILL.md, skills/harness/agents/openai.yaml, skills/harness/scripts/test_protection.py, skills/harness/tests/test_empty_decisions.py, vscode-extension/README.md, vscode-extension/package.json
- 本版納入的既有差異　無
- 舊快照排除的建置產物共 0 件
- 影響項目　TASK-1, AC-1, AC-2, TEST-1

### 規則與不變條件

- **REQ-1**　容許沒有移除決議的替代實測。接受有效的替代證據（SRC-1）　
- **REQ-2**　缺件仍然拒絕。每種無效證據都遭拒（SRC-1）　
- **REQ-3**　移除仍須有核定。未核定或原話不符一律拒絕，正式對應的核定才可移除（SRC-1）　
- **REQ-4**　錯誤格式不能當成空清單。拒絕不合法的決議資料，保留非空決議與通用必填檢查（SRC-1）　

### 三層開發文件

[前端](FRONTEND.md) · [後端](BACKEND.md) · [資料表](DB-TABLES.md) · [需求快照](request.json)

- FE-1　PASS　僅變更本機驗證命令的內部判定，沒有畫面元件或前端資料欄位。
- BE-1　PASS　修改，核對 0 個欄位，skills/harness/scripts/test_protection.py · validate
- DB-1　PASS　沿用工作歷史及樣本結構，沒有新增或變更資料表、索引及欄位。

## 8. 開發順序與交付

### TASK-1　先以原始產品重現，再修復 Harness 及建立本機修補包。

- 修改　app　skills/harness/scripts/test_protection.py, skills/harness/tests/test_empty_decisions.py, vscode-extension/README.md, vscode-extension/package.json, README.md, skills/harness/agents/openai.yaml, skills/harness/SKILL.md, docs/ci-gate-v7.0.yml, docs/replay-v7.0.json, dist/SHA256SUMS.txt, dist/harness-workflow-7.0.4.vsix, dist/harness-skill-7.0.4.zip, dist/harness-example-7.0.4.zip, .github/workflows/harness-70.yml
- 前置任務　無
- 交付　Harness 原始碼、具名回歸及版本化安裝包。（AC-1, AC-2）

## 9. 產品驗收

### AC-1　決議陣列可以是空的，替代證據仍須具名對應且實測通過

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷replacement
- 獨立依據　依原審查情境獨立判斷 決議陣列可以是空的，替代證據仍須具名對應且實測通過。模型參數依序為 has_decision linked passed
- 基準　evidence/baseline-app.json　
- [False, True, True] → 原值 False，預期 True

### AC-2　合法清單及所選審查路徑的有效憑證缺一不可

- 前提　依對應的各組技術輸入與觀測
- 操作　判斷controls
- 獨立依據　依原審查情境獨立判斷 合法清單及所選審查路徑的有效憑證缺一不可。模型參數依序為 valid removal backed
- 基準　evidence/baseline-app.json　
- [True, False, False] → 預期 False
- [True, True, False] → 預期 False
- [False, False, True] → 預期 False

**TEST-1**　app · 自動 · AC-1, AC-2

- 操作　隔離執行 Harness 具名測試，重驗保留與拒絕條件。
- 通過門檻　各例符合預期且無跳過
- 留證　具名 unittest 測試結果、輸出摘要與斷言雜湊
- 執行參數　['{python}', '-I', '-B', '-m', 'unittest', 'discover', '-s', 'skills/harness/tests', '-p', 'test_empty_decisions.py', '-v']
- CASE-01　test_empty_decisions.EmptyDecisions.test_replacement
- CASE-02　test_empty_decisions.EmptyDecisions.test_evidence_required
- CASE-03　test_empty_decisions.EmptyDecisions.test_removal
- CASE-04　test_empty_decisions.EmptyDecisions.test_invalid_decisions

## 10. 風險與復原

若對所有空值放行，無效證據、錯誤格式與未核定移除可能漏驗。

若回歸，停止使用新安裝包，退回原版及相應工作副本，保留所有歷史證據。

## 11. 決策及未決事項

沒有額外決議。

## 12. 雙向對帳與規格證據

| 需求 | 驗收 | 角色 | 開發任務 | 產品檢查 | 規格證據 |
|---|---|---|---|---|---|
| REQ-1 | AC-1 | reproduce | TASK-1 | TEST-1 | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-2, REQ-3, REQ-4 | AC-2 | preserve | TASK-1 | TEST-1 | z3 PASS / hypothesis PASS / crosshair PASS |

### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-1, REQ-1, AC-1 | 決議為空陣列，具名測試、引文及封存的通過收據一致 → 接受有效的替代證據 | 在查驗收據前以 decisions 不可空白 拒絕 | critical · 審查有測試保護提示的工作 | CASE-01 | BE-1, TASK-1 | TEST-1 |
| CLAIM-2, REQ-2, AC-2 | 空決議搭配缺少說明、錯測試、錯引文、失敗結果或缺少收據 → 每種無效證據都遭拒 | 空決議讓無效證據過關 | critical · 核對具名替代證據與收據 | CASE-02 | BE-1, TASK-1 | TEST-1 |
| CLAIM-3, REQ-3, AC-2 | 沒有決議或決議缺原始回答、引文或正確依據 → 未核定或原話不符一律拒絕，正式對應的核定才可移除 | 跳過移除授權核對 | critical · 對照核定回答及 scope 決議 | CASE-03 | BE-1, TASK-1 | TEST-1 |
| CLAIM-4, REQ-4, AC-2 | 決議欄位遺失、空值、格式錯誤、缺少 ID 或編號重複 → 拒絕不合法的決議資料，保留非空決議與通用必填檢查 | 把錯誤輸入視為合法空陣列 | standard · 在有測試保護提示時解析決議索引 | CASE-04 | BE-1, TASK-1 | TEST-1 |


### 原話逐段對照

| 來源 | 原文 | 對應需求、排除決議或待決問題 |
|---|---|---|
| SRC-1 · 1 · 輸入文字 L1 | 請幫我透過 @harness 將額外發現的空決議清單問題也一起修正 | REQ-1, REQ-2, REQ-3, REQ-4 |

### 規則、探索與決議

- RULE-01　　請幫我透過 @harness 將額外發現的空決議清單問題也一起修正 → 接受有效的替代證據（CLAIM-1）
- RULE-02　　請幫我透過 @harness 將額外發現的空決議清單問題也一起修正 → 每種無效證據都遭拒（CLAIM-2）
- RULE-03　　請幫我透過 @harness 將額外發現的空決議清單問題也一起修正 → 未核定或原話不符一律拒絕，正式對應的核定才可移除（CLAIM-3）
- RULE-04　　請幫我透過 @harness 將額外發現的空決議清單問題也一起修正 → 拒絕不合法的決議資料，保留非空決議與通用必填檢查（CLAIM-4）

### 開工基準

- app · local　用四個具名情境檢查工作區 7.0.3，確認只有合法替代證據被誤拒。　with one empty-list regression / Measured 4 cases，2026-12-27T08:24:34.391309+00:00　版本 `e2929528c62d8c488429b1992cb18569c32ddc06fb7891dd1227a20d5bb5586b`　[基準證據](<evidence/3c333ae7ff10c5939c8ff59517c7979d3e4b7b45802f9a2f66f45e0358da1014.json>)

### BDD／TDD 情境

[結構化算例](scenarios.json) · [Gherkin](scenarios.feature)

| CASE | 需求／AC | 風險與情境 | 輸入 JSON | 預期 JSON／觀測 | 能辨認的錯誤 | 任務 | 產品檢查 |
|---|---|---|---|---|---|---|---|
| CASE-01 | REQ-1, AC-1, CLAIM-1 | 修正空決議清單造成的替代實測誤拒 ／ 在查驗收據前以 decisions 不可空白 拒絕 ／ 決議為空陣列，具名測試、引文及封存的通過收據一致 ／ 審查有測試保護提示的工作 ／ 接受有效的替代證據 | [false,true,true] | true | MUT-1 | TASK-1 | TEST-1 |
| CASE-02 | REQ-2, AC-2, CLAIM-2 | 修正空決議清單造成的替代實測誤拒 ／ 空決議讓無效證據過關 ／ 空決議搭配缺少說明、錯測試、錯引文、失敗結果或缺少收據 ／ 核對具名替代證據與收據 ／ 每種無效證據都遭拒 | [true,false,false] | false | MUT-2 | TASK-1 | TEST-1 |
| CASE-03 | REQ-3, AC-2, CLAIM-3 | 修正空決議清單造成的替代實測誤拒 ／ 跳過移除授權核對 ／ 沒有決議或決議缺原始回答、引文或正確依據 ／ 對照核定回答及 scope 決議 ／ 未核定或原話不符一律拒絕，正式對應的核定才可移除 | [true,true,false] | false | MUT-2 | TASK-1 | TEST-1 |
| CASE-04 | REQ-4, AC-2, CLAIM-4 | 修正空決議清單造成的替代實測誤拒 ／ 把錯誤輸入視為合法空陣列 ／ 決議欄位遺失、空值、格式錯誤、缺少 ID 或編號重複 ／ 在有測試保護提示時解析決議索引 ／ 拒絕不合法的決議資料，保留非空決議與通用必填檢查 | [false,false,true] | false | — | TASK-1 | TEST-1 |
### 模型驗證與限制

規格工具回報 **VERIFIED**。產品驗收另依實際版本判定。

布林模型描述驗證規則。收據、回答與欄位型別另用真實檔案和產品驗證。

- ledger · reconcile · PASS　需求與驗收雙向連結完整
- AC-1 · z3 · PASS　決議陣列可以是空的，替代證據仍須具名對應且實測通過 前提可滿足，否定性質無解
- AC-2 · z3 · PASS　合法清單及所選審查路徑的有效憑證缺一不可 前提可滿足，否定性質無解
- AC-1 · hypothesis · PASS　reproduce 固定算例 1 組，性質測試 8 次
- AC-2 · hypothesis · PASS　preserve 固定算例 3 組，性質測試 8 次
- AC-1 · crosshair · PASS　replacement L2 Confirmed over all paths.
- AC-2 · crosshair · PASS　controls L11 Confirmed over all paths.
- MUT-1 · mutation · PASS　要求替代測試必須另有移除決議，辨認案例 CASE-01
- MUT-2 · mutation · PASS　只查清單結構而不核對所選路徑，辨認案例 CASE-02, CASE-03
- FE-1 · contract · PASS　僅變更本機驗證命令的內部判定，沒有畫面元件或前端資料欄位。
- BE-1 · contract · PASS　修改，核對 0 個欄位，skills/harness/scripts/test_protection.py · validate
- DB-1 · contract · PASS　沿用工作歷史及樣本結構，沒有新增或變更資料表、索引及欄位。
- ARCH-CASES · architecture · PASS　4 個代表情境，涵蓋各驗收、功能及承諾
- ARCH-C1 · architecture · PASS　驗證工具 與 1 個角色或外部系統
- ARCH-C2 · architecture · PASS　1 個應用程式或資料儲存
- ARCH-C3 · architecture · PASS　1 個元件、1 條關係、1 項開發設計
- semantics · semantics · PASS　核對 4 條規則，0 組固定探索

[完整紀錄](verification/results.json) · [反例](verification/counterexamples.json) · [需求與驗收帳](verification/ledger.json)

重跑規格驗證時，在專案根目錄執行下列指令。

~~~sh
python -I -B .harness/cache/empty-decisions-704/scripts/bootstrap.py --timeout 90 .harness/specs/empty-decisions
~~~


### 計畫審查與交接

本版審查　PASS

[/root/empty_plan 的審查紀錄](reviews/7cf811ed5bd99ccf558f8114fbd136d73009b3145a2ce5959018357eff0d85bb.json)　independent　新版計畫覆核通過。兩次凍結的 plan、ledger、origin、基準和模型規則一致。兩份隔離工具在 scripts 內僅 test_protection.py 不同，各與對應正式 ZIP 只差同一份 intake 語序修補。首次紅燈可追溯且仍相容，換版後應重新取得綠燈、最終收據及實作審查。
- 獨立派工　/root/empty_plan　host_default / unknown　獨立派工沿用宿主預設，未提供另選模型與強度的方式，也未揭露實際設定。xhigh 僅為建議。
- 從原話推導　前案 review12 有測試保護提示和有效替代實測，沒有要移除的測試。此次產品檔名也符合測試路徑，從首次開工盤點重算得到 LOSS-a83cddb1f6eaad205662，種類為 unparsed。原工具對空陣列的誤拒因此會在審查本次修補時重現。正確做法僅讓明列的空陣列產生空索引，保留提示逐項對帳、核定移除及具名實測要求。核對兩版工具差異後，沒有發現把缺口移除或改寫歷史證據的變更。
- 反例查核　我直接從 7.0.3 與 7.0.4 的正式技能 ZIP 載入 test_protection，分別代入 review12 的原始說明、空決議及 TEST-2 封存收據 a162408c。有效替代預期通過，舊包報 decisions 不可空白，新包通過。新包另測缺說明、錯測試名、錯引文、附有效替代資料卻指定假移除、缺收據，以及缺欄、null、空物件、空字串、false、列非物件、缺 ID 和重複 ID，十三項全數如預期拒絕。我也獨立列舉兩模型的十六組布林輸入並逐項核對結果。
- 審查限制　這份結果判定重規劃與紅燈相容性。直接重播針對正式包的 validate 函式，沒有冒用舊版的綠燈、最終收據或實作審查。布林模型驗證判定關係，檔案雜湊與引文來自額外查證。新版仍須經正式測試、缺口逐筆審查、C4 與驗收。原 context 所述原版驗證器適用於首次立案，本次改由 7.0.4 隔離工具覆核。

取得實作指示後，按任務順序開發，保留測試及差異，逐項驗證同一候選版本。所有必要檢查及實作審查通過後才能驗收。

[統一領域語言](GLOSSARY.md) · [上下文](context.md) · [計畫資料](plan.json) · [工作紀錄](progress.jsonl)
