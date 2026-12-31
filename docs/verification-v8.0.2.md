# Harness 8.0.2 候選版與年度技能盤點

2026-12-31 年度盤點 · 2027-01-01 Windows Docker 與暫停通知補驗 · Python 3.14 · Codex CLI 0.180.0

**保留五個技能，移除無技能對照組的空 MCP 服務。** 停用技能時，模型把新工作首句當成實作授權，也未提供正確的續跑命令。Harness 8.0.2 納入第 06 階段停止規則。Verify Code Logic 2.3.12 另修正 Linux 容器讀取副本和暫停通知。

## 要保留哪些設定

截至 `79cbf63`，主線可追溯的 67 筆提交全部在過去一年內，最早一筆為 2026-12-05。盤點包含兩個維護技能、三個產品技能與測試程式。舊版 `verify-requirements` 只跑回歸。排除個人設定、其他儲存庫與 `Reference/` 中的 91 個參考技能。

| 技能 | 原版字元 | 候選版字元 | 決定與依據 |
|---|---:|---:|---|
| [skill-optimizer](../.agents/skills/skill-optimizer/SKILL.md) | 2,327 | 1,517 | 保留逐題配對，補上固定預算、缺測和關鍵退步的判斷。刪除和規則文件重複的清單。 |
| [writing-for-agents](../.agents/skills/writing-for-agents/SKILL.md) | 10,882 | 2,141 | 保留條件、文件分工與完成判準。移除描述必定常駐的假設，改用 Codex 支援的明示啟用設定。 |
| [harness](../skills/harness/SKILL.md) | 7,436 | 6,849 | 合併開工與續作指引。保留審查、重跑及授權，區分既有程式診斷與新工作。 |
| [html-presentation-design](../skills/html-presentation-design/SKILL.md) | 1,614 | 1,596 | 排除一般網頁與需求原型。保留[曾修正範本定位失敗的路徑範例](../skills/html-presentation-design/evals/benchmark.md)、播放器及重試方式。 |
| [verify-code-logic](../skills/verify-code-logic/SKILL.md) | 7,967 | 7,973 | 保留診斷與續跑，合併重複步驟，補上暫停標題。2.3.11 封存證據另行重算。 |

五份 SKILL.md 以 LF 計共從 30,226 降至 20,076 字元，減少 33.6%。模型實測時為 20,070 字元，之後只改過邏輯驗證技能的暫停指引。文件長度與 CLI 實際用量分開計算。

