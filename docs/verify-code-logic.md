# Verify Code Logic 2.3.11

## 第一次使用

準備 Python 3.11 至 3.14、Codex 與可啟動的 Docker。從這份原始碼的根目錄執行一次，請替換引號內的專案路徑。這只在該專案安裝技能。

```powershell
python -I -B -X utf8 skills/verify-code-logic/scripts/install.py --target "<專案根目錄>"
```

在該專案開一個 Codex 新對話，貼上這句話。

```text
$verify-code-logic 請幫我驗證這個專案的邏輯
```

不必先寫設定或學命令。遇到同名個人版，確認載入的是專案內 `.agents/skills/verify-code-logic`。若環境缺件，請先看缺少哪個執行器或套件。可先啟動 Docker 或補齊該語言的工具，再說「從剛才的進度續跑」。如需下載，先確認下載範圍。未實跑的項目保留為未驗證。

| 想做的事 | 接著說 |
|---|---|
| 了解操作 | 怎麼開始？請先說明會檢查什麼。 |
| 選擇範圍 | 驗證整個 src/orders 子目錄。或說「只驗證重複收貨流程」。 |
| 查看結果 | 只診斷，不修改。或說「只查進度與剩餘問題」。 |
| 暫停及恢復 | 請暫停，等確認已暫停再回報。之後說「續跑原範圍」。 |
| 複查一案 | 只重放剛才那筆反例，保留全案進度。 |
| 決定是否修改 | 只核准這一批列出的程式與回歸測試，修正後重驗原範圍。也可說「暫緩」。 |

例如在獨立練習專案中，規則為滿 100 折 10，程式卻折 9。診斷應列出輸入 100、預期 90、兩次觀測各 91，以及多收 1 的影響。核准該批後，先讓測試重現差異，修正後重測 99、100、101，再查原範圍。可用 `python benchmarks/verify_code_logic/bench.py reproduce --case C01` 在暫存目錄跑這個例子。單一案例通過不代表全案通過。

[2.3.12 候選包](../dist/verify-code-logic-2.3.12.zip) · [SHA-256](../dist/verify-code-logic-2.3.12.sha256) · [容器與續跑驗證](verification-v8.0.2.md)

2.3.12 修正 Linux 上容器讀不到私有測試副本的問題。容器仍使用非特權帳號，唯讀掛載額外建立的副本。收到 `PAUSED` 時，`full` 和 `cycle` 的 `progress_notice` 都以「已暫停」為標題。收到續跑要求後，依原命令使用 `full --resume` 或 `cycle --resume`。

[2.3.11 安裝包](../dist/verify-code-logic-2.3.11.zip) · [SHA-256](../dist/verify-code-logic-2.3.11.sha256) · [對話修正與重驗](verify-code-logic-2.3.11.md)

2.3.11 在待確認差異中提供檔案、函式及對應的重放指令。實際暫停和續跑時，`progress_notice` 帶出原命令、任務代號及保存進度。單純查詢不會新增續跑紀錄。

[2.3.10 安裝包](../dist/verify-code-logic-2.3.10.zip) · [SHA-256](../dist/verify-code-logic-2.3.10.sha256) · [全案計時與逐項重驗](verify-code-logic-2.3.10-full.md)

2.3.10 在 Windows 上會將大型 Python 測試副本打包後送進 Docker，以減少逐檔複製的時間。每次仍使用新的隔離副本。原始碼、參數或版本有變動時，請分開檢視前後兩次的證據。

[2.3.9 安裝包](../dist/verify-code-logic-2.3.9.zip) · [SHA-256](../dist/verify-code-logic-2.3.9.sha256) · [2.3.9 離線收據](verify-code-logic-benchmark/2.3.9/evidence.zip)

2.3.9 改善大型專案的匯入分析、規則比對和重複插樁。預設每個遞迴群組最多使用 4,096 個遞迴計數狀態。跨函式總數未知時，單一函式仍可進行路徑分析及實測。調整方式與結果限制見[全案操作手冊](../skills/verify-code-logic/references/full.md)。

[2.3.8 安裝包](../dist/verify-code-logic-2.3.8.zip) · [SHA-256](../dist/verify-code-logic-2.3.8.sha256) · [逐項驗收](verify-code-logic-benchmark/README.md) · [獨立基準與限制](../benchmarks/verify_code_logic/README.md)

