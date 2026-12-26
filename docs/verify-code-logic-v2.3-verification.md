# Verify Code Logic 2.3.0 驗收紀錄

2026-12-26 · [使用指南](verify-code-logic.md) · [工作流程](../skills/verify-code-logic/references/cycle.md) · [機器可讀摘要](verify-code-logic-v2.3-comparison.json) · [獨立安裝包](../dist/verify-code-logic-2.3.0.zip)

這次驗收聚焦兩件事。使用者核准一批修改後，原反例與控制組能否在新版本重驗。原範圍仍有缺口時，技能能否持續追蹤並避免把局部通過說成全案完成。

**驗收結果**　最終版通過 91 項主測試與 3 項副本移植回歸測試，另通過 13 項技能對話測試、18 個 C# 案例及獨立 ZIP 安裝、升級與重放。從已解壓的最終安裝包重測核准、定向與全案續作。2.2 升級測試確認舊目錄有備份、重裝不改寫、已自訂的版本受到保護。

**實際任務的局部與全案對照**　用最終 ZIP 對 Task Tracker 的 TaskTrackerSettings.from_json 建立獨立規格、技術詞彙和產品轉接。三引擎都通過，19 筆產品觀測符合。刻意在第一批後暫停，再以同一個 run 接續到第二批。兩份快照的該流程都是 MATCH，全案都維持 PAUSED。19 筆沒有重複加總。

## 如何判讀

- `full.complete` 只表示當輪排程結束。`cycle.complete` 表示整個迭代任務符合完成條件。每一項都要有非空範圍，四項判定全過，以原範圍為準。未解的模型、業務規則、執行缺口及測試防護會留下待辦。
- 驗證包含盤點、Ubiquitous Language、雙帳、三引擎、產品重放、批次確認、修改重驗與原範圍續作。腳本記錄決議與證據，代理人依對話核對授權及修改範圍。關閉代理人後不會有額外背景服務替使用者改程式。
- 合成測例在暫存專案中實際寫入有誤和已修正的兩版程式。原專案測試斷言在有誤版本能抓到差異，同一批核准後在修正版通過。真實專案只重放已審閱的案例及讀取歷史資料，沒有把外部專案當作本次可寫入的測試夾具。
- 結論只適用於受測的版本、輸入、模型與界限。未重跑三個外部專案的完整驗證，以下數字不能相加成全案通過率。

## 五份對話與副本處理

來源列出對話代號開頭及關鍵結案行號，方便回查個人保留的原始 Markdown。舊版基準為 2.2.0 ZIP，SHA-256 為 `99b9113228c4f1aba9077df9b4d6a3d322af5596c74c461db6cab58ef519c670`。部分副本已被後續工作取代，依對話中保留的修改片段、驗證目錄及可取得的副本交叉核對。

| 來源與現象 | 整合到 Harness 的通用行為 | 保留在專案驗收的內容與結果 |
|---|---|---|
| 01a2ace1，L218578，Wiki 發佈流程 | catalog 與 environment 追蹤明列的 Python 支援路徑。driver、contracts、executor、paths 保留型別、關鍵字、參數組與檔案樹。measure 將缺 Git 的例外鏈列入環境缺口。mutants 區分同檔不同測試的基準結果 | 以四個函式的五筆合成 Git 輸入在現版重跑。離線容器五筆皆確認缺 Git，產品錯誤零筆。這不證明安裝 Git 後的遠端發佈行為 |
| 01a2add6，L94186，SymphonyADE 初次驗證 | 依實際模組格式載入 ESM，區分平台和派送問題，保留非 Python 來源偏移。prepare 讀取 .NET 目標框架、套件參考與桌面相依。使用同版已建置的離線組件 | 不移植產品編輯器、專案還原腳本或固定套件版本。以 .mjs、CRLF、缺件與 Windows Desktop 測例核對 |
| 01a2b1a3，L36689，Task Tracker | 可將相同參數搭配不同建構值。重放按完整替身識別。驗證可變參數、列舉、資料類別、日期、連續回覆、回滾與實際寫入。避免把字典方法誤連成同名業務函式 | 使用原驗證目錄的 tracker_fixture_runtime 和核定探針。Python 3.11、3.14 各通過 64 個情境、42 個核定案例共 51 步、6 個並行情境。服務專用物件建構、tracker_flow 的手工呼叫圖與固定識別碼未寫入共用引擎。歷史 21 個入口及 72 個分支沒有轉為新版結論 |
| 01a2b15c，L54891，SymphonyADE 續驗 | dotnet_bundle、csharp_trace、原生探針及執行器核對來源、DLL、可追蹤分支及原版與插樁輸出。支援已取消及未取消的 CancellationToken。TRX 與 Cobertura 依同版來源、類別與行核算下界 | 同版 86 個收錄檔一致。Normalize 19 筆、Open 13 筆、Parse 2 筆均符合原版輸出與追蹤。歷史排除清單另有一個超過 2 MiB 的檔案，僅採列明來源。核對既有三組 Windows 補驗報告的五個通過測試，合併分支下界為 938／1,021。沒有操作使用者桌面或重跑原生視窗 |
| 01a2b105，L87498，renderer 歷次補驗 | 補驗清單將每個檢查連回來源函式、規格、測試與詞彙。定向重驗保留舊輸入及控制組，先回報定向，再按原範圍增量重驗 | 七批共 28 個檢查、72 個固定輸入。最後六項共 15 個輸入在前一版全部可重現差異，後一版全部符合原預期。公式、快取、檔案與市場規則留在驗收資料 |

