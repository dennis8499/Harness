# 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令｜開發計畫

**正式計畫**　工作代號 zh-instructions　類型 bugfix　計畫審查 PASS

內容版本 `4f408593c298d7398262e79662c0f02ea36d9c5ba1c6feed79fc8104b791a496`

## 1. 目標及成功條件

辨識明確要求將某個問題一起修正的中文指令，正確保留原話及來源。

- 使用者　使用 Harness 開工的專案維護者
- 成功條件　辨識明確要求將某個問題一起修正的中文指令，正確保留原話及來源。

## 2. 需求與範圍

請幫我透過 @harness 將中文指令語序辨識的問題也一起修正

- 納入　修正本機開工指令辨識，覆核來源、疑問、規劃與否定，補回歸測試、使用說明及 7.0.5 本機安裝包。
- 排除　不變更審查、開工版本或原話來源的要求。不擴展至任意自然語言、資料表或線上發行。

### 現況與影響

Harness 7.0.4 要求透過 @harness 後面接「來」且動詞在前，另有狹窄的「請把…修好」特例。兩次實際請求均在開工前被擋下。

# 中文修正指令的語序與來源

在 7.0.4 的 intake.implementation_instruction 中，透過 @harness 後面要求「來」，主要分支尋找前置動詞。「請把…修好」是另一條既有捷徑。本次直接要求和前次空決議清單的指令都把問題放在動詞前，兩句均在正式版被拒。前次十二項的直接指令則有「來」和前置動詞，仍然有效。這三句可比對本次與前兩次工作的 request.json。

workflow.py 的 authorize 先核對當前計畫版本和審查，再從使用者直接輸入或後續回覆讀取文字。辨識通過才登錄引文，begin 仍需同版核准。測試必須確認兩種入口、原句與受限來源，避免只測可接受的短句。附件內容、技能名稱後綴、範例、問句和保留意見均可能含完整動詞，無法僅憑尾端有「修正」判斷。

工作流程本身沿用前次 .harness/cache/empty-decisions-704 的隔離副本，只有 ../empty-decisions/runner-intake.patch 讓它認得這次直接要求。這個補丁不是產品測試的輸入。基準與測試均匯入本機專案的 skills/harness/scripts/intake.py。交付前另從未套補丁的新舊 ZIP 重播原話和反例，核對正式版能否獨立判斷。

第一輪獨立審查指出舊版「請把…修好」會接受計畫書或引文。7.0.4 實測確認兩類均被當成直接指令。修訂後加入兩個舊真新假的情境，加上既有明確請把問題修好、一般 bug 修好及並補測的正對照。

## 驗收樣本

1. 原始需求保留完整語句。本次直接輸入「請幫我透過 @harness 將中文指令語序辨識的問題也一起修正」。由 request.json 的直接輸入段落辨識指令。逐字回傳原話，保留原始來源，不允許傳入替代引文。防止漏判原始指令或改寫原句。
2. 後續回覆與相同語序。上次回覆「請幫我透過 @harness 將額外發現的空決議清單問題也一起修正」及直接修正變體。由 reply 傳入完整原句，覆核將或把、問題、也一起或一併及修正動詞的順序。明確請求可辨識，保留原有空白、大小寫與句末標點。防止只接受一條固定字串或只支援一種來源。
3. 保留意圖限制。相同語句帶有疑問、否定、討論、計畫書或暫緩限制。檢查問題名稱、後續文字和整段原始語意。拒絕開工，保留原本的規劃終點。防止把問句、前置評估或否定文字當作直接開工指令。
4. 隔離來源及標記。輸入有相近的技能名稱、路徑後綴、引文、行內程式碼、附件或不完整指令。分別檢查正文與引用資料，核對完整技能標記和動詞。上述輸入不產生開工指示。防止借用附件、片段或其他技能的文字授權。
5. 舊句型維持相容。先前直接要求「請幫我透過 @harness來修正這12個問題」及既有中英文開工語句。逐句比對既有動詞在前的請求及不明確的反例。有效指令逐字保留，只有開始執行或詢問時仍拒絕。防止修正語序時改變既有指令的判斷。
6. 拒絕舊捷徑誤收的規劃文字。直接輸入「請把計畫書中的問題修好」。從回覆讀取舊句型，覆核問題所在的文件與限制。不登錄計畫書修訂、評估或暫緩文字為實作指令。防止舊的請把修好捷徑略過意圖限制。
7. 拒絕引用修正動詞的舊捷徑。使用者只是要求把「登入問題修好」列為待討論事項。檢查被引用的動詞與後續實際要求。拒絕把引號內的修好或用作範例的句段當成開工指令。防止從引文中取得開工授權。

