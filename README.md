# Harness v3

輸入文字或多份本機需求檔，讓 `$harness` 沿現有程式碼查到畫面、API 與資料表。先從原始需求獨立推導驗收案例，再核對三層設計、執行模型、變異測試與審查。

**下載 3.2.0**　[VSIX](dist/harness-workflow-3.2.0.vsix) · [獨立 Skill](dist/harness-skill-3.2.0.zip) · [SHA-256](dist/SHA256SUMS.txt) · [驗證紀錄](docs/verification-v3.2.md)

**3.1.0 歷史版本**　[VSIX](dist/harness-workflow-3.1.0.vsix) · [獨立 Skill](dist/harness-skill-3.1.0.zip) · [驗證紀錄](docs/verification-v3.1.md)

**3.0.0 歷史版本**　[VSIX](dist/harness-workflow-3.0.0.vsix) · [獨立 Skill](dist/harness-skill-3.0.0.zip) · [完整會員範例](dist/harness-example-3.0.0.zip) · [驗證紀錄](docs/verification-v3.md)

| 會員資料維護範例 | 開發者可以查到的資訊 |
|---|---|
| [開發計畫](docs/example-v3/PLAN.md) | 原文出處、範圍、任務順序、測試證據及審查 |
| [前端](docs/example-v3/FRONTEND.md) | 元件、欄位、互動狀態、API 串接與錯誤處理 |
| [後端](docs/example-v3/BACKEND.md) | 輸入輸出、處理器、權限、交易及錯誤碼 |
| [資料表](docs/example-v3/DB-TABLES.md) | 欄位異動、約束、索引、資料遷移及復原 |
| [情境 JSON](docs/example-v3/scenarios.json) · [Gherkin](docs/example-v3/scenarios.feature) | 每筆案例的輸入、期望、風險與對應設計 |

## 開始使用

### 3.2 審查、預檢、續接與交付

