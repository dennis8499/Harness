# Verify Code Logic 2.3.10 全案逾時修正與逐項重驗

2026-12-29，Harness 8.0.1 候選版原驗證快照。**全案排程已結束，驗收仍為 `UNVERIFIED`。** 前次 70 筆測試問題本輪逐項重跑均有通過紀錄。此結論只涵蓋原問題清單，全案四項驗收條件目前均未達標。

[全案數字](verify-code-logic-benchmark/2.3.10/full.json) · [逐函式與模組清單](verify-code-logic-benchmark/2.3.10/targets.csv) · [原 70 筆重驗](verify-code-logic-benchmark/2.3.10/recheck70.json) · [執行紀錄與雜湊](verify-code-logic-benchmark/2.3.10/checks.json) · [缺證原因、來源和問題編號](verify-code-logic-benchmark/2.3.10/blockers.zip)

## 原先的逾時與暫停

| 階段 | 先前結果 | 本輪觀測 |
|---|---|---|
| 全案 `cycle --resume` | 700 秒逾時 | 兩段執行耗時 636.2 與 1,676.8 秒，經過 7,184 批取得正式報告。待列舉 0、待處理 0 |
| 全案 `coverage --blockers --delta --hotspots` | 185 秒逾時 | 62.8 秒取得完整數字，與 SQLite、正式報告相符 |
| Linux 封裝階段快照 | 600 秒後退出 124 | 同 1,897 個檔案、同 600 秒上限，83.1 秒取得 `SCANNED` |
| Harness 套件補充分析 | 294 批後暫停 | 沿用原工作至 1,188 批。549 個單元、18,678 筆已處理、873 筆回傳，兩個佇列均為零 |
| 以 Harness 腳本目錄為根的分析與覆蓋查詢 | 690、150 秒各自逾時 | 安裝版 154.5、11.0 秒。505 個單元、17,353 筆已處理、1,069 筆回傳。執行完整性 424／505 |

全案實際耗時仍超過 700 秒。這次使用長時間外層作業和資料庫檢查點，單次容器上限維持 150 秒。Windows 在第 781 批替換 `current.json` 時回報存取被拒。確認 `INTERRUPTED` 後，我改以唯讀資料庫監看，在同一工作識別碼續跑。沒有證據保證所有主機都能在 700 秒內完成，或 Windows 檔案鎖永遠不再發生。

原始預算、執行時間、退出碼和對應日誌 SHA-256 收錄於[檢查紀錄](verify-code-logic-benchmark/2.3.10/checks.json)。覆蓋查詢和全案執行的退出碼為 2，對應尚未通過的判定，已產生完整可讀的結果。檔案數不同的 Linux 快照、腳本目錄、套件補驗各自統計。

## 全案驗收

- 本次沿用[前次修正](harness-8.0.1-recheck.md)的受測快照，含 Reference 與 docs 範例。323 個產品類檔案、162 個測試、821 個文件、586 個組態，共 1,892 個。這次修改的是驗證器與補驗工具。受測快照保留原版本，不會自動納入後來產生的工具及報告。
- 受測版本為 `e721de8fa339e1cb2d70c90f23d54707de6c3a2657d3f05e11efb4ad659edc15`。工作識別碼為 `20261229T030822497128Z`。升級引擎後重建全案，不沿用舊引擎的結果。第 781 批後的續跑保留本次進度。
- `full.complete=true`，`full.state=UNVERIFIED`。`cycle.state=RUNNING`，`cycle.complete=false`，下一步為 `INVESTIGATE`。程序已退出，保留 17,159 個工作佇列項目。這與 17,158 組覆蓋缺口是兩種統計。零個已確認的全案反例無法推論產品沒有錯誤。

| 驗收條件 | 已達標 | 尚未達標 | 核對結果 |
|---|---:|---:|---|
| 執行完整性 | 1,103／3,671 | 2,568 | 2,309 個單元沒有有效入口追蹤。分母另含執行環境及解析等檢查 |
| 結構完整性 | 43／3,569 | 3,526 | 分支及呼叫路徑仍有未解候選，1,208 個單元超出跨函式計數預算 |
| 商業邏輯 | 0／3,569 | 3,569 | 278 組、3,569 個待核定問題。三個定向檢查已有模型，另外 3,566 個單元缺少對應模型 |
| 測試防護 | 0／3,569 | 3,569 | 尚缺適用預期、可歸屬的測試與變異證據。原生測試通過數不填入此欄 |

