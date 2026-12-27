<!-- harness-v7 4a94bbc3102035222833f4327760850f27b3f8dc89565519424b0412f49cf445 -->
# cli-review｜雙向一致性報告

**COMPLETE** · retrospective　此份快照只適用於下列版本。即時結果請執行 trace。

計畫版本 4200101ff59c187006e3f0b6c4a61c7faab1d61dd38583c868eb48a1c3b76dfa

產品版本 18ff02a66c3ecb6f13f271d4b918eb8ed8d355267213673eec94774aa5683158

[開發計畫](PLAN.md) · [驗收情境](scenarios.json)

- [計畫審查](reviews/7e6b6cb5ba7b91bbf97cfa21119236488328db7a30b6f678664def0742d94d94.json)　independent PASS　
- [實作審查](reviews/c6db12acbd43fc243cbc8189a6a43fb538ff54dbaeea5d3f050dc943f19bb802.json)　independent PASS　

| 項目 | 完成 | 必要 |
|---|---:|---:|
| 原話審查 | 1 | 1 |
| 實作審查 | 7 | 7 |
| 差異反查 | 28 | 28 |
| 承諾實證 | 7 | 7 |
| 產品反例 | 3 | 3 |
| 代表情境與 C1～C3 | 4 | 4 |
| C4 元件與直接相依 | 4 | 4 |
| 執行期觀測 | 0 | 0 |
| 詞彙核定 | 0 | 0 |
| 決議回歸 | 0 | 0 |

## 待處理事項

無未結項目

## C4 程式碼與實測對照

箭頭標示已核對的入口或直接相依。靜態關係的測試證明可觀察的行為，動態關係另附執行期依據。

### CMP-1　指示判定

~~~mermaid
flowchart LR
  n0["專案維護者"]
  subgraph scope["指示判定"]
    n1["BE-1 · implementation_instruction"]
  end
  n0 -->|"LINK-1"| n1
~~~

**BE-1 · implementation_instruction**　app/skills/harness/scripts/intake.py L533

intake.py 從 request 直接文字跨度或 reply 取得原文。格式清理後匹配前置參照、動作與受詞，L625–632 各自處理參照和限制，最後才回傳 original。連到 workflow.py L517–536 的版本、寫入和 can_begin 判定。

承諾　CLAIM-1、CLAIM-2、CLAIM-3、CLAIM-4
差異　CHANGE-33fde87d3d00a0fd3a9628b4、CHANGE-b550314e1d507930fd020ac6、CHANGE-6f1c0740f7d29fa4cab59925、CHANGE-b84353e373dabb047e1997bd、CHANGE-25434a9ecb540696c04aebcc、CHANGE-2f734349d331b9cb3e2156f9、CHANGE-9104726434cb8af90d578be8、CHANGE-7d6ce493f644ed0d2bb87005

| 關係 | 入口或呼叫位置 | 審查判斷 | 案例與依據 | 實測收據 |
| --- | --- | --- | --- | --- |
| LINK-1 | BE-1 L533 | 使用者透過 authorize 交付原始要求，workflow.py L520 呼叫此函式。具名測試從 request.json 跨度讀出六份完整文字，與實際原句的逐字對照支持此入口。未同意時在寫入前拒絕，另有封裝歷程對照。 | CLAIM-3 · CASE-03 · 原始碼審查與具名測試 | [TEST-1](evidence/9cbcd963959af91231ed649a4b32556b248748b71fa4f2a00dfc3763131bc903.json) · test_cli_review.CliReview.test_review_and_fix |

### CMP-2　追溯輸出

~~~mermaid
flowchart LR
  n0["專案維護者"]
  subgraph scope["追溯輸出"]
    n1["BE-2 · workflow"]
    n2["BE-3 · markdown"]
  end
  n0 -->|"LINK-2"| n1
~~~

**BE-2 · workflow**　app/skills/harness/scripts/workflow.py L208

workflow.py L834 將 CLI 引數交給此入口。_dispatch 查閱本版差異或建構追溯矩陣，只有已限縮的單段與 Markdown 略過通用摘要。其他 compact 輸入仍由 diagnostics.compact 處理。

