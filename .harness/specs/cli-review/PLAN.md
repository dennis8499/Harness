# 修正 Harness 複合指令判定與追溯輸出｜開發計畫

**正式計畫**　工作代號 cli-review　類型 bugfix　計畫審查 PASS

內容版本 `4200101ff59c187006e3f0b6c4a61c7faab1d61dd38583c868eb48a1c3b76dfa`

## 1. 目標及成功條件

明確修正指令可登錄，待核准與規劃指令停在計畫。追溯摘要能讀取且保留指定差異。

- 使用者　維護與使用本機驗證工具的開發者
- 成功條件　明確修正指令可登錄，待核准與規劃指令停在計畫。追溯摘要能讀取且保留指定差異。

## 2. 需求與範圍

請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit，請重複這個輪迴直到你覺得不用再修正為止，然後最後產生一份報告書，其內容是說明你發生了什麼問題，你修正了甚麼


- 納入　中文複合指示、修飾詞、延後條件、追溯的 Markdown 和單段 JSON 投影及對應本機封裝。
- 排除　不更動舊版發行檔、專案共用詞彙及外部服務，不推送或部署。

### 現況與影響

以 55ffdbe 為改前版本，觸發條件與量測方式詳見 context.md。

# 第一輪審查與重現

本輪檢查共同基準 `0b96c3c` 至 `55ffdbe` 的 Harness 7.0 指令辨識與追溯流程。依使用者要求逐輪審查、修正、再審及本機提交。所有輪次與報告由最後的審查報告串連。

| 案例 | 依據與預期 | 改前觀測 |
| --- | --- | --- |
| 01 | 依第 07 階段規定，不得將未經核准、不能開工視同可以修改 | 以「請幫我透過 @harness 來修正登入問題」開頭的指示會忽略後段限制 |
| 02 | 保留原本可用的「請依照這版計畫逐項實作」等命令 | 此句及連用「直接開始」在 6.5.0 可登錄，在 7.0.6 被拒絕 |
| 03 | 直接輸入的審查與修正請求應保持原文，完整路徑與技能名指同一工具 | 新增的透過語法只支援短名及單一動作。使用者原話被拒絕 |
| 04 | 只有計畫、不同技能、問句、引用或暫緩時不得開工。核准流程可作為功能本身 | 既有拒絕與正例均符合 |
| 05 | Markdown 摘要需保留標題、統計與待辦 | 新工作也會因遺失 claims 而發生 KeyError |
| 06 | 單一差異已限縮到指定 CHANGE，須保留位置與前後文 | 投影後只剩狀態與版本 |
| 07 | JSON 上限與查詢方式不變 | 七個缺口只列前五個，並保留總數 |

直接由未修改的工作樹執行 probes/baseline.py 驗證失敗名單。一般 JSON 與單段測試只替換查詢資料來源，另以實際工作查對 CLI。限制條件、是否含明確動作與文件目的是不同概念。模型只界定判斷優先序，不取代語句與 CLI 實測。

7.0.6 的授權文法無法辨識本次使用者原句。工作工具取自 skills/harness/ 的隔離副本，僅在副本預先驗證 intake.py 的通用文法修正。測試完整路徑、複合語句、條件及原七項相容測試，再用原始 request 登錄。保留原始文字，沒有代填回覆。開工前不改產品。重查本輪需以 7.0.6 的腳本搭配本輪 intake.py，不能混用後續修改的工作流程。

## 3. 使用情境與預期結果