一般驗證遇到待核准的差異時，先交付證據，再請你決定是否修正這一批。你若只想收報告，請加上「只診斷」，此時略過修正請示。兩種方式都不會把提問本身當成核准。

同時要求診斷、查詢與重放時保留診斷階段編號，沿用原單案或全案的證據。找不到時交代缺口。暫停後以原命令接續並核對任務代號。

2.3.8 的開場範例補明第 05 階段的交付物與後續確認。若你說「暫不選定，先列出各選項的影響」，本輪就保留未決事項並直接交付比較，無須再回答同一題。執行程式與 2.3.7 相同，各版本分開驗收。

[2.3.7 安裝包](../dist/verify-code-logic-2.3.7.zip) · [2.3.7 完整驗收](verify-code-logic-benchmark/2.3.7/README.md)

[2.3.6 安裝包](../dist/verify-code-logic-2.3.6.zip) · [2.3.6 完整驗收](verify-code-logic-benchmark/2.3.6/README.md)

[2.3.5 安裝包](../dist/verify-code-logic-2.3.5.zip) · [2.3.5 原始驗收](verify-code-logic-benchmark/2.3.5/README.md)

用現行程式碼、測試斷言和已生效的規則做雙向對帳。適合剛接手缺少規格的專案，也能檢查既有測試遺漏的行為。可獨立使用，無須安裝 Harness、VS Code 擴充功能或建立開發計畫。

[2.3.4 獨立安裝包](../dist/verify-code-logic-2.3.4.zip) · [SHA-256](../dist/verify-code-logic-2.3.4.sha256) · [2.3.4 修復與複查報告](verify-code-logic-2.3.4-review.md) · [迭代驗證與決議](../skills/verify-code-logic/references/cycle.md) · [2.3.1 修補驗證](verification-v7.0.2.md) · [2.3 原版驗收紀錄](verify-code-logic-v2.3-verification.md)

## 先對齊語言，再逐批驗證

在載入新版技能的專案說「用 `$verify-code-logic` 驗證這個專案」。預設持續驗證原範圍。只要報告時加上「只診斷」。對話代理人負責建模、溝通與修改，命令列驗證器負責實跑、保存證據及決定下一步。

1. 盤點產品、測試及原始範圍，核對 Ubiquitous Language。現有 Harness v6 詞彙表可沿用。新詞與變更先確認，核定只儲存在本次工作中。
2. 分建規格帳與實作帳，雙向核對規則、前後狀態、實際寫入與測試斷言。每個可建模業務流程用 Python、Z3、Hypothesis 和 CrossHair 檢查，將固定輸入與反例送回受測程式。
3. 同一根因合為一批，列觸發實例、獨立規則、預期、兩次乾淨副本實測與檔案影響。使用者可以核准該批修正、改規則或暫緩。核定規則不授權改程式。
4. 先建立能重現問題的回歸測試。核准範圍內修正後，用 `cycle --targeted` 重放原反例及控制組。回報後自動 `cycle --resume` 增量重驗原全案。明說只重跑指定案例才限縮。
5. `cycle` 的 `COMPLETED` 需要執行完整性、結構完整性、商業邏輯和測試防護都通過，原範圍非空且所有必要證據齊備。無法前進時保存缺口、解法和續跑條件。結果受版本、規則、資料域與迴圈、遞迴界限限制。

## Python 相依檔與增量驗證

隔離執行會依載入順序追蹤套件初始化、相對匯入、測試輔助檔，以及使用字面路徑載入的模組。例如主程式先把 `.agents/helpers` 加到搜尋路徑，再匯入 `shop.prices`，副本會保留 `shop/__init__.py` 和 `prices.py` 實際引用的相依檔。檔案仍須通過既有的路徑、大小及類型檢查。

調整 `sys.path` 或使用動態載入器時，僅靠匯入名稱無法確定所有來源。執行 `full --incremental` 會把這些入口及相依的呼叫端，連同可能影響結果的 Python 來源一起核對。無關入口仍按原有指紋規則決定能否沿用。這項判斷採保守策略，可能增加重算量。靜態盤點無法展開任意執行期變數、分支或自訂匯入器。

## 引擎與舊版工作

