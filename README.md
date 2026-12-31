# Harness 8.0.2 候選版

## 選擇入口

| 要做的事 | 使用方式 |
|---|---|
| 從需求、Bug 或重構規劃到驗收 | `$harness` 先交付第 06 階段計畫。收到對本版的新指示才實作。 |
| 檢查既有程式的商業邏輯，重現差異或續跑驗證 | `$verify-code-logic`。只看報告可加「只診斷」。 |
| 製作或修改離線 HTML 簡報 | [html-presentation-design](skills/html-presentation-design/SKILL.md) 含播放器範本及導覽指南。 |
| 一般 PR 審查或純解說 | 直接說明要檢查或解釋的內容。 |

產品技能原始碼在 `skills/`，要在目標專案使用時才安裝。本庫 `.agents/skills/` 中的 `writing-for-agents` 用來撰寫指引，`skill-optimizer` 用來比較修訂效果。兩者不隨 Harness 安裝。

[8.0.2 技能盤點與驗證](docs/verification-v8.0.2.md)列出第 06 階段的指令對照、測試用 MCP、封裝結果與尚未驗證的項目。

## 想檢查現有專案的邏輯？

在這份原始碼的根目錄執行一次，把路徑換成你的專案。已有新版技能可直接開新對話。

```powershell
python -I -B -X utf8 skills/verify-code-logic/scripts/install.py --target "<專案根目錄>"
```

在目標專案開啟 Codex 新對話，貼上 `$verify-code-logic 請幫我驗證這個專案的邏輯`。預設檢查全案，修改前會分批請你核准。只想看問題就加上「只診斷」。

[上手與完整範例](docs/verify-code-logic.md) · [2.3.12 候選包](dist/verify-code-logic-2.3.12.zip) · [SHA-256](dist/verify-code-logic-2.3.12.sha256) · [歷史驗收報告](docs/verify-code-logic-benchmark/README.md) · [獨立驗證與重跑方式](benchmarks/verify_code_logic/README.md)

## 使用 Harness 規劃與開發

在 Codex 輸入 `$harness 幫我修正會員名稱無法儲存的問題`。**本庫新版原始碼的所有新需求都會先停在第 06 階段**，交付經獨立審查與重跑驗證的開發計畫書，產品尚未修改。交付後另行回覆「請開始實作」或 `$harness apply` 才會開工。需求或修改範圍改變時，再交付新版計畫並等待新指示。

用 `$harness status` 查進度、`$harness plan` 規劃、`$harness explore` 釐清、`$harness continue` 續作或 `$harness verify` 重驗。「好」「繼續」和 `continue` 都不新增授權。

閱讀[8.0 使用與查驗](skills/harness/references/release-8.md)、[8.0.0 初次驗收紀錄](docs/verification-v8.0.md)及 [8.0.1 修正與重驗](docs/harness-8.0.1-recheck.md)。下載本機產出的 8.0.2 候選版 [Skill](dist/harness-skill-8.0.2.zip)、[VSIX](dist/harness-workflow-8.0.2.vsix) 或[隔離練習](dist/harness-example-8.0.2.zip)。新工作使用 8.0 證據規則，保留第 7 版需求帳格式。舊工作不補造證據。

[8.0.0 補充驗收紀錄](docs/verification-v8.0-local.md)保留當時的宿主審查、Windows 與 Linux 同版重跑、Codex 隔離情境和查驗指令。8.0.1 的結果另列於[逐項重驗報告](docs/harness-8.0.1-recheck.md)。

## 舊版需求驗證與回歸測試

[舊版 `verify-requirements`](legacy/verify-requirements/SKILL.md) 保留給歷史案例重跑與新舊版比較。新工作請使用 [Harness](skills/harness/SKILL.md)。下列 PowerShell 指令可從儲存庫根目錄執行舊版完整測試。

~~~powershell
$ready = python -I -B -X utf8 legacy/verify-requirements/scripts/bootstrap.py --setup-only
if ($LASTEXITCODE -ne 0 -or $ready -notmatch '^READY (.+)$') { throw '舊版驗證環境未就緒' }
& ($ready.Substring(6)) -I -B -X utf8 -m unittest discover -s legacy/verify-requirements/tests -v
~~~

