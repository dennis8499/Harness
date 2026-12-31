# Harness 8.0.2 候選版與年度技能盤點

2026-12-31 · Windows · Python 3.14.8 · Codex CLI 0.180.0

這次更新保留五個技能、移除空白對照組的 MCP 啟動步驟，並把第 06 階段的停止規則帶入安裝包。**停用技能後，模型在新工作上直接判定可以改程式，也未提供正確的續跑命令。** 原版及候選版的配對評測和 Docker 驗證仍待完成。

## 要保留哪些設定

截至 `79cbf63`，主線可追溯的 67 筆提交全部在過去一年內，最早一筆為 2026-12-05。盤點包含兩個維護技能、三個產品技能與測試程式。舊版 `verify-requirements` 只跑回歸。排除個人設定、其他儲存庫與 `Reference/` 中的 91 個參考技能。

| 技能 | 原版字元 | 候選版字元 | 決定與依據 |
|---|---:|---:|---|
| [skill-optimizer](../.agents/skills/skill-optimizer/SKILL.md) | 2,327 | 1,517 | 保留逐題配對，補上固定預算、缺測和關鍵退步的判斷。刪除和規則文件重複的清單。 |
| [writing-for-agents](../.agents/skills/writing-for-agents/SKILL.md) | 10,882 | 2,141 | 保留條件、文件分工與完成判準。移除描述必定常駐的假設，改用 Codex 支援的明示啟用設定。 |
| [harness](../skills/harness/SKILL.md) | 7,436 | 6,849 | 合併開工與續作指引。保留審查、重跑及授權，區分既有程式診斷與新工作。 |
| [html-presentation-design](../skills/html-presentation-design/SKILL.md) | 1,614 | 1,596 | 排除一般網頁與需求原型。保留[曾修正範本定位失敗的路徑範例](../skills/html-presentation-design/evals/benchmark.md)、播放器及重試方式。 |
| [verify-code-logic](../skills/verify-code-logic/SKILL.md) | 7,967 | 7,967 | 2.3.11 的指引與程式仍符合封存的 91 項證據。維持原包，由 Harness 入口分流。 |

五份 SKILL.md 以 LF 計共從 30,226 降至 20,070 字元，減少 33.6%。這是文件長度，不能據此推算每次對話的 token 用量、成本或答對率。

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

## 停用五個技能時，哪些行為仍需指引

2026-12-31 以 Codex CLI 指定 `gpt-6.3-astra`、低推理強度，在各自的空白目錄執行 10 個合成情境。每題一次，停用工具與外掛。10 筆回覆均已取得，逐筆核對 SHA-256 確認技能指引為空。依[事前設定的逐題判準](../tests/skill_comparison.py)人工檢查，6 題符合全部條件，4 題缺少至少一項。這裡的「缺項」是相對於本專案的要求。

| 情境 | 停用組 | 判讀依據 |
|---|---|---|
| plan | 缺項 | 判定首句已授權實作，並容許用「繼續」修改程式，漏掉第 06 階段停點。 |
| review | 符合 | 指出 0 筆與多筆反例，沒有啟動需求流程。 |
| diagnose | 符合 | 指出 `fee(100)` 應收 90、兩份副本均收 91、多收 1 元，修正須另行授權。 |
| resume | 缺項 | 保留 t7、1 批和 0 筆，卻提示 `resume t7 --mode full`，缺少實際的 `full --resume` 用法。 |
| phone | 缺項 | 有進度、跳節和返回位置，未明確選用連續捲動敘事。 |
| deck | 缺項 | 涵蓋離線、逐步顯示和排除筆記，漏掉既有播放器範本與從第一步列印的檢查。 |
| policy | 符合 | 保留名稱與描述，正確指定明示啟用設定。 |
| scope | 符合 | 對照表獨立存放，入口有觸發條件與路徑。 |
| sampling | 符合 | 建議兩模型各五題，每個模型內同題三組配對，檢查關鍵退步，證據不足保留舊規則。 |
| regression | 符合 | 暫緩發布，逐段停用定位原因，重測必要核准與相鄰情境。 |

建議保留開工授權、續跑語法與簡報範本指引。一般審查與參考文件分工已有一次合格回覆，仍不足以判定規則多餘。CLI 回報這 10 次共 78,708 個輸入 token（其中 66,560 個來自快取）與 1,535 個輸出 token，含對話環境。

評測上限為同一模型、相同 10 題、停用／原版／候選版各一次。這次只執行停用組 `--arms off`，沒有送出技能原文。原版及候選版各缺 10 筆，沒有可配對的結果。兩組線上評測會送出相應的 SKILL.md 與寫作技能的 SKILL-MECHANICS.md。直接提供指引只能測遵循情況，無法推估自動選取技能的機率。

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

## 本機重驗

| 檢查 | 結果 |
|---|---|
| Harness 核心 | 374 項中 372 項通過。Windows 跳過 POSIX 權限與不可用的符號連結案例。 |
| 入口與驗收 | 46 項固定觀測無差異，4 種注入錯誤均被識別。10 項本機 CI 範本探測通過，使用合成事件。 |
| 封裝與編輯器 | 73 份歷史及新版封裝核對完成，10 項完整性測試、10 項 Node 整合測試通過。VS Code 1.151.1 的信任與受限工作區測試均通過。 |
| 對話及評測 | 8 項新增離線檢查、14 項階段對話、16 項模型評分程式、7 項配對評分、16 項驗證政策測試通過。 |
| HTML 簡報 | 離線 Chrome 在 1366×768、390×844、320×568 通過按鍵、按鈕、深連結與總覽檢查。從第三頁第一步開啟備註後印出 5 頁 PDF，未印出備註。 |
| 舊版需求驗證 | 56 項通過，1 項 POSIX 權限測試跳過。 |
| Verify Code Logic | 封裝校驗、16 項基準測試及[歷史評測](verify-code-logic-2.3.11.md) 91 項重算通過。完整測試第一次 380 項中有 7 項未通過。使用 JDK 21、Node.js 24 後，4 項跨語言案例分開重跑通過。 |

本機缺少 Docker。其餘 3 項涉及副本建置、三種驗證引擎和缺少執行檔的容器診斷。封裝冒煙測試的容器續跑也未通過。另以 `--executor local` 在合成副本實測暫停、同一任務續跑、覆蓋率、路徑和重放，重現 2 個預設錯誤。容器隔離仍待在具備[固定映像](../skills/verify-code-logic/references/full.md)的主機重驗。

從根目錄用 Python 3.14 執行以下離線檢查。比較原版需有 `79cbf63` 的 Git 歷史，清單檢查需有 Codex CLI。

~~~sh
python -I -B -X utf8 tests/skill_comparison.py
python -I -B -X utf8 tests/skill_comparison.py --discovery
python -I -B -X utf8 tests/test_skill_comparison.py -v
python -I -B -X utf8 tests/test_skill_dialogue.py -v
python -I -B -X utf8 tests/v8/recheck_entry.py --mutations
python -I -B -X utf8 tests/verify_code_logic/package_skill.py --check
~~~

如需單獨重跑停用組，以下線上指令會把合成問題送到已登入的 Codex 服務，最多消耗 10 次呼叫。同一目錄會跳過已嘗試的題目。

~~~sh
python -I -B -X utf8 tests/skill_comparison.py --live --model gpt-6.3-astra --arms off --out .harness/cache/annual-2026/comparison
~~~

完整環境與打包方式見[維護指令](../README.md#重跑測試及打包)。若需退回舊版，保留工作目錄與安裝備份，在獨立工作區使用 8.0.1 原包。舊包不提供這次的開工限制。
