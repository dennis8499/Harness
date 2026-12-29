# Harness 8.0.0 候選版初次驗收

> **最新結果請看[補充驗收報告](verification-v8.0-local.md)。** 本輪依指示略過 CI，已查回原宿主審查紀錄、在 Linux 跑完 367 項，並驗證 Codex 受限工具流程及同一工作跨系統重跑。以下保留初次驗收當時的結果與缺口。

**整體尚未通過正式驗收。** 這份紀錄分開呈現候選程式實測、隔離工作範例、正式環境所缺的證據。只在測試工作內看到的 PASS 不適用於正式發布。

本次從 Git `182303e8ad9104214589d411107fd8b4f1e5c92f` 開始。驗收分母固定於[需求與反例清單](../tests/v8/requirements.json)，SHA-256 為 `bec28035c74ea730c3c8a0636c7a54f88bfbae2b026a40981f10945a5ad82cbe`。可對照[修改前觀測](acceptance-v8/baseline.txt)、[第一輪失敗輸出](acceptance-v8/red.txt)、[規劃審查](acceptance-v8/review-06.md)及[實作審查與修正](acceptance-v8/review-09.md)。

**最終安裝包測試由 Windows AMD64、Python 3.14.7 執行，共 367 項，365 通過，0 失敗，2 跳過。** 跳過原因為 POSIX 權限及本機無法建立符號連結，見[分組執行紀錄](acceptance-v8/automated/run.json)。下列矩陣與反例包含套件測試內部的斷言，不能再加到 367 項上。

先執行 `python -I -B -X utf8 tests/v8/check_receipts.py` 核對[驗收檔案清單](acceptance-v8/SHA256SUMS.txt)，再按下方程序重新執行。此工具核對檔案、版本和證據之間的一致性。清單與檔案同處工作樹，不提供外部身分認證。原始錯誤輸出的工作區路徑已取代為 `<repo>`。

## 驗收範圍