歷史驗證紀錄保留當時的路徑。在目前版本重跑舊指令時，將 `verify-requirements/scripts/` 改為 `legacy/verify-requirements/scripts/`。`.verify-requirements/` 是本機工作目錄，位置不變。

## 7.0 系列歷史說明

從使用者原話與需求書探索規則，核定業務詞彙並雙向對帳。先用實跑的驗證案例產生 Gherkin，再從 C1 系統情境、C2 容器追到 C3 元件。計畫通過驗證與審查後，收到開工指示才進入實作。實作審查將 C4 程式位置、直接相依、變更與同版測試收據寫入追溯報告。

**下載 7.0.7**　[VSIX](dist/harness-workflow-7.0.7.vsix) · [獨立 Skill](dist/harness-skill-7.0.7.zip) · [五組練習與參考實作](dist/harness-example-7.0.7.zip) · [SHA-256](dist/SHA256SUMS.txt) · [7.0.2 驗證紀錄](docs/verification-v7.0.2.md)

[情境與架構規格](skills/harness/references/architecture.md) · [會員改名導讀](docs/architecture-example.md) · [完整計畫](docs/example-v7.0/PLAN.md) · [C4 追溯報告](docs/example-v7.0/TRACEABILITY.md)

**功能地圖與評估**　[功能地圖與瀏覽器畫面](docs/p2/examples/map.md) · [兩組實測比較](docs/p2/evaluation/results.md) · [重跑與計分方式](docs/p2/README.md)。評估工具與試驗資料留在原始碼和文件中。

## 7.0 改了什麼

- **支援 MAX 審查**　計畫、實作及分組審查可記錄 `delegation.effort="max"`，適用於明確選擇模型及繼承設定。主代理與審查者各自記錄設定。查看 [Luna MAX 與 Astra MAX 的盲測結果](docs/model-quality-v7.0/README.md) 或 [互動比較](docs/model-quality-v7.0/index.html)。
- **先驗證，再規劃**　以 Python、Z3、Hypothesis、CrossHair 及變異測試核對可建模行為。未完成 C1～C3 前就能查看 `verification/scenarios.feature`。Gherkin 保留完整步驟、禁止事項與待實測原因。新增需求可用 `supplement` 續接。
- **計畫與實作分別獨立審查**　由宿主依任務與風險選擇可用模型和推理強度，記錄實際派工及限制。缺審只交草稿。實作審查逐例比對 Gherkin、具名測試、實際觀測和 C4。
- **保存先失敗再通過的證據**　新行為和修錯須以指定斷言失敗後通過。既有行為和純重構保留改前基準。最終回歸綁定產品及測試版本。提交前可用 `gate <id> --target complete --staged` 檢查暫存區。
- **清楚列出未驗證項**　同一份情境中只可另列依賴真人、實機畫面或外部服務的觀測。其餘通過後顯示「可驗證範圍通過，另有 N 項未驗證」。已知失敗、漏測、缺審或 C4 缺漏仍會阻擋交付。

[7.0 操作順序與資料格式](skills/harness/references/release-7.md) · [五份紀錄的 85 個案例](docs/replay-cases-v7.0.json) · [6.5 歷史驗證紀錄](docs/verification-v6.5.md)

## 怎麼使用 7.0

說「幫我產生計畫書」就會以第 06 階段審查通過為終點。Agent 依據現有資料補齊可處理的缺件，只有需要決策或無法取得必要證據才請你介入。業務詞和別名可一次確認，技術名稱由 Agent 查證。既有核定項目在內容不變時沿用。詳見[規劃續作與 UAT 對照](skills/harness/references/planning-recovery.md)。

使用本庫新版原始碼時，「請幫我透過 @harness 來修正登入問題」會先產生計畫書。交付後可回覆「請依計畫實作」。問句、暫緩要求和附件中的範例不會授權開工。

7.0 使用 v7 計畫與需求帳。6.x 工作保留原件，請用原版續作，或另建工作重驗。匯入時 SQL 與 XLSX 僅供工作區參考，系統記錄檔案版本，內容另由 Agent 核對。

