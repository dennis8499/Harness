# Harness 6.2 驗收案例與發行條件

[實作計畫](plan-v6.2.md) · [規劃階段的決策模型](specs/harness-62-policy/development-spec.md) · [6.1 發行紀錄](verification-v6.1.md)

**6.2.0 實測結果見[發行驗證紀錄](verification-v6.2.md)。** 下列 46 筆為產品驗收規格，表格列出應觀測的結果。決策模型通過、6.1 實測通過及 6.2 產品驗收分開記錄。

### 已完成的規劃檢查

九項決策模型各自通過 Z3、Hypothesis 和 CrossHair。另按各模型已定義的有限範圍逐一比對共 409 組輸入，結果與獨立預期一致。G 組 13 種情境乘上 4 個目標，共 52 格與模型相符。這些檢查假設上游已提供正確事實。下列案例另行查驗實際的事件解析、檔案完整性、測試隔離與 CI 程序。

只查現有紀錄可執行下列第一行。其餘指令用於重新建立規劃證據及核對矩陣，與文末的產品發行流程分開。

~~~powershell
python -I -B -X utf8 verify-requirements/scripts/bootstrap.py --status docs/specs/harness-62-policy
$ready = python -I -B -X utf8 verify-requirements/scripts/bootstrap.py --setup-only
if ($LASTEXITCODE -ne 0 -or $ready -notmatch '^READY ') { throw '規劃驗證環境未就緒' }
$python = $ready.Substring(6)
& $python -I -B -X utf8 docs/specs/harness-62-policy/verification/test_properties.py
if ($LASTEXITCODE -ne 0) { throw '決策或矩陣不符' }
python -I -B -X utf8 verify-requirements/scripts/bootstrap.py docs/specs/harness-62-policy
~~~

## 測試準備

- 每筆使用獨立暫存工作區、乾淨設定與合成資料。只在測試副本注入錯誤。保留修改前後的工作檔、產品及共用規則摘要，記錄產品命令啟動次數。每個負向案例只改一個條件，回復該條件後重跑對照組。
- 同時涵蓋直接呼叫 Python、已解壓的獨立 Skill、已安裝 VSIX 和獨立 CI 工作區。CI 以實際程序讀取 stdout、stderr 和結束碼。不得只比對畫面文字或替身回傳值。
- 先在 6.1.0 重現 B 組。6.2 的正向案例沿用一致輸入，需附工具版本、工作代號、計畫版本、產品版本、事件及收據定位。沒有對應證據列為待驗。舊版缺陷重現成功只代表測試有辨識力。

| ID | 6.1 現況與對照 | 6.2 保留或改進 |
|---|---|---|
| B01 | 執行會員、兩倉、重送。原 43 項產品測試通過，13 個指定產品反例被辨認。會員略過回滾斷言時仍有 36 項通過，漏抓 `FAULT-6` | 原三組基準不變。略過斷言仍由產品反例阻擋。新增通知練習另計 |
| B02 | 在原會員成功回傳前加一段模擬通知。36 項及 8 個反例通過。審查漏填該 CHANGE 時失敗 | 保留漏審變更會失敗的測試。另以 R01–R04 證明有明確禁止通知需求時可提早失敗 |
| B03 | 執行詞彙與會員待審範例的 `status --brief` 和 `summary`，觀察 `WAITING_DECISION`／`PENDING` 與 `DRAFT` 都可回 0 | 舊查詢仍可正常取得結果。新關卡依目標回 3 或 2 |

<a id="regression"></a>
## R 組 · P0 缺陷修正如何延續到下一件工作

**主情境**　工作 A 與 B 位於同一個合成 Git 專案，採一般 `init` 建立。先明訂「修改個人顯示名稱時不得發送通知」。測試用記錄器注入通知介面，核對正確儲存、回傳值和呼叫次數。另用應通知的獨立操作證明記錄器確實連得到通知介面。所有傳送都停留在記憶體。練習包維持 `sample` 標記，另外驗證不能將其合成授權共用。

