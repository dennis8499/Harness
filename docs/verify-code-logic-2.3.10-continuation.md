# Verify Code Logic 2.3.10 續驗與逐項判定

2026-12-29。**全案排程完成，驗收仍為 `UNVERIFIED`。** 期初 5 件，每筆 3 件，兩輪都符合本次核定的同編號 8 件、不同編號 11 件。姓名上限依決定保留 `QUESTION`。先前的 70 筆測試問題均有新的通過紀錄。全案四項驗收條件都還沒達標。

[逐項判定表](verify-code-logic-2.3.10-continuation/gates.csv) · [各目錄彙總](verify-code-logic-2.3.10-continuation/scope.csv) · [目標與缺證原因](verify-code-logic-2.3.10-continuation/targets.csv) · [待確認與阻礙](verify-code-logic-2.3.10-continuation/blockers.zip) · [基準 91 項](verify-code-logic-2.3.10-continuation/benchmark.csv) · [原始報告](verify-code-logic-2.3.10-full.md)

## 全案核對

沿用原快照 `e721de8fa339e1cb2d70c90f23d54707de6c3a2657d3f05e11efb4ad659edc15`。1,892 個檔案含產品 323、測試 162、文件 821、組態 586，涵蓋 Reference 與文件範例。3,414 個函式和 155 個模組逐項對齊。新增的測試、驗證工具和報告另行檢查，不回填原快照。安裝檢查回傳 `current`，技能 74 檔與本機 2.3.10 原始碼逐檔相符。

| 驗收條件 | 原始 | 庫存決議後 | 隔離環境重驗 | 仍未達標 | 相對原始新增通過／失效 |
|---|---:|---:|---:|---:|---:|
| 執行完整性 | 1,103／3,671 | 1,161／3,671 | 1,691／3,671 | 1,980 | 604／16 |
| 結構完整性 | 43／3,569 | 43／3,569 | 53／3,569 | 3,516 | 10／0 |
| 商業邏輯 | 0／3,569 | 0／3,569 | 0／3,569 | 3,569 | 0／0 |
| 測試防護 | 0／3,569 | 0／3,569 | 0／3,569 | 3,569 | 0／0 |

[三輪比較](verify-code-logic-2.3.10-continuation/comparison.json)以相同識別碼核對。執行分母另含 102 項環境或解析等檢查。目錄彙總只列函式與模組。三輪工作代號依序為 `20261229T030822497128Z`、`20261229T041108913421Z`、`20261229T044207117705Z`。中間一輪沿用 1,788 個目標。最後一輪未沿用任何目標，重新驗證 3,569 項，沒有新增或移出範圍。

- **真實觀測。** 7,185 批、81,287 筆輸入，實際回傳 13,844 筆，原始為 8,839 筆。實際進入 1,884／3,569 個單元，1,685 個缺少入口追蹤。命中 2,841／38,472 個分支、1,445 條函式內路徑、386 條跨函式或跨層流程。跨函式分母仍未知。
- **依據和邊界。** 原工具的函式內候選路徑與基底分母均為 `約 3.40744e+224`，完整整數見 [full.json](verify-code-logic-2.3.10-continuation/full.json)。核定規則命中 2／2，基底命中 2，變異 0／0。規則只涵蓋核定的庫存分支。變異沒有可計分集合。5 個不同目標已有模型，3,564 個尚缺。全案確認反例為 0，仍不能推出所有行為皆正確。
- **判定。** `QUESTION` 3,568、`GAP` 3,125、`UNVERIFIED` 3,549，狀態可重疊。待核定問題分 278 組。相較庫存決議後一輪，按目標及原因計，解除 2,024 項、新增 1,999 項、持續 45,616 項。另有 17,119 組覆蓋缺口，迭代工作清單則為 17,120 項，兩者計數單位不同。
- **執行狀態。** `cycle --resume` 耗時 1714.8 秒，`coverage --blockers --delta --hotspots` 耗時 46.3 秒。兩者均交付結果並以 2 退出。`full.complete=true`，待列舉及待處理都為 0，執行程序已退出。`cycle.state=RUNNING`、`cycle.complete=false`、`next=INVESTIGATE`，仍有待辦，沒有待核准修改批次。
- **核對方式。** [檢查紀錄](verify-code-logic-2.3.10-continuation/checks.json)記載命令批次、退出碼、耗時、日誌與腳本雜湊。讀取報告、SQLite 和覆蓋查詢，兩次獨立重算得到相同的逐項表，SHA-256 為 `f7a2933f65fad2c3f2378fad98cf088414780cc25dd046cf877530c462bc59f1`。這是兩次核算同一批觀測，沒有宣稱執行了兩輪完整的相同環境。