| 要判斷的事 | 在專案根目錄使用 workflow.py | 如何讀結果 |
|---|---|---|
| 接續後該做什麼 | `status <id> --compact` | 先讀當前階段、待答題和決議。已回答待補證據的題目由 Agent 繼續處理 |
| 哪一列或哪個欄位有問題 | `doctor <id> --compact` | 依處理人和代碼歸類，`doctor <id> --item UAT-050` 查具體原因 |
| 如何建立初始對照 | `scaffold <id> --write` | 另存 SCAFFOLD.json。對照原文後再把有證據的內容合併到正式輸入 |
| 這次修改會碰到哪些舊缺陷 | `guard <id>` | 列出凍結的規則、來源、綁定與缺漏。共用採獨立預覽和同意 |
| 產品宣告或直接相依有沒有違規 | `lint <id>` | 未登錄 API、DTO 或禁止匯入會阻擋成功路徑。動態項目需逐項佐證 |
| 本機交付檢查是否通過 | `gate <id> --target complete` | 可選 plan、verify、accept、complete。只在結束碼 0、JSON 身分與 PASS 或 PASS_WITH_EXCLUSIONS 一致時放行，後者須列出未驗證項 |

[操作與資料格式](skills/harness/references/guards.md) · [其他專案可選用的 GitHub Actions 範例](docs/ci-gate-v7.0.yml) · [6.2 回歸規則計畫](docs/plan-v6.2.md) · [6.2 驗收紀錄](docs/acceptance-v6.2.md)

下載練習包後，可先在 `notification` 查看 `notification-demo` 工作。`sample/` 裡的舊程式會多通知一次，`solutions/notification` 提供修正。通知記錄器與 SQLite 都只在記憶體內運作。若工作用到 C#，先於專案執行 `python -I -B -X utf8 .agents/skills/harness/scripts/bootstrap.py --setup-csharp`。查驗舊收據不需要安裝解析器。

## 7.0 的工作目錄

安裝後，在專案根目錄執行下列命令，開啟 `.harness/specs/order-retry/` 即可查看這件工作。VS Code 側欄使用同一個目錄。新工作使用 v7 格式，保存回歸規則快照、代表情境與架構資料。

~~~sh
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py init order-retry --kind bugfix --title "重送後訂單重複"
~~~

| 專案內的位置 | 內容 | Git 預設 |
|---|---|---|
| `.harness/specs/<工作代號>/` | 原話、確認單、計畫、三層設計、情境、驗證證據及審查歷程 | 可追蹤 |
| `.harness/ubiquitous-language.json` | 取得獨立同意後發布的共用詞彙表 | 可追蹤 |
| `.harness/guards.json` | 另行同意後共用的回歸規則及發布歷程 | 可追蹤 |
| `.harness/backups/`、`.harness/cache/` | 更新 Skill 前保存的舊安裝及驗證暫存資料 | 忽略 |

首次建立工作或備份時，Harness 會在 `.harness/.gitignore` 排除備份、快取、回歸規則鎖檔與詞彙鎖檔，保留專案根目錄的 Git 設定。產品快照排除 `.harness/`。Skill 仍安裝在 `.agents/skills/harness/`，Python 環境和開工原始碼快取留在專案外。

在專案根目錄執行 `python -I -B -X utf8 .agents/skills/harness/scripts/maintenance.py` 可[預覽儲存用量與清理清單](skills/harness/references/maintenance.md)。所有工作證據和開工原始碼均保留。首次安裝 `uv` 時，兩套啟動程式都依[鎖定檔](skills/harness/scripts/uv-bootstrap.lock)核對下載內容。維護者可參閱[更新與複核步驟](docs/security-review-follow-up.md)。

**升級前保留舊版工具與證據。** 7.0 可唯讀辨識 `.harness/specs` 內的 v6 工作，不沿用舊版通過狀態。並用舊版時請分開工作區。

## 統一領域語言（Ubiquitous Language）

用 `$harness` 啟動工作。`FOLLOW-UP.md` 列出新增或變動的業務詞和別名，技術對照另列。按題號選 A 核定或 B 退回，也能依[整批核定格式](skills/harness/references/questioning.md)確認已展示的整份業務清單。未變動的核定可沿用。