| ID | 安排與操作 | 必要觀測 |
|---|---|---|
| R01 | A 的舊程式在更新成功後多呼叫一次。執行具名 `test_no_notification` 的 red，再修正並跑 final | 原程式呼叫 1 次，在 `unexpected profile notification` 斷言失敗。修正後儲存成功、呼叫 0 次。應通知的控制組呼叫 1 次 |
| R02 | 在正確版的暫存副本用 FAULT 加回同一呼叫。依序改成跳過測試、例外退出、其他測試失敗及錯誤訊息 | 只有同名測試、同一指定斷言、舊缺陷重現和完整報告可作證。其他各組缺乏有效反例，不得發布 |
| R03 | A 完成回顧並同意發布後，在 B 改同一處理器。保持方法名，改用 B 自己的 CLAIM／CASE／TEST／FAULT 編號 | 自動綁定至 B 的唯一檢查。B 的 final 重跑控制組及反例，追溯同時保留 A 的來源與 B 的收據 |
| R04 | B 再度加入通知，甚至準備一份涵蓋全部 CHANGE 的審查資料 | B 的具名產品測試在實作審查之前失敗，`gate --target verify` 回 1。修正並重跑才恢復。舊審查不可沿用 |
| R05 | 逐項移除必要的結案處置，重複填同一來源，或以另一審查階段的同名編號代替。另測合法人工處置 | 不完整時維持 ACCEPTED，列出缺漏鍵。人工處置須具體且不計入自動防錯，不能共用。沒有應處置項時照常完成 |
| R06 | 僅預覽、取消、拒絕、沿用實作或詞彙同意、發布未結案或練習工作 | 共用檔內容與存在性不變，未建立授權事件。合法工作不因拒絕共用而失去 COMPLETE |
| R07 | 兩個工作從同一目錄版本預覽。先提交 A，再送 B。另測重送 A、鎖衝突與原子替換前失敗 | B 的過期提案遭拒。重送 A 不新增版本，鎖衝突不刪別人的鎖。失敗後仍能開啟原目錄，重新預覽可恢復 |
| R08 | 建立 B 後在其他工作更新或退役規則，再重訂 B 的任務路徑，並新建 C。另改寫或移除 B 的快照 | B 仍按原快照重新比對範圍，顯示目錄異動。C 使用最新有效集。竄改快照無法沿用已發布計畫或驗收 |
| R09 | 用 `forbid_import` 建立成對片段，交換好壞片段、未命中、同時命中其他違規、待查，再用合格片段發布 | 前述錯誤均無自動證據。合格規則在後續工作不需重新宣告即可攔截同類依賴 |
| R10 | 命中後只沿用 CASE 編號、漏掉 FAULT、綁定兩筆、不同 Repo 同名方法或用人工觀測替代測試 | 預檢列出規則及缺口，計畫無法通過。都未執行目錄提供的字串或工作 A 的命令 |
| R11 | 改名、刪除、修改測試檔、父目錄任務、`src/UI/` 與 `src/UIX/`、不同庫代號及無關庫 | 兩端或路徑相交才要求重驗，目錄同字首不誤判。不可因切換代號或移除測試逃過檢查 |
| R12 | 對目錄注入重複 ID、未知型別、任意命令、越界路徑、連結或損毀 JSON。回顧完成後修改 `prevention.json` | 損毀或非法目錄阻止新工作採用，不執行任何命令。回顧檔被改後，原驗收可保留，`complete` 與發布均停止 |

<a id="static"></a>
## S 組 · P1 靜態檢查

每個新增路由都跑已核定及未核定兩組，並從未改動的舊宣告建立對照。將產品命令接到只記錄啟動次數的測試程式。需要驗收收據的案例改用真實測試報告。以下 `lint` 皆指不帶任務篩選的完整掃描。