### 怎麼查一項結果

1. 用 `gates.csv` 的檔名、行號或識別碼定位。`PASS` 代表該欄已達標，其他值是未過原因。以 `7f8855fe1775a2b3` 查庫存練習。商業規則已登錄，仍缺全域預期、路徑和測試證據。
2. 以識別碼連到 `targets.csv`。該表可保留歷史問題編號。是否仍待決以 `gates.csv` 最後一欄及 `blockers.zip` 內的 `questions.csv` 為準。
3. 在 `sources.csv` 按目標識別碼找出組別，再查 `blockers.csv` 的原因、受影響範圍和下一步。對應名稱不能代替規則核定。

### 本次新增與失效的證據

[實測映像與模組對應](verify-code-logic-2.3.10-continuation/lab-image.json) · [失效 16 項與優先 5 項](verify-code-logic-2.3.10-continuation/regressions.csv) · [兩次重放及呼叫端紀錄](verify-code-logic-2.3.10-continuation/regressions.zip)

隔離環境使用離線 Docker、Git 2.43.0、PyYAML 6.0.5、gherkin-official 43.1.1、Z3、Hypothesis、CrossHair。以 98 個無歧義的 Python 名稱對應實際腳本，排除重名。這改變模組載入順序，成果只適用於該環境。沒有更換日常使用的驗證器或下載額外套件。

- 與原始相比，執行多 604 項通過、16 項失效，淨增 588。結構多 10 項、無失效。16 項中有 256 筆輸入因 `changes`、`reconcile`、`bootstrap` 或缺檔而未能正常載入。兩輪各以實際腳本目錄為根，689 筆都進入目標，逐筆與原始紀錄相符。只有 7 筆正常回傳，其餘為 424 筆 AttributeError、257 筆 TypeError、1 筆 ValueError。獨立補驗未更改正式分數。
- 工具建議的前五個 BMAD 入口，原始 29 筆自動參數重放仍有 14 筆參數綁定錯誤和 15 筆建構錯誤。另以 Path、命名參數和實際呼叫者重跑兩次，兩次都進入 5 個入口，確認解析、排序、標籤及巢狀路徑對照。這些觀測不賦予其餘輸入正確的判定。
- 最後一輪對庫存練習取得 268 筆實際回傳。204 筆有預期且吻合，64 筆無適用規則。`replay --full` 的 268 筆全部重現。全案仍有一條未解跨函式流程、兩條未解函式內路徑，候選測試基準未能完整驗證。以下另列針對該題的獨立結果。

## 兩項規則決定

[決議與適用範圍](verify-code-logic-2.3.10-continuation/decisions.json) · [兩輪逐筆實測](verify-code-logic-2.3.10-continuation/exercises.json) · [庫存證明](verify-code-logic-2.3.10-continuation/proof-receipts.json)

| 觸發條件 | 預期 | 第一次實測 | 第二次實測 | 判讀 |
|---|---|---|---|---|
| 期初 5 件，每筆 3 件，編號 1、1 | 8 件，寫入 1 次 | 8 件，1 次 | 8 件，1 次 | 符合 |
| 同一條件，編號 1、2 | 11 件，寫入 2 次 | 11 件，2 次 | 11 件，2 次 | 符合 |
| 會員姓名為 51 至 100 個 A | 預期待確認 | 每個長度皆回傳 409，寫入 0 筆 | 每個長度皆回傳 409，寫入 0 筆 | 依決定保留矛盾 |

### 收貨重送