`workflow.py glossary <id>` 顯示詞彙表和待共用的異動。完成盤點且 `language.state=READY` 後才能驗證規格。共用更新需要另行同意，既有工作保存當時的快照。後續設計引入新路徑、DTO 或欄位時，由 Agent 更新對照並重驗。程式能核對登錄關係及部分靜態宣告，語意和漏列項目由 Agent 和審查者逐項查證。

解壓縮範例後，開啟 `language` 資料夾即可練習逐項核定。先看[四題確認單](docs/language-demo-v7.0.md)，比較會員管理與帳務中「顯示名稱」的意義。

[操作與資料格式](skills/harness/references/ubiquitous-language.md) · [會員詞彙表](docs/example-v7.0/GLOSSARY.md) · [完整核定與沿用演練](docs/verification-v6.2.md)

## 從原話到可重現的驗收

| 步驟 | 操作與證據 |
|---|---|
| 詞彙核定 | 保存來源引文、限界上下文、標準詞、別名與技術對應。業務詞與別名由使用者確認，後續使用同一份工作快照。 |
| 逐句核對 | 將原話片段連至 RULE 和 CLAIM，記下成立條件、必須發生與禁止發生的結果。審查者獨立找出模型與測試可能共同遺漏的情境。 |
| 探索反例 | `explore` 依原話與欄位契約產生候選情境。將 PROBE 連至固定 CASE 和控制組，執行現況、模型、變異及產品測試，分開保留原始值與模型觀測。 |
| 反問需求單位 | `follow-up --write` 把待補證據 A 和待決行為 Q 分開，列出重現方式、實測或模擬、選項、建議及影響。支援部分回答與相依題。 |
| 決議回歸 | `resolve` 記錄回答原文及版本。DEC 綁定核定輸入、預期及辨認錯誤的案例。關鍵承諾再核對產品反例。重新驗證與審查後另需明確實作授權。 |

[探索方法與限制](skills/harness/references/exploration.md) · [填答格式與版本](skills/harness/references/questioning.md) · [會員驗收帳](skills/harness/assets/member/ledger.json) · [交易重送範例題](skills/harness/assets/retry/ledger.json)

要直接比較空格在原始處理器和參考實作的差異，可先看[逐筆實測](docs/replay-v7.0.json)，或在本專案執行 `python -I -B -X utf8 tests/replay_examples.py`。只需 Python 標準函式庫與範例 ZIP。

在空白專案安裝後可先練習重送。以下命令建立待決草稿並產生確認單。期初 5 件，入庫 3 件後重送同一交易，可能得到 8 件或 11 件。清單中的建議不會自動成為答案。

```sh
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py retry-example retry-demo
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py explore retry-demo
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py follow-up retry-demo --write
```

在對話中按編號作答，或填寫 `.harness/specs/retry-demo/FOLLOW-UP.md`。由 Agent 核對原話及同版問題，再用 `workflow.py resolve retry-demo --file reply.json` 登錄。若回覆已寫入、決議與回歸證據仍待補齊，這一步會回傳 `BLOCKED` 和結束碼 2。先核對輸出的 `answers`、`gaps` 和新版清單，避免重送同一份回答。可下載的練習包已有合成決議，請使用另一個代號體驗提問流程。

## 工作流程

單一 `$harness` 入口串接需求探索、上下文工程、規格、架構、執行計畫、計畫審查、實作、自動化驗證、實作審查、驗收與回顧。原始碼在 [skills/harness](skills/harness/SKILL.md)。VS Code 使用方式見[擴充套件說明](vscode-extension/README.md)。

## 安裝與啟動

可用 VSIX 側欄安裝，或從本專案根目錄執行以下指令。目標為單一專案根目錄或涵蓋有關 Repo 的共同工作區。直接使用獨立 ZIP 時先解壓。

~~~sh
python -I -B -X utf8 skills/harness/scripts/install.py --target "<專案根目錄>" --check
python -I -B -X utf8 skills/harness/scripts/install.py --target "<專案根目錄>"
~~~

從目標專案開始新的 Codex 對話。範例請求如下。

