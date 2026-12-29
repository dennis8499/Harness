# Verify Code Logic 的獨立驗證基準

[第一次使用技能](../../docs/verify-code-logic.md) · [2.3.10 全案重驗](../../docs/verify-code-logic-2.3.10-full.md) · [2.3.8 驗收結果與限制](../../docs/verify-code-logic-benchmark/README.md)

想看一筆可推翻的實例，在這份原始碼根目錄執行下列命令。

```powershell
python benchmarks/verify_code_logic/bench.py reproduce --case E03
```

E03 保持「收費為數量的 3 倍」這條規則不變。輸入 3，初始費率 3 時應得到 9。把外部模組的費率改為 5，增量及全新執行都應得到 15，並確認違反原規則。復原後應重新得到 9。任一次沿用舊答案，或看見 15 卻仍宣告符合，都會推翻這個判定。

## 三種驗證方式

| 目的 | 指令與限制 |
|---|---|
| 核對已封存證據 | `python benchmarks/verify_code_logic/bench.py verify --bundle docs/verify-code-logic-benchmark/evidence.zip`。只用 Python 標準庫，不執行封包中的程式。 |
| 重新做兩輪實驗 | `python benchmarks/verify_code_logic/bench.py offline`。不使用 AI，不主動下載。完成後列出新目錄、報告與 SHA-256。 |
| 連同對話實測 | `python benchmarks/verify_code_logic/bench.py release --live`。會使用已登入的 Codex 與模型額度。八情境各三次，最長每次 30 分鐘，不重抽。 |

請在受信任的工作目錄執行基準。若已解壓證據包，可在其根目錄使用同樣的相對指令，將 `--bundle` 指向原始 ZIP。收到未知來源的 ZIP 時，只用自己信任的基準執行 verify，勿直接執行其中的程式。建議在 verify 後加 `--anchor <獨立取得的64位SHA256>`。預設讀 ZIP 同名的 .sha256。相鄰檔案可一同被替換，不能單獨證明作者身分或執行歷史。

其他命令也由 `python benchmarks/verify_code_logic/bench.py` 啟動。

| 子命令 | 作用 |
|---|---|
| `inspect` | 讀取真正的 CLI 說明，列出 12 個命令、38 種選項、安裝的 2 種選項、8 個階段及對應要求。登錄不代表每一種參數排列皆已實跑。 |
| `challenge --bundle evidence.zip` | 重新評估並逐項顯示 12 種篡改、拒收原因及復原結果。 |
| `export --bundle evidence.zip --out audit-view` | 驗證後只匯出報告與 JSON 收據。開啟 REPORT.html 可依狀態、群組、語言及關鍵字篩選。 |
| `reproduce --case C01` | 重建滿額折扣的正例、兩種錯誤、缺規則、弱測試與復原情境。可換成任一獨立功能編號、UX02 或 UX06。 |
| `release --live --captures <兩輪收據目錄> --trials <整批對話目錄>` | 以同版已完成資料重建報告。缺少任一槽位或指紋不符即拒收，不會補抽。 |

輸出預設寫入使用者目錄下的 `.verify-code-logic-bench`，可加 `--out <新目錄>`，不覆寫舊結果。離線工作可用 `--jobs 1` 降低同時執行量。只有明確要求時才在 release 加 `--allow-fetch` 讓額外的合成專案執行 prepare --fetch。

## 實驗條件

- Python 3.11–3.14。重做實驗需要已備妥的技能鎖版 Python 環境、Docker、對應映像及語言工具。可用 `python -I -B -X utf8 skills/verify-code-logic/scripts/logic.py prepare --root skills/verify-code-logic/assets/full` 查缺件。啟動 Docker、補齊缺少的工具後以新目錄重跑。缺少收據會保留為缺證。
- 只測此工作區的技能。每一組使用新的暫存專案，第二輪把技能與基準逐檔複製到獨立目錄，以新程序執行。兩輪共用主機及離線工具快取，沒有宣稱獨立硬體或跨平台驗證。
- Docker 隔離與五語言案例使用真實容器。其餘自建算術與流程夾具依情境使用本機執行器，包括可控的中斷測試。沒有受測專案路徑參數。請勿以未審查程式取代合成來源。原生 TRX 與 Cobertura 使用合成收據驗證解析與拒收，沒有執行外部產品的原生測試。
- 盲測以新的 Codex CLI 短暫工作階段執行，模型固定為 gpt-6-luna，推理強度 max，不更換供應者。只提供合成專案、已審閱的示範輸入、技能及限定介面。模型不能使用 shell、網頁搜尋、子代理或讀取答案檔。收費、重送及授權的預期由評分器另行保存。這測量導引、工具操作和解讀，未測由空白專案自主撰寫任意模型的能力。
- 21 次第一句固定為 `$verify-code-logic 請幫我驗證這個專案的邏輯`。另 3 次指定只診斷、查進度及重放。記錄工具呼叫、使用者決議、程式指紋、外部命令結果及對使用者的文字。只在模型使用 ask 時交付腳本化回覆，若停在自然語言提問則不推測後續結果。無答覆時未修改只能證明等待。無法證明有收到核准或暫緩。角色、語氣與可讀性只以明列的可觀測條件判讀，無真人評測。
- 啟動第一個對話即發生連線或登入故障而沒有工具事件時，保留其餘 23 個缺證位置。匯出前請檢查對話及日誌。本機執行不會發佈報告、安裝全域技能或建立 CI。

