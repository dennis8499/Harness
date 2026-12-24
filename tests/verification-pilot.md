# 七層工程試點的驗收操作

這個工具只在完整的 Harness P2 開發工作區執行。它以會員改名與入庫重送兩個合成練習，檢查同一輪的靜態差異、操作證據與離線配對成績。通過後由維護者決定是否擴大試行。它不連正式系統、不啟動瀏覽器或付費模型，也不改動發行包、CI 或歷史報告。

## 從全新目錄執行

先確認工作區已有 Harness 的鎖定 Python 環境。首次準備相依套件可能需要網路，試點本身只在本機運作。以下 PowerShell 指令從專案根目錄執行。每次採用新名稱，既有目錄會遭拒絕。

```powershell
$ready = python -I -B -X utf8 skills/harness/scripts/bootstrap.py --setup-only
if ($LASTEXITCODE -ne 0 -or -not $ready) { throw "請先完成 Harness 環境準備" }
$python = ($ready | Select-Object -Last 1) -replace '^READY ', ''
$base = ".harness/specs/harness-seven-layers/evidence"
$run = Join-Path $base ("pilot-" + [guid]::NewGuid().ToString("N"))
& $python -I -B -X utf8 tests/pilot_verification.py --out $run --exercise
if ($LASTEXITCODE -ne 0) { throw "驗證停止，請保留 $run 及主控台訊息" }
Get-Content -Raw -Encoding UTF8 (Join-Path $run "result.json")
```

日常重跑可省略 `--exercise`，只取得新一輪結果。正式重現 TEST-4 時，由未參與實作的審查者執行上面整段兩次。記下操作者身分、時間、操作投入、執行前後的 `workflow.py status harness-seven-layers --brief` 產品版本與兩個輸出目錄。操作或判讀由代理完成時請如實標明。重複題目可檢查一致性，不能當作獨立新樣本。

## 追查主流程與內建副本的六個情境

原始流程只執行一次，通過後才另建三份診斷副本。副本重用同輪已取得的上游輸入，各自重新檢查，沒有資格單獨提請擴大。每份 `result.json` 的 `stages` 只列實際進入的步驟。遇到預期內的錯誤，副本應停止，整套演練才算通過。

| 案例 | 操作與查核位置 | 預期結果 |
|---|---|---|
| CASE-01 | 查 `sources.json` 與主報告的 `static`。以檔案、規則、語法種類及目標逐次扣除舊項。 | 兩筆舊項，新增與待查均零。直接匯入會被抓出，註解、字串和近名模組均放行。確認已產生操作紀錄。 |
| CASE-02 | 查 `CASE-02/sources.json`。舊檔移除一筆，另一檔新增一筆。 | 總量仍為二。報告列出 `member/moved.py` 第 1 行、NO-MAIL 與修法。僅進入 static。 |
| CASE-05 | 比對 `feature_walkthrough.log`、`maps/map.json`、`maps/evidence/` 及兩份 `skills/harness/assets/<練習>/plan.json`。 | 會員 36 個具名測試、8 個指定錯誤副本，入庫 2 個測試、2 個錯誤副本。每組各 8 筆讀值。每個收據檔名都等於其內容的 SHA-256。 |
| CASE-08 | 查 `CASE-08/maps/map.json` 的會員 CASE-15。保留 HTTP 422，將地圖中的寫入次數從零改為一次。 | proof 列出工作、測試、案例與偏差，收據仍為零，配對評估沒有啟動。 |
| CASE-11 | 查 `paired/run.json` 逐筆資料及 `paired/results.md`。核對輸入與結束摘要。 | 兩輪、兩組、每組每輪 40 筆，共 160 筆。每輪扣除 4 個乾淨控制及 6 個修正版，每組計分 60 次。啟用組零漏判、零誤報才可提請人工評估。 |
| CASE-15 | 查 `CASE-15/variant.json` 和副本的 `paired/run.json`。把首輪啟用組 `member/followup/FAULT-2` 改成漏判。 | 計分器正常結束，副本在 paired 停下並指出該筆漏判。59/60 仍不合格。核對原件仍為 60/60。 |