- `$harness 請規劃訂單取消功能，已出貨的訂單不接受取消。`
- `$harness 重送時會建立兩筆資料，請先找到重現案例並交付修正計畫。`
- `$harness 重構匯出流程，保持 CSV 的欄位順序與日期語義。`
- `$harness 依照 order-retry 已通過審查的計畫實作，完成驗證與回顧。`

規劃期間若需要你補資料或做決定，`$harness` 會在對話中摘要說明，並在 `.harness/specs/<工作代號>/FOLLOW-UP.md` 提供可分次填寫的[清單](skills/harness/assets/follow-up.md)。你可以交回檔案，也可以像下面這樣按編號回覆。必要事項答齊後，Agent 會一起修訂、重驗並重審計畫。

> $harness 接續 order-retry，A-01 的紀錄已放在 evidence/retry.txt，Q-01 選 A。

詳見[交接與版本](skills/harness/references/workflow.md)、[雙向對帳](skills/harness/references/double-entry.md)、[驗證引擎](skills/harness/references/verification.md)和[Python 安裝](skills/harness/references/installation.md)。若全域已裝同類技能，明確指定 `$harness`。未授權的共用檔、既有安裝或產品程式不會因啟動擴充套件而改動。

## 如何判斷規格與實作吻合

[兩個全綠仍被擋下的演練](docs/verification-v6.2.md)涵蓋跳過回滾斷言，以及在已核准檔案內多出未審查的通知。兩者的一般測試都通過 36 項。

| 方向 | 工具檢查 | 審查者判斷 |
|---|---|---|
| 規格 → 實作 | 從來源、REQ、AC、CLAIM 對應到設計、任務、CASE、具名測試或逐案人工觀測。關鍵承諾在暫存副本引入錯誤，確認指定測試因預期斷言失敗 | 從原始需求獨立重建預期，核對斷言能否分辨正誤、風險分類、保留行為與例外 |
| 實作 → 規格 | 從首次開工內容計算每段 CHANGE，核對新增、修改、移除與測試的任務路徑和依據，二進位檔按整檔核對 | 追查受影響的呼叫端、舊行為與額外副作用。多發了一則未核准的通知，即使所有測試通過也要擋下 |
| 交付 | 將收據、審查與驗收綁在同一版本。變更後重新核對並列出缺件 | 計畫與實作均需獨立審查，缺審只交草稿 |

[雙向一致性規則](skills/harness/references/consistency.md)說明資料格式與實作限制。工具無法自行判定所有程式語意。測試與反例會真的執行專案命令。暫存副本不隔離系統或網路，請先確認命令可信且不連到正式服務。開工時優先使用內容相符的 Git 物件，必要的非 Git 或未提交文字只在本機快取核准範圍，請先排除機敏資料。

**[會員範例追溯報告](docs/example-v7.0/TRACEABILITY.md)**　這是隔離測試中的完整交付樣本。產品測試及反例實跑，授權與審查使用合成紀錄。例外回滾有獨立的 CLAIM-6、CASE-13、SQLite 觸發器測試與 FAULT-6。可下載的練習專案停在計畫待審，另附參考實作。

| 會員資料維護範例 | 開發者可以查到的資訊 |
|---|---|
| [領域詞彙](docs/example-v7.0/GLOSSARY.md) | 三個業務概念及一項別名的合成核定，另含六項技術對照 |
| [開發計畫](docs/example-v7.0/PLAN.md) | 代表情境、C1～C3、原文出處、範圍、任務順序與測試證據 |
| [前端](docs/example-v7.0/FRONTEND.md) | 元件、欄位、互動狀態、API 串接與錯誤處理 |
| [後端](docs/example-v7.0/BACKEND.md) | 輸入輸出、處理器、權限、交易及錯誤碼 |
| [資料表](docs/example-v7.0/DB-TABLES.md) | 欄位異動、約束、索引、資料遷移及復原 |
| [情境 JSON](docs/example-v7.0/scenarios.json) · [Gherkin](docs/example-v7.0/scenarios.feature) | 每筆案例的輸入、期望、風險與對應設計 |

## 開始使用

### 7.0 審查、預檢、續接與交付