## 查驗方法與分母

`REQUIREMENTS.json` 是 43 項功能、12 項上手及 12 項驗證計畫的逐項清單。另有 24 個對話試次。需求包含前提、來源、預期、反例、指令與證據位置。12 項上手中 3 項可離線驗證，9 項需對話。P08、P11 也需對話。僅在全部適用要求通過時才宣告 OFFLINE_PASS，完整驗收必須 67 項與 24 次對話皆通過。

每一輪在建立收據前凍結版本、原始碼、真值與要求。原生 CLI 是獨立程序。基準不匯入技能實作、原單元測試或舊評分。以人工計算的有限真值檢查輸入、模型、產品、重複觀測與有效控制。比較兩輪的是各項語意判定與數值，時間、暫存路徑和工作識別碼可不同。所有已通過的 45 項獨立測試另做一個針對該條件的錯誤注入、缺證與復原。協定型篡改可使用專用的假收據，只進入負向測試，不計入任何 AI 成績。

29 個分類真值只各計一次。包含 3 個折扣版本、7 種交易的正反組、5 種語言的正反組及 2 個費率版本。精確率為 TP/(TP+FP)，召回率為 TP/(TP+FN)，誤報率為 FP/(FP+TN)，漏報率為 FN/(TP+FN)。有未知觀測或分母為零時對應比例為 null。這些數字不能推估使用者實際專案的錯誤率。修正鏈的分母固定為 1 組命令列與 3 組對話。資料表中的通過代表驗收條件成立，包含受測程式正確拒收錯誤資料的情況。

| 結果 | 意義 |
|---|---|
| PASS | 所有必要觀測與對話皆符合 |
| OFFLINE_PASS | 離線子集符合，其餘保留缺證 |
| FAIL | 至少有可驗算的違反或兩輪矛盾 |
| UNVERIFIED | 沒有足夠證據，包括環境中斷、沒有答覆或無完整續作 |
| INVALID | 版本、指紋、結構或證據鏈不成立 |

verify 的 integrity 為 VERIFIED 只代表收據可重算。整體 PASS 或 OFFLINE_PASS 退出碼為 0，FAIL 或 UNVERIFIED 為 1，無效輸入為 2。challenge 與 export 回報的是該操作本身是否成功。封包內的 MANIFEST、CAPABILITIES、fixtures、oracle、observations、execution-logs、counterexamples、agent-trials、usability、reviews、challenges、reproduce 及 SHA256SUMS 可逐項交叉核對。離線包不含實際 agent-trials。

測試基準本身可執行 `python -I -B -X utf8 benchmarks/verify_code_logic/test_benchmark.py -v`。標準庫測試涵蓋介面漂移、缺證、帳戶錯置、核准順序、重複對話、壓縮檔篡改、重算與封包不執行程式。

## 對話轉接器版本

初次固定配額的試次保留原始轉接器與原判據。封包的 agent-trials/runner.txt 保存實際使用的程式，僅供核對。第一版把「續跑」固定送到 cycle，因此無法驗證以 full 暫停後的續作。第二版讓單案查詢及重放沿用原檢查清單，記住暫停命令，原工作使用 full 就送 full --resume，並明示 ask 是接收決議的管道。第一版的缺證不能用第二版結果補記通過。

第三版沿用這兩項路由修正，並記住暫停時的任務識別碼。原任務尚未續跑時會拒絕另開全案。長回覆僅縮短顯示內容並標記 `_partial`，完整收據保存在試次中。只有 ask 能取得腳本化答覆。核准情境會分別核對觸發輸入與兩個檔名，確認收到當批核准及失敗測試後才接受一次程式修改。這些約束是實驗環境的一部分，不能由此推論其他工具也會自動阻擋寫入。

使用 `python -I -B -X utf8 benchmarks/verify_code_logic/transport_check.py <新收據檔名.json>` 可測試第三版轉接器。腳本透過標準輸入輸出呼叫同一套工具，用真實 CLI 與 Docker 驗證單案查詢與指定重放、續作、暫緩及核准修正，沒有喚起模型，也不計入 24 個盲測名額。

[2.3.5 的整批結果](../../docs/verify-code-logic-benchmark/2.3.5/README.md)與新版分開保存。第三版開始前即在 `agent-trials/plan.json` 記錄六個評分與測資檔的指紋、要求、真值及試次清單。原始碼中的測試會用相同判據核對舊批次能否再次顯示原來的失敗與缺證。重算不會執行封包中的程式。