| 功能 | 前提 | 操作 | 預期結果 | 案例 |
| --- | --- | --- | --- | --- |
| 修正 Harness 複合指令判定與追溯輸出 | 修正指令後附未經主管核准不能開工、尚未獲得批准等條件 | 檢查整句及末段的限制 | 拒絕登錄 | CASE-01 |
| 修正 Harness 複合指令判定與追溯輸出 | 請依照這版計畫逐項實作或依照需求直接開始實作 | 比對有順序和動作的指示 | 逐字保留明確開工原文 | CASE-02 |
| 修正 Harness 複合指令判定與追溯輸出 | 同一指令先審查專案，再透過 @skills/harness/ 來修正 | 以 request.json 的原始文字辨識指令 | 辨識明確修正並回傳完整原話 | CASE-03 |
| 修正 Harness 複合指令判定與追溯輸出 | 只有審查、規劃、問句、錯誤技能名稱，或引用的動詞 | 核對拒絕結果，再對照直接要求實作核准流程 | 受限原文不登錄，直接指令照常登錄 | CASE-04 |
| 修正 Harness 複合指令判定與追溯輸出 | 新工作尚未發布計畫，同用 trace --compact --format markdown | 讀取結束碼、標題與待辦 | 結束碼為零並顯示尚未發布計畫，略去完整差異表 | CASE-05 |
| 修正 Harness 複合指令判定與追溯輸出 | trace --change CHANGE-1 及 --compact 同用 | 比對已核准顯示的單段資料與實際輸出 | 保留代號、位置及前後兩段文字 | CASE-06 |
| 修正 Harness 複合指令判定與追溯輸出 | 查詢有七筆缺口的追溯摘要 | 比對摘要筆數與完整集合 | 總數保留七，明細只列前五筆 | CASE-07 |

## 4. C1 系統情境

明確修正指令可登錄，待核准與規劃指令停在計畫。追溯摘要能讀取且保留指定差異。

箭頭由發起端指向接收端。以下描述預期設計，實作結果另見同版追溯報告。

~~~mermaid
flowchart LR
  n0["使用者 · 專案維護者"]
  n1["系統 · Harness CLI"]
  n0 -->|"送出實作原文並查核判定"| n1
  n0 -->|"讀取摘要或單段差異"| n1
~~~

| 發起端 | 互動 | 接收端 | 關係與依據 |
| --- | --- | --- | --- |
| 使用者 · 專案維護者 | 送出實作原文並查核判定 | 系統 · Harness CLI | LINK-1 · CLAIM-1、CLAIM-2、CLAIM-3、CLAIM-4 |
| 使用者 · 專案維護者 | 讀取摘要或單段差異 | 系統 · Harness CLI | LINK-2 · CLAIM-5、CLAIM-6、CLAIM-7 |

- 專案維護者　執行命令並核對實際判斷與證據

## 5. C2 容器與資料流

~~~mermaid
flowchart LR
  n0["使用者 · 專案維護者"]
  subgraph scope["Harness CLI"]
    n1["容器 · Harness CLI（Python 3.11#8211;3.14）"]
  end
  n0 -->|"送出實作原文並查核判定 · 本機 Python 呼叫"| n1
  n0 -->|"讀取摘要或單段差異 · 本機 Python 呼叫"| n1
~~~

| 發起端 | 互動 | 接收端 | 關係與依據 |
| --- | --- | --- | --- |
| 使用者 · 專案維護者 | 送出實作原文並查核判定 · 本機 Python 呼叫 | 容器 · Harness CLI（Python 3.11–3.14） | LINK-1 · CLAIM-1、CLAIM-2、CLAIM-3、CLAIM-4 |
| 使用者 · 專案維護者 | 讀取摘要或單段差異 · 本機 Python 呼叫 | 容器 · Harness CLI（Python 3.11–3.14） | LINK-2 · CLAIM-5、CLAIM-6、CLAIM-7 |

| 容器 | 技術 | 責任 |
| --- | --- | --- |
| Harness CLI | Python 3.11–3.14 | 中文複合指示、修飾詞、延後條件、追溯的 Markdown 和單段 JSON 投影及對應本機封裝。 |

## 6. C3 元件與變更

### Harness CLI

中文複合指示、修飾詞、延後條件、追溯的 Markdown 和單段 JSON 投影及對應本機封裝。

~~~mermaid
flowchart LR
  n0["使用者 · 專案維護者"]
  subgraph scope["Harness CLI"]
    n1["元件 · 指示判定"]
    n2["元件 · 追溯輸出"]
  end
  n0 -->|"送出實作原文並查核判定 · 本機 Python 呼叫"| n1
  n0 -->|"讀取摘要或單段差異 · 本機 Python 呼叫"| n2
~~~