[2.2 獨立安裝包](../dist/verify-code-logic-2.2.0.zip) · [SHA-256](../dist/verify-code-logic-2.2.0.sha256) · [全案驗證指南](../skills/verify-code-logic/references/full.md) · [Skill 原始碼](../skills/verify-code-logic/SKILL.md) · [指定流程的檢查格式](../skills/verify-code-logic/references/execution.md)

### 2.2 全案驗證

[2.2 驗收紀錄](verify-code-logic-v2.2-verification.md)對照固定輸入與兩種單筆逾時。先用 `prepare` 讀取離線依賴狀態。用 `coverage --blockers` 檢視執行、結構、商業邏輯及測試四項判定，分開核對實測及可重驗的證明。排程完成只表示已處理本輪工作。核定前以 `resolve --file answers.json --preview` 列出目標及衝突。

保留 [2.1 獨立安裝包](../dist/verify-code-logic-2.1.0.zip)及[校驗碼](../dist/verify-code-logic-2.1.0.sha256)。

[2.1 驗證紀錄](verify-code-logic-v2.1-verification.md)包含 1,225 個函式的壓力測試、實際專案、四組語言、三個模型和安裝包驗收。查閱舊結果請保留 [2.0 安裝包](../dist/verify-code-logic-2.0.0.zip)、[校驗碼](../dist/verify-code-logic-2.0.0.sha256)和[驗證紀錄](verify-code-logic-v2-verification.md)。

輸入 `$verify-code-logic 請完整驗證目前工作區的商業邏輯`。整個工作區會先產生函式與分支清單，再批次列舉有界路徑，核對跨函式呼叫順序與實際輸入輸出。未提供規格時，工具會整理假設、已觀測行為和待確認清單。

從技能根目錄重跑四組語言的範例。請先按[環境準備](../skills/verify-code-logic/references/full.md)安裝對應 SDK、Docker 和已鎖定的映像。

~~~powershell
python -I -B -X utf8 scripts/logic.py full --root assets/full
python -I -B -X utf8 scripts/logic.py coverage --root assets/full
python -I -B -X utf8 scripts/logic.py replay --full --root assets/full --check discount
~~~

查看 REPORT.md 與 COVERAGE.md。範例在滿百折十的門檻故意少折 1 元，應分別從折扣函式及結帳入口重現。任一項變異、模型或結構覆蓋都無法單獨證明整個專案正確。各項覆蓋率、未解析檔案、缺少的商業依據和執行界限需合併判讀。

單獨查驗全案引擎時，初次使用 `full`，中途中止使用 `full --resume`，變更後使用 `full --incremental`。依使用者的實際決策執行 `resolve --file answers.json`。各命令共用相同的專案與工作目錄。只有明確選擇 `--executor local` 才將全案實跑移到本機副本。

### 大型專案的進度與查證

完整子目錄使用 `full --root shared/renderer`，後續命令沿用同一個根目錄。預設每函式輪流處理 128 筆或 5 秒，先有輸入的函式可先實測。大型路徑集合以可重建的圖保存，原始觀測、反例與證明逐筆留存。使用 `paths --check 函式識別碼 --group flow --limit 20` 分頁展開，下一頁帶入回傳的 `next_cursor` 作為 `--cursor`。

用 `coverage --hotspots` 區分當前工作與上次提交。要中途離開時用 `pause`，等到 `PAUSED`。若看到 `INTERRUPTED`，核對輸入後以同一組分析設定續跑。暫停快照與同一次全案共用資料庫。舊版工作可用 `coverage --legacy` 唯讀查閱。新版預設另存於專案代號下的 `v2.3` 目錄。

報告的 `observed` 計算取得回傳值的輸入。函式及分支覆蓋按實際追蹤另計。無法確定分母時保留空值。整體能否判定符合，還須核對缺少的規則、逾時、例外以及未觀測路徑。