承諾　CLAIM-5、CLAIM-6、CLAIM-7
差異　CHANGE-d93c33ff6e903c8cb62a50a1、CHANGE-ce6d9e0f7c3f59e7a4f564e9

**BE-3 · markdown**　app/skills/harness/scripts/tracing.py L229

tracing.py 接收完整 report。workflow.py L847 傳顯示模式，先列版本、排除資訊及統計，再於精簡模式加入數量和前五項待辦並返回。L326 發布仍使用完整模式。

承諾　CLAIM-5
差異　CHANGE-e684f683d46e005a798bf627、CHANGE-52a14ace626dbaed83deb179、CHANGE-73a4f2ac595eefec78f1dbc3

| 關係 | 入口或呼叫位置 | 審查判斷 | 案例與依據 | 實測收據 |
| --- | --- | --- | --- | --- |
| LINK-2 | BE-2 L208 | 維護者查詢未發布計畫的摘要，main L834 經 workflow 取得未投影的對帳資料，L847 再由 BE-3 產生文字。具名子程序測試確認成功返回、標題與待辦完整，詳細差異表未印到終端。 | CLAIM-5 · CASE-05 · 原始碼審查與具名測試 | [TEST-1](evidence/9cbcd963959af91231ed649a4b32556b248748b71fa4f2a00dfc3763131bc903.json) · test_cli_review.CliReview.test_markdown |


## 使用者功能地圖

| 功能與 CASE | 前提與使用者操作 | 預期結果 | 本版觀測 | 檢查收據 | 需求與承諾 |
|---|---|---|---|---|---|
| 修正 Harness 複合指令判定與追溯輸出 · CASE-01 | 修正指令後附未經主管核准不能開工、尚未獲得批准等條件 → 檢查整句及末段的限制 | 拒絕登錄 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/9cbcd963959af91231ed649a4b32556b248748b71fa4f2a00dfc3763131bc903.json) | REQ-1、AC-1、CLAIM-1 |
| 修正 Harness 複合指令判定與追溯輸出 · CASE-02 | 請依照這版計畫逐項實作或依照需求直接開始實作 → 比對有順序和動作的指示 | 逐字保留明確開工原文 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/9cbcd963959af91231ed649a4b32556b248748b71fa4f2a00dfc3763131bc903.json) | REQ-2、AC-1、CLAIM-2 |
| 修正 Harness 複合指令判定與追溯輸出 · CASE-03 | 同一指令先審查專案，再透過 @skills/harness/ 來修正 → 以 request.json 的原始文字辨識指令 | 辨識明確修正並回傳完整原話 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/9cbcd963959af91231ed649a4b32556b248748b71fa4f2a00dfc3763131bc903.json) | REQ-3、AC-1、CLAIM-3 |
| 修正 Harness 複合指令判定與追溯輸出 · CASE-05 | 新工作尚未發布計畫，同用 trace --compact --format markdown → 讀取結束碼、標題與待辦 | 結束碼為零並顯示尚未發布計畫，略去完整差異表 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/9cbcd963959af91231ed649a4b32556b248748b71fa4f2a00dfc3763131bc903.json) | REQ-5、AC-2、CLAIM-5 |
| 修正 Harness 複合指令判定與追溯輸出 · CASE-06 | trace --change CHANGE-1 及 --compact 同用 → 比對已核准顯示的單段資料與實際輸出 | 保留代號、位置及前後兩段文字 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/9cbcd963959af91231ed649a4b32556b248748b71fa4f2a00dfc3763131bc903.json) | REQ-6、AC-2、CLAIM-6 |
| 修正 Harness 複合指令判定與追溯輸出 · CASE-04 | 只有審查、規劃、問句、錯誤技能名稱，或引用的動詞 → 核對拒絕結果，再對照直接要求實作核准流程 | 受限原文不登錄，直接指令照常登錄 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/9cbcd963959af91231ed649a4b32556b248748b71fa4f2a00dfc3763131bc903.json) | REQ-4、AC-3、CLAIM-4 |
| 修正 Harness 複合指令判定與追溯輸出 · CASE-07 | 查詢有七筆缺口的追溯摘要 → 比對摘要筆數與完整集合 | 總數保留七，明細只列前五筆 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/9cbcd963959af91231ed649a4b32556b248748b71fa4f2a00dfc3763131bc903.json) | REQ-7、AC-3、CLAIM-7 |