核定原文為「同編號只入庫一次，結餘 8 件。不同編號各入庫一次，結餘 11 件」。預覽無衝突，只登錄 `Q-6dcd6efe6721dd`，對應 [stock.py 第 1 行](../skills/harness/assets/retry/stock.py#L1) 的 `receive`。原題的判定域為整數期初量 ≥ 0、每次入庫量 > 0、兩筆請求。未將這項決定套用至其他同名程式、故意出錯的變異版或姓名練習。原始練習帳本保留，驗證工作另存決議。

- **兩份乾淨副本。** 期初量 0、1、5、10、25，入庫量 1、3、9、12、30，兩次編號各取 1、2、3。每輪 225 組均符合。若每次都入庫，75 組會失敗。若所有編號都合併，150 組會失敗。原測試各能檢出一個故障。
- **單獨執行。** 268 筆產品回傳重放一致，204 筆適用規則，64 筆超出條件。分支 4／4，路徑 2／4，規則 2／2，基底 2／4。原生測試通過且追到兩處斷言。工具的變異結果為 `NO_OPERATOR`，沒有可替換運算子，不能把手動變異算進工具成績。單獨執行的執行與測試兩項達標，結構與商業邏輯仍是缺證。
- **獨立檢查。** [prove_receipts.py](../tests/verify_code_logic/continuation/prove_receipts.py) 先比對完整函式語法樹，再用 Z3 5.5.0 核對兩筆請求。用 1 表示編號已出現。初始集合為空，`10`、`11` 不可行。`00`、`01` 皆可行，找不到違反上述庫存與次數的解。將初始集合改為非空或套入兩個錯誤邏輯都能產生反例。這項證明依賴該語法樹、人工翻譯的轉移條件與整數模型，不含並行、跨程序、持久化或多於兩筆請求。沒有改寫全案工具的未決路徑。

### 姓名上限

依「保留刻意矛盾的練習，維持待確認」，[saveName](../skills/verify-code-logic/assets/demo/project/profile.ts) 的 `Q-927c9c6cdbd12b` 仍在待確認清單。對每個長度 0 至 101 各測兩次。表單宣告上限 100，程式允許 1 至 100，SQLite 約束允許 1 至 50。1 至 50 回傳 200、寫入 1 筆，0 和 101 回傳 422、寫入 0 筆。只檢查表單屬性、程式與資料庫，未操作瀏覽器或測量複合字元。

兩個暫存對照都跑過。若資料庫放寬至 100，51 至 100 均回傳 200、寫入 1 筆。若程式先擋下超過 50 的輸入，這一段均回傳 422、寫入 0 筆。原檔沒有改動，兩組假設都不算已核定規則。

## 補測和故障對照

[定向檢查與重放](verify-code-logic-2.3.10-continuation/focused.json) · [逐筆輸入與觀測](verify-code-logic-2.3.10-continuation/observations.zip) · [新回歸測試](../tests/verify_code_logic/test_harness_inventory.py)

原快照的六項定向驗證中，工作入口、風險、撤銷、收貨和案例判定均符合。調撥模型觀測吻合，但 [model-template.py](../skills/harness/assets/model-template.py) 缺少可歸屬測試，正式快照保留 `GAP`。

在含 157 個檔案的定向副本納入回歸測試，保留原本的收貨、調撥與案例判定程式。調撥測試枚舉 810 組，檢查不足量不動帳、恰好足量、目的地與總量守恆。基準版通過，四個暫存錯誤版本分別出現 73、325、397、325 次失敗。此處計的是失敗的子測試。兩個新測試檔共 8 項另在斷網容器通過。

| 項目 | 原快照 | 加入測試的副本 | 產品觀測 | 固定案例重放 |
|---|---|---|---:|---:|
| 收貨 | MATCH | MATCH | 104 | 4／4 |
| 調撥 | GAP | MATCH | 103 | 4／4 |
| 案例判定 | MATCH | MATCH | 16 | 16／16 |

三項的 Z3、Hypothesis、CrossHair 皆通過，24 筆固定案例重放無差異。這是定向測試，和 24 場對話盲測無關。更新副本指紋為 `db25ca92366e867bb04f82785028f0ff88a36f0cd67e26199475ef224ea62158`。

### 保留的示範反例

以下是驗證器內建的[倉儲示範規則](../skills/verify-code-logic/assets/demo/project/rules.md)與[跨語言示範規則](../skills/verify-code-logic/assets/full/verify-logic.json)，故障設計用來檢查驗證器能否找出錯誤。這些差異未列入 Harness 主程式缺陷。

| 案例與輸入 | 規則預期 | 第一次實測 | 第二次實測 | 證據 |
|---|---|---|---|---|
| 示範收貨 `[5,3,1,1]` | 8 件、1 次 | 11 件、2 次 | 11 件、2 次 | 204 筆觀測，重放 201 筆，200 筆差異 |
| C# 調撥，a、b、c 各 5、1、0 件，移 2 件 | 3、3、0 件，入 b | 3、1、2 件，入 c | 3、1、2 件，入 c | 97 筆觀測，重放 81 筆，80 筆差異 |
| 會員消費 100 元，折扣及結帳各自呼叫 | 90 元 | 各 91 元 | 各 91 元 | 兩個獨立入口都重現 |

操作更新 103 筆觀測，3 筆固定案例重放相符。姓名示範有 23 筆觀測，重放 12 筆，10 筆與候選假設不同，保留 `QUESTION`。另一組跨語言示範含 7 個函式，81 筆直接案例均成功重放，另重放 5 項證明。折扣另有 22 筆來自結帳的間接呼叫，未重複計入。

## 先前未通過的測試

[原 70 筆逐項結果](verify-code-logic-2.3.10-continuation/recheck70.json) · [428 項測試首跑與重驗](verify-code-logic-2.3.10-continuation/native.csv) · [實際呼叫對照](verify-code-logic-2.3.10-continuation/calls.zip) · [測試批次與雜湊](verify-code-logic-2.3.10-continuation/native.json)

- 原清單包含 Harness 49、verify-requirements 14、驗證器 6 個類別與 VS Code 1，70 筆都有本輪通過紀錄。與下述測試重疊，不相加。
- Harness 371 項與 verify-requirements 57 項，首次 416 通過、4 錯誤、8 略過。縮短 Windows 暫存路徑後重跑 Python 環境建置，在有解析器的工作目錄重跑 C# 組 9／9，再到 Linux 補跑 POSIX 和符號連結。428 項均有通過紀錄，分屬不同環境和批次。
- 另外在 Linux 執行驗證器測試 225 項，VS Code 測試 10 項通過。VS Code 首輪缺少套件，改用本機已核對的快取後完成。
- Python 3.14 的 `sys.monitoring` 以相同檔案雜湊、行號及函式核對，422 項測試連結 504 個入口，共 29,991 組呼叫關係。子程序不在追蹤內。進入函式無法證明斷言有效或預期正確。

## 離線基準逐項判定

[91 項判準與反證條件](verify-code-logic-2.3.10-continuation/benchmark.csv) · [原始評分與規則](verify-code-logic-2.3.10-continuation/scorecard.zip) · [基準彙總](verify-code-logic-2.3.10-continuation/benchmark.json) · [12 項故障檢查](verify-code-logic-2.3.10-continuation/challenge.json)

2.3.10 既有封包經兩次離線核驗，輸出一致。功能 43／43、上手 3／12、計畫 10／12、對話 0／24，合計 56／91 有通過證據。45 組重複、冷重放及對照均通過，12 項竄改都被拒絕，原包均已恢復。29 個分類案例中有 15 個真陽性、14 個真陰性，沒有誤報或漏報。以上限於這組合成案例。

缺證為 UX01、03、04、05、07、08、09、10、11，計畫 P08、P11，及 8 個情境各 3 場對話。未追加付費盲測，未把 2.3.7 的對話成績移至 2.3.10。無法據此證明真人上手速度或與 SpecKit、OpenSpec、BMAD 的相對易用性。

## 逾時、匯入和流程計數

[逾時逐鍵對照](verify-code-logic-2.3.10-continuation/timeouts.csv) · [伺服器生命週期](verify-code-logic-2.3.10-continuation/workflowkit.json) · [原始缺證輸入逐筆重放](verify-code-logic-2.3.10-continuation/replays.zip) · [重放分類](verify-code-logic-2.3.10-continuation/replays.json) · [呼叫端補驗](verify-code-logic-2.3.10-continuation/valid-calls.json)

**全案外層沒有逾時，內層仍有一批逾時。** 迴圈、遞迴界限各 3，單一容器 150 秒，跨函式計數狀態預算 4,096。原始與最後一輪有完全相同的 94 筆 JavaScript 輸入逾時，影響 55 個目標，三次拆分後仍未完成。保留原結果，再以 WorkflowKit 內建的 `BRAINSTORM_IDLE_TIMEOUT_MS=2000`、`BRAINSTORM_LIFECYCLE_CHECK_MS=250` 重跑全部 853 筆直接輸入兩次。伺服器兩次均啟動並因閒置正常退出。94 筆都交回紀錄，40 筆相同回傳、27 筆呼叫例外、23 筆匯入失敗、4 筆不同。縮短閒置時間只用於補驗。

以下以原始工作代號的 41,839 筆輸入為母體。補驗分組會重疊，不能加總成通過數。

| 範圍 | 兩輪重放與限制 |
|---|---|
| Python 40,986 筆 | 12,818 筆回傳一致、25,308 筆例外一致、24 筆不同、2,836 筆缺證。差異含 1 筆 UTC 時間及 23 筆時間與識別碼紀錄不完整 |
| JavaScript 853 筆 | 278 筆回傳一致、310 筆呼叫例外、260 筆匯入失敗、5 筆差異。260 筆另用受限的 VS Code 宿主替身與固定 TypeScript 編譯器，6 筆回傳、254 筆呼叫例外，未驗證真實編輯器 |
| 補支援資料 924 筆 | 410 筆回傳、432 筆例外、82 筆缺證。驗證器自身的驅動程式另以未插樁版本避免遞迴，不把該觀測當成入口覆蓋 |
| 型態與參數 550 筆 | 312 筆看見回傳型態、167 筆缺必要關鍵字參數、71 筆可變參數形狀錯誤。未能序列化結果時，型態資訊不能代替值 |
| 依賴與載入 | 這批原始補驗仍有 1,315 筆缺 Jinja2、53 筆缺 tree_sitter。最後的 Linux 驗證映像實際匯入也失敗。Tk 可找到模組位置，但載入時缺 `libtk8.6.so`。實測內容見 `checks.json` 的 `environment.imports` |

[流程上下界逐項表](verify-code-logic-2.3.10-continuation/flow-bounds.csv) · [計數彙總](verify-code-logic-2.3.10-continuation/flow-bounds.json) · [獨立計數檢查](../tests/verify_code_logic/continuation/bound_flows.py)

工具原本有 1,208 個目標跨函式計數逾預算。以保存的圖及相同深度界限另算，570 個得到相同上下界，其中 342 個為零。其餘 638 個只能證明至少 10⁶⁰⁰，精確值保留未知。核對 1,407 個原有已知計數，另有 14 個原計數已達上限。三輪獨立計數表的位元組一致。小型對照逐一枚舉三節點的 512 種呼叫關係及兩種深度。候選數為零僅描述保存的圖，沒有證明產品分支不可達。

## 如何重驗或推翻

從專案根目錄執行。前兩項僅需 Python 3.11 至 3.14 標準函式庫，未執行產品。清單雜湊須與這份報告內固定值核對。若連本文件和檢查程式都可同時更改，仍需另外保存可信的雜湊副本。`VERIFIED` 僅確認證據內部相符。

~~~powershell
$dir = 'docs/verify-code-logic-2.3.10-continuation'
$tools = 'tests/verify_code_logic/continuation'
$anchor = '9da60c8045469ffb1fdad3be6b089b1bd1fffc757abff02f19c963a8545ade54'
python -I -B -X utf8 "$tools/verify_bundle.py" $dir --anchor $anchor
python -I -B -X utf8 "$tools/check_tampering.py" $dir --anchor $anchor
python -I -B -X utf8 tests/verify_code_logic/test_flow_certificates.py -v
python -I -B -X utf8 benchmarks/verify_code_logic/bench.py verify --bundle docs/verify-code-logic-benchmark/2.3.10/evidence.zip --anchor dd68607adad533bcf7a129f192c85b889243d5c376cd281c80136675923a18b4
~~~

[清單](verify-code-logic-2.3.10-continuation/manifest.json)涵蓋 31 份檔案。第一項會重算目標、核定狀態、基準、重放、漏項、呼叫與四項分母，並執行 8 個內建反證。第二項另複製 8 份暫存資料，依序改位元組、移走檔案、錯批姓名、篡改達標欄、截短測試、虛報盲測、刪減入口與改寫逾時紀錄。後六種重做清單雜湊。8 份皆被預期的檢查拒絕，前後原件核對通過。任一遭接受、任一觀測重放不同或原件雜湊漂移，均須撤回相應結論。

### 重跑定向實測

[驗證輸入](verify-code-logic-2.3.10-continuation/inputs.zip)包括核定答覆、原快照檔案雜湊、檢查目錄、庫存原始碼、單題資料庫與測試。使用已備妥原始摘要映像的 Docker。下列實測建立斷網暫存副本，只讀取與原檔雜湊一致的練習。證明步驟使用裝有 `z3-solver==5.5.0` 的 Python。實際環境在本機 Harness 的快取內。

~~~powershell
$tmp = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
Expand-Archive -LiteralPath "$dir/inputs.zip" -DestinationPath $tmp
python -I -B -X utf8 "$tools/exercise_decisions.py" --root . --report "$tmp/original" --out "$tmp/observed.json"
python -I -B -X utf8 "$tools/check_mutations.py" --root . --report "$tmp/original"
$solverPython = Join-Path $HOME '.harness/environments/674358fd955e23d8e37a9819e68fde00b5321316ea9ee189901da357870fe5da/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $solverPython)) { $solverPython = 'python' }
& $solverPython -I -B -X utf8 "$tools/prove_receipts.py" --root "$tmp/stock-product" --report "$tmp/20261229T044938762552Z" --out "$tmp/proof.json"
~~~

本輪已從解壓的資料重跑這三項。對照 `exercises.json`、`focused.json` 的 `mutations` 與 `proof-receipts.json`。改變已核定的例子、讓合併或重複故障逃過測試、讓未走到的兩條路徑變為可行，都會推翻相應結論。

### 同機原工作查詢與續跑

原快照、SQLite 與完整日誌保留在本機使用者目錄的 `.verify-code-logic-bench`。封包沒有附上完整原始專案、整個全案資料庫、Docker 映像或所有原始日誌。沒有原快照或缺少相同映像時，只能核驗已封裝的證據和可重現的子集。重算全案須保留同一份 `extension/evidence.json`、同一專案和工作目錄。

~~~powershell
$cache = Join-Path $HOME '.verify-code-logic-bench'
$prior = Join-Path $cache 'harness-recheck-20261229-0857'
$lab = Join-Path $cache 'harness-evidence-20261229-1158'
$logic = Join-Path $env:CODEX_HOME 'skills/verify-code-logic/scripts/logic.py'
$originalProfile = $env:USERPROFILE
$originalHome = $env:HOME
$context = @('--root', "$prior/snapshot", '--work', "$prior/analysis", '--evidence', "$lab/extension/evidence.json")
try {
    $env:USERPROFILE = "$lab/lab"
    $env:HOME = "$lab/lab"
    python -I -B -X utf8 $logic coverage --blockers --delta --hotspots @context
    # 需要重放收貨練習時啟用下一行
    # python -I -B -X utf8 $logic replay --full --check 7f8855fe1775a2b3 --executor docker --timeout 150 @context
    # 具備新證據後啟用下一行以續跑原範圍
    # python -I -B -X utf8 $logic cycle --resume --executor docker --timeout 150 --batch-size 3072 --flow-state-limit 4096 --max-batches 20000 @context
} finally {
    $env:USERPROFILE = $originalProfile
    $env:HOME = $originalHome
}
~~~

重放 16 個失效目標與 5 個優先入口可用下列命令。以第一次查詢所用的 `$prior` 與前一節新建的 `$tmp` 為基準。`--target` 可重複指定，省略時維持原先只挑 Python 匯入失敗的行為。未知識別碼會被拒絕。原始 40,986 筆快取重算後，索引與修改前完全相符。

~~~powershell
$run = "$prior/analysis/full/20261229T044207117705Z"
$image = (Get-Content -Raw -Encoding utf8 "$dir/lab-image.json" | ConvertFrom-Json).image
$ids = foreach ($row in (Import-Csv -Encoding utf8 "$dir/regressions.csv")) { '--target', $row.識別碼 }
python -I -B -X utf8 tests/verify_code_logic/replay_imports.py --root "$prior/snapshot" --report $run --image $image --out "$tmp/isolated" @ids
python -I -B -X utf8 tests/verify_code_logic/recheck_examples.py --root "$prior/snapshot" --inventory "$run/inventory.json"
python -I -B -X utf8 tests/verify_code_logic/replay_workflowkit.py --root "$prior/snapshot" --report $run --out "$tmp/js"
~~~

## 仍待處理的前三項

1. **執行入口與環境。** 將已實測的腳本目錄、建構參數、呼叫端及伺服器啟停條件分別對應至原工作。Linux 仍缺相依套件。`verify-code-logic` 的全案指南要求取得明確下載許可才使用 `prepare --fetch`，本輪限既有離線材料。
2. **結構與測試。** 核實 638 個仍無精確計數的呼叫圖與動態派送，將有依據的測試及有效斷言歸屬到目標，以獨立故障對照逐項檢查。新測試若要納入全案，需另建含該測試的版本並保留本次比較基準。
3. **規則與基準。** 逐組比對 3,568 個未決問題的適用範圍、單位、版本與副作用。核定庫存域外條件前不推定負值行為，姓名練習依指定保持未決。未取得本版獨立對話收據前，35 項離線無法判定的要求維持缺證。