| 需要做的事 | 使用方式 |
|---|---|
| 核對審查證據 | `review-template <id>` 列出待審 ID、來源與未結缺陷。審查者逐項提供判斷與引文，沿用原缺陷編號記錄修正和結案依據。[審查格式](skills/harness/references/workflow.md#審查輸入) |
| 提早查出環境問題 | `preflight <id>` 分開列出規劃、實作和驗收的阻擋項。用 `--task TASK-1 --path src/File.cs` 預查修改範圍 |
| 恢復進度或修訂規格 | `status <id> --brief` 查看決議和下一步。`--explain` 列出失效原因及受影響編號，`revision-template <id>` 整理待修訂項目 |
| 交付前核對進度 | `summary <id>` 只計入當前版本的有效驗收證據。詳見[預檢、續接與交付](skills/harness/references/diagnostics.md) |

### 開工與驗收

預設交付經審查的計畫。即使所有需求問題已答覆，仍要有使用者明確的實作指示才能開工。新版本會把指示與審查版本一起保存，`status` 顯示 `target` 及 `can_begin`。

Git 子目錄依所屬版本庫的忽略規則建立快照。開工後需要擴大範圍時，先用 `workflow.py replan <id>` [預覽差異](skills/harness/references/workflow.md)，逐檔確認並發布新版重審。v2、v3 自動驗收依 [CASE 測試報告](skills/harness/references/product-results.md)逐項比對實際的 TRX、unittest 或 JSON 結果。既有工作升級前保留原工具和證據，舊版的測試總數無法代替新版的逐例紀錄。

安裝後在目標專案的 Codex 對話輸入以下內容，或用 VS Code 側欄的「建立工作」貼上文字、多選文件並預覽，再複製接續指令給 Codex。

> $harness 依照「會員需求.docx」和「編輯畫面.html」規劃會員資料維護。顯示名稱上限改為 100 字，未授權時保留原值。請查現有程式碼、驗證需求與三層設計，先交付開發文件。

支援 TXT、Markdown、DOCX、文字型 PDF 與靜態 HTML。若表單和 API 支援 100 字，資料表只有 50 字，工具會列出 51 字反例。三份文件即使有相同錯誤，也要和獨立建立的驗收規則比對。未異動的層會說明沿用或不適用的理由。工具使用本機結構證據，不直接連接資料庫。詳見 [v3 契約與輸入限制](skills/harness/references/contract-v3.md)。

安裝至練習目錄後執行下列指令可以重跑內建範例。先檢閱範例命令與模型。新建範例在審查前維持 PENDING。

~~~sh
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py member-example member-demo
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py preflight member-demo
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py baseline member-demo
python -I -B -X utf8 .agents/skills/harness/scripts/bootstrap.py docs/specs/member-demo
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py plan member-demo
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py status member-demo --brief
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py summary member-demo
~~~

工具更新會使舊驗證指紋失效。既有工作可用原版本接續。若要用 3.2 接續相同格式的已開工工作，先備份原資料，依[重新規劃流程](skills/harness/references/workflow.md)重驗並重審。保留歷史審查檔案，新送審的 `coverage` 須採用逐項判斷及引文，舊版未結缺陷需補處置紀錄。從 v1 或 v2 切換至 v3 格式時另開代號，保留舊工作。

## 歷史版本 v2

在開工前用可執行算例確認需求。先核對原話與舊版證據，再以 Z3、Hypothesis、CrossHair 驗證模型，實跑合理的錯誤版本，檢查固定案例能否辨認偏差。最後從同一份驗收帳產生[開發計畫](docs/example-v2/PLAN.md)、[情境 JSON](docs/example-v2/scenarios.json)與 [Gherkin](docs/example-v2/scenarios.feature)。詳見 [v2 契約與升級](skills/harness/references/contract-v2.md)及[本版驗證紀錄](docs/verification-v2.md)。

下載 [VSIX](dist/harness-workflow-2.0.0.vsix)、[獨立 Skill](dist/harness-skill-2.0.0.zip)、[完整範例](dist/harness-example-2.0.0.zip)及 [SHA-256](dist/SHA256SUMS.txt)。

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

規劃期間若需要你補資料或做決定，`$harness` 會在對話中摘要說明，並在 `docs/specs/<工作代號>/FOLLOW-UP.md` 提供可分次填寫的[清單](skills/harness/assets/follow-up.md)。你可以交回檔案，也可以像下面這樣按編號回覆。必要事項答齊後，Agent 會一起修訂、重驗並重審計畫。

> $harness 接續 order-retry，A-01 的紀錄已放在 evidence/retry.txt，Q-01 選 A。

詳見[交接與版本](skills/harness/references/workflow.md)、[雙向對帳](skills/harness/references/double-entry.md)、[驗證引擎](skills/harness/references/verification.md)和[Python 安裝](skills/harness/references/installation.md)。若全域已裝同類技能，明確指定 `$harness`。未授權的共用檔、既有安裝或產品程式不會因啟動擴充套件而改動。

## 重跑測試及打包

在此專案根目錄準備驗證環境，再以該環境執行測試。其他平台將 Python 路徑換成 `.verify-requirements/.venv/bin/python`。

~~~sh
python -I -B skills/harness/scripts/bootstrap.py --setup-only
.verify-requirements/.venv/Scripts/python.exe -I -B -X utf8 -m unittest discover -s skills/harness/tests -v
node --test vscode-extension/test/runner.test.js vscode-extension/test/commands.test.js
python -B -X utf8 vscode-extension/build.py
python -B -X utf8 vscode-extension/test/smoke.py
~~~

打包需 Node.js、npm 及 @vscode/vsce 3.6.2。可用 VSCE_JS 指定本機已安裝的 vsce 入口。打包程式重新建立暫存目錄，逐檔比對封裝內容，再輸出 VSIX、獨立 Skill ZIP 及 SHA-256。測試樣本和版本紀錄僅供對照，不能當成其他專案的驗收證據。

命令整合測試會在空白專案安裝驗證套件。實機測試使用獨立 VS Code 設定檔和合成工作區。需要評估自然語言觸發時，可在已登入的 Codex CLI 環境執行 `python -B -X utf8 tests/activation.py`，這會送出合成測試提示並使用模型額度。

在空白練習專案使用「建立兩倉調撥範例」可重新驗證 v2。既有 [v1 計畫](docs/example/PLAN.md)與[歷史驗證紀錄](docs/verification-report.md)保留供對照。