3,414 個函式和 155 個模組共 3,569 個單元。排程處理 80,210 筆輸入，取得 8,839 筆實際回傳。命中 1,260 個單元、1,884／38,472 個分支選項、928 條函式內路徑及 273 條跨函式流程。跨函式總數仍為 `null`。規則與變異欄的 0／0 表示缺乏可判定集合，不能計算百分比。

逐項表的狀態可重疊，`QUESTION` 3,569、`GAP` 3,125、`UNVERIFIED` 3,553。下載 [blockers.zip](verify-code-logic-benchmark/2.3.10/blockers.zip) 後，以組別連接 `blockers.csv` 與 `sources.csv`，再用目標識別碼查 `targets.csv`。用問題編號查 `questions.csv` 可見候選依據與優先級。文件標題相同無法證明業務意義相同。重複核對兩次，逐項表 SHA-256 都是 `efb691fe602a94d776bae8d16621dde22cc1812424b7ceb85d87f3b940d2a7de`。

## 補驗和反例

[重放逐項表](verify-code-logic-benchmark/2.3.10/replays.csv)與[兩輪對照摘要](verify-code-logic-benchmark/2.3.10/replays.json)按原始識別碼對應。補驗更換了工作目錄、相依套件或伺服器閒置設定，未加到原全案四項分子。兩次相同例外只代表例外可重現。缺乏獨立預期時，回傳相同也不判為正確。

| 補驗 | 輸入與結果 |
|---|---|
| 原先 70 筆 | Harness 49、verify-requirements 14、驗證器 6 個類別、VS Code 1，各有本次通過紀錄。另核對前輪雙平台結果與原日誌雜湊。類別內測試沒有重複計數 |
| 環境反證 | 首次重跑 VS Code 時離線安裝檔目錄設錯。改用經鎖檔雜湊核對的 uv 和本機快取後，整組 10 項通過。暫存目錄的 2 項 C# 檢查缺解析器，在已準備的專案根目錄重跑相關 9 項與該組完整 17 項均通過 |
| Python 匯入 | 原失敗的 40,986 筆輸入，按 51 個腳本目錄重放兩次。12,818 筆回傳一致、25,272 筆相同例外、24 筆不同、2,872 筆仍缺證 |
| JavaScript | 最終 853 筆直接輸入各重放兩次，278 筆回傳一致、310 筆呼叫例外、260 筆匯入失敗、5 筆差異涉及隨機連接埠或權杖。匯入失敗包括 VS Code 宿主與原生索引工具 |
| 原先逾時子集 | 原排程內還有一批 94 筆 JavaScript 在三次拆分後逾時。工作流程範例預設以四小時為閒置上限。獨立補驗採用範例內建的 2 秒閒置、250 毫秒巡檢。兩次伺服器皆啟動後正常停止，94 筆均交回紀錄，其中 40 筆相同回傳、27 筆呼叫例外、23 筆匯入失敗、4 筆不同 |

Python 補驗使用隔離副本、Git 2.43.0、經逐檔核對的 PyYAML 6.0.5 純 Python 檔案及快取的 Z3 等套件。補入原帳本、原生執行器、情境資料及範本指定的 `model.py` 副本。最初一版補驗重複放入原生執行器，已修正並重跑。其餘 2,872 筆包括 Jinja2、tree-sitter、gherkin、區域模組、資料檔、序列化及追蹤限制。主排程的預設映像仍缺 Git 和 Tk。另在含 Git 的隔離映像核對 8 筆命令結果及有效倉庫對照，通用轉接器仍不能直接序列化 `CompletedProcess`。未下載額外依賴。

原入口缺口中，1,362 個目標有本輪批次補驗紀錄，484 個至少有一筆一致回傳。另以實際的 Path 參數、命名參數及呼叫端，在兩個獨立容器追蹤本輪建議的前五個入口，涵蓋 BMAD 的表格解析、排序、標籤和巢狀路徑處理。這些個別觀測沒有核定其他模組的預期。

### 最高優先問題