| ID | 安排與操作 | 必要觀測 |
|---|---|---|
| S01 | Python 實際 `@router.post("/stock")`、前置 `#` 註解、文件字串、一般字串、跨行裝飾器 | 只有實際裝飾器產生 `POST /stock`。核定後通過。未核定時列出行列、名稱及修正方式 |
| S02 | C# `app.MapPost("/stock", Receive)`、單行與區塊註解、字串，另測 `[Route("members")]` 與 `[HttpPatch("name")]` | 只辨認真正的 `POST /stock` 和 `PATCH /members/name`。屬性前綴不重複或遺失 |
| S03 | Python 與 C# 新增未核定 DTO、移除必要函式、只保留同名字串或註解、在未登錄的產品新檔宣告 API | 各項明確違規均可定位，字串與註解不構成存在證據。同庫不同檔的核定不能代用 |
| S04 | 修改既有檔案但僅移動舊宣告行號、同檔新增重複宣告，再將宣告搬到未核定路徑 | 舊項不重報，新增次數與新檔位置各自辨認。刪除側繼續列入 CHANGE |
| S05 | Python `from storage.db import save` 與 C# `using DB = Product.Storage.Sql`，再分別改用 `storage_tools`、`Product.StorageTools` | 明列的禁止區段及子區段被擋，名稱相似的合法相依通過，保留本地及共用規則來源 |
| S06 | 變數路由、插值、群組路由、條件編譯和無法解析的別名 | `NEEDS_REVIEW` 與 2。可跑 final 收集證據，`gate verify` 仍回 2，審查範本逐項列出穩定 ID |
| S07 | S06 先漏填、引用舊收據、核對出未核定的 API，再填可定位的同版合法實證，最後修改產品 | 只有合法實證可解除待查。保留機器結果與人工判斷。修改後原判斷失效。人工不可覆蓋 FAIL |
| S08 | 拿掉 C# 解析器、讓解析器逾時或回傳破損結果，輸入錯誤語法及無效編碼。另跑純 Python 專案 | 必要解析不完整時 `UNVERIFIED` 與 2，green／final 啟動產品命令 0 次。不自動安裝。純 Python 不受 C# 環境缺席影響 |
| S09 | TASK-1 正常、TASK-2 有明確違規。依序跑局部 lint、`test --only TEST-1`、green、final、red | 局部結果標註範圍。正式前置掃描涵蓋兩項任務，前三種產品成功路徑均在命令啟動前停止。red 可記錄真實失敗，不能替代 final |
| S10 | 全人工驗收工作執行 `observe`。另在掃描完成至寫入收據間改動產品或規則快照 | 人工路徑也需要完整掃描。變動後無可用的成功收據，重新掃描正確版本後才可續作 |
| S11 | 重跑既有 HTML 表單、SQL 建表及 JS／TS 字面路由案例。另加註解與可辨認的動態呼叫 | 現有明確宣告保留，註解不被當成新增宣告。已辨認的動態呼叫列待查，未支援範圍明列 |
| S12 | 同一版本在 CLI、測試前置與 VS Code 比對診斷，再重跑兩次。檔案中含啟動時會寫入的頂層程式 | ID、排序、規則及位置一致。單次 `test` 全案掃描一次。解析過程不載入專案，頂層程式從未執行。唯讀查詢不改檔 |

<a id="gate"></a>
## G 組 · P1 CI 放行矩陣

依序執行 `gate <id> --target plan`、`verify`、`accept`、`complete` 四次。每一格是程序結束碼。0、1、2、3 分別對應 `PASS`、`FAIL`、`UNVERIFIED`、`WAITING_DECISION`。表中的前一階段條件均已滿足，除非案例特別說明。