## 3. 使用情境與預期結果

| 功能 | 前提 | 操作 | 預期結果 | 案例 |
| --- | --- | --- | --- | --- |
| 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令 | 本次直接輸入「請幫我透過 @harness 將中文指令語序辨識的問題也一起修正」 | 由 request.json 的直接輸入段落辨識指令 | 逐字回傳原話，保留原始來源，不允許傳入替代引文 | CASE-01 |
| 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令 | 上次回覆「請幫我透過 @harness 將額外發現的空決議清單問題也一起修正」及直接修正變體 | 由 reply 傳入完整原句，覆核將或把、問題、也一起或一併及修正動詞的順序 | 明確請求可辨識，保留原有空白、大小寫與句末標點 | CASE-02 |
| 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令 | 相同語句帶有疑問、否定、討論、計畫書或暫緩限制 | 檢查問題名稱、後續文字和整段原始語意 | 拒絕開工，保留原本的規劃終點 | CASE-03 |
| 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令 | 輸入有相近的技能名稱、路徑後綴、引文、行內程式碼、附件或不完整指令 | 分別檢查正文與引用資料，核對完整技能標記和動詞 | 上述輸入不產生開工指示 | CASE-04 |
| 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令 | 先前直接要求「請幫我透過 @harness來修正這12個問題」及既有中英文開工語句 | 逐句比對既有動詞在前的請求及不明確的反例 | 有效指令逐字保留，只有開始執行或詢問時仍拒絕 | CASE-05 |
| 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令 | 直接輸入「請把計畫書中的問題修好」 | 從回覆讀取舊句型，覆核問題所在的文件與限制 | 不登錄計畫書修訂、評估或暫緩文字為實作指令 | CASE-06 |
| 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令 | 使用者只是要求把「登入問題修好」列為待討論事項 | 檢查被引用的動詞與後續實際要求 | 拒絕把引號內的修好或用作範例的句段當成開工指令 | CASE-07 |

## 4. C1 系統情境

核對來源和原話，接受使用者明確的實作指令。

箭頭由發起端指向接收端。以下描述預期設計，實作結果另見同版追溯報告。

~~~mermaid
flowchart LR
  n0["使用者 · 專案維護者"]
  n1["系統 · Harness 開工流程"]
  n0 -->|"辨識原話或拒絕含糊指令，保留同版審查條件。"| n1
~~~

| 發起端 | 互動 | 接收端 | 關係與依據 |
| --- | --- | --- | --- |
| 使用者 · 專案維護者 | 辨識原話或拒絕含糊指令，保留同版審查條件。 | 系統 · Harness 開工流程 | LINK-1 · CLAIM-1、CLAIM-2、CLAIM-3、CLAIM-4、CLAIM-5、CLAIM-6、CLAIM-7 |

- 專案維護者　提供指令和驗證規格，查核回報。

## 5. C2 容器與資料流

~~~mermaid
flowchart LR
  n0["使用者 · 專案維護者"]
  subgraph scope["Harness 開工流程"]
    n1["容器 · Harness（Python 3.11#8211;3.14）"]
  end
  n0 -->|"輸入直接開工請求 · 本機 Python 工作流程"| n1
~~~

| 發起端 | 互動 | 接收端 | 關係與依據 |
| --- | --- | --- | --- |
| 使用者 · 專案維護者 | 輸入直接開工請求 · 本機 Python 工作流程 | 容器 · Harness（Python 3.11–3.14） | LINK-1 · CLAIM-1、CLAIM-2、CLAIM-3、CLAIM-4、CLAIM-5、CLAIM-6、CLAIM-7 |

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
    n1["元件 · 中文指令辨識"]
  end
  n0 -->|"輸入直接開工請求 · 本機 Python 工作流程"| n1
~~~

| 發起端 | 互動 | 接收端 | 關係與依據 |
| --- | --- | --- | --- |
| 使用者 · 專案維護者 | 輸入直接開工請求 · 本機 Python 工作流程 | 元件 · 中文指令辨識 | LINK-1 · CLAIM-1、CLAIM-2、CLAIM-3、CLAIM-4、CLAIM-5、CLAIM-6、CLAIM-7 |