| 問題 | 具體檢查與判讀 |
|---|---|
| `Q-8df59bd89985ed`、`Q-fd67adb023722a` | [庫存重送練習](../skills/harness/assets/retry/mutants.py)的兩個變異。以不同編號的數量獨立計算，兩個容器各跑 225 筆，正確實作和模型都吻合，誤合併與重複入庫各被抓到 180 與 45 次 |
| `Q-45fc0e5ff3eecc` | 這是調撥輸入轉換函式，原輸入得到 `[0,0,2]`。若直接與整份入帳結果比較，會混淆輸入轉換與實際調撥。另以原版練習帳本驗證 C# 調撥，應入 b 的 2 件實際入 c，80 筆差異重現 |
| `Q-286e106eb44740` | [倉儲範例](../skills/verify-code-logic/assets/demo/project/rules.md)同編號重送，輸入 `[5,3,1,1]` 應得 `[8,1]`，兩次實測均為 `[11,2]`，共重現 200 筆差異 |
| `Q-927c9c6cdbd12b` | 會員範例表單與程式允許 100 字，資料庫限制 50 字。原版帳本重現 10 筆差異，保留 `QUESTION`，無獨立依據判斷應採何者 |

這些都是保留給驗證器的合成案例。定向示範另有 103 筆更新觀測未發現差異，四項檢查皆成功重放。未修改示範答案，未把示範錯誤當成 Harness 8.0.1 的產品故障。

## 下一步

1. 將已驗證的腳本入口與資料檔正式定義成可追溯的轉接器。優先處理 2,309 個入口缺口、缺失套件與伺服器生命週期，再重驗原範圍。
2. 按呼叫來源區分框架同名方法，從 1,208 個跨函式計數未知的單元開始核對。只有可證明不可能的連線才排除。
3. 逐組核定實際業務適用條件、單位、輸入域、預期結果和副作用。定義新規則後再補測試與變異驗證。現有文件候選、範例和本次產品回傳不能自行轉成核定答案。

## 驗證器為什麼會逾時

- Python 分析反覆解析跨資料夾匯入和載入器。現在會先判別要找的名稱、備選路徑和 `sys.path` 是否可能被傳遞或改動。動態載入與不確定的情形保留追蹤。舊版在三個小型反例超過操作預算，分別為 151／150、151／150、41／40。新版通過相同斷言。
- 產生規則依據與問題編號時，同樣的文件列被重複編碼。現在依原有順序重用序列化結果。舊版反例為 554 次，預算 42 次。原快照逐項比對 3,569 個識別碼、依據雜湊與問題編號均吻合。引擎版本改變，所以執行指紋已失效，沒有沿用舊版的通過判定。
- 互相遞迴的函式群組可能產生極多計數狀態。新增 `--flow-state-limit`，預設為每群 4,096 個遞迴計數狀態。迴圈與遞迴深度仍各為 3。超出預算的函式保留圖、函式內路徑與實測軌跡，跨函式總數記為未知。數量上限只影響計數，不能據此證明不可達。
- Windows 大型 Python 副本經壓縮封裝後唯讀掛載到 Docker，再解開到容器的暫存檔案系統。舊的逐檔複製對照超過 220 秒。在本機兩個新容器逐檔核對相對路徑與 SHA-256，各 1,892 個檔案完全相符，傳輸和檢查用了 35.496、24.382 秒。這些時間不含準備副本，會隨主機負載改變。
- 另調整插樁快取的容量及大型批次的安排。排程器仍先取得首筆觀測，並將耗時單元分段處理。詳見[分析界限](../skills/verify-code-logic/references/full.md)、[匯入回歸](../tests/verify_code_logic/test_dependency_regressions.py)與[效能反例](../tests/verify_code_logic/test_scaling.py)。

## 已驗證的產品行為與工具

| 項目 | 實測結果與限制 |
|---|---|
| Harness 8.0.0 與 8.0.1 | 46 筆案例。原版 20 筆差異，新版 0 筆。將指令分流、風險顯示、撤銷提示與分檔容量判定分別改錯後，四個變異都被抓到。詳細輸入見[原修正報告](harness-8.0.1-recheck.md) |
| 全案所附三個技術檢查 | 分流 36、風險 8、撤銷 2，全部 `MATCH`。三組各自的 Z3、Hypothesis、CrossHair 皆為 `PASS`。這些是限定輸入域的技術證據，未授予其他業務規則效力 |
| 驗證器回歸 | [371 個測試名稱](verify-code-logic-benchmark/2.3.10/regression.json)與原始碼逐項核對。Windows 146、斷網 Linux 225，零失敗、零跳過。對話規約 13 項、離線基準測試 16 項、套件與範例冒煙測試另計 |
| 安裝 | 來源、受測副本、[ZIP](../dist/verify-code-logic-2.3.10.zip) 和使用者安裝目錄的 74 個技能檔案相同。`install.py --check` 報告 `current`。保留舊安裝備份，未對外發布 |
| 發行與歷史 | 發行完整性 10 項通過，獨立讀取器拒絕 15 種破壞並接受還原收據。歷史盲測與模擬審查身分不授予本版發行權限 |
| 離線基準 | [2.3.10 證據包](verify-code-logic-benchmark/2.3.10/evidence.zip) 驗得 `VERIFIED`、`OFFLINE_PASS`。重複、冷啟動重放、正負對照各 45／45，破壞挑戰 12／12。29 筆有標準答案的分類中，15 真陽性、14 真陰性，誤判與漏判均為 0 |
| 仍缺的基準證據 | 43 項功能、3 項使用體驗、10 項計畫有證據，合計 56／91。未驗證為 UX01、UX03–UX05、UX07–UX11、P08、P11 及 24 場盲測。依先前決定只跑離線驗收。未使用新模型額度重跑盲測，未把 2.3.7 的成績轉給 2.3.10 |