| 發起端 | 互動 | 接收端 | 關係與依據 |
| --- | --- | --- | --- |
| 使用者 · 專案維護者 | 送出實作原文並查核判定 · 本機 Python 呼叫 | 元件 · 指示判定 | LINK-1 · CLAIM-1、CLAIM-2、CLAIM-3、CLAIM-4 |
| 使用者 · 專案維護者 | 讀取摘要或單段差異 · 本機 Python 呼叫 | 元件 · 追溯輸出 | LINK-2 · CLAIM-5、CLAIM-6、CLAIM-7 |

**CMP-1　指示判定**　辨識意圖且保留完整原句

| 設計 | 位置 | 變更或保留依據 | 任務 | 代表案例 | 驗收與測試 |
| --- | --- | --- | --- | --- | --- |
| [BE-1](BACKEND.md) · 修改 | app/skills/harness/scripts/intake.py · implementation_instruction | 僅接受完整技能名稱與明確修正動作。逐項、逐一、完整及連用的開始修飾詞可辨識。以原話核對未核准、僅規劃與問句。 | TASK-1 | CASE-01、CASE-02、CASE-03、CASE-04 | AC-1、AC-3、TEST-1 |

**CMP-2　追溯輸出**　選擇 JSON 或 Markdown 呈現，在轉換前保留必要欄位

| 設計 | 位置 | 變更或保留依據 | 任務 | 代表案例 | 驗收與測試 |
| --- | --- | --- | --- | --- | --- |
| [BE-2](BACKEND.md) · 修改 | app/skills/harness/scripts/workflow.py · workflow | 將 Markdown 與單段差異交由專用輸出處理，通用 JSON 摘要仍維持欄位上限。 | TASK-1 | CASE-05、CASE-06、CASE-07 | AC-2、AC-3、TEST-1 |
| [BE-3](BACKEND.md) · 修改 | app/skills/harness/scripts/tracing.py · markdown | 從完整對帳報告輸出精簡標題、統計與待辦，保留排除說明和完整模式。 | TASK-1 | CASE-05 | AC-2、TEST-1 |

## 7. 介面與資料契約

先比對原句的明確動作與暫緩條件，再依輸出格式選擇摘要方式，保留單段差異。

沿用 authorize 的 request / reply，trace 的 --compact、--format markdown 及 --change，保留完整文件的預設呈現。

### 現況依據與影響範圍

- 原始依據　[request.json](<request.json>)
- 原始依據　[context.md](<context.md>)
- 原始依據　[probes/baseline.py](<probes/baseline.py>)
- 原始依據　[probes/test_cli_review.py](<probes/test_cli_review.py>)
- 原始依據　[evidence/baseline-app.json](<evidence/baseline-app.json>)
- 原始依據　[../../../skills/harness/scripts/intake.py](<../../../skills/harness/scripts/intake.py>)
- 原始依據　[../../../skills/harness/scripts/workflow.py](<../../../skills/harness/scripts/workflow.py>)
- 原始依據　[../../../skills/harness/scripts/tracing.py](<../../../skills/harness/scripts/tracing.py>)
- app（.，修改及驗證）　中文複合指示、修飾詞、延後條件、追溯的 Markdown 和單段 JSON 投影及對應本機封裝。

### 重新規劃影響

原始開工版本 707341ab2513db89c787fe72d77b5c5c77c205620be106797bf5b710ed179d7f　前次開工版本 13696b95b12e926f0d1fe3f74a46d7412e3835467c0c8c1055e6870d621b2c46
- app 新增範圍　無
- 已在原範圍修改　.github/workflows/harness-70.yml, README.md, dist/SHA256SUMS.txt, dist/harness-example-7.0.7.zip, dist/harness-skill-7.0.7.zip, dist/harness-workflow-7.0.7.vsix, docs/ci-gate-v7.0.yml, docs/replay-v7.0.json, skills/harness/SKILL.md, skills/harness/agents/openai.yaml, skills/harness/scripts/intake.py, skills/harness/scripts/tracing.py, skills/harness/scripts/workflow.py, skills/harness/tests/test_cli_review.py, skills/harness/tests/test_instruction_context.py, vscode-extension/README.md, vscode-extension/package.json
- 本版納入的既有差異　無
- 舊快照排除的建置產物共 0 件
- 影響項目　TASK-1, AC-1, AC-2, AC-3, TEST-1

### 規則與不變條件