## 靜態檢查

掃描 17 個檔案，結果 PASS。

## 統一領域語言

[工作詞彙表](GLOSSARY.md)

- TECH-1　implementation_instruction → 
- TECH-2　workflow → 
- TECH-3　markdown → 

## 語意規則與探索

- RULE-1 · SRC-1　請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit，請重複這個輪迴直到你覺得不用再修正為止，然後最後產生一份報告書，其內容是說明你發生了什麼問題，你修正了甚麼 → CLAIM-1
- RULE-2 · SRC-1　請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit，請重複這個輪迴直到你覺得不用再修正為止，然後最後產生一份報告書，其內容是說明你發生了什麼問題，你修正了甚麼 → CLAIM-2
- RULE-3 · SRC-1　請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit，請重複這個輪迴直到你覺得不用再修正為止，然後最後產生一份報告書，其內容是說明你發生了什麼問題，你修正了甚麼 → CLAIM-3
- RULE-4 · SRC-1　請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit，請重複這個輪迴直到你覺得不用再修正為止，然後最後產生一份報告書，其內容是說明你發生了什麼問題，你修正了甚麼 → CLAIM-4
- RULE-5 · SRC-1　請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit，請重複這個輪迴直到你覺得不用再修正為止，然後最後產生一份報告書，其內容是說明你發生了什麼問題，你修正了甚麼 → CLAIM-5
- RULE-6 · SRC-1　請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit，請重複這個輪迴直到你覺得不用再修正為止，然後最後產生一份報告書，其內容是說明你發生了什麼問題，你修正了甚麼 → CLAIM-6
- RULE-7 · SRC-1　請幫我 $review-agent 這個專案，並透過 @skills/harness/ 來修正，最後Commit，請重複這個輪迴直到你覺得不用再修正為止，然後最後產生一份報告書，其內容是說明你發生了什麼問題，你修正了甚麼 → CLAIM-7

## 決議與回歸案例


## CLAIM-1　拒絕登錄

修正指令後附未經主管核准不能開工、尚未獲得批准等條件。禁止 把待核准視為已同意。

風險 critical　驗法 檢查整句及末段的限制

SRC-1 → REQ-1 → AC-1 → BE-1 → TASK-1

對應差異　CHANGE-33fde87d3d00a0fd3a9628b4, CHANGE-6f1c0740f7d29fa4cab59925, CHANGE-2f734349d331b9cb3e2156f9, CHANGE-9104726434cb8af90d578be8, CHANGE-7d6ce493f644ed0d2bb87005, CHANGE-5848343b7542fae6ea34e5f8, CHANGE-3fc59339e34318deb63c64ab

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-01 · TEST-1 · test_cli_review.CliReview.test_hold | 拒絕登錄 | app/skills/harness/tests/test_cli_review.py L32 | [PASS](evidence/9cbcd963959af91231ed649a4b32556b248748b71fa4f2a00dfc3763131bc903.json) |

- FAULT-1　[PASS](evidence/9cbcd963959af91231ed649a4b32556b248748b71fa4f2a00dfc3763131bc903.json)　skills/harness/scripts/intake.py → test_cli_review.CliReview.test_hold　預期失敗訊息「pending approval accepted」

## CLAIM-2　逐字保留明確開工原文

請依照這版計畫逐項實作或依照需求直接開始實作。禁止 誤拒原本可執行的指令。

風險 standard　驗法 比對有順序和動作的指示

SRC-1 → REQ-2 → AC-1 → BE-1 → TASK-1