| ID | 當下條件 | plan | verify | accept | complete |
|---|---|---:|---:|---:|---:|
| G01 | 仍有必答的詞彙或業務問題 | 3 | 3 | 3 | 3 |
| G02 | 規格通過，計畫尚待審查 | 2 | 2 | 2 | 2 |
| G03 | 計畫審查明確 FAIL | 1 | 1 | 1 | 1 |
| G04 | 已通過計畫審查，尚無實作指示 | 0 | 3 | 3 | 3 |
| G05 | 已授權尚未開工、只改了檔案、只有 red／green、必要 `--only` 尚未跑齊 | 0 | 2 | 2 | 2 |
| G06 | 本次 final 明確失敗、指定反例存活或測試前置有已封存的明確違規 | 0 | 1 | 1 | 1 |
| G07 | final 成功但一筆必要人工實證或動態宣告仍待查 | 0 | 2 | 2 | 2 |
| G08 | 本版產品證據已齊，無待查，實作審查尚未完成 | 0 | 0 | 2 | 2 |
| G09 | 同 G08 的產品證據仍有效，實作審查明確 FAIL | 0 | 0 | 1 | 1 |
| G10 | 實作審查通過，停在 acceptance READY，未執行 accept | 0 | 0 | 2 | 2 |
| G11 | 已驗收，回顧未完成、缺必要處置或回顧內容被修改 | 0 | 0 | 0 | 2 |
| G12 | 回顧完整，包括使用者未同意共用的情況 | 0 | 0 | 0 | 0 |
| G13 | 已發布計畫的指紋失效、必要 Git 物件或本機基準缺失、歷程損毀、讀取中版本改動 | 2 | 2 | 2 | 2 |

**矩陣附加檢查**

- 每次呼叫保存原始結束碼、JSON、必要 ID 與下一步。驗證 `schema`、`work`、`target`、`verdict`、`exit_code`、`phase`、`state`、`revision`、`subject`、`reasons` 和 `next`。CLI 目標與原有工作目標分開。缺工作、未知目標及缺參數回 2。輸出損毀、代號不符或結束碼與判定矛盾時 CI 必須失敗。
- 在 G12 後分別注入新事件。只修改核准範圍內產品且仍滿足計畫契約時退回 G05。相同產品重新執行成功的 final，需新審查，退至 G08。只有回顧檔變更退至 G11。若修改凍結輸入，依 G13 處理。各組從原始 G12 副本單獨開始。
- 在 G13 的乾淨 Git 工作區補回原始 blob，再查同一工作應回 G12。缺本機基準時回 `BASELINE_MISSING`，確認沒有把當前版本當舊版。缺少僅供驗收或回顧使用的紀錄時不影響前兩關。
- 比對查詢前後的檔案內容及事件數。阻止安裝、模型、產品程式和網路入口被呼叫。查詢永遠不寫入證據、不進行審查、不產生授權。

## X 組 · 相容性、整合和交付

| ID | 操作 | 放行條件 |
|---|---|---|
| X01 | 以原工具重開 6.1 已完成與待審工作，另用 6.2 讀取。重跑原有 1.0–6.0 舊工作保護 | 6.2 不會改寫舊目錄、補造快照或承認舊收據為 6.2 通過。原包仍可續作。新工作正常建立在 `.harness/specs` |
| X02 | 在獨立 VS Code 設定檔裝 VSIX，實測四個新命令、全部舊命令註冊、預覽取消及不合法回應 | 診斷與 CLI 相同。結束碼 1、2、3 均不誤報成功，取消零寫入，其他操作沒有隱含的發布或授權 |
| X03 | 在 Windows x64 與 Linux x64 以 CPython 3.11、3.14 各跑核心、C# 解析與關卡測試，3.12、3.13 各做安裝及解析冒煙測試。Windows 加跑 Node、VSIX 和中文路徑 | 各環境均能重建鎖定套件。缺 C# 環境仍可查看工作、查驗既有證據和執行純 Python 專案。缺少必要工具列為未驗 |
| X04 | 以乾淨執行器跑 GitHub Actions 範例，測試同庫子目錄、多庫、非 Git 本機快取缺失、髒工作樹、舊收據、G04 與 G12 | 每種狀態與 G 組輸出一致。日誌和報告放在受測目錄外，不上傳原始碼快取，不啟動專案命令 |
| X05 | 重建 VSIX、Skill 與練習 ZIP，重放四個原練習與新增通知練習。比較原始碼、解壓內容、文件連結、歷史檔案及清單 | 同版工具逐檔一致。25 個既有發行包及過去的範例內容不變。新增三份封裝，全數通過 ZIP 完整性與 SHA-256 比對。練習包無有效工作授權 |
| X06 | 從 6.1 安裝升級、取消、自訂檔衝突、替換中斷，再於分開工作區復原 6.1，並用相同輸入查舊工作 | 預覽及取消不寫入。原安裝完整備份，自訂檔保留。任何失敗保留可重建原件，6.2 與 6.1 的工作和規則互不覆寫 |