renderer 的七批歸檔重放使用 2.3 候選包，合計 174 筆產品觀測，包含 72 個固定案例。第一次重跑有兩組引文對不上較早快照，改用各自的 verified-snapshot。另有一批耗時超過 140 秒，後續統一使用 450 秒上限和 24 筆生成設定。七批在各自的版本執行，沒有合併到某一版的全案通過數。最終 ZIP 另修正 Docker 建置產物必須留在同一個暫存副本的問題，已由獨立回歸測試確認。這七批原有的轉接器各自啟動離線容器，未使用該建置分支。

## 各項驗收方法

| 項目 | 實際驗收與失敗控制 |
|---|---|
| 詞彙核定 | 使用 v6 詞彙與別名。沒有發佈同意或摘要遭改動時拒絕。預覽不登錄。變更標準詞後，舊的別名核准同步失效 |
| 雙帳與模型 | Python 純模型、獨立預期、Z3、Hypothesis、CrossHair 與實際 Docker 產品轉接器均執行。即使檔名相同，引用的行不在對應函式內也拒絕採計 |
| 批次決議 | 同一根因影響兩個函式，核准範圍漏列其中一個會拒絕。核准後重驗兩者，下一個根因另行請示。暫緩後不重問，舊版本回覆不能套用。規則另測預覽、替換、撤銷及過期回覆 |
| 定向與續作 | 核准前來源未變。改版後原反例、控制組各跑兩個副本。先驗定向後核對全案。省略獨立定向命令時，續跑會先重驗核准批次。移除原目標或檢查、留下阻擋或少一個門檻均不能完成 |
| 增量失效 | 只改測試時沿用執行與路徑，重判測試防護。相同補驗輸入可重用先前 MATCH，改動轉接器會令舊報告失效。測試過缺件、同檔紅綠測試、無斷言、變異等價與未觸發變異 |
| 長任務 | 執行 1,225 函式壓力測試、時間片輪替、真實程序暫停、重啟、計數與游標恢復。逾時拆批到單案，保留未取得觀測的原因。無進展可記錄阻擋與解法 |
| 歷史相容 | 在實際 2.2 資料庫以唯讀模式列出 10,752 筆候選輸入。回傳 HISTORICAL 和 verified=false。原生覆蓋不轉為靜態路徑，舊報告不直接加入新版本分子 |
| 跨語言與離線建置 | 獨立包驗證 Python、Java、C# 及 JavaScript／TypeScript 範例，故意植入的門檻錯誤回報 CONFIRMED。另測 Docker 裡建置和轉接器共用同一個暫存副本，產物未寫入產品目錄。18 個 C# 案例包含雜湊錯誤、不同輸出、非同步、分支和取消狀態 |

## 對話演練

用三個模型各跑「如何開始」「同根因待核准」「定向通過後的下一步」三個合成情境。比較不載入技能、2.2 和 2.3，共 27 則。只送合成案例。評量用語列在 JSON 摘要，逐題要求指定資訊同時出現，另閱讀回覆核對語意。

- 初始說明同時提及詞彙、規格帳與實作帳、Python、Z3、Hypothesis、CrossHair。
- 待核准時列出 order.py、test_order.py、核准、調整、暫緩。
- 修正後並列 91 元與 90 元，保留 12 個待驗函式和全案增量重驗的說明。

2.3 有 9／9 則包含該題全部指定用語。2.2 與不載入技能分別為 0／9。舊回覆中也有能辨認部分通過或要求先核准的案例。這是小樣本的明示資訊檢查，無法用來估計模型的一般正確率。程式是否真的重跑、是否阻擋越權和是否判定完成，由上方的實跑測試核對。

## 重現步驟

在 Harness 根目錄執行。需要預先備妥[離線映像與 SDK](../skills/verify-code-logic/references/full.md)。實際外部專案、原始對話與個人路徑不放入公開安裝包。

~~~powershell
python -I -B -X utf8 -m unittest discover -s tests/verify_code_logic -v
python -I -B -X utf8 -m unittest discover -s tests -p test_skill_dialogue.py -v
python -I -B -X utf8 tests/verify_code_logic/csharp_regression.py
python -I -B -X utf8 tests/verify_code_logic/package_skill.py --check --smoke
~~~

真實專案的驗收腳本位於 [tests/verify_code_logic](../tests/verify_code_logic)。下列變數分別指向已審查的受測來源、對話保留的輸入目錄和專案外新工作目錄。對話演練使用模型額度，須明確帶入 `--live`。

~~~powershell
python -I -B -X utf8 tests/verify_code_logic/recheck_git.py $wikiRoot $gitArchive "$work/wiki-git.json"
python -I -B -X utf8 tests/verify_code_logic/recheck_tracker.py $fixtureArchive $contractArchive "$work/tracker"
python -I -B -X utf8 tests/verify_code_logic/recheck_link.py skills/verify-code-logic "$fixtureArchive/sample" "$work/tracker-cycle"
python -I -B -X utf8 tests/verify_code_logic/recheck_dotnet.py $appRoot $branchArchive "$work/symphony"
python -I -B -X utf8 tests/verify_code_logic/replay_suites.py --archive $rendererArchive --scripts skills/verify-code-logic/scripts --output "$work/release-renderer" --examples 24
python -I -B -X utf8 tests/verify_code_logic/recheck_renderer.py $rendererArchive "$work/renderer-compare"
python -I -B -X utf8 tests/verify_code_logic/evaluate_cycle.py --live --out "$work/dialogue-release"
~~~