對應差異　CHANGE-6f1c0740f7d29fa4cab59925, CHANGE-7d6ce493f644ed0d2bb87005, CHANGE-5848343b7542fae6ea34e5f8, CHANGE-3fc59339e34318deb63c64ab

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-02 · TEST-1 · test_cli_review.CliReview.test_qualified | 逐字保留明確開工原文 | app/skills/harness/tests/test_cli_review.py L37 | [PASS](evidence/9cbcd963959af91231ed649a4b32556b248748b71fa4f2a00dfc3763131bc903.json) |

## CLAIM-3　辨識明確修正並回傳完整原話

同一指令先審查專案，再透過 @skills/harness/ 來修正。禁止 只取修正片段而遺失前後文。

風險 critical　驗法 以 request.json 的原始文字辨識指令

SRC-1 → REQ-3 → AC-1 → BE-1 → TASK-1

對應差異　CHANGE-b550314e1d507930fd020ac6, CHANGE-b84353e373dabb047e1997bd, CHANGE-25434a9ecb540696c04aebcc, CHANGE-9104726434cb8af90d578be8, CHANGE-5848343b7542fae6ea34e5f8, CHANGE-3fc59339e34318deb63c64ab

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-03 · TEST-1 · test_cli_review.CliReview.test_review_and_fix | 辨識明確修正並回傳完整原話 | app/skills/harness/tests/test_cli_review.py L54 | [PASS](evidence/9cbcd963959af91231ed649a4b32556b248748b71fa4f2a00dfc3763131bc903.json) |

- FAULT-3　[PASS](evidence/9cbcd963959af91231ed649a4b32556b248748b71fa4f2a00dfc3763131bc903.json)　skills/harness/scripts/intake.py → test_cli_review.CliReview.test_review_and_fix　預期失敗訊息「review and repair request lost」

## CLAIM-4　受限原文不登錄，直接指令照常登錄

只有審查、規劃、問句、錯誤技能名稱，或引用的動詞。禁止 將示例或計畫誤作開工指示。

風險 standard　驗法 核對拒絕結果，再對照直接要求實作核准流程

SRC-1 → REQ-4 → AC-3 → BE-1 → TASK-1

對應差異　CHANGE-33fde87d3d00a0fd3a9628b4, CHANGE-b550314e1d507930fd020ac6, CHANGE-b84353e373dabb047e1997bd, CHANGE-2f734349d331b9cb3e2156f9, CHANGE-9104726434cb8af90d578be8, CHANGE-7d6ce493f644ed0d2bb87005, CHANGE-5848343b7542fae6ea34e5f8, CHANGE-3fc59339e34318deb63c64ab

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-04 · TEST-1 · test_cli_review.CliReview.test_limits | 受限原文不登錄，直接指令照常登錄 | app/skills/harness/tests/test_cli_review.py L69 | [PASS](evidence/9cbcd963959af91231ed649a4b32556b248748b71fa4f2a00dfc3763131bc903.json) |

## CLAIM-5　結束碼為零並顯示尚未發布計畫，略去完整差異表

新工作尚未發布計畫，同用 trace --compact --format markdown。禁止 先套用 JSON 篩選而造成 KeyError。

風險 critical　驗法 讀取結束碼、標題與待辦

SRC-1 → REQ-5 → AC-2 → BE-2, BE-3 → TASK-1

對應差異　CHANGE-e684f683d46e005a798bf627, CHANGE-52a14ace626dbaed83deb179, CHANGE-73a4f2ac595eefec78f1dbc3, CHANGE-d93c33ff6e903c8cb62a50a1, CHANGE-ce6d9e0f7c3f59e7a4f564e9, CHANGE-5848343b7542fae6ea34e5f8

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-05 · TEST-1 · test_cli_review.CliReview.test_markdown | 結束碼為零並顯示尚未發布計畫，略去完整差異表 | app/skills/harness/tests/test_cli_review.py L83 | [PASS](evidence/9cbcd963959af91231ed649a4b32556b248748b71fa4f2a00dfc3763131bc903.json) |

- FAULT-5　[PASS](evidence/9cbcd963959af91231ed649a4b32556b248748b71fa4f2a00dfc3763131bc903.json)　skills/harness/scripts/workflow.py → test_cli_review.CliReview.test_markdown　預期失敗訊息「compact markdown failed」