**CMP-1　中文指令辨識**　核對請求、技能名稱與動詞位置，套用整句限制並保留原文。

| 設計 | 位置 | 變更或保留依據 | 任務 | 代表案例 | 驗收與測試 |
| --- | --- | --- | --- | --- | --- |
| [BE-1](BACKEND.md) · 修改 | app/skills/harness/scripts/intake.py · implementation_instruction | Harness 7.0.4 要求透過 @harness 後面接「來」且動詞在前，另有狹窄的「請把…修好」特例。兩次實際請求均在開工前被擋下。 | TASK-1 | CASE-01、CASE-02、CASE-03、CASE-04、CASE-05、CASE-06、CASE-07 | AC-1、AC-2、AC-3、TEST-1 |

## 7. 介面與資料契約

先區分直接輸入和參考資料，再辨識完整技能標記與明確的問題修正句。動詞在後時限制目標、意圖與句尾，仍由共用檢查否決暫緩和問句。

沿用 authorize 的 request 與 reply 入口，驗證後寫入原話和既有版本紀錄。

### 現況依據與影響範圍

- 原始依據　[request.json](<request.json>)
- 原始依據　[evidence/baseline-app.json](<evidence/baseline-app.json>)
- 原始依據　[../../../skills/harness/scripts/intake.py](<../../../skills/harness/scripts/intake.py>)
- 原始依據　[../../../skills/harness/scripts/workflow.py](<../../../skills/harness/scripts/workflow.py>)
- 原始依據　[../../../skills/harness/tests/test_start_instruction.py](<../../../skills/harness/tests/test_start_instruction.py>)
- 原始依據　[../empty-decisions/runner-intake.patch](<../empty-decisions/runner-intake.patch>)
- 原始依據　[../empty-decisions/request.json](<../empty-decisions/request.json>)
- 原始依據　[../review12/request.json](<../review12/request.json>)
- 原始依據　[probes/baseline.py](<probes/baseline.py>)
- 原始依據　[probes/test_chinese_instruction.py](<probes/test_chinese_instruction.py>)
- 原始依據　[context.md](<context.md>)
- app（.，修改及驗證）　中文指令辨識、開工紀錄與安裝包

### 規則與不變條件

- **REQ-1**　原始需求保留完整語句。逐字回傳原話，保留原始來源，不允許傳入替代引文（SRC-1）　
- **REQ-2**　後續回覆與相同語序。明確請求可辨識，保留原有空白、大小寫與句末標點（SRC-1）　
- **REQ-3**　保留意圖限制。拒絕開工，保留原本的規劃終點（SRC-1）　
- **REQ-4**　隔離來源及標記。上述輸入不產生開工指示（SRC-1）　
- **REQ-5**　舊句型維持相容。有效指令逐字保留，只有開始執行或詢問時仍拒絕（SRC-1）　
- **REQ-6**　拒絕舊捷徑誤收的規劃文字。不登錄計畫書修訂、評估或暫緩文字為實作指令（SRC-1）　
- **REQ-7**　拒絕引用修正動詞的舊捷徑。拒絕把引號內的修好或用作範例的句段當成開工指令（SRC-1）　

### 三層開發文件

[前端](FRONTEND.md) · [後端](BACKEND.md) · [資料表](DB-TABLES.md) · [需求快照](request.json)

- FE-1　PASS　僅變更本機驗證命令的內部判定，沒有畫面元件或前端資料欄位。
- BE-1　PASS　修改，核對 0 個欄位，skills/harness/scripts/intake.py · implementation_instruction
- DB-1　PASS　沿用工作歷史及樣本結構，沒有新增或變更資料表、索引及欄位。

## 8. 開發順序與交付

### TASK-1　重現兩條指令輸入路徑的漏判，修正辨識、驗證拒絕與相容性，更新說明和安裝包。

- 修改　app　skills/harness/scripts/intake.py, skills/harness/tests/test_chinese_instruction.py, vscode-extension/README.md, vscode-extension/package.json, README.md, skills/harness/agents/openai.yaml, skills/harness/SKILL.md, docs/ci-gate-v7.0.yml, docs/replay-v7.0.json, dist/SHA256SUMS.txt, dist/harness-workflow-7.0.5.vsix, dist/harness-skill-7.0.5.zip, dist/harness-example-7.0.5.zip, .github/workflows/harness-70.yml
- 前置任務　無
- 交付　Harness 原始碼、具名回歸及版本化安裝包。（AC-1, AC-2, AC-3）

