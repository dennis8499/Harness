# Harness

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

可檢視[經獨立審查的兩倉調撥示例](docs/example/PLAN.md)。這份資料是隔離測試的歷史結果，在其他專案請透過「建立兩倉調撥範例」重新驗證。