## CLAIM-6　保留代號、位置及前後兩段文字

trace --change CHANGE-1 及 --compact 同用。禁止 將指定的差異靜默刪去。

風險 standard　驗法 比對已核准顯示的單段資料與實際輸出

SRC-1 → REQ-6 → AC-2 → BE-2 → TASK-1

對應差異　CHANGE-d93c33ff6e903c8cb62a50a1, CHANGE-5848343b7542fae6ea34e5f8

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-06 · TEST-1 · test_cli_review.CliReview.test_change | 保留代號、位置及前後兩段文字 | app/skills/harness/tests/test_cli_review.py L95 | [PASS](evidence/9cbcd963959af91231ed649a4b32556b248748b71fa4f2a00dfc3763131bc903.json) |

## CLAIM-7　總數保留七，明細只列前五筆

查詢有七筆缺口的追溯摘要。禁止 一般摘要改為輸出全部差異。

風險 standard　驗法 比對摘要筆數與完整集合

SRC-1 → REQ-7 → AC-3 → BE-2 → TASK-1

對應差異　CHANGE-d93c33ff6e903c8cb62a50a1, CHANGE-5848343b7542fae6ea34e5f8

| 案例與測試 | 斷言或觀測 | 位置 | 實證 |
|---|---|---|
| CASE-07 · TEST-1 · test_cli_review.CliReview.test_summary | 總數保留七，明細只列前五筆 | app/skills/harness/tests/test_cli_review.py L103 | [PASS](evidence/9cbcd963959af91231ed649a4b32556b248748b71fa4f2a00dfc3763131bc903.json) |

## 差異反查