## 9. 產品驗收

### AC-1　僅在明確要求時接受舊句型、原始新句型或回覆新句型

- 前提　使用相同版本的直接輸入或對照樣本
- 操作　重現兩種來源的漏判
- 獨立依據　固定輸入依序為舊句型、直接需求的新句型、後續回覆的新句型、意圖明確。兩句原始要求都是直接修正，兩種來源應同樣生效。
- 基準　evidence/baseline-app.json　
- [False, True, False, True] → 原值 False，預期 True
- [False, False, True, True] → 原值 False，預期 True

### AC-2　來源合格、具備指令且無否決才開工

- 前提　使用相同版本的直接輸入或對照樣本
- 操作　保留開工限制
- 獨立依據　固定輸入依序為來源合格、具有直接動詞、存在否決。以 7.0.4 的三組基準和限制規則手算。
- 基準　evidence/baseline-app.json　
- [True, True, True] → 預期 False
- [False, True, False] → 預期 False
- [True, True, False] → 預期 True

### AC-3　含規劃限制或引用的動詞不得授權，保留直接的修正請求

- 前提　使用相同版本的直接輸入或對照樣本
- 操作　檢查舊版請把修好分支
- 獨立依據　根據 ZH-PC-1，舊版只要命中捷徑就可能接受。固定參數依序為命中舊式表達、目標受限、引用或非指令。
- 基準　evidence/baseline-app.json　
- [True, True, False] → 原值 True，預期 False
- [True, False, True] → 原值 True，預期 False

**TEST-1**　app · 自動 · AC-1, AC-2, AC-3

- 操作　用隔離 Python 執行具名案例，分別檢查兩條輸入路徑的原始引文、授權限制和相容性。
- 通過門檻　各例符合預期且無跳過
- 留證　具名 unittest 測試結果、輸出摘要與斷言雜湊
- 執行參數　['{python}', '-I', '-B', '-m', 'unittest', 'discover', '-s', 'skills/harness/tests', '-p', 'test_chinese_instruction.py', '-v']
- CASE-01　test_chinese_instruction.ChineseInstruction.test_request
- CASE-02　test_chinese_instruction.ChineseInstruction.test_reply
- CASE-03　test_chinese_instruction.ChineseInstruction.test_intent
- CASE-04　test_chinese_instruction.ChineseInstruction.test_sources
- CASE-05　test_chinese_instruction.ChineseInstruction.test_legacy
- CASE-06　test_chinese_instruction.ChineseInstruction.test_planning_target
- CASE-07　test_chinese_instruction.ChineseInstruction.test_quoted_target

## 10. 風險與復原

過度寬鬆的詞序匹配可能使附件、討論或暫緩指示被誤解為開工。

發現漏判或誤放時停用新安裝包，切回上版工具複核，保留工作紀錄與證據。

## 11. 決策及未決事項

沒有額外決議。

## 12. 雙向對帳與規格證據

| 需求 | 驗收 | 角色 | 開發任務 | 產品檢查 | 規格證據 |
|---|---|---|---|---|---|
| REQ-1, REQ-2 | AC-1 | reproduce | TASK-1 | TEST-1 | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-3, REQ-4, REQ-5 | AC-2 | preserve | TASK-1 | TEST-1 | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-6, REQ-7 | AC-3 | reproduce | TASK-1 | TEST-1 | z3 PASS / hypothesis PASS / crosshair PASS |

### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-1, REQ-1, AC-1 | 本次直接輸入「請幫我透過 @harness 將中文指令語序辨識的問題也一起修正」 → 逐字回傳原話，保留原始來源，不允許傳入替代引文 | 漏判原始指令或改寫原句 | critical · 由 request.json 的直接輸入段落辨識指令 | CASE-01 | BE-1, TASK-1 | TEST-1 |
| CLAIM-2, REQ-2, AC-1 | 上次回覆「請幫我透過 @harness 將額外發現的空決議清單問題也一起修正」及直接修正變體 → 明確請求可辨識，保留原有空白、大小寫與句末標點 | 只接受一條固定字串或只支援一種來源 | critical · 由 reply 傳入完整原句，覆核將或把、問題、也一起或一併及修正動詞的順序 | CASE-02 | BE-1, TASK-1 | TEST-1 |
| CLAIM-3, REQ-3, AC-2 | 相同語句帶有疑問、否定、討論、計畫書或暫緩限制 → 拒絕開工，保留原本的規劃終點 | 把問句、前置評估或否定文字當作直接開工指令 | critical · 檢查問題名稱、後續文字和整段原始語意 | CASE-03 | BE-1, TASK-1 | TEST-1 |
| CLAIM-4, REQ-4, AC-2 | 輸入有相近的技能名稱、路徑後綴、引文、行內程式碼、附件或不完整指令 → 上述輸入不產生開工指示 | 借用附件、片段或其他技能的文字授權 | critical · 分別檢查正文與引用資料，核對完整技能標記和動詞 | CASE-04 | BE-1, TASK-1 | TEST-1 |
| CLAIM-5, REQ-5, AC-2 | 先前直接要求「請幫我透過 @harness來修正這12個問題」及既有中英文開工語句 → 有效指令逐字保留，只有開始執行或詢問時仍拒絕 | 修正語序時改變既有指令的判斷 | standard · 逐句比對既有動詞在前的請求及不明確的反例 | CASE-05 | BE-1, TASK-1 | TEST-1 |
| CLAIM-6, REQ-6, AC-3 | 直接輸入「請把計畫書中的問題修好」 → 不登錄計畫書修訂、評估或暫緩文字為實作指令 | 舊的請把修好捷徑略過意圖限制 | critical · 從回覆讀取舊句型，覆核問題所在的文件與限制 | CASE-06 | BE-1, TASK-1 | TEST-1 |
| CLAIM-7, REQ-7, AC-3 | 使用者只是要求把「登入問題修好」列為待討論事項 → 拒絕把引號內的修好或用作範例的句段當成開工指令 | 從引文中取得開工授權 | critical · 檢查被引用的動詞與後續實際要求 | CASE-07 | BE-1, TASK-1 | TEST-1 |


### 原話逐段對照

| 來源 | 原文 | 對應需求、排除決議或待決問題 |
|---|---|---|
| SRC-1 · 1 · 輸入文字 L1 | 請幫我透過 @harness 將中文指令語序辨識的問題也一起修正 | REQ-1, REQ-2, REQ-3, REQ-4, REQ-5, REQ-6, REQ-7 |

### 規則、探索與決議

- RULE-01　　請幫我透過 @harness 將中文指令語序辨識的問題也一起修正 → 逐字回傳原話，保留原始來源，不允許傳入替代引文（CLAIM-1）
- RULE-02　　請幫我透過 @harness 將中文指令語序辨識的問題也一起修正 → 明確請求可辨識，保留原有空白、大小寫與句末標點（CLAIM-2）
- RULE-03　　請幫我透過 @harness 將中文指令語序辨識的問題也一起修正 → 拒絕開工，保留原本的規劃終點（CLAIM-3）
- RULE-04　　請幫我透過 @harness 將中文指令語序辨識的問題也一起修正 → 上述輸入不產生開工指示（CLAIM-4）
- RULE-05　　請幫我透過 @harness 將中文指令語序辨識的問題也一起修正 → 有效指令逐字保留，只有開始執行或詢問時仍拒絕（CLAIM-5）
- RULE-06　　請幫我透過 @harness 將中文指令語序辨識的問題也一起修正 → 不登錄計畫書修訂、評估或暫緩文字為實作指令（CLAIM-6）
- RULE-07　　請幫我透過 @harness 將中文指令語序辨識的問題也一起修正 → 拒絕把引號內的修好或用作範例的句段當成開工指令（CLAIM-7）

### 開工基準

- app · local　用 7.0.4 的七個具名案例確認兩條明確指令誤拒，兩組受限舊句型誤收，三組對照正常。　with four instruction regressions / Measured 7 cases，2026-12-27T08:56:29.683267+00:00　版本 `778feba589ede43a371e374c5028e99fcf2555848c2e5e1cc292ae421432adc0`　[基準證據](<evidence/22d31e77df53d2ebbe24e2f489c3810443aeb802af1ea9997c765c60e8b00ed5.json>)

### BDD／TDD 情境

[結構化算例](scenarios.json) · [Gherkin](scenarios.feature)