[逐階段實測](dialogue-eval-20261222/index.html#V01/flow/roles)可以比較三個模型的開場交付物、轉場措辭、各階段分工及診斷結果。當規則尚未決定時，[待確認案例](dialogue-eval-20261222/index.html#V-ask/solo/roles)展示如何分開說明已觀測的事實與各選項的預期影響。[轉交重跑](dialogue-eval-20261222/index.html#V-transfer/solo/roles)則展示如何區分先前由誰操作、目前由誰重跑，以及誰判讀結果。

## 指定流程與 1.0 相容模式

開啟目標專案，在已載入技能的新對話輸入以下提示。

> $verify-code-logic 請盤點這個專案的產品程式與測試，優先檢查交易重送、數量異動、失敗回滾及跨層欄位限制。請重現差異，分開列出已確認問題、待確認規則、測試缺口和未測範圍。

若指定單一流程，Agent 會閱讀實作及測試、建立獨立預期、選擇安全的本機測試入口。命令列的 scan 本身只產生盤點與空白輸入。沒有明文規格時，仍可試驗假設。已確認問題需有適用於當前版本的獨立規則，以及兩份暫存副本上的實際觀測。可另下載 [1.0 安裝包](../dist/verify-code-logic-1.0.0.zip) 與[原版校驗碼](../dist/verify-code-logic-1.0.0.sha256)查驗歷史結果。

## 安裝

使用 Python 3.11 至 3.14。下載 ZIP 並解壓，在解壓位置執行以下命令。

~~~powershell
python -I -B -X utf8 verify-code-logic/scripts/install.py --check
python -I -B -X utf8 verify-code-logic/scripts/install.py
~~~

直接從本儲存庫安裝時，在上述腳本路徑前加 `skills/`。預設安裝至個人 Codex 技能庫。若只需要單一專案，兩個命令都加 `--target "<專案根目錄>"`。使用 --check 只預覽安裝位置。安裝器會保留手動修改過的版本。首次執行 run 會準備個人專用 Python 環境，可能需要下載鎖定套件。

## 重跑 1.0 合成範例

在解壓後的 verify-code-logic 目錄執行。完整演練需要 Node.js 24 與能建置 net10.0 的 .NET SDK。

~~~powershell
$demo = @('--root', 'assets/demo/project', '--checks', 'assets/demo/checks')
python -I -B -X utf8 scripts/logic.py scan @demo
python -I -B -X utf8 scripts/logic.py run --preflight @demo
python -I -B -X utf8 scripts/logic.py run @demo
python -I -B -X utf8 scripts/logic.py status @demo
python -I -B -X utf8 scripts/logic.py replay @demo
~~~

| 合成案例 | 預期診斷 |
|---|---|
| Python 收貨 | 同編號重送使 5 件加 3 件變成 11 件。既有測試只核對次數，數量算錯仍通過。 |
| Python 更新 | 拒絕零寫入、失敗回滾、合法寫入均符合。移除回滾後，指定測試因正確的斷言失敗。 |
| TypeScript 與 SQLite | 表單和服務接受 100 字，資料庫上限 50 字。51 字實測失敗，缺少獨立決議，列待確認。 |
| C# 調撥 | 借貸加總為零，實際轉入 c，核定對象是 b。缺少原生測試。 |

run 與 status 預期退出 1，表示確認合成案例中的錯誤。replay 預期退出 0，表示重放與前次一致。工作位於個人目錄下的 `.verify-code-logic/projects/`，每次 run 分開保存 REPORT.md、逐筆結果、反例與盤點。變更程式、測試、驗證輸入或引擎腳本後需重新 run。

## 指定流程的使用限制

- 模型可以檢查被表達的性質。盤點線索及測試名稱仍須查證，完整性取決於獨立規則、選定輸入與實際觀測。
- 掃描與查詢不啟動受測程式。全案產品實測預設使用斷網容器。純模型和傳統 run 會呼叫檢閱過的本機程式，單靠暫存副本無法隔離網路或作業系統。請使用合成資料與可重置的測試環境。
- 支援無副作用的單檔 Python 實作直接驗證。其他語言由 Python 模型配合原生程式實測，依專案準備 JSON 轉接介面。

## 維護與封裝

在本儲存庫根目錄執行。所有建置、驗證和發行檔都與 Harness 分開。

~~~powershell
python -I -B -X utf8 -m unittest discover -s tests/verify_code_logic -v
python -I -B -X utf8 tests/test_skill_dialogue.py -v
python -I -B -X utf8 tests/verify_code_logic/package_skill.py --smoke
python -I -B -X utf8 tests/verify_code_logic/package_skill.py --check
~~~
