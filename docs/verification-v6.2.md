# Harness 6.2.0 發行驗證紀錄

2026-12-23（Asia/Taipei） · [設計](plan-v6.2.md) · [46 筆驗收規格](acceptance-v6.2.md) · [實測資料](evidence-v6.2.json) · [GitHub Actions](https://github.com/dennis8499/Harness/actions/runs/51341680593) · [SHA-256 清單](../dist/SHA256SUMS.txt)

**發行判定為通過。** 46 筆案例均取得預期結果，52 格關卡判定及結束碼一致。八組 CI 工作全部成功。發行核對比對 28 個 Harness 封裝、113 個 Skill 檔案及 382 個文件連結，25 個歷史封裝的位元組未變。

**驗收對象**　發行內容對應提交 `6cc2691`。舊版基準為 `f3e5c5a`。產品程式、解析器、SQLite 交易、測試、反例、Git 物件與 VSIX 均實際執行。測試工作中的核定、授權、審查和回顧為隔離環境的合成資料。通知只寫入記憶體，不會發送郵件。下載的練習包沒有實作授權。

**環境**　Windows x64、CPython 3.14.7、uv 0.13.1、Git 2.56.1.windows.2、Node 24.21.0、VS Code 1.151.1、vsce 3.6.2。Windows 上使用既有 vsce 入口打包。Python 的模型和 C# 分為兩個鎖定環境，後者使用 tree-sitter 0.27.0 與 tree-sitter-c-sharp 0.25.0。

**執行範圍**　完整套件有 212 項。另跑 13 項對話測試、9 項 Node 測試、VSIX 主機、練習包、升級復原和發行核對。核心套件在 Windows 與 Linux 的 Python 3.11、3.14 執行，3.12、3.13 重建兩套環境並執行語法測試。各組詳見[執行器](../tests/ci_62.py)及[驗收工作流程](https://github.com/dennis8499/Harness/blob/22fbcf15ba846ccf36e79a0e13227822c19b9589/.github/workflows/harness-62.yml)。執行前檢查封裝摘要及來源檔，測試報告保存在產品目錄之外。

| 作業系統 | 完整套件 | 安裝及語法測試 |
|---|---|---|
| Windows x64 | 3.11.9、3.14.11 各通過 211 項，略過 POSIX 專用權限 1 項 | 3.12.10、3.13.17 各通過 8 項 |
| Linux x64 | 3.11.18、3.14.11 各通過 212 項，包含權限與符號連結 | 3.12.16、3.13.18 各通過 8 項 |

本機 Windows 另以 3.14.7 驗證。由於本機無法建立符號連結，該案例在 GitHub Windows 與 Linux 執行器驗證。四組完整工作均執行發行包版本的 52 格產品矩陣及 X04 範例。

規劃層的 [9 項決策模型](specs/harness-62-policy/development-spec.md)各自取得 Z3、Hypothesis、CrossHair 的 PASS。獨立列舉核對 409 組輸入與 52 格預期。下表使用產品實測。

## B 組 · 舊版對照

可在[範例產生器](../tests/release_examples.py)及[實際 CLI 對照](../tests/check_gate_example.py)重跑。實測 JSON 的 `baseline_6_1` 和 `replay_6_2` 按練習保存 revision、subject、測試數和追溯統計。會員的[事件歷程](example-v6.2/progress.jsonl)與[追溯表](example-v6.2/TRACEABILITY.md)可定位完整收據。

| ID | 預期 | 觀測結果 |
|---|---|---|
| B01 | 保留原產品基準及回滾反例 | 6.1 與 6.2 的會員、調撥、重送均分別通過 36、5、2 項測試，辨認 8、3、2 個反例。略過回滾斷言仍有 36 項通過，FAULT-6 存活使驗證失敗 |
| B02 | 拒絕漏審變更 | 注入額外通知後，原會員 36 項測試和 8 個反例仍通過。漏列 CHANGE 的審查被拒絕。另見 R04 的提早攔截 |
| B03 | 查詢與放行分開 | 兩版詞彙及會員的 status 分別回 WAITING_DECISION、PENDING，summary 都回 DRAFT，命令結束碼均為 0。6.2 的 plan 關卡分別回 3、2 |

## R 組 · 防止同一缺陷再次發生

[測試程式](../skills/harness/tests/test_guards.py)以案例編號命名。[通知練習](../skills/harness/tests/notification_fixture.py)使用兩件一般 init 工作、同一個合成 Git 專案及真實的更新處理器。實測 JSON 的 `notification.A` 和 `notification.B` 保存各自的版本、事件、收據、正確版報告及反例摘要。A 的發布使用測試中的獨立同意。另有禁止共用的 sample 練習。

| ID | 預期 | 觀測結果 |
|---|---|---|
| R01 | 先看到多發通知，再驗證儲存且不發通知 | request_notification 先記錄 1 次。清空記錄後，舊版 test_no_notification 在次數 1 與預期 0 的比對失敗。修正後回覆 200、SQLite 回讀相同名稱、通知 0 次 |
| R02 | 只承認能抓到原缺陷的具名斷言 | 加回 notify 時 FAULT-9 由指定斷言辨認。跳過、例外、其他案例失敗、訊息不符都未取得有效反例 |
| R03 | 後續工作重新綁定並取證 | A 的 CLAIM-9、CASE-01、TEST-1、FAULT-9 對應到 B 的 CLAIM-10、CASE-02、TEST-2、FAULT-10，trace 同時保留來源及新收據 |
| R04 | 在審查前抓到再犯 | B 加回通知後具名測試失敗，verify 回 1，無法驗收。修正重跑 37 項和 9 個反例後 verify 回 0，仍須審查 |
| R05 | 未處置保留 ACCEPTED | 個別缺項、重複來源及跨階段編號均拒絕。完整人工處置可結案且不能發布。無需處置見 G12 |
| R06 | 共用須獨立同意 | 未結案、一般實作指示、詞彙同意、拒絕與練習工作均無法發布。單純預覽沒有新增目錄或授權 |
| R07 | 過期及重送不覆蓋資料 | 同目錄版本的兩個提案先後提交，後者須重新預覽。重送回 UNCHANGED。外部鎖仍在，模擬寫入中斷沒有留下半份目錄 |
| R08 | 退役只影響新工作 | B 的 catalog_changed 變更但沿用舊快照，調整任務後重算命中。C 的新快照不含退役項。B 快照被替換或移除時 verify 回 2 |
| R09 | 匯入規則需有效對照 | 正反交換、未命中、重複或另有違規、相對匯入待查均遭拒絕。B 不含本地規則仍擋下 smtp.client |
| R10 | 只接受唯一自動對照 | 錯誤方法、移除反例、重複綁定、人工或其他庫的同名測試都回報缺口。規則目錄不能提供 argv |
| R11 | 按實際庫及路徑交集判斷 | 父目錄、原路徑與測試檔均命中，UIX 和無關庫不命中。切換庫代號保留義務。刪除、改名另由差異及任務範圍測試核對 |
| R12 | 拒絕損毀或越界資料 | 非法類別、重複 ID、命令、越界、連結、破損 JSON 均受阻。改動已結案的處置後 accept 仍回 0，complete 回 2，發布遭拒 |

## S 組 · 靜態檢查

[語法與工作流測試](../skills/harness/tests/test_static_checks.py)檢查解析結果、診斷位置、實際程序、同版審查及產品啟動次數。解析器錯誤、逾時及輸出損毀以隔離故障注入，正常 C# 路徑載入真實語法解析器。

| ID | 預期 | 觀測結果 |
|---|---|---|
| S01 | Python 只辨認實際裝飾器 | 跨行 POST /stock 在第 4 行第 2 欄，註解及字串不命中，補上同檔核定後通過 |
| S02 | C# 正確組合路由 | POST /stock 與 PATCH /members/name 各一筆，核定後通過，註解及字串無誤報 |
| S03 | 遺漏函式、額外 DTO 或新檔 API 均失敗 | Python 和 C# 的同名字串與註解無法補足必要符號。SYMBOL、TECH 分別列出位置 |
| S04 | 忽略純行號變動 | 移動行號通過，多出一份或搬到未核定檔案被拒 |
| S05 | 依命名空間區段比對 | storage.db 與 Product.Storage.Sql 同時列出本地及共用來源，storage_tools 和 Product.StorageTools 可通過 |
| S06 | 動態宣告須人工核對 | 變數、插值、別名、群組與條件編譯回 NEEDS_REVIEW 和 2，保留穩定 ID |
| S07 | 只接受同版合法判斷 | 漏填、錯誤收據引文、解析出禁止相依均被拒。合法判斷後 verify 轉 0，修改產品再回 2 |
| S08 | 解析不完整時停止 | 解析器缺席、逾時、損毀回應、語法及編碼問題均為 UNVERIFIED。缺解析器時 green 與 final 啟動 0 次，純 Python 路徑正常 |
| S09 | 局部測試仍要全案預檢 | TASK-1 局部通過，TASK-2 違規使 only、green、final 均未啟動產品。red 可記錄實際失敗，不能放行 |
| S10 | 人工觀測也須同版 | 觀測期間改動產品或規則快照時無成功收據。還原後重跑才能取證 |
| S11 | 保留原有語法範圍 | HTML 表單、SQL 建表、JS／TS 路由可辨識，註解不計，動態呼叫待查 |
| S12 | 唯讀、可重現 | CLI 重查與測試前置診斷一致，每次測試只掃描一次，未觸發頂層檔案寫入。VSIX 的 TECH 診斷與 CLI 完整 JSON 一致 |

## G 組 · 四個里程碑

[實際程序測試](../skills/harness/tests/test_gate.py)依序呼叫 plan、verify、accept、complete。每格 0、1、2、3 對應 PASS、FAIL、UNVERIFIED、WAITING_DECISION。原始回應見實測 JSON 的 `matrix`，另有 `additional_queries` 48 筆狀態變動與重查。

| ID | 情境 | 預期 | 實測 |
|---|---|---|---|
| G01 | 有待決問題 | 3333 | 3333 |
| G02 | 計畫尚未審查 | 2222 | 2222 |
| G03 | 計畫審查失敗 | 1111 | 1111 |
| G04 | 計畫通過，尚未授權 | 0333 | 0333 |
| G05 | 授權後仍缺最終證據 | 0222 | 0222 |
| G06 | 最終產品檢查失敗 | 0111 | 0111 |
| G07 | 動態項目待查 | 0222 | 0222 |
| G08 | 證據齊全，實作待審 | 0022 | 0022 |
| G09 | 實作審查失敗 | 0011 | 0011 |
| G10 | 等待執行驗收 | 0022 | 0022 |
| G11 | 已驗收，仍缺有效回顧 | 0002 | 0002 |
| G12 | 回顧完成，未共用 | 0000 | 0000 |
| G13 | 計畫或快照失效、缺基準、歷程受損 | 2222 | 2222 |

查驗前後工作及產品摘要相同。若同一產品重跑 final，舊審查失效。產品改動退回 G05，僅修改回顧退回 G11。取走 Git blob 時回 BASELINE_MISSING，補回相同物件後恢復通過。執行中的版本變動以兩次摘要不符驗證。

## X 組 · 整合與發行

| ID | 預期 | 觀測與證據 |
|---|---|---|
| X01 | 舊工作保留原狀 | [相容性測試](../tests/verify_release.py)逐版檢查 1.0 到 6.0 的 14 種拒絕，6.1 原版可開啟 PENDING 與 COMPLETE，6.2 不補造快照 |
| X02 | 四個新命令和舊命令可用 | [實機主機](../vscode-extension/test/host.js)載入 6.2.0，34 個命令已註冊，退出 0。[命令測試](../vscode-extension/test/commands.test.js)覆蓋發布、退役預覽及取消，[執行器測試](../vscode-extension/test/runner.test.js)拒絕矛盾輸出 |
| X03 | 兩平台、四種 Python | [八組 CI 工作](https://github.com/dennis8499/Harness/actions/runs/51341680593)各由發行 ZIP 重建環境。Windows 實機另跑中文路徑、Node 及 VSIX |
| X04 | 在乾淨環境重查 | [範例](ci-gate-v6.2.yml)由測試改用本地相同摘要的 ZIP，執行相同判定程式。另查 Git 子目錄、多庫、局部測試、髒工作樹、缺非 Git 快取、過期收據、錯誤目標和損毀輸出 |
| X05 | 封裝、來源與歷史檔一致 | [發行核對](../tests/verify_release.py)覆核 28 個 Harness 檔案及 113 個 Skill 檔案。四份待審工作重新解壓後仍為 PENDING，詞彙練習有六個待確認項目 |
| X06 | 可復原升級 | check_upgrade_61 在隔離專案驗證預覽無寫入、自訂檔衝突、替換中斷、備份逐檔相符，以及獨立工作區重開原版 |

## 發行包與限制

| 檔案 | SHA-256 |
|---|---|
| [Skill ZIP](../dist/harness-skill-6.2.0.zip) | `db0c38209825beb74a1fcc31d8d68c9ec74bcea8d0b29805f274b1bee0bde5fc` |
| [VSIX](../dist/harness-workflow-6.2.0.vsix) | `b9a10bf0b0ded6b0878510bb48bc0d9d15619702fcb189dbf4d6a44d435ca440` |
| [五組練習](../dist/harness-example-6.2.0.zip) | `3256859ab14ef1f20e07a7b14c3f152b504d9d5af3359af276ad901506656b7d` |

- 首輪 Windows CI 因暫存根目錄使用 8.3 短路徑而在建立測試工作時失敗。已在測試入口取得實際根目錄，保留產品的連結防護。Linux 驗證 POSIX 專用權限與符號連結。
- 語法檢查只分析可辨識的宣告及直接匯入，不保證執行期行為、間接相依或完整框架語義。待查項目的語義需由審查者核對。控制組只測合成通知介面，不連外。
- 共享同意保留原話及提案版本，無法驗證發話者身分。非 Git 的本機快取與原路徑綁定，未打包或上傳。實測 JSON 只保存隔離工作中的摘要和可比對結果，臨時工作收據路徑供重跑時定位。
- 上線後由工作區持有人從 guard、trace、summary 及 gate 的既有輸出彙整命中、綁定缺口、待查及誤報、提前停止次數和各關卡阻擋原因。沒有自動收集或上傳。