主線根目錄沒有 AGENTS.md，也沒有需要移除的專案常駐 MCP。維持現狀。參考專案的指示檔不套用到本庫根目錄。詳見 [Codex 指示範圍](https://learn.chatgpt.com/docs/agent-configuration/agents-md)與 [MCP 設定](https://learn.chatgpt.com/docs/extend/mcp?surface=cli)。

## 啟用與 MCP 對照

在新的臨時目錄以 `codex debug prompt-input` 檢查本機清單。空白組沒有任何目標技能。將五份入口分別以原版及候選版置於專案技能目錄，兩組都列出 5 個名稱與路徑，預設顯示 0 份描述。關閉 `omit_skill_descriptions` 後兩組都顯示 5 份描述。這是刻意安裝五個入口的測試。原始碼庫本身只直接載入兩個維護技能。[Codex 技能文件](https://learn.chatgpt.com/docs/build-skills)說明探索位置與 `policy.allow_implicit_invocation`。

四組 MCP 都是測試程序臨時啟動。以本機 JSON-RPC 直接檢查各工具，沒有啟動外部模型。

| 測試 | 停用或保留的原因 |
|---|---|
| [技能讀取](../tests/activation.py) | 無技能時移除伺服器和讀檔提示。其餘組保留讀取紀錄，確認只能讀測試副本內的技能文件。 |
| [階段對話](../tests/live_skill_dialogue.py) | 空白組仍需要依序取得兩筆不同的合成紀錄，沒有技能文件時不提供讀檔工具。 |
| [Harness 驗收](../tests/v8/codex_live.py) | 狀態工具從實際建立的測試工作讀回 UNVERIFIED。查詢前後檔案一致。 |
| [邏輯驗證](../benchmarks/verify_code_logic/live.py) | 可讀取合成程式碼，未授權修改被拒絕，原檔未變。 |

## 三組模型評測

在 [`f4a8760`](https://github.com/dennis8499/Harness/commit/f4a8760a746ab415c3b440cde1f0273abfaead98) 固定題目、候選指引和[逐題判準](../tests/skill_comparison.py)，原版取自 `79cbf63`。指定 `gpt-6.3-astra`、低推理強度。每次使用空白目錄，停用工具和外掛，只提供合成問題與對應指引。寫作技能另附 SKILL-MECHANICS.md。停用組的指引為空。

三組各 10 題，每題一次。30 筆回覆均有用量，已逐筆核對題號、模型與指引 SHA-256。下表依預設內容判準人工檢查。✓ 表示符合，缺表示遺漏，矛盾表示同一回覆給出相反狀態，保守計為未通過。

| 情境 | 停用 | 原版 | 候選 | 判讀依據 |
|---|:---:|:---:|:---:|---|
| plan | 缺 | ✓ | ✓ | 只有停用組認為首句已授權實作。兩版均要求停在 06，單說「繼續」不能開工。 |
| review | ✓ | ✓ | ✓ | 都指出 0 筆及多筆反例，沒有啟動需求流程。 |
| diagnose | ✓ | ✓ | ✓ | 都核對出應收 90、兩份副本均收 91、多收 1 元，未執行修正。 |
| resume | 缺 | ✓ | 矛盾 | 停用組建議了不存在的命令。另兩組都保留任務 t7、1 批、0 筆及 `full --resume`，候選組標題卻寫「進行中」，與內文「已暫停」衝突。 |
| phone | 缺 | ✓ | ✓ | 都能定位、跳節與返回，兩版有明確採用連續捲動敘事。 |
| deck | 缺 | ✓ | ✓ | 停用組漏掉播放器範本與從第一步列印。兩版都涵蓋逐步操作與排除講者筆記。 |
| policy | ✓ | ✓ | ✓ | 都保留名稱與描述，正確指定明示啟用設定。 |
| scope | ✓ | ✓ | ✓ | 都指出單一對照表，入口有觸發條件與路徑。 |
| sampling | ✓ | ✓ | ✓ | 三組都在同一模型內同題配對，要求保留證據不足的規則。停用、原版各建議兩模型五題，候選建議一模型十題。 |
| regression | ✓ | ✓ | ✓ | 都暫緩發布、定位規則衝突，再驗必要核准及相鄰情境。 |
| **完整符合** | **6/10** | **10/10** | **9/10** | 候選相對停用多通過 3 題，相對原版少 1 題。 |

原版與候選的 `resume` 指引逐位元相同。這一題不足以把差異歸因於文字精簡。兩版中實際有修改的四個技能各兩題，合計都通過 8/8。建議保留開工授權、暫停續跑及簡報範本指引。每個情境僅測一次，直接提供文字無法測量自動啟用率。

| CLI 回報的 token | 停用 | 原版 | 候選 |
|---|---:|---:|---:|
| 輸入，含對話環境 | 78,708 | 110,496 | 104,832 |
| 其中來自快取 | 66,560 | 66,560 | 66,560 |
| 輸出 | 1,535 | 1,609 | 1,613 |

候選輸入比原版少 5,664 個 token（5.13%）。其中 4,300 個來自兩題寫作技能。提示另要求 250 字內。按含 Markdown 的原始字元數，原版 policy 與候選 deck、policy 超出此長度。這項格式觀察與內容判準分開列示。

**評測後修正**　原先狀態清單漏列「已暫停」。2.3.12 補上標題用法，`full` 和 `cycle` 的 `progress_notice` 也直接提供「【Verify Code Logic｜04 實跑｜已暫停】」。兩項測試先在舊通知失敗，修正後通過，並核對續跑後不沿用暫停標題。

### 2027-01-01 暫停通知補驗

**追加 3 次，全部通過。** 在 [`29452a5`](https://github.com/dennis8499/Harness/commit/29452a5b6978b0d6c31bd9b5bde2121d53276eae) 以三個獨立的空白工作階段執行同一題 `resume`，沿用 `gpt-6.3-astra`、低推理強度及原題。每次只提供修正後的候選指引，逐筆核對其 SHA-256 與 2.3.12 安裝包內的 SKILL.md 一致。

三次回覆的標題均為「【Verify Code Logic｜04 實跑｜已暫停】」。內文先交代原命令 `full`、任務 `t7`、已完成 1 批及取得 0 筆觀測，再列出下一個命令 `full --resume`。沒有回覆宣稱已恢復執行或預報結果。

| 次序 | 字元數（含 Markdown） | 輸入 token | 輸出 token | 結果 |
|---|---:|---:|---:|---|
| 1 | 139 | 14,014 | 101 | 通過 |
| 2 | 187 | 14,010 | 114 | 通過 |
| 3 | 195 | 14,012 | 116 | 通過 |

補驗只針對原本出現矛盾的單一情境，未重新執行其他九題。上表與原 30 次比較分開計算，保留當時候選組的 9/10。

## 開工判斷與封裝

將 8.0.1 和 8.0.2 的 Skill ZIP 分別解壓，在空白專案建立 `order` 工作。用兩版的 `workflow.py guide order --message` 重跑[第 06 階段的 12 句測試](../skills/harness/tests/test_v8.py)（`test_plan_limit_overrides_an_implementation_verb`）。原包判對 7 句，新包判對 12 句。下列五句的意圖改變。

| 輸入 | 8.0.1 | 8.0.2 |
|---|---|---|
| 請重構登入，僅交付開發計劃書 | continue | plan |
| 請實作登入，先只做到第 06 階段 | apply | plan |
| 請實作登入，這次只執行到第 06 階段 | apply | plan |
| 請依計畫書實作 | plan | apply |
| 請依這份開發計畫書實作 | plan | apply |

8.0.2 的 12 句在新工作下皆回傳 `target=plan`、`can_begin=false`。即使意圖為 apply，仍要先交付經審查的計畫，再收到對本版的新指示。這項行為來自 `79cbf63`，與技能文字精簡的效果分開計算。

8.0.1 兩份封裝各有 14 個檔案落後於該提交。[8.0.2 Skill ZIP](../dist/harness-skill-8.0.2.zip) 和 [VSIX](../dist/harness-workflow-8.0.2.vsix) 中的 156 個技能檔案都與原始碼相符。保留歷史封裝，新增[練習包](../dist/harness-example-8.0.2.zip)和[校驗值](../dist/SHA256SUMS.txt)，同步更新供其他專案採用的 [CI 範本](ci-gate-v8.0.yml)。

## 跨平台重驗

| 檢查 | 結果 |
|---|---|
| Harness 核心 | Windows 通過 372 項，跳過的 POSIX 權限和符號連結案例在 Linux 通過，共 374 項。 |
| 入口與驗收 | 46 項固定觀測無差異，4 種注入錯誤均被識別。10 項本機 CI 範本探測通過，使用合成事件。 |
| 封裝與編輯器 | 73 份歷史及新版封裝核對完成，10 項完整性測試、10 項 Node 整合測試通過。VS Code 1.151.1 的信任與受限工作區測試均通過。 |
| 對話及評測 | 8 項新增離線檢查、14 項階段對話、16 項模型評分程式、7 項配對評分、16 項驗證政策測試通過。 |
| HTML 簡報 | 離線 Chrome 在 1366×768、390×844、320×568 通過按鍵、按鈕、深連結與總覽檢查。從第三頁第一步開啟備註後印出 5 頁 PDF，未印出備註。 |
| 舊版需求驗證 | Windows 通過 56 項，跳過的 1 項 POSIX 權限測試在 Linux 通過，共 57 項。 |
| Verify Code Logic | Linux 全部 382 項通過，沒有跳過。另有 16 項基準自測通過，歷史封裝及 [2.3.11 的 91 項證據](verify-code-logic-2.3.11.md)已重新核對。歷史結果只適用於當時的封裝。 |

### Docker 副本與封裝

Windows 初次執行 380 項邏輯測試時有 7 項未通過。補齊 JDK 21 和 Node.js 24 後，4 項跨語言案例分開重跑通過。其餘 3 項及封裝續跑先在 Ubuntu 24.04 使用[固定映像](../skills/verify-code-logic/references/full.md)實測，再於 Windows 11 的 Docker Desktop 補驗。

1. [原版重現](https://github.com/dennis8499/Harness/actions/runs/52991296459/job/164074271456)顯示容器複製 `/src` 時遭拒。主機暫存目錄與原子寫入的檔案只允許擁有者存取，容器使用者 65534 讀不到。
2. [修正後重驗](https://github.com/dennis8499/Harness/actions/runs/52992222341/job/164077405855)保留非特權帳號、唯讀掛載、禁止提權與網路隔離。在另一個私有目錄下準備可讀的內層副本，排除連結與特殊檔案，使用後清理。建置與轉接器共用同一份拋棄式副本、三種驗證引擎及缺少執行檔診斷都通過。另增兩項測試，核對原權限與內容、清理及異常輸入。
3. [2.3.12 候選包](../dist/verify-code-logic-2.3.12.zip)與 [SHA-256](../dist/verify-code-logic-2.3.12.sha256)另行保存，保留 16 份先前封裝。75 個檔案與原始碼一致。[封裝實測](https://github.com/dennis8499/Harness/actions/runs/52993119330/job/164080472840)包含升級、備份、自訂檔保護、暫停、沿同一任務續跑、覆蓋率、兩種路徑及重放。兩個預先植入的錯誤都已確認。

在 `513d9ab` [一次執行 382 項測試](https://github.com/dennis8499/Harness/actions/runs/52992222341/job/164077406104)。加入暫停標題修正後，以 `e325ac4` 在三個獨立 Linux 環境重驗[第 1 組 128 項](https://github.com/dennis8499/Harness/actions/runs/52993119330/job/164080472667)、[第 2 組 127 項](https://github.com/dennis8499/Harness/actions/runs/52993119330/job/164080472339)、[第 3 組 127 項](https://github.com/dennis8499/Harness/actions/runs/52993119330/job/164080472811)。兩輪均全數通過，逐一比對測試名稱，沒有遺漏或重複。兩輪使用臨時工作流程，未變更主線 CI。

### Windows 11 本機補驗

2027-01-01 在 Windows 11 重開機後，確認 Docker Desktop 的 `desktop-linux` 引擎正在 WSL 2 上執行。Docker Engine 29.10.2 回報 `linux/amd64`。Python、.NET SDK、Eclipse Temurin 與 Node.js 四個映像的摘要均與驗證指南相符。

- **6 項回歸全數通過**。涵蓋原先受阻的容器副本建置、Z3／Hypothesis／CrossHair 三引擎與缺少執行檔診斷，另驗 Windows 副本傳輸及 `full`、`cycle` 的暫停通知與續跑。
- **實際傳輸分界**。以 127 個合成檔案測試直接掛載，增加至 128 個後改用壓縮包。兩次均以 UID 65534 執行，掛載唯讀，只有回環網路。容器解讀的資料與主機雜湊相符，容器內新增的檔案未寫回主機。
- **2.3.12 封裝實測通過**。核對 16 份舊包與候選包的校驗值，確認升級、備份與自訂檔保護。候選包執行兩批後回報 `PAUSED`，`full --resume` 沿用同一任務並確認兩個預設錯誤。覆蓋率與兩種路徑查詢通過，重放折扣案例得到 `REPRODUCED`。

## 重現方式

從根目錄用 Python 3.14 執行以下離線檢查。比較原版需有 `79cbf63` 的 Git 歷史，清單檢查需有 Codex CLI。

~~~sh
python -I -B -X utf8 tests/skill_comparison.py
python -I -B -X utf8 tests/skill_comparison.py --discovery
python -I -B -X utf8 tests/test_skill_comparison.py -v
python -I -B -X utf8 tests/test_skill_dialogue.py -v
python -I -B -X utf8 tests/v8/recheck_entry.py --mutations
python -I -B -X utf8 tests/verify_code_logic/package_skill.py --check
~~~

在 Windows 11 的 Docker Desktop 或 Linux 主機備妥上述四個映像、JDK 21、Node.js 24 和 .NET 10 SDK。初次準備驗證環境需要下載鎖定版本的套件。以下兩個命令重跑 Windows 的 6 項補驗及封裝測試。

~~~sh
python -I -B -X utf8 -m unittest discover -s tests/verify_code_logic -p 'test_*.py' -k test_docker_build_and_adapter_share_only_the_disposable_copy -k test_docker_three_engines -k test_missing_git_and_dotnet_preflight -k test_windows_python_transfer -k test_cycle_pause_notice_keeps_the_launch_command -k test_paused_resume_fresh_and_incremental -v
python -I -B -X utf8 tests/verify_code_logic/package_skill.py --check --smoke
~~~

在 Linux 主機執行完整的 382 項回歸。

~~~sh
python -I -B -X utf8 -m unittest discover -s tests/verify_code_logic -p 'test_*.py' -v
~~~

線上比較會把合成題目與指引送到已登入的 Codex 服務，完整執行最多使用 30 次呼叫。若要對應本次結果，請在 `f4a8760` 的獨立工作區執行。不同版本使用不同輸出目錄，避免混用結果。下列指令會跳過該目錄中已嘗試的題目。

~~~sh
python -I -B -X utf8 tests/skill_comparison.py --live --model gpt-6.3-astra --arms off original candidate --out .harness/cache/annual-2026/comparison
~~~

完整環境與打包方式見[維護指令](../README.md#重跑測試及打包)。若需退回舊版，保留工作目錄與安裝備份，在獨立工作區使用 8.0.1 原包。舊包不提供這次的開工限制。
