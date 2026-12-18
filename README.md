# Harness 4.0

用 `$harness` 把需求拆成可逐項核對的行為承諾。規劃時，每個承諾要有驗法。驗收時，每個承諾都要有這一版的證據，每一段變更也都要能說明用途及影響。

**下載 4.0.0**　[VSIX](dist/harness-workflow-4.0.0.vsix) · [獨立 Skill](dist/harness-skill-4.0.0.zip) · [會員與兩倉範例](dist/harness-example-4.0.0.zip) · [SHA-256](dist/SHA256SUMS.txt) · [驗證紀錄](docs/verification-v4.md)

**不相容更新。** 4.0 僅接受第四版工作。已用 3.2 或更早版本開工的專案請保留原工具與工作目錄，用原版續作。若要改用 4.0，請在另一個工作區安裝新版，以新代號重建、審查與重新驗收。舊收據不轉入新版。

## 如何判斷規格與實作吻合

[兩個全綠仍被擋下的演練](docs/verification-v4.md#一般測試全過時的兩個反例)涵蓋跳過回滾斷言，以及在已核准檔案內多出未審查的通知。兩者的一般測試都通過 24 項。

| 方向 | 工具檢查 | 審查者判斷 |
|---|---|---|
| 規格 → 實作 | 從來源、REQ、AC、CLAIM 對應到設計、任務、CASE、具名測試或逐案人工觀測。關鍵承諾在暫存副本引入錯誤，確認指定測試因預期斷言失敗 | 從原始需求獨立重建預期，核對斷言能否分辨正誤、風險分類、保留行為與例外 |
| 實作 → 規格 | 從首次開工內容計算每段 CHANGE，核對新增、修改、移除與測試的任務路徑和依據，二進位檔按整檔核對 | 追查受影響的呼叫端、舊行為與額外副作用。多發了一則未核准的通知，即使所有測試通過也要擋下 |
| 交付 | 將收據、審查與驗收綁在同一版本。變更後重新核對並列出缺件 | 優先獨立審查，無法取得時記錄自審原因，證據要求相同 |

[雙向一致性規則](skills/harness/references/consistency.md)說明資料格式與實作限制。工具無法自行判定所有程式語意。測試與反例會真的執行專案命令。暫存副本不隔離系統或網路，請先確認命令可信且不連到正式服務。開工時優先使用內容相符的 Git 物件，必要的非 Git 或未提交文字只在本機快取核准範圍，請先排除機敏資料。

**[會員範例追溯報告](docs/example-v4/TRACEABILITY.md)**　這是隔離測試中的完整交付樣本。產品測試及反例實跑，授權與審查使用合成紀錄。例外回滾有獨立的 CLAIM-6、CASE-13、SQLite 觸發器測試與 FAULT-6。可下載的練習專案停在計畫待審，另附參考實作。

| 會員資料維護範例 | 開發者可以查到的資訊 |
|---|---|
| [開發計畫](docs/example-v4/PLAN.md) | 原文出處、範圍、任務順序、測試證據及審查 |
| [前端](docs/example-v4/FRONTEND.md) | 元件、欄位、互動狀態、API 串接與錯誤處理 |
| [後端](docs/example-v4/BACKEND.md) | 輸入輸出、處理器、權限、交易及錯誤碼 |
| [資料表](docs/example-v4/DB-TABLES.md) | 欄位異動、約束、索引、資料遷移及復原 |
| [情境 JSON](docs/example-v4/scenarios.json) · [Gherkin](docs/example-v4/scenarios.feature) | 每筆案例的輸入、期望、風險與對應設計 |

## 開始使用

### 4.0 審查、預檢、續接與交付

| 需要做的事 | 使用方式 |
|---|---|
| 核對審查證據 | `review-template <id>` 列出待審 ID、來源與未結缺陷。審查者逐項提供判斷與引文，沿用原缺陷編號記錄修正和結案依據。[審查格式](skills/harness/references/workflow.md#審查輸入) |
| 提早查出環境問題 | `preflight <id>` 分開列出規劃、實作和驗收的阻擋項。用 `--task TASK-1 --path src/File.cs` 預查修改範圍 |
| 恢復進度或修訂規格 | `status <id> --brief` 查看決議和下一步。`--explain` 列出失效原因及受影響編號，`revision-template <id>` 整理待修訂項目 |
| 交付前核對進度 | `summary <id>` 只計入當前版本的有效驗收證據。詳見[預檢、續接與交付](skills/harness/references/diagnostics.md) |

### 開工與驗收

預設交付經審查的計畫。即使所有需求問題已答覆，仍要有使用者明確的實作指示才能開工。新版本會把指示與審查版本一起保存，`status` 顯示 `target` 及 `can_begin`。

Git 子目錄依所屬版本庫的忽略規則建立快照。開工後需要擴大範圍時，先用 `workflow.py replan <id>` [預覽差異](skills/harness/references/workflow.md)，逐檔確認並發布新版重審。v4 自動驗收依 [CASE 測試報告](skills/harness/references/product-results.md)逐項比對實際的 TRX、unittest 或 JSON 結果。既有工作升級前保留原工具和證據，舊版的測試總數無法代替新版的逐例紀錄。

安裝後在目標專案的 Codex 對話輸入以下內容，或用 VS Code 側欄的「建立工作」貼上文字、多選文件並預覽，再複製接續指令給 Codex。

> $harness 依照「會員需求.docx」和「編輯畫面.html」規劃會員資料維護。顯示名稱上限改為 100 字，未授權時保留原值。請查現有程式碼、驗證需求與三層設計，先交付開發文件。

支援 TXT、Markdown、DOCX、文字型 PDF 與靜態 HTML。若表單和 API 支援 100 字，資料表只有 50 字，工具會列出 51 字反例。三份文件即使有相同錯誤，也要和獨立建立的驗收規則比對。未異動的層會說明沿用或不適用的理由。工具使用本機結構證據，不直接連接資料庫。詳見 [v4 契約與輸入限制](skills/harness/references/layers.md)。

安裝至練習目錄後執行下列指令可以重跑內建範例。先檢閱範例命令與模型。新建範例在審查前維持 PENDING。

~~~sh
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py member-example member-demo
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py preflight member-demo
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py baseline member-demo
python -I -B -X utf8 .agents/skills/harness/scripts/bootstrap.py docs/specs/member-demo
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py plan member-demo
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py status member-demo --brief
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py trace member-demo --write
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py summary member-demo
~~~

## 歷史版本

**3.2.0 歷史版本**　[VSIX](dist/harness-workflow-3.2.0.vsix) · [獨立 Skill](dist/harness-skill-3.2.0.zip) · [SHA-256](dist/SHA256SUMS.txt) · [驗證紀錄](docs/verification-v3.2.md)

**3.1.0 歷史版本**　[VSIX](dist/harness-workflow-3.1.0.vsix) · [獨立 Skill](dist/harness-skill-3.1.0.zip) · [驗證紀錄](docs/verification-v3.1.md)

**3.0.0 歷史版本**　[VSIX](dist/harness-workflow-3.0.0.vsix) · [獨立 Skill](dist/harness-skill-3.0.0.zip) · [完整會員範例](dist/harness-example-3.0.0.zip) · [驗證紀錄](docs/verification-v3.md)

## 歷史版本 v2

在開工前用可執行算例確認需求。先核對原話與舊版證據，再以 Z3、Hypothesis、CrossHair 驗證模型，實跑合理的錯誤版本，檢查固定案例能否辨認偏差。最後從同一份驗收帳產生[開發計畫](docs/example-v2/PLAN.md)、[情境 JSON](docs/example-v2/scenarios.json)與 [Gherkin](docs/example-v2/scenarios.feature)。詳見[本版驗證紀錄](docs/verification-v2.md)。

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
.verify-requirements/.venv/Scripts/python.exe -I -B -X utf8 tests/release_examples.py
python -I -B -X utf8 tests/verify_release.py
~~~

打包需 Node.js、npm 及 @vscode/vsce 3.6.2。可用 VSCE_JS 指定本機已安裝的 vsce 入口。打包程式重新建立暫存目錄，逐檔比對封裝內容，再輸出 VSIX、獨立 Skill ZIP 及 SHA-256。測試樣本和版本紀錄僅供對照，不能當成其他專案的驗收證據。

命令整合測試會在空白專案安裝驗證套件。實機測試使用獨立 VS Code 設定檔和合成工作區。需要評估自然語言觸發時，可在已登入的 Codex CLI 環境執行 `python -B -X utf8 tests/activation.py`，這會送出合成測試提示並使用模型額度。

在空白練習專案使用「建立兩倉調撥範例」可重新驗證 v4。既有 [v1 計畫](docs/example/PLAN.md)與[歷史驗證紀錄](docs/verification-report.md)保留供對照。