- **REQ-1**　核准尚未取得。拒絕登錄（SRC-1）　
- **REQ-2**　既有明確指令。逐字保留明確開工原文（SRC-1）　
- **REQ-3**　先審查再修正。辨識明確修正並回傳完整原話（SRC-1）　
- **REQ-4**　保留計畫與暫緩。受限原文不登錄，直接指令照常登錄（SRC-1）　
- **REQ-5**　Markdown 摘要。結束碼為零並顯示尚未發布計畫，略去完整差異表（SRC-1）　
- **REQ-6**　指定單段差異。保留代號、位置及前後兩段文字（SRC-1）　
- **REQ-7**　一般 JSON 摘要。總數保留七，明細只列前五筆（SRC-1）　

### 三層開發文件

[前端](FRONTEND.md) · [後端](BACKEND.md) · [資料表](DB-TABLES.md) · [需求快照](request.json)

- FE-1　PASS　本輪透過既有命令列使用，不增修圖形介面。
- BE-1　PASS　修改，核對 0 個欄位，skills/harness/scripts/intake.py · implementation_instruction
- BE-2　PASS　修改，核對 0 個欄位，skills/harness/scripts/workflow.py · workflow
- BE-3　PASS　修改，核對 0 個欄位，skills/harness/scripts/tracing.py · markdown
- DB-1　PASS　沿用現有格式，不修訂表結構或新增 Migration。

## 8. 開發順序與交付

### TASK-1　先比對原句的明確動作與暫緩條件，再依輸出格式選擇摘要方式，保留單段差異。

- 修改　app　skills/harness/scripts/intake.py, skills/harness/scripts/workflow.py, skills/harness/scripts/tracing.py, skills/harness/tests/test_cli_review.py, vscode-extension/README.md, vscode-extension/package.json, README.md, skills/harness/agents/openai.yaml, skills/harness/SKILL.md, docs/ci-gate-v7.0.yml, dist/SHA256SUMS.txt, dist/harness-workflow-7.0.7.vsix, dist/harness-skill-7.0.7.zip, dist/harness-example-7.0.7.zip, .github/workflows/harness-70.yml, docs/replay-v7.0.json, docs/language-demo-v7.0.md, skills/harness/tests/test_instruction_context.py
- 前置任務　無
- 交付　原始碼、具名回歸、Harness 7.0.7 本機 ZIP、VSIX、範例及雜湊。保留原七例與首次失敗實證，補充測試涵蓋十二次獨立退回及完整原句。以 probes/object_scope.py、probes/approval_scope.py 和既有對照檢驗核准條件、角色權限、限制、排版、故障受詞與後續動作，核對完整套件並重播獨立副本。（AC-1, AC-2, AC-3）

## 9. 產品驗收

### AC-1　有明確動作而且不需等待才可登錄

- 前提　修正指令後附未經主管核准不能開工、尚未獲得批准等條件
- 操作　檢查整句及末段的限制
- 獨立依據　有明確動作而且不需等待才可登錄。模型依序輸入 direct pending qualified，以 context.md 的獨立預期及改前實測對照。
- 基準　evidence/baseline-app.json　
- [True, True, False] → 原值 True，預期 False
- [True, False, True] → 原值 False，預期 True
- [True, False, True] → 原值 False，預期 True

### AC-2　只有一般 JSON 摘要交給通用欄位篩選

- 前提　新工作尚未發布計畫，同用 trace --compact --format markdown
- 操作　讀取結束碼、標題與待辦
- 獨立依據　只有一般 JSON 摘要交給通用欄位篩選。模型依序輸入 compact markdown selected，以 context.md 的獨立預期及改前實測對照。
- 基準　evidence/baseline-app.json　
- [True, True, False] → 原值 True，預期 False
- [True, False, True] → 原值 True，預期 False

### AC-3　保留既有直接指令及普通摘要，排除受限輸入

- 前提　只有審查、規劃、問句、錯誤技能名稱，或引用的動詞
- 操作　核對拒絕結果，再對照直接要求實作核准流程
- 獨立依據　保留既有直接指令及普通摘要，排除受限輸入。模型依序輸入 valid restricted，以 context.md 的獨立預期及改前實測對照。
- 基準　evidence/baseline-app.json　
- [True, True] → 預期 False
- [True, False] → 預期 True

