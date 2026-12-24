# Harness P2｜功能地圖與成效評估

[使用者功能地圖](examples/map.md) · [逐例證據](examples/map.json) · [配對成效報告](evaluation/results.md) · [逐筆評估](evaluation/run.json)

本次修改沿用 v6 的需求帳、審查及產品收據。已發布的 6.2.0 套件維持原版。腳本摘要屬於計畫輸入，舊工作請沿用其原始工具。試用開發版時用新工作代號，依[執行期證據格式](../../skills/harness/references/product-results.md#使用者功能地圖與執行期證據)設定必要讀值。

## 審查者從操作開始核對

| 功能與 CASE | 使用者操作 | 預期結果 | 同版實測與原件 |
|---|---|---|---|
| 修改會員名稱 · member-demo / CASE-04 | [輸入 100 字並儲存](examples/CASE-04-form.png) | 完整保存，只改本人 | [回應畫面](examples/CASE-04-response.png)顯示 100 字。HTTP 200，寫入一次，SQLite 讀回逐字相同 |
| 拒絕空白名稱 · member-demo / CASE-15 | [輸入一個全形空格並儲存](examples/CASE-15-form.png) | 拒絕，原值不變 | HTTP 422，畫面顯示 [INVALID_NAME](examples/CASE-15-response.png)。SQLite 零寫入，兩筆原值均未改變 |
| 交易重送 · retry-demo / CASE-01 | 期初 5 件，交易 1 入庫 3 件，重送同一交易 | 只入庫一次 | [操作與庫存紀錄](examples/map.md#retry-demo)顯示交易編號 1、1，入庫一次，結餘 8 件 |
| 不同交易 · retry-demo / CASE-02 | 期初 5 件，交易 1、2 各入庫 3 件 | 兩筆都計入 | [對照紀錄](examples/map.md#retry-demo)顯示入庫兩次，結餘 11 件 |

- `workflow.py trace <id>` 與 `review-template <id>` 共用 `feature_map`。查詢鍵為工作與 CASE，避免將兩份工作中的 CASE-01 混用。從 `req`、`ac` 和 `claims` 可回到需求與承諾。`evidence` 列出實際具名測試、檢查收據、指定讀值及人工原件。
- `trace <id> --write`、`accept`、`retro` 會產生附版本的 `TRACEABILITY.md`。在表內核對前提、操作、預期、通過的測試數、實際讀值和連結。未指定讀值的案例只列測試結果。`summary` 與 `gate` 也核對已宣告的讀值。
- 會員範例有 19 個 CASE、36 個具名測試、8 個產品反例，交易範例有 2 個 CASE、2 個具名測試、2 個產品反例。每組另有 8 筆必要讀值，兩組均走到 `COMPLETE`。授權、業務決議與審查是隔離練習用的合成紀錄。
- Chrome 補測使用同一版會員表單與處理器，在本機測試站直接顯示回應本文。瀏覽器輸入、實際 POST 內容、回應及資料庫回讀均有核對。全形空格在圖片中看來是空白，送出前及伺服器收到後另以字串比對。圖片摘要、產品版本和觀測見 `map.json` 的 `member.browser`。一般驗證不需瀏覽器。入庫練習只測單次函式呼叫，沒有跨程序、持久化或並行保證。

## 配對實驗如何判讀

### 2026-12-23 本機結果

兩輪共 80 組配對、160 筆執行紀錄。兩輪使用相同題目並交換執行順序，兩次判斷一致。各組扣除控制與修正版本後有 60 筆計分樣本。未啟用組判斷正確 26 筆，啟用組 60 筆。6 次刻意重植中，未啟用組放行 4 次，啟用組全部攔下。兩組均未誤報合法片段，只有啟用組找出 4 次違規匯入。

未啟用組共用時 6.786 秒，啟用組 19.943 秒。計入未成功的嘗試與控制組後，每次有效驗證平均由 0.261 秒增加至 0.332 秒，產品測試執行數由 4.08 增至 16.07。會員組的缺陷攔截率由 25% 升至 100%。交易組原有測試已攔下全部預植缺陷，加入檢查後每次有效驗證由 0.151 秒增加至 0.288 秒。各組明細見[實測結果](evaluation/results.md)。

核心測試 217 項中 215 項通過，Windows 未執行 POSIX 權限與缺少可用符號連結的兩項測試。另有 7 項計分測試、13 項對話測試通過。由逐筆紀錄重算，JSON 與 Markdown 均逐位元相同。

### 任務與分母

固定會員與交易兩種任務。每輪有 40 組配對，兩邊收到同一份需求、規格草稿、候選程式和預植變更。每個樣本各建乾淨暫存目錄，依樣本及輪次交替執行順序。測試不連線到正式服務。每筆 `fixture` 摘要涵蓋輸入、題型、版本及基準測試。同一模型、輪次與組別必須完整配對，缺件、重複或摘要不同時拒絕計分。

| 題型 | 未啟用 | 啟用 Harness | 判斷依據 |
|---|---|---|---|
| 需求與假設 | 解析相同的 JSON 草稿 | 加做 `semantics.inspect`，無缺口時執行 Hypothesis 獨立算例 | 逐一移除原話對應的規則，或更改單一 CASE 的預期。正確草稿需先通過 |
| 已知缺陷與後續版本 | 會員跑原有 3 項測試，入庫跑 2 項測試 | 會員跑包含原有測試的 36 項，入庫跑相同 2 項。核對具名斷言與讀值 | 會員預植截斷、拒絕仍寫入、寫錯會員、純空格被接受。入庫預植重複計入與吞掉合法交易 |
| 靜態檢查 | Python 編譯檢查 | 加做禁止直接匯入 `smtplib` 的掃描 | 每種任務各有註解、字串、名稱相近的合法模組和真違規 |

例如，將全形空格的預期改成接受並寫入一次，語意檢查未直接攔下。Hypothesis 的獨立算例算出拒絕、零寫入，指出錯誤假設。可在 `run.json` 搜尋 `member/assumption/CASE-15` 查看兩組差異。產品實測另見上方功能地圖。

| 指標 | 分子 | 分母 |
|---|---|---|
| 需求遺漏率 | 仍未指出的需求遺漏 | 逐一移除的 6 條原話規則 |
| 錯誤需求假設辨認率 | 能指出錯誤預期的樣本 | 4 個錯誤假設 |
| 已知缺陷攔截率 | 引發有效斷言失敗的預植缺陷 | 6 個獨立缺陷 |
| 靜態檢查誤報率 | 被誤報的合法片段 | 6 個合法片段。另列 2 個真違規的攔截率 |
| 相同缺陷再次發生率 | 修正後在後續版重現的相同缺陷 | 6 個已確認修正且有後續版的缺陷 |
| 相同缺陷再次放行率 | 重現且未被攔下的缺陷 | 同一批已確認修正的缺陷 |
| 每次有效驗證時間與成本 | 全部樣本的耗時、成本或產品測試執行數，包含失誤與控制組 | 正確判斷的非控制樣本數，每輪最多 30 次 |

每輪另有 4 個乾淨控制和 6 個修正版本。以任務與 FAULT 配對首次缺陷、修正版及後續版。在 6 個後續版中固定重植 3 個，兩組原始復發率相同。用「再次放行率」觀察修正後的回歸保護。此設計無法推估真實團隊自然復發的機率。耗時從檢查開始算至取得判斷，排除建立副本。缺費率、無有效分母時顯示「—」。未完成、非斷言失敗或控制組不合格會列出缺件，停算差值並回傳非零結束碼。

本次 `offline-python` 比較本機檢查流程，包含新增的驗收測試。未執行付費模型、人工計時或正式產品流量。報告的成本按每小時 1 個本機運算小時換算，另附產品測試執行數。不可把這組數字當作模型能力增幅、推論帳單或人力節省。

## 重跑與匯入

在專案根目錄執行。以下 PowerShell 範例使用專案鎖定的 Python 環境。每次請指定新的輸出目錄。先完成核心測試再執行範例安裝，以免將測試建立的暫存環境一併複製。

~~~powershell
$ready = python -I -B -X utf8 skills/harness/scripts/bootstrap.py --setup-only
$py = $ready -replace '^READY ', ''
& $py -I -B -X utf8 -m unittest discover -s skills/harness/tests -v
& $py -I -B -X utf8 tests/test_skill_dialogue.py -v
& $py -I -B -X utf8 tests/test_effectiveness.py -v
& $py -I -B -X utf8 tests/feature_walkthrough.py --out .harness/map-run
& $py -I -B -X utf8 tests/effectiveness.py --repeat 2 --hourly-rate 1 --unit 本機運算小時 --out .harness/paired-run
& $py -I -B -X utf8 tests/effectiveness.py --replay docs/p2/evaluation/run.json --out .harness/rescored
~~~

要重跑畫面，需本機 Chrome 或 Edge、Node.js 及可載入的 `playwright-core`。這次使用 Chrome 和 `playwright-core@1.63.0`。可將依賴安裝在獨立目錄，再執行以下命令。

~~~powershell
npm install --prefix .harness/browser --no-save --ignore-scripts playwright-core@1.63.0
$env:NODE_PATH = (Resolve-Path .harness/browser/node_modules).Path
& $py -I -B -X utf8 tests/feature_walkthrough.py --browser chrome --out .harness/map-browser
~~~

### 對照真實模型

執行 `tests/effectiveness.py --export --out .harness/blind` 產生不含計分標籤的題包。`off/tasks` 和 `on/tasks` 對應檔內容相同。啟用組另附 Skill 與參考文件。每次只給模型一個任務，兩組使用全新會話、同一模型、參數、工具與時間上限。停用全域 Skill 和其他提示來源，啟用組確認讀取指引。模型盲測用於評估指引對判讀的影響，與自動執行工具的 `offline-python` 分開報告。

由獨立評分者比對原始答覆及預植位置，回填 `schema=1`、`at`、`unit` 和 `records`。每筆使用題包中的 `fixture`、`model`、正整數 `repeat`、`arm`（`off` 或 `on`）、`verdict`、`evidence`、`seconds`、`tests` 與 `cost`。`finding` 代表有可定位的問題判斷，`clear` 代表檢查後未提出問題。無法核對、環境錯誤或未實際完成填 `invalid` 並附原因。證據應能追到原始輸出，未執行產品測試填 0，缺費用填 `null`。用 `--replay` 重算，計分器核對配對與格式，評分者負責核實證據語意。工具不自動送出模型請求。
