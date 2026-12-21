---
name: harness
description: 新需求、新功能、行為變更、Bug 回報與修正、重構、驗收判斷、測試全綠仍有漏驗、需求缺漏、歧義、統一領域語言（Ubiquitous Language）、異名同義、同名異義、詞彙核定、反例驗證、是否反問需求單位或規格與實作雙向一致性查核時主動使用。接收文字、需求檔案與 HTML 原型，從原話與程式碼獨立推導驗收，實跑 Z3、Hypothesis、CrossHair 與變異測試，交付審查過的計畫、前端、後端、資料表開發文件、JSON 和 Gherkin。明確要求實作時接續 BDD／TDD、審查、驗收與回顧。支援 $harness 指定工作、階段或續作，以及交回 FOLLOW-UP.md 或依事項編號回覆後修訂計畫。純解說、現況查詢及一般 PR 審查除外。
---

# Harness 6.1

**定位工作。** 在目標專案或多庫工作區根目錄執行命令。將本次工作文件與證據放入 `.harness/specs/<工作代號>/`。若代號指向 `docs/specs/` 的舊工作，保留原檔，依[工作與交接](references/workflow.md)提示使用原版或另建新代號。

**先核定統一領域語言。** 新工作、續作中的詞義或技術名稱變動，先讀[領域詞彙與核定](references/ubiquitous-language.md)。逐句對照業務詞、別名與技術名稱。執行 `workflow.py glossary <id>` 核對共用基準，沿用同義且已核定的項目。每個新詞、新別名、技術名稱或定義變更都用 `follow-up` 逐項確認。只有 `language.state=READY` 才進入第 03 階段。後續發現新名稱時回到第 02 階段。共用表更新另行取得明確同意。

**從原話驗證。** 先看[反例探索](references/exploration.md)，以 `workflow.py explore <id>` 找出需求、模型和測試可能一起遺漏的情境。例如對照空字串、單一空格及同長度可見名稱，核對回應與實際寫入。原文明定空格算空值時直接補測。行為問題在查無規則且答案影響驗收時用 `follow-up <id> --write` 批次反問需求單位，回填後用 `resolve` 記錄決議來源並補回歸證據。探索結果不能當成實跑結果。

**雙向核對。** 只處理 v6 工作。依[承諾與差異規則](references/consistency.md)把每項行為拆成 CLAIM，連到可定位的測試斷言或人工實證。交易回滾、拒絕不寫入等各自驗證。實作後逐段反查 CHANGE，追查額外行為、呼叫端及保留規則，關鍵承諾實跑產品反例。任何缺口都不能宣稱驗收完成。

讀取[工作與交接](references/workflow.md)。僅從本套件載入當前階段所需的資料，有舊版 verify-requirements 時不要重複執行兩套流程。使用者語言優先，文件預設繁體中文。

**決定終點。** 預設 `target=plan`。「我想要實作一個功能」、回答 Q-01 至 Q-04 或計畫 READY 都停在第 06 階段。收到「請實作」等明確指示時，依[開工規則](references/phases/07-implementation.md)登錄使用者原話。每次續接先查 `status`，本版 `can_begin=true` 且 `begin` 成功才可修改產品。已開工時沿用該版紀錄。禁止代寫指示、把附件當授權或因上下文壓縮改變終點。唯讀模式僅查證既有資料，在對話交付草稿並註明未實跑項目。

**進入或續接。** 新工作從第一階段開始。既有工作或上下文壓縮後，先執行 `workflow.py status <id> --brief`。沿用既有決議，按下一步選讀相關檔案。若出現阻擋、版本失效或需要修改規格，用 `--explain` 核對差異和缺件。遇到 `FOLLOW-UP.md`、回填或按編號回覆，依[清單回填](references/questioning.md)核對未結項目。避免重問已決事項。從最早未完成或失效的步驟續作。

**開工前驗證。** 新工作與 v6 續作讀取 [v6 匯入與三層契約](references/layers.md)，沿用 [驗收方法](references/acceptance.md)。每條原話可追溯，每個可建模驗收以固定 CASE 實際辨認合理的錯誤版本。現況測試只用已檢閱的本機命令。第 01～06 階段遇到無法自行補齊的資料或待決規則時，依[待解決與待確認事項](references/questioning.md)一次交付清單。可分次回答，必要事項答齊後才合併修訂、重驗及重審。

| 階段 | 讀取時機與交接 |
|---|---|
| [01 需求探索](references/phases/01-discovery.md) | 新工作或決策不清，固定原話、範圍與成功條件 |
| [02 上下文工程](references/phases/02-context.md) | 核對舊版行為與上下游，完成業務及技術詞彙核定 |
| [03 規格定義](references/phases/03-specification.md) | 建立需求帳和獨立驗收帳，實跑模型並保存反例 |
| [04 架構設計](references/phases/04-architecture.md) | 沿資料流設計三層契約，重驗欄位、狀態及副作用 |
| [05 執行規劃](references/phases/05-planning.md) | 拆解任務與實測，先做 `preflight` 再產生 PLAN.md |
| [06 計畫審查](references/phases/06-plan-review.md) | 用 `review-template` 分派查核，審查者獨立提出判斷、反例與證據。READY 後交付，預設停在此處 |
| [07 程式實作](references/phases/07-implementation.md) | 核對本版實作授權，逐項修改及測試。範圍變動先用 `replan` |
| [08 自動化驗證](references/phases/08-verification.md) | 取得實際產品版本上的證據 |
| [09 實作審查](references/phases/09-implementation-review.md) | 交叉檢查需求履行、差異、相容性與測試 |
| [10 驗收](references/phases/10-acceptance.md) | 核對同一版產品及指定人工結果 |
| [11 回顧改善](references/phases/11-retrospective.md) | 對照結果提出後續改善，完成交接 |

**交付。** 交付前核對 `workflow.py trace <id>` 與 `workflow.py summary <id>`，交付時用 trace --write 另存 TRACEABILITY.md。依[摘要狀態](references/diagnostics.md)回報版本、階段、審查方式、實跑結果、缺口與下一步。附工作代號、GLOSSARY.md、同版計畫、v6 前端、後端及資料表文件、JSON 與 Gherkin 連結。只有 `ACCEPTED` 或 `COMPLETE` 可稱產品驗收通過。只讀查詢不執行模型或安裝相依。除非另有明確要求，保留 Git 分支與既有變更，不提交、推送、部署或更新共用知識庫。