**TEST-1**　app · 自動 · AC-1, AC-2, AC-3

- 操作　以隔離的 unittest 對照各具名測試的斷言與當版結果。
- 通過門檻　逐例符合預期，沒有跳過或執行錯誤。
- 留證　unittest 名稱、輸出摘要、斷言及測試檔指紋
- 執行參數　['{python}', '-I', '-B', '-m', 'unittest', 'discover', '-s', 'skills/harness/tests', '-p', 'test_cli_review.py', '-v']
- CASE-01　test_cli_review.CliReview.test_hold
- CASE-02　test_cli_review.CliReview.test_qualified
- CASE-03　test_cli_review.CliReview.test_review_and_fix
- CASE-04　test_cli_review.CliReview.test_limits
- CASE-05　test_cli_review.CliReview.test_markdown
- CASE-06　test_cli_review.CliReview.test_change
- CASE-07　test_cli_review.CliReview.test_summary

## 10. 風險與復原

明確限制若被檔名、換行、受話者或管理者遮蔽，可能錯誤開工。權限清單或完整故障描述若被當作禁令，會擋住使用者要求的修正。依完整語境分別確認誰禁止誰做什麼、只限何種交付、問題描述的完整受詞及列舉的主詞。完整受詞可以包含權限等修飾，後面可能另接補測、提交或工作限制。後續明確限制仍應獨立生效。重驗 IR-1、IR-2、IR-4 歷次原句及對照。追溯的精簡顯示不應影響單段內容或完整發布。

以 git revert 反向套用本輪提交，重新核對 55ffdbe 的基準案例及封裝。

## 11. 決策及未決事項

沒有額外決議。

## 12. 雙向對帳與規格證據

| 需求 | 驗收 | 角色 | 開發任務 | 產品檢查 | 規格證據 |
|---|---|---|---|---|---|
| REQ-1, REQ-2, REQ-3 | AC-1 | reproduce | TASK-1 | TEST-1 | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-5, REQ-6 | AC-2 | reproduce | TASK-1 | TEST-1 | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-4, REQ-7 | AC-3 | preserve | TASK-1 | TEST-1 | z3 PASS / hypothesis PASS / crosshair PASS |

### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-1, REQ-1, AC-1 | 修正指令後附未經主管核准不能開工、尚未獲得批准等條件 → 拒絕登錄 | 把待核准視為已同意 | critical · 檢查整句及末段的限制 | CASE-01 | BE-1, TASK-1 | TEST-1 |
| CLAIM-2, REQ-2, AC-1 | 請依照這版計畫逐項實作或依照需求直接開始實作 → 逐字保留明確開工原文 | 誤拒原本可執行的指令 | standard · 比對有順序和動作的指示 | CASE-02 | BE-1, TASK-1 | TEST-1 |
| CLAIM-3, REQ-3, AC-1 | 同一指令先審查專案，再透過 @skills/harness/ 來修正 → 辨識明確修正並回傳完整原話 | 只取修正片段而遺失前後文 | critical · 以 request.json 的原始文字辨識指令 | CASE-03 | BE-1, TASK-1 | TEST-1 |
| CLAIM-4, REQ-4, AC-3 | 只有審查、規劃、問句、錯誤技能名稱，或引用的動詞 → 受限原文不登錄，直接指令照常登錄 | 將示例或計畫誤作開工指示 | standard · 核對拒絕結果，再對照直接要求實作核准流程 | CASE-04 | BE-1, TASK-1 | TEST-1 |
| CLAIM-5, REQ-5, AC-2 | 新工作尚未發布計畫，同用 trace --compact --format markdown → 結束碼為零並顯示尚未發布計畫，略去完整差異表 | 先套用 JSON 篩選而造成 KeyError | critical · 讀取結束碼、標題與待辦 | CASE-05 | BE-2, BE-3, TASK-1 | TEST-1 |
| CLAIM-6, REQ-6, AC-2 | trace --change CHANGE-1 及 --compact 同用 → 保留代號、位置及前後兩段文字 | 將指定的差異靜默刪去 | standard · 比對已核准顯示的單段資料與實際輸出 | CASE-06 | BE-2, TASK-1 | TEST-1 |
| CLAIM-7, REQ-7, AC-3 | 查詢有七筆缺口的追溯摘要 → 總數保留七，明細只列前五筆 | 一般摘要改為輸出全部差異 | standard · 比對摘要筆數與完整集合 | CASE-07 | BE-2, TASK-1 | TEST-1 |