| 編號與位置 | 類別 | 依據 | 理由及影響 |
|---|---|---|---|
| CHANGE-800292c6caad0fb27b3237e4 · app/.github/workflows/harness-70.yml -[1, 1] +[1, 1] | technical | TASK-1 | GitHub 工作流程標題改用 7.0.7。 執行清單顯示新版驗證名稱。 |
| CHANGE-779fc8281b8d2a89506e0491 · app/README.md -[1, 1] +[1, 1] | technical | TASK-1 | 根 README 標題對應這次的修補版本。 讀者能辨認本地套件版本。 |
| CHANGE-a4283600a060599a4dc51595 · app/README.md -[5, 1] +[5, 1] | technical | TASK-1 | 同步三個下載連結和版號。 README 指向本輪建立的 VSIX、Skill 與範例。 |
| CHANGE-1a2adcad29106351eaa7198a · app/dist/SHA256SUMS.txt -[1, 61] +[1, 64] | technical | TASK-1 | 加入三個封裝的 SHA-256。 重算三檔後與清單逐一相符。首次基準用 CRLF，本版用 LF，因此差異覆蓋全檔。 |
| CHANGE-d87675c5a4d480a0bc990915 · app/dist/harness-example-7.0.7.zip -[1, 0] +[1, 0] | technical | TASK-1 | 新增 7.0.7 練習範例封裝。 30fde6a7 封裝共 152 條目，壓縮檔完整性檢查無錯，範例日誌含四組重開 PENDING 及詞彙待決。 |
| CHANGE-a1106686b38d3d1b481efd8f · app/dist/harness-skill-7.0.7.zip -[1, 0] +[1, 0] | technical | TASK-1 | 交付與產品快照相符的獨立 Skill。 fd5a8c25 內三支變動腳本及兩支新測試逐位元與工作樹相同。封裝實跑拒絕六句，重送明確指令僅寫一次。 |
| CHANGE-4ef11cbeb9ccda4c698557a2 · app/dist/harness-workflow-7.0.7.vsix -[1, 0] +[1, 0] | technical | TASK-1 | 附上 VS Code 擴充套件的本機 7.0.7 檔。 0758e179 內兩項測試、三支產品檔均與來源相同。正常主機日誌 ok，未受信任環境註冊命令數為 0。 |
| CHANGE-15b82838b17ebfc7fa2b8dae · app/docs/ci-gate-v7.0.yml -[39, 2] +[39, 2] | technical | TASK-1 | CI 範本將下載版號和預期摘要一併更新。 expected 與本機 Skill 完整 SHA-256 一致。遠端位置須待相應發行檔可用，未把本機驗證當成遠端已發布。 |
| CHANGE-a8d58d47642033bf09e72d87 · app/docs/replay-v7.0.json -[2, 1] +[2, 1] | technical | TASK-1 | 重播資料指定新的範例 ZIP。 本輪範例可按現行檔名讀取。 |
| CHANGE-49542b6253fd05117371f4d9 · app/skills/harness/SKILL.md -[6, 1] +[6, 1] | technical | TASK-1 | SKILL.md 的標題更新為 Harness 7.0.7。 使用者讀取操作指引時看見正確版號。 |
| CHANGE-413a562d99e19a056e138c3f · app/skills/harness/agents/openai.yaml -[2, 1] +[2, 1] | technical | TASK-1 | 同步 agents/openai.yaml 的 display_name。 技能選單與文件的版本一致。 |
| CHANGE-33fde87d3d00a0fd3a9628b4 · app/skills/harness/scripts/intake.py -[305, 0] +[305, 228] | behavior | TASK-1, CLAIM-1, CLAIM-4, BE-1 | 把角色、禁令、待決狀態、限定交付和完整受詞分開判定。 會員不能修改檔案可描述產品權限。對受話者的禁令則否決工作。受詞接受有副檔名的檔案並保留後接補測，後面的新限制仍獨立檢查。 |
| CHANGE-b550314e1d507930fd020ac6 · app/skills/harness/scripts/intake.py -[336, 2] +[564, 7] | behavior | TASK-1, CLAIM-3, CLAIM-4, BE-1 | 同一祈使句容許先審查，再透過短名或完整路徑要求修正。 實際委託不須裁掉審查開頭，只有審查或相近的錯誤技能名稱仍無法匹配。 |
| CHANGE-6f1c0740f7d29fa4cab59925 · app/skills/harness/scripts/intake.py -[339, 3] +[572, 4] | behavior | TASK-1, CLAIM-1, CLAIM-2, BE-1 | 參照語保留供再次查核，修飾語按次序分組。 需求直接開始與計畫逐項可連到實作。長空白後仍須有動作，補測含 4096 空格的拒絕案例。 |
| CHANGE-b84353e373dabb047e1997bd · app/skills/harness/scripts/intake.py -[353, 1] +[587, 1] | behavior | TASK-1, CLAIM-3, CLAIM-4, BE-1 | 沒有「來」的透過句也共用審查及技能路徑配對。 只有帶完整問題受詞且到句尾的修正可走此備援，不會從後接的計畫說明中取出動詞。 |
| CHANGE-25434a9ecb540696c04aebcc · app/skills/harness/scripts/intake.py -[360, 1] +[594, 1] | behavior | TASK-1, CLAIM-3, BE-1 | 使用技能路徑的請求可在動作前加「來」。 「請使用 @skills/harness/ 來修正問題」可由同一入口登錄。保留分隔符與明確命令限制。 |
| CHANGE-2f734349d331b9cb3e2156f9 · app/skills/harness/scripts/intake.py -[370, 1] +[604, 1] | behavior | TASK-1, CLAIM-1, CLAIM-4, BE-1 | 原先分開的核准詞改用共用清單，涵蓋簽核、許可與允許等用語。 問題前置句及等待條件使用同一詞義，避免僅因核准同義詞不同而放行。 |
| CHANGE-9104726434cb8af90d578be8 · app/skills/harness/scripts/intake.py -[384, 6] +[618, 15] | behavior | TASK-1, CLAIM-1, CLAIM-3, CLAIM-4, BE-1 | 在判斷動詞後段之外另行檢查被匹配的參照，行內引文或前置問題也按整句覆核。 待核准計畫不能被後續修正故障的受詞掩蓋。一般計畫、待辦清單及查詢未核准訂單則保留。 |
| CHANGE-7d6ce493f644ed0d2bb87005 · app/skills/harness/scripts/intake.py -[392, 2] +[635, 2] | behavior | TASK-1, CLAIM-1, CLAIM-2, CLAIM-4, BE-1 | 排除「先前確認」的歷史描述，並將不得所限制的動作交由上下文辨識。 已確認的需求可登錄，禁止開工與禁止修改程式仍能攔截，產品的退款限制不阻擋明確實作。 |
| CHANGE-e684f683d46e005a798bf627 · app/skills/harness/scripts/tracing.py -[229, 1] +[229, 1] | behavior | TASK-1, CLAIM-5, BE-3 | markdown 接受僅透過關鍵字指定的 compact。 顯示端可以選擇摘要，publish(work,report) 未帶此參數時仍會產生完整內容。 |
| CHANGE-52a14ace626dbaed83deb179 · app/skills/harness/scripts/tracing.py -[243, 1] +[243, 1] | behavior | TASK-1, CLAIM-5, BE-3 | 精簡模式略過逐組審查清單。 審查總結和排除理由仍顯示。僅完整模式逐組展開，沒有改寫任何審查收據。 |
| CHANGE-73a4f2ac595eefec78f1dbc3 · app/skills/harness/scripts/tracing.py -[251, 1] +[251, 8] | behavior | TASK-1, CLAIM-5, BE-3 | 從原始集合計算承諾、差異及待辦數量，再輸出前五項待辦及查看全文的方法。 未發布計畫可讀，沒有待辦也有提示。摘要在詳細表格前返回，完整輸出仍列出全部缺口。 |
| CHANGE-d93c33ff6e903c8cb62a50a1 · app/skills/harness/scripts/workflow.py -[210, 0] +[210, 4] | behavior | TASK-1, CLAIM-5, CLAIM-6, CLAIM-7, BE-2 | 分派後依 trace 格式或單段代號決定是否跳過通用 JSON 投影。 Markdown 可讀到統計來源，單段可讀到兩側文字。一般精簡 JSON 保留原五筆上限，其他命令沒有提前返回。 |
| CHANGE-ce6d9e0f7c3f59e7a4f564e9 · app/skills/harness/scripts/workflow.py -[843, 1] +[847, 1] | behavior | TASK-1, CLAIM-5, BE-2 | 在實際寫出 Markdown 的位置傳入 compact 引數。 主控台可只顯示摘要，--write 仍於前段執行完整發布。JSON 編碼及結束狀態處理無異動。 |
| CHANGE-5848343b7542fae6ea34e5f8 · app/skills/harness/tests/test_cli_review.py -[1, 0] +[1, 105] | test | TASK-1, CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4, CLAIM-5, CLAIM-6, CLAIM-7, CASE-01, CASE-02, CASE-03, CASE-04, CASE-05, CASE-06, CASE-07 | 七項具名回歸分別對應授權四例、輸出三例。 與首次紅燈指紋相同。Markdown 跑真實子程序，兩項 JSON 只替代查詢結果以隔離欄位投影，真實工作另經 trace_cli 核對。 |
| CHANGE-3fc59339e34318deb63c64ab · app/skills/harness/tests/test_instruction_context.py -[1, 0] +[1, 358] | test | TASK-1, CLAIM-1, CLAIM-2, CLAIM-3, CLAIM-4, CASE-01, CASE-02, CASE-03, CASE-04 | 除原七例外，補強歷次退回的角色、檔名、待核准參照、後續限制及辨識效能。 本次補測原先 116 次失敗，修正後 28 個測試全數成功。獨立於 TEST-1，不改原來預期或取代正式收據。 |
| CHANGE-370235da89030bc6a102cf6e · app/vscode-extension/README.md -[1, 1] +[1, 1] | technical | TASK-1 | 擴充套件說明標題同步 7.0.7。 套件頁能對照本次本機交付。 |
| CHANGE-940096021ef5f7c5d6bf29da · app/vscode-extension/package.json -[5, 1] +[5, 1] | technical | TASK-1 | 更新 package.json 的 version 以產生對應 VSIX。 主機測試回報擴充套件 7.0.7，可與 0758e179 封裝交叉核對。 |