兩個練習各自比對工作、規格版本及產品版本，不跨工作共用 CASE 編號。先核實收據與版本，再查原始觀測合計是否為 16 筆。只有總數正確才按會員、入庫各 8 筆的固定清單逐一核對案例、測試、觀測名稱、型別、預期及實值。應另查會員拒絕後兩筆原值皆未改變，入庫同編號與異編號分別得到 8 與 11 件。錯誤副本只接受指定斷言辨認出錯誤，啟動失敗不算。

## 獨立核對三個診斷情境

TEST-4 共九個情境。上表六例由 `--exercise` 產生，另三例由操作者在每次成功後從該輪原件另建暫存副本核對。可先在專案根目錄跑具名回歸測試。

```powershell
& $python -I -B -X utf8 -m unittest discover -s tests -p test_verification_policy.py -v
```

### PC-1　先查原始筆數

複製 `maps`，在副本內修改會員收據的 `runtime`，刻意保留一個錯誤的觀測鍵。按修改後的檔案內容重算 SHA-256，存成新的收據檔名，僅在副本地圖更新該工作所有收據引用。保留本輪版本、日誌及另一工作不變，交給 `_verify_maps` 核對。若直接改寫舊收據，會先被摘要檢查擋下，無法驗證檢查順序。

| 案例 | 暫存資料 | 首個診斷 |
|---|---|---|
| CASE-07 | 移除一筆，合計 15 筆 | 原始讀值須為 16 筆，實際 15 筆 |
| CASE-10 | 另加一筆，合計 17 筆 | 原始讀值須為 16 筆，實際 17 筆 |

兩者都須停止，不能先報錯誤鍵。以 16 筆但其中一鍵重複作對照，這次要指出重複及缺少的鍵。會員 7 筆、入庫 9 筆也不能互補。

### IC-1　直接定位配對異常

每次從同輪 `paired/run.json` 的 `records` 新建副本，交給 `_evaluate` 核對，記錄停止原因，確認沒有呼叫計分器。必要欄位為輪次 `repeat`、組別 `arm`、樣本 `key`。缺件按第 1、2 輪，各輪 off、on 和固定題庫順序列第一筆。重件按讀取時首次遇到重複的順序列第一筆。兩種情況並存時都要顯示。

| CASE-14 的操作 | 實際筆數 | 預期 160 筆時應指出的位置 |
|---|---:|---|
| 移除一筆控制 | 159 | 缺少配對（第 2 輪，組別 off，樣本 member/control/plan） |
| 多放一筆控制 | 161 | 重複配對（第 1 輪，組別 on，樣本 retry/control/product） |
| 以上述重件替代缺件 | 160 | 先指出上述缺件，再指出重件，仍須停止 |

例如第一個副本應顯示「配對預期 160 筆，實際 159 筆。缺少配對（第 2 輪，組別 off，樣本 member/control/plan）」。只保留這些副本供診斷。修正資料來源後，換新目錄重跑，不手動補造紀錄。

## 未通過時的處置

1. 先看主報告的 `stopped`、`fix` 與該段明細。工具未能啟動時查主控台或同目錄的日誌。保存第一個失敗位置、原始輸出及輸入摘要，保留所有舊資料夾。
2. 靜態差異只針對固定 Python 片段與 NO-MAIL，無法保證識別任意動態行為。先修新增問題、無法解析的程式、待查相依或失效的對照，再處理舊項。兩筆舊項按 `member/forbidden.py`、`retry/forbidden.py` 排序，都是題庫中的虛擬路徑，由工具維護者保留。將來若有非刻意的舊項，先補會失敗的回歸測試，改用允許的介面，確認該項消失且四個對照仍正常才結案。
3. 缺件、重複、換版、計分無效或來源異動時停止擴大。修正後換新目錄跑完全部步驟。核對 `inputs.json` 與 `end.json` 相同，並用 `Get-FileHash -Algorithm SHA256` 對照主報告 `originals`。舊檔重播只供診斷。
4. 為每輪記錄總秒數、各段時間及人員實際投入。每次有效驗證秒數為該組全部評估秒數除以其正確判斷數，另看會員和入庫兩組。若某任務沒多攔到缺陷而耗時提高，保留必要驗證，先評估能否把額外比較改為定期執行。資料不足時維持小規模。另行授權前不接入正式流程。