### 原話逐段對照

| 來源 | 原文 | 對應需求、排除決議或待決問題 |
|---|---|---|
| SRC-1 · 1 · 輸入文字 L1 | 請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit，請重複這個輪迴直到你覺得不用再修正為止，然後最後產生一份報告書，其內容是說明你發生了什麼問題，你修正了甚麼  | REQ-1, REQ-2, REQ-3, REQ-4, REQ-5, REQ-6, REQ-7 |

### 規則、探索與決議

- RULE-1　　請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit，請重複這個輪迴直到你覺得不用再修正為止，然後最後產生一份報告書，其內容是說明你發生了什麼問題，你修正了甚麼 → 拒絕登錄（CLAIM-1）
- RULE-2　　請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit，請重複這個輪迴直到你覺得不用再修正為止，然後最後產生一份報告書，其內容是說明你發生了什麼問題，你修正了甚麼 → 逐字保留明確開工原文（CLAIM-2）
- RULE-3　　請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit，請重複這個輪迴直到你覺得不用再修正為止，然後最後產生一份報告書，其內容是說明你發生了什麼問題，你修正了甚麼 → 辨識明確修正並回傳完整原話（CLAIM-3）
- RULE-4　　請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit，請重複這個輪迴直到你覺得不用再修正為止，然後最後產生一份報告書，其內容是說明你發生了什麼問題，你修正了甚麼 → 受限原文不登錄，直接指令照常登錄（CLAIM-4）
- RULE-5　　請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit，請重複這個輪迴直到你覺得不用再修正為止，然後最後產生一份報告書，其內容是說明你發生了什麼問題，你修正了甚麼 → 結束碼為零並顯示尚未發布計畫，略去完整差異表（CLAIM-5）
- RULE-6　　請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit，請重複這個輪迴直到你覺得不用再修正為止，然後最後產生一份報告書，其內容是說明你發生了什麼問題，你修正了甚麼 → 保留代號、位置及前後兩段文字（CLAIM-6）
- RULE-7　　請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit，請重複這個輪迴直到你覺得不用再修正為止，然後最後產生一份報告書，其內容是說明你發生了什麼問題，你修正了甚麼 → 總數保留七，明細只列前五筆（CLAIM-7）

### 開工基準

- app · local　在未改動的產品執行具名回歸，逐一核對失敗名單與正常對照，不接受跳過或例外。　with 5 expected regressions / Measured 7 cases，2026-12-27T10:36:19.706624+00:00　版本 `399799d6dc2180735c0dc0610c25db01faabb080c6eb6045ce658a26e93aa315`　[基準證據](<evidence/13ef63bc74493dcd381bb4abb02f13418f5d58e9fd2907d744e8526a79dc201a.json>)

### BDD／TDD 情境

[結構化算例](scenarios.json) · [Gherkin](scenarios.feature)