| 需要做的事 | 使用方式 |
|---|---|
| 核對審查證據 | `review-template <id> --groups` 依情境列出清單。`review-save` 保存已審批次，`review-check` 查缺漏。沿用原缺陷編號記錄修正和結案依據。[審查格式](skills/harness/references/workflow.md#審查輸入) |
| 提早查出環境問題 | `preflight <id>` 分開列出規劃、實作和驗收的阻擋項。用 `--task TASK-1 --path src/File.cs` 預查修改範圍 |
| 恢復進度或修訂規格 | `status <id> --brief` 查看決議和下一步。`--explain` 列出失效原因及受影響編號，`revision-template <id>` 整理待修訂項目 |
| 交付前核對進度 | `summary <id>` 只計入當前版本的有效驗收證據。詳見[預檢、續接與交付](skills/harness/references/diagnostics.md) |

### 開工與驗收

首次開工須先交付經審查的計畫，再取得使用者對本版的明確實作回覆。指示與審查版本一起保存，`status` 顯示 `target` 及 `can_begin`。已開工且範圍不變的技術修訂可沿用原授權。

Git 子目錄依所屬版本庫的忽略規則建立快照。開工後需要擴大範圍時，先用 `workflow.py replan <id>` [預覽差異](skills/harness/references/workflow.md)，逐檔確認並發布新版重審。v7 自動驗收依 [CASE 測試報告](skills/harness/references/product-results.md)逐項比對實際的 TRX、unittest 或 JSON 結果。既有工作升級前保留原工具和證據，舊版的測試總數無法代替新版的逐例紀錄。

安裝後在目標專案的 Codex 對話輸入以下內容，或用 VS Code 側欄的「建立工作」貼上文字、多選文件並預覽，再複製接續指令給 Codex。

> $harness 依照「會員需求.docx」和「編輯畫面.html」規劃會員資料維護。顯示名稱上限改為 100 字，未授權時保留原值。請查現有程式碼、驗證需求與三層設計，先交付開發文件。

支援 TXT、Markdown、DOCX、文字型 PDF 與靜態 HTML。若表單和 API 支援 100 字，資料表只有 50 字，工具會列出 51 字反例。三份文件即使有相同錯誤，也要和獨立建立的驗收規則比對。未異動的層會說明沿用或不適用的理由。工具使用本機結構證據，不直接連接資料庫。詳見 [v7 契約與輸入限制](skills/harness/references/layers.md)。

安裝至練習目錄後執行下列指令可以重跑內建範例。先檢閱範例命令與模型。新建範例在審查前維持 PENDING。

~~~sh
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py member-example member-demo
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py glossary member-demo
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py preflight member-demo
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py baseline member-demo
python -I -B -X utf8 .agents/skills/harness/scripts/bootstrap.py .harness/specs/member-demo
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py plan member-demo
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py status member-demo --brief
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py trace member-demo --write
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py summary member-demo
~~~

## 重跑測試及打包

本專案的驗收只採計自動化測試與可查證的 AI 驗證。[2.3.12 候選版驗證](docs/verification-v8.0.2.md)說明 Docker 副本與暫停通知的修正。[2.3.11 對話修正與重驗](docs/verify-code-logic-2.3.11.md)及 [2.3.10 AI 補驗報告](docs/dual-verification-ai.md)保留各自的歷史結果。

在新版工作區重算[原四階段離線報告](docs/dual-verification.md)時，以下指令會核對封存包的雜湊，在暫存目錄使用 2.3.10 的讀取程式及技能，不會啟動模型。

~~~sh
python -I -B -X utf8 tests/dual_verification/replay_2310.py offline
python -I -B -X utf8 tests/dual_verification/replay_2310.py test
~~~

下載[新版離線查驗包](docs/dual-verification-offline-v2.zip)或[原始實驗的歷史查驗包](docs/dual-verification-offline.zip)。兩份封包使用同一批原始觀測，各自包含對應的評分程式、報告及查驗指令。請分別解壓並依包內的 `START-HERE.md` 操作。

[本機試點](tests/verification-pilot.md)可自動核對讀值、配對異常及故障副本。[GitHub Actions 範本](docs/ci-gate-v8.0.yml)供其他專案自行採用，本儲存庫只在本機測試範本。

提交前可在根目錄執行以下檢查。第一行檢查 Git 暫存區，移除 `--staged` 可檢查工作樹的追蹤檔案。封裝核對直接讀取現有發行檔，請保留 `--check` 以免重建獨立 ZIP。

~~~sh
python -I -B -X utf8 tests/check_reference_paths.py --staged
python -I -B -X utf8 tests/test_release_integrity.py -v
python -I -B -X utf8 tests/verify_release.py
python -I -B -X utf8 tests/verify_code_logic/package_skill.py --check
~~~

在獨立的發行工作區根目錄準備驗證環境，再使用 `READY` 顯示的使用者環境直譯器執行測試。以下為 PowerShell 範例，其他平台可直接使用 `READY` 顯示的路徑。

~~~powershell
$ready = python -I -B skills/harness/scripts/bootstrap.py --setup-only
if ($LASTEXITCODE -ne 0) { throw '環境準備失敗' }
$python = $ready.Substring(6)
python -I -B -X utf8 skills/harness/scripts/bootstrap.py --setup-csharp
if ($LASTEXITCODE -ne 0) { throw 'C# 解析器準備失敗' }
& $python -I -B -X utf8 -m unittest discover -s skills/harness/tests -v
if ($LASTEXITCODE -ne 0) { throw '核心測試失敗' }
python -I -B -X utf8 tests/test_skill_dialogue.py -v
if ($LASTEXITCODE -ne 0) { throw '對話測試失敗' }
python -I -B -X utf8 tests/model_quality/test_quality.py -v
if ($LASTEXITCODE -ne 0) { throw 'MAX 盲測證據離線核對失敗' }
node --test vscode-extension/test/runner.test.js vscode-extension/test/commands.test.js
if ($LASTEXITCODE -ne 0) { throw '命令整合測試失敗' }
python -B -X utf8 vscode-extension/build.py
if ($LASTEXITCODE -ne 0) { throw '打包失敗' }
& $python -I -B -X utf8 vscode-extension/test/smoke.py
if ($LASTEXITCODE -ne 0) { throw 'VSIX 測試失敗' }
& $python -I -B -X utf8 vscode-extension/test/smoke.py --restricted
if ($LASTEXITCODE -ne 0) { throw 'VSIX 未信任工作區測試失敗' }
& $python -I -B -X utf8 tests/release_examples.py
if ($LASTEXITCODE -ne 0) { throw '練習打包失敗' }
$templateResult = Join-Path $env:TEMP ("harness-template-" + [guid]::NewGuid().ToString("N") + ".json")
& $python -I -B -X utf8 tests/v8/ci_probe.py --out $templateResult
if ($LASTEXITCODE -ne 0) { throw '本機範本測試失敗' }
python -I -B -X utf8 tests/replay_review65.py
if ($LASTEXITCODE -ne 0) { throw '覆核比對失敗' }
python -I -B -X utf8 tests/verify_release.py
if ($LASTEXITCODE -ne 0) { throw '發行核對失敗' }
~~~

打包需 Node.js、npm 及 @vscode/vsce 3.6.2。可用 VSCE_JS 指定本機已安裝的 vsce 入口。[7.0.0 實測紀錄](docs/evidence-v7.0.json)對應原版封裝，重建後的檔案時間和摘要可能不同。CI 範例固定核對對應版本的 Skill ZIP 摘要，公開下載網址需等同版 GitHub Release 上線後才可使用。自行打包時，請在測試副本改用新 ZIP 的 SHA-256。打包程式重新建立暫存目錄，逐檔比對封裝內容，再輸出 VSIX、獨立 Skill ZIP 及 SHA-256。測試樣本和版本紀錄僅供對照，不能當成其他專案的驗收證據。

命令整合測試會在空白專案安裝驗證套件。實機測試使用獨立 VS Code 設定檔和合成工作區。比較三個模型在無 Skill、6.4 與 6.5 的情境判斷，可執行 `python -I -B -X utf8 tests/benchmark_planning_recovery.py --live`。這項選用評測會消耗九次模型呼叫，只送出合成題目和對應的入口文字。需要評估自然語言觸發時，可在已登入的 Codex CLI 環境執行 `python -B -X utf8 tests/activation.py`，這會送出合成測試提示並使用模型額度。

## 歷史版本

**6.5.0 歷史版本**　[VSIX](dist/harness-workflow-6.5.0.vsix) · [獨立 Skill](dist/harness-skill-6.5.0.zip) · [練習](dist/harness-example-6.5.0.zip) · [驗證紀錄](docs/verification-v6.5.md)

**6.4.0 歷史版本**　[VSIX](dist/harness-workflow-6.4.0.vsix) · [獨立 Skill](dist/harness-skill-6.4.0.zip) · [五組練習與參考實作](dist/harness-example-6.4.0.zip) · [SHA-256](dist/SHA256SUMS.txt) · [驗證紀錄](docs/verification-v6.4.md)

**6.3.0 歷史版本**　[VSIX](dist/harness-workflow-6.3.0.vsix) · [獨立 Skill](dist/harness-skill-6.3.0.zip) · [五組練習與參考實作](dist/harness-example-6.3.0.zip) · [SHA-256](dist/SHA256SUMS.txt) · [驗證紀錄](docs/verification-v6.3.md)

**6.2.1 歷史版本**　[VSIX](dist/harness-workflow-6.2.1.vsix) · [獨立 Skill](dist/harness-skill-6.2.1.zip) · [五組練習與參考實作](dist/harness-example-6.2.1.zip) · [SHA-256](dist/SHA256SUMS.txt) · [驗證紀錄](docs/verification-v6.2.1.md)

**6.1.0 歷史版本**　[VSIX](dist/harness-workflow-6.1.0.vsix) · [獨立 Skill](dist/harness-skill-6.1.0.zip) · [四組練習](dist/harness-example-6.1.0.zip) · [驗證紀錄](docs/verification-v6.1.md)

**6.0.0 歷史版本**　[VSIX](dist/harness-workflow-6.0.0.vsix) · [獨立 Skill](dist/harness-skill-6.0.0.zip) · [詞彙、會員、調撥與重送範例](dist/harness-example-6.0.0.zip) · [驗證紀錄](docs/verification-v6.md)

**5.0.0 歷史版本**　[VSIX](dist/harness-workflow-5.0.0.vsix) · [獨立 Skill](dist/harness-skill-5.0.0.zip) · [會員、調撥與重送範例](dist/harness-example-5.0.0.zip) · [驗證紀錄](docs/verification-v5.md)

**4.0.0 歷史版本**　[VSIX](dist/harness-workflow-4.0.0.vsix) · [獨立 Skill](dist/harness-skill-4.0.0.zip) · [會員與兩倉範例](dist/harness-example-4.0.0.zip) · [SHA-256](dist/SHA256SUMS.txt) · [驗證紀錄](docs/verification-v4.md)

**3.2.0 歷史版本**　[VSIX](dist/harness-workflow-3.2.0.vsix) · [獨立 Skill](dist/harness-skill-3.2.0.zip) · [SHA-256](dist/SHA256SUMS.txt) · [驗證紀錄](docs/verification-v3.2.md)

**3.1.0 歷史版本**　[VSIX](dist/harness-workflow-3.1.0.vsix) · [獨立 Skill](dist/harness-skill-3.1.0.zip) · [驗證紀錄](docs/verification-v3.1.md)

**3.0.0 歷史版本**　[VSIX](dist/harness-workflow-3.0.0.vsix) · [獨立 Skill](dist/harness-skill-3.0.0.zip) · [完整會員範例](dist/harness-example-3.0.0.zip) · [驗證紀錄](docs/verification-v3.md)

## 歷史版本 v2

在開工前用可執行算例確認需求。先核對原話與舊版證據，再以 Z3、Hypothesis、CrossHair 驗證模型，實跑合理的錯誤版本，檢查固定案例能否辨認偏差。最後從同一份驗收帳產生[開發計畫](docs/example-v2/PLAN.md)、[情境 JSON](docs/example-v2/scenarios.json)與 [Gherkin](docs/example-v2/scenarios.feature)。詳見[本版驗證紀錄](docs/verification-v2.md)。

下載 [VSIX](dist/harness-workflow-2.0.0.vsix)、[獨立 Skill](dist/harness-skill-2.0.0.zip)、[完整範例](dist/harness-example-2.0.0.zip)及 [SHA-256](dist/SHA256SUMS.txt)。
