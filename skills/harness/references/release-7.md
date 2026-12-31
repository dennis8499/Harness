# Harness 7.0 操作順序與證據

以下省略 `python -I -B -X utf8 .agents/skills/harness/scripts/`。命令在目標專案執行。工作位於 `.harness/specs/<id>/`。先看 `workflow.py status <id> --compact`。6.x 原件留在原工具，升級時另建代號重驗。遇到版本失效，先查 `status <id> --explain`。

## 先驗證需求，再規劃

1. 用 [init 或 preview](layers.md) 讀取原話與需求書。補充需求用 `workflow.py supplement <id> --request-file update.md` 或 `--request-stdin`。保留先前快照與決議，補齊新段落的 `source_map`，回到需求探索。附件與補充不授權開工。產品已改過時先看[重規劃](workflow.md)，不要重設首次基準。
2. 執行 `explore`、`glossary`，先查程式與舊版基準。依[確認單](questioning.md)只問有影響的未決規則及新增或變更的業務用語。核定同版業務清單可整批回答。技術名稱自行登錄。確定 `language.state=READY`。
3. 依[雙向對帳](double-entry.md)分別寫出需求帳與驗收帳。從原話追查規則與承諾，從獨立手算、決議或實證推回每個驗收的依據。保留原始輸入、完整操作次序、預期結果及禁止的副作用。已有產品先取得[現況基準](workflow.md)。在 `plan.json` 列出 `authors`，包括所有計畫撰寫者及實作者的真實識別。
4. 執行 `bootstrap.py .harness/specs/<id>`。Python 依序核對帳本、Z3、Hypothesis、CrossHair、變異測試與固定算例。每個可建模案例的實際輸入及結果必須與本版期望相符。看到 `VERIFIED_CASES` 後，核對 `verification/scenarios.json` 的 `model`、`verification/scenarios.feature` 的每一步、標籤、型別和副作用。另列的待觀測案例不計入模型通過。尚無架構時整體可為 `UNVERIFIED` 且退出碼 2，先查缺口，這時不能宣稱計畫通過。失敗後殘留的舊檔不算本次成果。
5. 按案例補齊 C1 系統情境、C2 容器、C3 元件及[前端、後端、資料表契約](architecture.md)，明列不適用理由。規劃任務、測試及斷言，執行 `preflight`、重跑 bootstrap，再執行 `plan`。工具比較本版驗證情境與計畫情境，只允許綁定資訊及版本標頭有所差異。交付 `PLAN.md`、三層文件、`GLOSSARY.md`、`scenarios.json` 及 `scenarios.feature`。規則改變時重新走探索、核定和驗證。

## 兩次獨立審查

計畫和實作各派一位未參與撰寫或修改產品的獨立 Review Agent。由宿主建立全新唯讀審查工作，提供原話、版本、模型、測試、實際輸出與待審範圍，請審查者先獨立推導，再查 `review-template <id>`。不可代寫審查者的判斷。缺少獨立結果時只交草稿，不送 PASS。