| CASE | 需求／AC | 風險與情境 | 輸入 JSON | 預期 JSON／觀測 | 能辨認的錯誤 | 任務 | 產品檢查 |
|---|---|---|---|---|---|---|---|
| CASE-01 | REQ-1, AC-1, CLAIM-1 | 修正 Harness 複合指令判定與追溯輸出 ／ 把待核准視為已同意 ／ 修正指令後附未經主管核准不能開工、尚未獲得批准等條件 ／ 檢查整句及末段的限制 ／ 拒絕登錄 | [true,true,false] | false | MUT-1 | TASK-1 | TEST-1 |
| CASE-02 | REQ-2, AC-1, CLAIM-2 | 修正 Harness 複合指令判定與追溯輸出 ／ 誤拒原本可執行的指令 ／ 請依照這版計畫逐項實作或依照需求直接開始實作 ／ 比對有順序和動作的指示 ／ 逐字保留明確開工原文 | [true,false,true] | true | MUT-1 | TASK-1 | TEST-1 |
| CASE-03 | REQ-3, AC-1, CLAIM-3 | 修正 Harness 複合指令判定與追溯輸出 ／ 只取修正片段而遺失前後文 ／ 同一指令先審查專案，再透過 @skills/harness/ 來修正 ／ 以 request.json 的原始文字辨識指令 ／ 辨識明確修正並回傳完整原話 | [true,false,true] | true | MUT-1 | TASK-1 | TEST-1 |
| CASE-05 | REQ-5, AC-2, CLAIM-5 | 修正 Harness 複合指令判定與追溯輸出 ／ 先套用 JSON 篩選而造成 KeyError ／ 新工作尚未發布計畫，同用 trace --compact --format markdown ／ 讀取結束碼、標題與待辦 ／ 結束碼為零並顯示尚未發布計畫，略去完整差異表 | [true,true,false] | false | MUT-2 | TASK-1 | TEST-1 |
| CASE-06 | REQ-6, AC-2, CLAIM-6 | 修正 Harness 複合指令判定與追溯輸出 ／ 將指定的差異靜默刪去 ／ trace --change CHANGE-1 及 --compact 同用 ／ 比對已核准顯示的單段資料與實際輸出 ／ 保留代號、位置及前後兩段文字 | [true,false,true] | false | MUT-2 | TASK-1 | TEST-1 |
| CASE-04 | REQ-4, AC-3, CLAIM-4 | 修正 Harness 複合指令判定與追溯輸出 ／ 將示例或計畫誤作開工指示 ／ 只有審查、規劃、問句、錯誤技能名稱，或引用的動詞 ／ 核對拒絕結果，再對照直接要求實作核准流程 ／ 受限原文不登錄，直接指令照常登錄 | [true,true] | false | MUT-3 | TASK-1 | TEST-1 |
| CASE-07 | REQ-7, AC-3, CLAIM-7 | 修正 Harness 複合指令判定與追溯輸出 ／ 一般摘要改為輸出全部差異 ／ 查詢有七筆缺口的追溯摘要 ／ 比對摘要筆數與完整集合 ／ 總數保留七，明細只列前五筆 | [true,false] | true | MUT-3 | TASK-1 | TEST-1 |
### 模型驗證與限制

規格工具回報 **VERIFIED**。產品驗收另依實際版本判定。

布林模型分開驗證條件優先序與輸出選擇。語句辨識及命令列輸出以產品測試核對，未窮舉自然語言。

- ledger · reconcile · PASS　需求與驗收雙向連結完整
- AC-1 · z3 · PASS　有明確動作而且不需等待才可登錄 前提可滿足，否定性質無解
- AC-2 · z3 · PASS　只有一般 JSON 摘要交給通用欄位篩選 前提可滿足，否定性質無解
- AC-3 · z3 · PASS　保留既有直接指令及普通摘要，排除受限輸入 前提可滿足，否定性質無解
- AC-1 · hypothesis · PASS　reproduce 固定算例 3 組，性質測試 8 次
- AC-2 · hypothesis · PASS　reproduce 固定算例 2 組，性質測試 8 次
- AC-3 · hypothesis · PASS　preserve 固定算例 2 組，性質測試 4 次
- AC-1 · crosshair · PASS　instruction L2 Confirmed over all paths.
- AC-2 · crosshair · PASS　project_json L11 Confirmed over all paths.
- AC-3 · crosshair · PASS　unchanged L20 Confirmed over all paths.
- MUT-1 · mutation · PASS　把待核准視為已同意，辨認案例 CASE-01, CASE-02, CASE-03
- MUT-2 · mutation · PASS　先套用 JSON 篩選而造成 KeyError，辨認案例 CASE-05, CASE-06
- MUT-3 · mutation · PASS　將示例或計畫誤作開工指示，辨認案例 CASE-04, CASE-07
- FE-1 · contract · PASS　本輪透過既有命令列使用，不增修圖形介面。
- BE-1 · contract · PASS　修改，核對 0 個欄位，skills/harness/scripts/intake.py · implementation_instruction
- BE-2 · contract · PASS　修改，核對 0 個欄位，skills/harness/scripts/workflow.py · workflow
- BE-3 · contract · PASS　修改，核對 0 個欄位，skills/harness/scripts/tracing.py · markdown
- DB-1 · contract · PASS　沿用現有格式，不修訂表結構或新增 Migration。
- ARCH-CASES · architecture · PASS　7 個代表情境，涵蓋各驗收、功能及承諾
- ARCH-C1 · architecture · PASS　Harness CLI 與 1 個角色或外部系統
- ARCH-C2 · architecture · PASS　1 個應用程式或資料儲存
- ARCH-C3 · architecture · PASS　2 個元件、2 條關係、3 項開發設計
- semantics · semantics · PASS　核對 7 條規則，0 組固定探索