| CASE | 需求／AC | 風險與情境 | 輸入 JSON | 預期 JSON／觀測 | 能辨認的錯誤 | 任務 | 產品檢查 |
|---|---|---|---|---|---|---|---|
| CASE-01 | REQ-1, AC-1, CLAIM-1 | 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令 ／ 漏判原始指令或改寫原句 ／ 本次直接輸入「請幫我透過 @harness 將中文指令語序辨識的問題也一起修正」 ／ 由 request.json 的直接輸入段落辨識指令 ／ 逐字回傳原話，保留原始來源，不允許傳入替代引文 | [false,true,false,true] | true | MUT-1 | TASK-1 | TEST-1 |
| CASE-02 | REQ-2, AC-1, CLAIM-2 | 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令 ／ 只接受一條固定字串或只支援一種來源 ／ 上次回覆「請幫我透過 @harness 將額外發現的空決議清單問題也一起修正」及直接修正變體 ／ 由 reply 傳入完整原句，覆核將或把、問題、也一起或一併及修正動詞的順序 ／ 明確請求可辨識，保留原有空白、大小寫與句末標點 | [false,false,true,true] | true | MUT-2 | TASK-1 | TEST-1 |
| CASE-03 | REQ-3, AC-2, CLAIM-3 | 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令 ／ 把問句、前置評估或否定文字當作直接開工指令 ／ 相同語句帶有疑問、否定、討論、計畫書或暫緩限制 ／ 檢查問題名稱、後續文字和整段原始語意 ／ 拒絕開工，保留原本的規劃終點 | [true,true,true] | false | MUT-3 | TASK-1 | TEST-1 |
| CASE-04 | REQ-4, AC-2, CLAIM-4 | 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令 ／ 借用附件、片段或其他技能的文字授權 ／ 輸入有相近的技能名稱、路徑後綴、引文、行內程式碼、附件或不完整指令 ／ 分別檢查正文與引用資料，核對完整技能標記和動詞 ／ 上述輸入不產生開工指示 | [false,true,false] | false | MUT-4 | TASK-1 | TEST-1 |
| CASE-05 | REQ-5, AC-2, CLAIM-5 | 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令 ／ 修正語序時改變既有指令的判斷 ／ 先前直接要求「請幫我透過 @harness來修正這12個問題」及既有中英文開工語句 ／ 逐句比對既有動詞在前的請求及不明確的反例 ／ 有效指令逐字保留，只有開始執行或詢問時仍拒絕 | [true,true,false] | true | MUT-5 | TASK-1 | TEST-1 |
| CASE-06 | REQ-6, AC-3, CLAIM-6 | 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令 ／ 舊的請把修好捷徑略過意圖限制 ／ 直接輸入「請把計畫書中的問題修好」 ／ 從回覆讀取舊句型，覆核問題所在的文件與限制 ／ 不登錄計畫書修訂、評估或暫緩文字為實作指令 | [true,true,false] | false | MUT-6 | TASK-1 | TEST-1 |
| CASE-07 | REQ-7, AC-3, CLAIM-7 | 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令 ／ 從引文中取得開工授權 ／ 使用者只是要求把「登入問題修好」列為待討論事項 ／ 檢查被引用的動詞與後續實際要求 ／ 拒絕把引號內的修好或用作範例的句段當成開工指令 | [true,false,true] | false | MUT-7 | TASK-1 | TEST-1 |
### 模型驗證與限制

規格工具回報 **VERIFIED**。產品驗收另依實際版本判定。

布林模型核對來源與判斷組合。字串、空白、路徑、附件和重播另用產品實測。CLI 無法驗證發言人身分。