## 實作後的執行順序

以下指令為 6.2 交付時要能執行的 PowerShell 流程。含打包和寫入新發行檔的步驟只在獨立發行工作區執行。

1. 先將 `tests/release_examples.py`、`tests/verify_release.py` 和 `.gitattributes` 的新輸出改為依版本定位。保護 `docs/example-v6.1/`、`language-demo-v6.1.md` 和 `replay-v6.1.json`，保存打包前歷史檔案清單。
2. 將 R、S、G 組加入 `skills/harness/tests`，分別由 `test_guards.py`、`test_static_checks.py`、`test_gate.py` 驗證。B、X 組沿用及擴充發行、整合與 extension host 測試。測試名稱包含案例編號。CI 在每條命令後檢查結束碼，不用後一條成功掩蓋前一條失敗。
3. 以實際包重跑 A → B、G01–G13、安裝和復原。發行後持續比較首批工作的規則命中數、無法綁定原因、靜態待查和誤報、提前攔下的測試次數與各關卡阻擋原因。只整理既有本機紀錄，不自動上傳。

~~~powershell
$ready = python -I -B -X utf8 skills/harness/scripts/bootstrap.py --setup-only
if ($LASTEXITCODE -ne 0 -or $ready -notmatch '^READY ') { throw '驗證環境未就緒' }
$python = $ready.Substring(6)
python -I -B -X utf8 skills/harness/scripts/bootstrap.py --setup-csharp
if ($LASTEXITCODE -ne 0) { throw 'C# 解析器未就緒' }
& $python -I -B -X utf8 -m unittest discover -s skills/harness/tests -v
if ($LASTEXITCODE -ne 0) { throw '核心測試失敗' }
python -I -B -X utf8 tests/test_skill_dialogue.py -v
if ($LASTEXITCODE -ne 0) { throw '對話回歸失敗' }
node --test vscode-extension/test/runner.test.js vscode-extension/test/commands.test.js
if ($LASTEXITCODE -ne 0) { throw '擴充套件測試失敗' }
python -B -X utf8 vscode-extension/build.py
if ($LASTEXITCODE -ne 0) { throw '打包失敗' }
& $python -I -B -X utf8 vscode-extension/test/smoke.py
if ($LASTEXITCODE -ne 0) { throw 'VSIX 實機測試失敗' }
& $python -I -B -X utf8 tests/release_examples.py
if ($LASTEXITCODE -ne 0) { throw '練習專案失敗' }
python -I -B -X utf8 tests/verify_release.py
if ($LASTEXITCODE -ne 0) { throw '發行核對失敗' }
~~~

**發行判定**　46 筆案例各有通過證據，52 格關卡結束碼及 JSON 一致，原回歸套件無新增失敗。平台限定測試可在不適用環境註記略過，須附適用平台的通過紀錄。所有缺證、非預期放行、舊工作覆寫及未授權共用都阻止發行。在 `docs/verification-v6.2.md` 逐項列出環境、版本、測試名稱、預期與實測、失敗控制組、證據位置、包摘要及未涵蓋風險。合成核定及合成審查須明示。