### 重跑與反證

在原始碼根目錄使用 PowerShell。離線封包的錨點固定如下，修改封包內容應被拒絕。原版 Harness 對照應退出 1，新版加變異測試應退出 0。復現結果時請一同核對退出碼和輸出內容。

~~~powershell
$bundle = "docs/verify-code-logic-benchmark/2.3.10/evidence.zip"
python -I -B -X utf8 benchmarks/verify_code_logic/bench.py verify --bundle $bundle --anchor dd68607adad533bcf7a129f192c85b889243d5c376cd281c80136675923a18b4
python -I -B -X utf8 tests/v8/recheck_entry.py --baseline
python -I -B -X utf8 tests/v8/recheck_entry.py --mutations
python -I -B -X utf8 tests/verify_code_logic/package_skill.py --check --smoke
~~~

下列命令使用本機保留的原快照、驗證工作目錄與相依快取。原始工作區含未提交的檔案，只取得 Git 基準版本無法重建這次的輸入。請先核對版本與工作識別碼。全案表由獨立程式唯讀比對 SQLite、盤點及覆蓋報告，會拒絕中途快照、未完成排程、重複識別碼、筆數或版本不符。

~~~powershell
$base = Join-Path $HOME ".verify-code-logic-bench/harness-recheck-20261229-0857"
$logic = Join-Path $HOME ".codex/skills/verify-code-logic/scripts/logic.py"
$run = "$base/analysis/full/20261229T030822497128Z"
$out = Join-Path ([System.IO.Path]::GetTempPath()) ("vcl-audit-" + [guid]::NewGuid())
python -I -B -X utf8 $logic coverage --root "$base/snapshot" --work "$base/analysis" --evidence "$base/evidence.json" --blockers --delta --hotspots
python -I -B -X utf8 tests/verify_code_logic/audit_coverage.py $run --out $out
Get-FileHash -Algorithm SHA256 "$out/targets.csv"
python -I -B -X utf8 tests/verify_code_logic/recheck_transfer.py --root "$base/snapshot" --inventory "$run/inventory.json"
python -I -B -X utf8 tests/verify_code_logic/recheck_examples.py --root "$base/snapshot" --inventory "$run/inventory.json"
python -I -B -X utf8 tests/verify_code_logic/replay_workflowkit.py --root "$base/snapshot" --report $run --out "$out/js"
python -I -B -X utf8 tests/verify_code_logic/replay_imports.py --root "$base/snapshot" --report $run --out "$out/imports" --image sha256:f22cb7d59c2fd28000252aee4dd1c555929d64b7041b300e0ba8a7e4b6a5cda6
~~~

離線容器識別碼只在這台主機已備妥的映像有效。重放腳本會執行原快照中的程式，必須用受信任的輸入。先備妥必要映像及編譯器。核對固定檔案時以[全案摘要](verify-code-logic-benchmark/2.3.10/full.json)中的雜湊為準。計時、連接埠、隨機權杖與重跑識別碼不保證一致。針對 505 個單元的核對程式負向測試中，九種破壞都被拒絕，復原後輸出再次一致。

補齊規則、依賴或轉接器後，原工作可用相同參數續跑。若要改變分析上限，請使用獨立工作目錄。把 `--flow-state-limit` 設為 0 會移除計數預算，可能消耗大量時間與記憶體。

~~~powershell
python -I -B -X utf8 $logic cycle --resume --root "$base/snapshot" --work "$base/analysis" --evidence "$base/evidence.json" --executor docker --timeout 150 --batch-size 3072 --flow-state-limit 4096 --max-batches 20000
~~~