- 候選 ZIP SHA-256 為 `6d16fdf282a33d0f29362de76a67ea502604b2969cdad725cc2d78d9176bbc4b`，VSIX 為 `e0763e5b090b519234ac35470ae79ea8379b32cf2d587062005d39163761b87a`。完整安裝包雜湊見[發行檔清單](../dist/SHA256SUMS.txt)。
- 入口操作及各階段的補件程序見[使用手冊](../skills/harness/references/release-8.md)。[當時的測試工作流程](https://github.com/dennis8499/Harness/blob/22fbcf15ba846ccf36e79a0e13227822c19b9589/.github/workflows/harness-80.yml)驗證安裝包。[專案放行範本](ci-gate-v8.0.yml)對受保護分支上的工作做唯讀查驗，依範本要求將已核對的 ZIP 放到 `.harness/tools/`，由保護環境提供可信的宿主事件或真人公開簽署者清單。沒有外部來源時不得放行。
- 既有練習保留原本的流程，用於比對升級前後行為。嚴格模式測試另用 `demo` 工作、測試用身分及事件。只能確認驗證機制如何處理這些輸入。

## 驗收結論與證據

[正式判定](acceptance-v8/decision.json)為 `UNVERIFIED`，未核准例外也未發布。尚缺本次真實工作的獨立身分證明、同事或另一台主機的重現、遠端 CI 矩陣，以及 Codex 直接執行到回顧的實測。Windows 上另外有兩個環境限定的測試跳過。本次測試沒有將這些項目事後改列為例外。

|項目|實際結果|可核對資料|
|---|---|---|
|封裝與升級|67 份封裝檔、156 份相同的 Skill 檔案，歷史範例、舊工作防寫入、升級及復原均受測。另 10 項完整性測試通過。|[封裝驗證](acceptance-v8/release.log)、[完整性測試](acceptance-v8/integrity.log)、[產生練習](acceptance-v8/examples.log)|
|11 階段|66 格逐階段檢查及 11 次指定輸入變異。實測流程用測試宿主事件。|[逐階段矩陣](acceptance-v8/automated/matrix.json)、[拒絕原因](acceptance-v8/automated/injections.json)、[範例報告](acceptance-v8/automated/synthetic/ACCEPTANCE.md)|
|驗收資料查驗器|獨立程序先驗原件，再逐一破壞 11 份階段收據、矩陣、重跑、反例清單與會員第二次輸出。15 次皆以指定原因和退出碼 2 拒絕。還原後通過。|[逐筆拒絕輸出](acceptance-v8/reader-challenges.json)|
|Gate 與獨立驗收|13 種工作狀態 × 4 個目標。另在嚴格工作跑過 4 個目標，獨立查驗器拒絕 14 份刻意破壞的輸入。|[52 格練習紀錄](acceptance-v8/automated/gates-0.jsonl)、[嚴格模式結案](acceptance-v8/automated/synthetic/complete.json)、[獨立程序結果](acceptance-v8/automated/synthetic/release-check.json)、[V01～V14](acceptance-v8/automated/faults.json)|
|使用體驗|12 個 CLI 情境的 32 次呼叫符合預期。包含阻擋路徑與非零退出碼。|[輸入與實際輸出欄位](acceptance-v8/ux.json)、[實測腳本](../tests/v8/ux_probe.py)|
|編輯器|Node 10 項通過。實際 VSIX 在 VS Code 1.151.1 一般工作區有 41 個命令，受限工作區 0 個。缺證工作顯示 01、UNVERIFIED，報告共 11 階段。|[Node](acceptance-v8/node.log)、[一般工作區](acceptance-v8/vscode.json)、[受限工作區](acceptance-v8/vscode-restricted.json)|
|CI|本機用相同 ZIP，於第二個目錄重跑及重新寫報告。10 項符合預期，包括四個放行點，以及移除宿主事件、修改 Markdown、替換 ZIP 的拒絕。|[10 項逐筆紀錄](acceptance-v8/ci-local.json)、[執行輸出](acceptance-v8/ci-local.log)|
|Codex|0.180.0 直接讀取被自動審批拒絕，沒有提供具體原因。另一次以當次 guide 與 audit 輸出測試，正確回覆工作代號、未驗證、第一階段缺件和補件指令。|[直接使用未驗證](acceptance-v8/codex-direct.json)、[判讀通過](acceptance-v8/codex-view.json)|

### 每一階段能如何被推翻

每階段有正確對照、移除收據、破壞收據位元組、重跑對照、指定反例、無關差異共六格。另由[整合測試](../skills/harness/tests/test_v8_flow.py)改動以下實際檔案、收據內容或傳給驗證函式的事件副本，逐項要求指定拒絕原因，還原後重驗正確結果。兩類數據分開計算。收據內的自動反例只改一項比對值。輸入變異驗證各階段的核心函式，沒有逐一模擬整個前端操作。

|階段|正向檢查|刻意破壞的輸入|預期且觀察到的阻擋|
|---|---|---|---|
|01 需求探索|原始需求、逐段對照|更動 request.json|原始需求不符|
|02 上下文工程|情境、基準與用語|清空 context.md|上下文未完成|
|03 規格定義|模型與固定案例|更改凍結的模型輸出|P03 實測不符|
|04 架構設計|元件、契約與情境|移除元件|架構檢查不通過|
|05 執行規劃|依賴、任務覆蓋、必要觀測|清空 tasks|任務不可空白|
|06 計畫審查|同版審查者及輸出|換成另一份計畫的版本|缺同版派工|
|07 程式實作|有效授權、紅燈與綠燈順序|刪除紅燈事件|TEST-1 缺少 red|
|08 自動化驗證|具名測試、實際讀值與反例|改寫執行期讀值|觀測與計畫不符|
|09 實作審查|逐段變更及審查內容|更改審查結論|宿主輸出不符|
|10 驗收|驗收版本與產品對照|更換驗收產品版本|P10 實測不符|
|11 回顧改善|回顧與預防行動|更換回顧文件|P11 實測不符|

[第 06 階段完整收據](acceptance-v8/automated/replay-06.json)與[第 11 階段完整收據](acceptance-v8/automated/replay-11.json)包含相異的執行代號、輸入連結、工具版本與實際結果。以原始紀錄核對各階段判斷及審查身分。另在臨時目錄重建檔案，執行可重跑的模型及適用產品命令。這個轉倉案例的紅燈成功 0/5，綠燈與最終均為 5/5，最終比對 5 筆讀值並測到 3 個產品反例。測試亦故意讓後續局部重跑失敗，確認舊的成功收據不會維持放行，完成新一次完整重跑才恢復。未重新生成 AI 或真人的判斷。

### 12 項原始要求

以下結論以各列指定範圍為限。可從[安裝包輸入](acceptance-v8/automated/inputs.json)和[測試分組](acceptance-v8/automated/run.json)查到對應檔案及執行環境。

|需求|驗收結果與界線|證據|
|---|---|---|
|R01 逐階段阻擋|缺 01 時直接授權、開工、驗收、回顧及四個 Gate 全部被擋。完整工作另逐一刪除各階段收據。|[UX10](acceptance-v8/ux.json)、[矩陣](acceptance-v8/automated/matrix.json)|
|R02 乾淨重跑|同機第二目錄可用相同版本及新收據重跑。未實測異機 Git clone 或遠端執行器。|[另目錄紀錄](acceptance-v8/ci-local.json)|
|R03 獨立審查|測試宿主與臨時 OpenSSH 金鑰可驗證，改內容、版本、身分、作者自審均拒絕。真實對話複核沒有外部可信簽證。|[來源與簽署測試](acceptance-v8/automated/python-3.log)、[驗證程式](../skills/harness/scripts/review_trust.py)|
|R04 正反例與重跑|逐階段 66 格、另外 11 項輸入變異與兩次完整重跑均有記錄。|[階段收據索引](acceptance-v8/automated/synthetic/PHASE-EVIDENCE.md)|
|R05 四處判讀|CLI、Markdown、VSIX、CI 範本有各自的實測。修改 Markdown 即使原 Gate 通過，獨立程序仍拒絕。未在四處同步操作同一個正式工作。|[CI 報告被改的結果](acceptance-v8/ci-local.json)、[VSIX](acceptance-v8/vscode.json)|
|R06 事前例外|限事前核准的真人、實機或外部服務。舊失敗不可排除，部分通過即使退出碼為 0 仍不可發布。重跑保留例外有獨立測試。|[例外生命週期](acceptance-v8/automated/python-0.log)、[部分通過測試](acceptance-v8/automated/python-1.log)|
|R07 判斷覆核|同版核對原始結論和反例。更改 06 版本或 09 判斷都失敗。|[變異紀錄](acceptance-v8/automated/injections.json)|
|R08 單一入口|六個簡短指令和自然語言經 guide 分流。空專案回 NEW，單一待辦續接，多個待辦回 SELECT。|[UX01、04、08、09](acceptance-v8/ux.json)|
|R09 依規模呈現|標題錯字精簡、退款及跨系統權限詳細。切換三種顯示，缺件與下一步相同。尚無實際新手可用性研究。|[UX02、03、10、11](acceptance-v8/ux.json)、[大規模案例](acceptance-v8/automated/python-4.log)|
|R10 實際工具|已實跑 CLI、VS Code、Codex 判讀和本機 CI 腳本。遠端 Actions、Codex 直接操作尚未驗證。|上方各工具逐筆紀錄|
|R11 沿用授權|明確原話可被識別，continue、只規劃及引用不產生新授權。撤銷後舊原話不得重用。整合工作用明確回覆授權。尚未證實 Codex 能單靠最初原話無人介入走到回顧。|[指令測試](acceptance-v8/automated/python-1.log)、[完整工作](acceptance-v8/automated/python-2.log)|
|R12 集中確認|同版兩個用語可用「以上詞彙全部同意」一起核准，含糊的「都同意」被擋。另測部分答覆、過期清單及變更後重問。|[UX06、07](acceptance-v8/ux.json)、[確認單測試](acceptance-v8/automated/python-2.log)、[部分答覆](acceptance-v8/automated/python-4.log)|

### 八個驗證缺口的回歸證據

1. **GAP-01**　僅填派工編號會被拒絕。獨立的來源與簽署測試在 [test_v8_trust.py](../skills/harness/tests/test_v8_trust.py)。
2. **GAP-02**　原本 36 項測試在錯誤版本仍全綠。新增「林　美」內部全形空格，逐一讓 API、SQLite 或兩者錯誤轉成半形，三者都只命中新案例。比對[第一次](acceptance-v8/automated/member-0.json)與[第二次](acceptance-v8/automated/member-1.json)。這是額外的驗收測試，練習本身仍保有 19 個情境。
3. **GAP-03**　同一工作的完整 `$harness apply` 可授權，引用、否定、疑問、其他工作及 `continue` 不可。指令分流和寫入授權分開驗證。
4. **GAP-04**　已驗證 checkpoint、challenge、audit、replay 可載入。另以實際工作檢查階段與完整重跑。
5. **GAP-05**　對部分通過同時核對退出碼與 verdict。獨立放行拒絕例外及練習工作。
6. **GAP-06**　plan、verify、accept、complete 分別檢查到 06、08、10、11。52 格來自相容性練習，嚴格版另有完整與缺件對照。
7. **GAP-07**　移除必要觀測、把 expected 混入實測、調換產品版本均受測。個案內語意上是否涵蓋全部副作用仍需審查。
8. **GAP-08**　獨立程序核對證據鏈、放行結果、觀測、授權及三份繁中報告。V01～V14 是輸入破壞測試，不代表改寫了 14 份驗證器。另有[版本漂移紀錄](acceptance-v8/rejected-drift.json)，前一版測試分組退出碼皆為 0，但測試期間原始碼已改動，該輪結果已拒用。

## 如何重現

在完整專案根目錄，以 Python 3.11～3.14、Git、OpenSSH 及對應的測試相依執行。第一次建立鎖定環境需要取得套件。每次重跑請使用尚不存在的輸出目錄。記錄中的時間、工作執行代號及相依的摘要可不同，應比對固定輸入、判定、具名測試、實測值、反例命中及各次收據內部關聯。

```powershell
python -I -B -X utf8 tests/v8/check_receipts.py
python -I -B -X utf8 tests/v8/run.py --workers 3 --out .harness/cache/reproduce-v8-01
python -I -B -X utf8 tests/v8/check_receipts.py --automated .harness/cache/reproduce-v8-01
python -I -B -X utf8 tests/v8/challenge_receipts.py --automated .harness/cache/reproduce-v8-01 --out .harness/cache/challenges-01.json
python -I -B -X utf8 tests/v8/ux_probe.py --out .harness/cache/reproduce-ux-01.json
python -I -B -X utf8 tests/test_release_integrity.py -v
python -I -B -X utf8 tests/verify_release.py
node --test vscode-extension/test/commands.test.js vscode-extension/test/runner.test.js
python -I -B -X utf8 vscode-extension/test/smoke.py
python -I -B -X utf8 vscode-extension/test/smoke.py --restricted
```

VS Code 兩項需本機有 `code` 指令及可啟動的桌面。這兩項使用獨立的設定與擴充目錄。以下為第二個目錄重跑及本機執行 CI 內嵌 Python 的方法，僅用於可信的本專案版本。

```powershell
$ready = python -I -B -X utf8 skills/harness/scripts/bootstrap.py --setup-only
if ($LASTEXITCODE -ne 0 -or -not $ready.StartsWith('READY ')) { throw '模型環境尚未就緒' }
$python = $ready.Substring(6)
& $python -I -B -X utf8 tests/v8/ci_probe.py --out .harness/cache/reproduce-ci-01.json
```

可另以有登入的 Codex CLI 在合成專案測試。第一個命令測試直接讀取，第二個只判讀由執行器取得的當次查驗結果，兩者各自保存判定。

```powershell
python -I -B -X utf8 tests/v8/codex_smoke.py --out .harness/cache/codex-direct-01.json
python -I -B -X utf8 tests/v8/codex_smoke.py --recorded --out .harness/cache/codex-view-01.json
```