- ledger · reconcile · PASS　需求與驗收雙向連結完整
- AC-1 · z3 · PASS　兩種直接輸入具有相同效力 前提可滿足，否定性質無解。拒絕意圖優先 前提可滿足，否定性質無解。沒有直接要求時不得開工 前提可滿足，否定性質無解
- AC-2 · z3 · PASS　缺少合法來源或存在限制一律拒絕 前提可滿足，否定性質無解。保留既有明確指令 前提可滿足，否定性質無解。只有來源不能開工 前提可滿足，否定性質無解
- AC-3 · z3 · PASS　拒絕文件與引文 前提可滿足，否定性質無解。保留明確的舊修正句 前提可滿足，否定性質無解
- AC-1 · hypothesis · PASS　reproduce 固定算例 2 組，性質測試 16 次
- AC-2 · hypothesis · PASS　preserve 固定算例 3 組，性質測試 8 次
- AC-3 · hypothesis · PASS　reproduce 固定算例 2 組，性質測試 8 次
- AC-1 · crosshair · PASS　recognize L2 Confirmed over all paths.
- AC-2 · crosshair · PASS　authorize L11 Confirmed over all paths.
- AC-3 · crosshair · PASS　shortcut L20 Confirmed over all paths.
- MUT-1 · mutation · PASS　遺漏直接需求，辨認案例 CASE-01
- MUT-2 · mutation · PASS　遺漏後續回覆，辨認案例 CASE-02
- MUT-3 · mutation · PASS　略過否決，辨認案例 CASE-03
- MUT-4 · mutation · PASS　略過來源，辨認案例 CASE-04
- MUT-5 · mutation · PASS　完全拒絕舊指令，辨認案例 CASE-05
- MUT-6 · mutation · PASS　保留計畫書誤收，辨認案例 CASE-06
- MUT-7 · mutation · PASS　保留引文誤收，辨認案例 CASE-07
- FE-1 · contract · PASS　僅變更本機驗證命令的內部判定，沒有畫面元件或前端資料欄位。
- BE-1 · contract · PASS　修改，核對 0 個欄位，skills/harness/scripts/intake.py · implementation_instruction
- DB-1 · contract · PASS　沿用工作歷史及樣本結構，沒有新增或變更資料表、索引及欄位。
- ARCH-CASES · architecture · PASS　7 個代表情境，涵蓋各驗收、功能及承諾
- ARCH-C1 · architecture · PASS　Harness 開工流程 與 1 個角色或外部系統
- ARCH-C2 · architecture · PASS　1 個應用程式或資料儲存
- ARCH-C3 · architecture · PASS　1 個元件、1 條關係、1 項開發設計
- semantics · semantics · PASS　核對 7 條規則，0 組固定探索

[完整紀錄](verification/results.json) · [反例](verification/counterexamples.json) · [需求與驗收帳](verification/ledger.json)

重跑規格驗證時，在專案根目錄執行下列指令。

~~~sh
python -I -B .harness/cache/empty-decisions-704/scripts/bootstrap.py --timeout 90 .harness/specs/zh-instructions
~~~


### 計畫審查與交接

本版審查　PASS

[/root/zh_plan 的審查紀錄](reviews/0ba5720481e1e580ac169229b8172cc805d0beac4c848b1a6c3b7ac32fcfac4e.json)　independent　重審通過。七個具名案例的改前基準符合四個指定失敗與三組有效對照。補入計畫書、引文兩種誤收的契約、模型、測試及產品反例後，ZH-PC-1 在計畫層已結清。產品仍須實跑紅綠燈及回歸。
- 獨立派工　/root/zh_plan　host_default / xhigh　依宿主實際派工沿用預設模型，未揭露可核實的模型代號。推理強度依本次派工選定的 xhigh 記錄。
- 從原話推導　本次與空決議清單原話均以「請幫我」請求直接修正，工具標記完整，動作置於問題之後。兩次都應在 request 與 reply 帶回原句。若動作只是引文內容，或目標是修訂計畫書，不能授予修改程式的權限。7.0.4 的「請把…修好」有獨立匹配，需同時確認舊合法直接修復及帶補測的指令不受影響。
- 反例查核　本輪直接從 7.0.4 ZIP 讀取辨識函式，計畫書與列為待討論事項的兩個反例均被舊版誤收。原先合法的「請把問題修好」「請把這個 bug 修好」「請把登入問題修好並補測」「請把匯出的錯誤修好，謝謝」也都收到原話。新測試把兩類情況分開，能攔截放行全部或刪掉舊句型的偏差。
- 審查限制　只讀核對 7.0.4 辨識函式與正式 ZIP、已存基準與模型結果、草擬測試、文件及呼叫點。未呼叫 authorize 或 begin，未執行 7.0.5 的產品測試、故障注入或套件重播。布林模型未處理語句切分與發言者身分。

取得實作指示後，按任務順序開發，保留測試及差異，逐項驗證同一候選版本。所有必要檢查及實作審查通過後才能驗收。

[統一領域語言](GLOSSARY.md) · [上下文](context.md) · [計畫資料](plan.json) · [工作紀錄](progress.jsonl)