- 根據範本 `policy` 查宿主可用模型及推理強度。計畫重視需求推理及架構，實作重視程式與測試，需看畫面時選擇能讀圖的模型。一般計畫建議 medium，實作 high。涉及高風險承諾、修錯、多庫或動態相依時建議 xhigh。依實際能力挑選並寫明原因。
- 計畫、實作及分組審查的 `delegation.effort` 可記錄 `low`、`medium`、`high`、`xhigh` 或 `max`。例如獨立審查者使用 GPT-6 Luna MAX 時，填 `model="gpt-6-luna"` 和 `effort="max"`。繼承設定且已知實際強度時也照實填寫。不能只憑主代理的設定推定審查者用了 MAX。
- 每次及每批均用 `mode=independent`，保留 `delegation.stage` 與 `subject`，填入宿主派工識別 `dispatch_id`、`agent_id`（同 `by`）、`rationale`。能指定時用 `selection=selected` 和實際 `model`、`effort`。若宿主無法指定，仍要派獨立 Agent，用 `selection=host_default`，模型可填 `host_default`，強度未揭露填 `unknown`，在 `limitation` 說明限制。CLI 核對紀錄、作者與版本，模型啟動及身分查證由宿主負責。
- 依[審查格式](workflow.md#審查輸入)提交 `review-plan`，再按[本版交付規則](release-8.md#逐階段查驗)重跑及交付。首次開工須等交付後的新指示。`begin` 成功後，`preflight <id> --task TASK-1 --path src/File.cs` 的 `can_edit` 須為 true。
- 實作階段核對每個 C4 程式位置、直接相依、實際差異及舊測試保護。從未分組的範本取得 `case_review`，即使[分批覆核](group-review.md)也要提交完整逐例結果。保留每個 CASE 的 `digest` 及 `result`，在 `judgment` 說明 Gherkin 的條件、步驟、預期與禁止事項如何對應本版具名測試與讀值，未實測的說明原因。執行 `review-implementation`。修改產品後重取同版證據，重做實作審查。

## 用專案的測試框架保存紅綠燈

`case_tests` 對應同庫的具名測試。詳見[報告契約](product-results.md)及[範例計畫](../assets/example-plan.json)。每個自動檢查依自己的案例選擇下列流程，先跑完所有初始測試再改產品。

| 行為 | 改產品前 | 改產品後 |
|---|---|---|
| 新行為或重現錯誤 | `test <id> --only TEST-1 --stage red` | `--stage green` 後執行完整 `test <id> --stage final` |
| 已符合的行為、純重構 | `test <id> --only TEST-1 --stage baseline` | 完整 `test <id> --stage final` |
| 同一檢查混合兩種 | 用 red。每個目標案例命中預設失敗，所有保留案例通過 | green 及 final 均須通過 |

- 在 `assertions` 填入可定位的 `path`、`quote`、測試名與可辨認的 `failure` 訊息。重複引文可加 `method` 限定所在方法。啟動失敗、測試跳過、他例例外或錯誤訊息不同都不算紅燈。TRX 使用 Microsoft.Testing.Platform 時設 `runner=mtp` 並使用 `--report-trx`。
- 既有行為列入該檢查的 `existing_cases`，保留行為 `role=preserve` 自動計入。不能豁免 `reproduce` 或全新產品。初始測試與開工前盤點的 `workflow.py baseline` 用途不同，兩者都保留。
- 新介面若需要可執行骨架，在計畫審查前用 `red_scaffolds` 登錄全新設計檔的 `repo`、`path`、`sha256`，讓審查者確認只有骨架。開工後按原位元組建立。不得改壞既有產品或放寬斷言。
- 改完跑 `preflight <id> --evidence`，一次查找定位問題。green 和 final 必須對應同一產品快照及最初測試檔。重構後重跑適用的 green 和 final。重規劃只沿用可核對的原始紅燈或基準，規則、模型、開工基準或測試改變時不可冒用。

## 未驗證項與結案

同一份 Gherkin 中保留所有情境。先把可驗證規則獨立建模並自動測試。只有確實依賴真人、實機畫面或外部服務的部分才另拆人工 AC。以下片段加在已有來源、條件、預期及風險的人工 AC 上。

~~~json
{
  "case_id": "CASE-UI",
  "manual": "在現場終端確認調撥後兩倉數字均完整顯示",
  "after_implementation": true,
  "exclusion": {"category": "ui", "reason": "測試環境沒有該型號終端機"}
}
~~~

`category` 限 `human`、`ui`、`external`。為此 AC 與 CASE 設一個獨立的 `kind=human` 檢查，Gherkin 可見 `@manual @pending @ui` 及理由。已有失敗觀測就須同版重驗，不能改名略過。只有 `after_implementation` 而無 `exclusion` 的人工項仍須補證。本機缺測、實際失敗、C4 或獨立審查欠缺仍會阻擋交付。

`gate --target verify` 檢查技術證據。驗收用 `accept`，回顧後以 `gate <id> --target complete`、`summary <id>` 及 `trace <id> --write` 核對交付。提交前可加 `--staged` 檢查各 Git 產品目錄的未暫存、未追蹤及衝突檔案。特殊索引旗標如 `assume-unchanged`、`skip-worktree` 也會阻擋放行。這個選項不會修改暫存區。

當必要證據齊備，尚有明列項時，保留 `PASS_WITH_EXCLUSIONS`、退出碼 0、`message` 和 `exclusions`。照實顯示「可驗證範圍通過，另有 N 項未驗證」，逐項附 CASE、檢查方式和原因。沒有排除項且通過才回報全部通過。