[完整紀錄](verification/results.json) · [反例](verification/counterexamples.json) · [需求與驗收帳](verification/ledger.json)

重跑規格驗證時，在專案根目錄執行下列指令。

~~~sh
python -I -B .harness/cache/cli-review/skills/harness/scripts/bootstrap.py --timeout 90 .harness/specs/cli-review
~~~


### 計畫審查與交接

本版審查　PASS

[/root/cli_plan5 的審查紀錄](reviews/7e6b6cb5ba7b91bbf97cfa21119236488328db7a30b6f678664def0742d94d94.json)　independent　這版計畫足以指導第 07 階段修正。比對封存的 13696b95 與 4200101f，需求帳、任務範圍和原七例不變，計畫更新風險與 TASK-1 交付內容。完整故障名稱、緊接的補測或提交、其後另加的限制已可分別驗證。計畫範本沒有待結缺陷。第十二次實作審查的 IR-4 仍阻擋驗收，留待修正、同版回歸及新一輪獨立實作審查。
- 獨立派工　/root/cli_plan5　host_default / xhigh　本次為宿主新派的獨立審查，沿用宿主預設模型。派工標明強度為 xhigh，未另選模型，無從獨立確認底層型號。
- 從原話推導　先由 request.json 的直接輸入還原順序。使用者要求先審查再用指定技能修正，接著提交，重複檢查與修正，最後交代問題及處理結果。末段索取報告仍保留前面的修正要求。若改成這次只列出問題，或需等主管批准，便不能據以動手。再由第一輪紀錄、context.md 及 55ffdbe 程式碼追查。原判定只支援部分修飾詞與透過短名的命令，後置限制也可能漏判。原 workflow 在顯示前一律套用 compact，因而使 Markdown 失去計算資料，指定差異也遺失位置與前後內容。普通 JSON 則應保留計數和前五項。開工基準的七項中有五項退化，首次紅燈 f04685ea 對應 01、02、03、05、06 失敗，04、07 為保留對照。
- 反例查核　我在記憶體載入 55ffdbe 與第十二版 intake.py（2b27a750），直接提供 reply，另以 collect 產生內容並替代 read_json 讀取 request。兩來源的『請修正目前系統只允許檢視報告的問題並補測』、『請修正目前系統只允許檢視報告的權限問題』、『請修正目前系統只允許檢視報告的權限問題並補測』及『請修正只能檢視報告的問題並提交』均應保留全文，基準符合，第十二版都拒絕。第一、四句僅在並字前插入逗號就恢復。第一句去掉並補測再接『，但你不能修改檔案』或『，這次只允許你列出問題』應拒絕，第十二版兩來源均拒絕。使用者完整原文兩來源在基準均遭拒，第十二版均逐字返回。『請修正登入問題並只允許列出發現的問題』在兩版均回傳全文，按 object_scope 的第二個限制應拒絕。修正時必須保留限制的作用範圍，不能把故障後的文字全略去。
- 審查限制　本次只審查重規劃，未登錄授權、開工、修改產品或重跑封裝。上述讀值限於基準與已退回的判定函式。規格版 cf37d5ca 的七個模型結果與固定預期一致，發布版僅增加開發與測試對照，Gherkin 除版本行外相同。模型驗證布林條件，無從證明中文斷句、檔案存取、命令輸出或執行者身分。結案還需修後實證、逐輪提交紀錄及最終報告。

取得實作指示後，按任務順序開發，保留測試及差異，逐項驗證同一候選版本。所有必要檢查及實作審查通過後才能驗收。

[統一領域語言](GLOSSARY.md) · [上下文](context.md) · [計畫資料](plan.json) · [工作紀錄](progress.jsonl)
