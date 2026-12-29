# 七層工程試點的驗收操作

這個工具只在完整的 Harness P2 開發工作區執行。它以會員改名與入庫重送兩個合成練習，檢查同一輪的靜態差異、操作證據與離線配對成績。通過時會輸出「自動化驗證通過」並以 0 結束。失敗時輸出「停止」、指出失敗階段並以非零碼結束。試點不連正式系統、不啟動瀏覽器或付費模型，也不改動發行包或歷史報告。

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

日常重跑可省略 `--exercise`。完整驗收請保留這個選項，主流程和診斷全部符合預期才算通過。每輪由程式記錄開始、結束、分段耗時和輸入摘要。

## 主流程和三份隔離副本

主流程通過後，`--exercise` 會自動執行診斷。程式在副本中逐一引入錯誤，確認每個副本在指定階段停止，並核對主流程的原件沒有被改寫。`result.json` 的 `stages` 只列實際執行的步驟。

| 案例 | 程式核對的結果 | 紀錄位置 |
|---|---|---|
| CASE-01 | 舊項兩筆，新增與待查均零。直接匯入會被攔截，註解、字串和近名模組可通過。 | `sources.json`、主報告的 `static` |
| CASE-02 | 移動違規項目後總量不變，仍能指出 `member/moved.py` 第 1 行的 NO-MAIL 違規，並停在 static。 | `CASE-02/sources.json` |
| CASE-05 | 會員有 36 個具名測試及 8 個故障副本，入庫有 2 個測試及 2 個故障副本。每組各 8 筆讀值，收據檔名與內容摘要相符。 | `feature_walkthrough.log`、`maps/map.json`、`maps/evidence/` |
| CASE-08 | 程式把會員 CASE-15 的寫入次數從零改為一次。原始收據仍為零，副本停在 proof。 | `CASE-08/maps/map.json` |
| CASE-11 | 兩輪、兩組、每輪每組 40 筆，共 160 筆。扣除控制及修正版後每組計分 60 次。啟用組須零漏判、零誤報。 | `paired/run.json`、`paired/results.md` |
| CASE-15 | 首輪啟用組的 `member/followup/FAULT-2` 被改成漏判，副本得 59/60，停在 paired。 | `CASE-15/variant.json`、`CASE-15/paired/run.json` |

程式分別核對兩個練習的工作、規格版本和產品版本。讀值總數須為 16 筆，且每組的 8 筆都須符合該組的案例、測試、型別及預期值。故障副本必須由指定斷言攔截，啟動失敗不計入檢出。

## 自動診斷

`--exercise` 會呼叫 [三個具名回歸測試](test_verification_policy.py)，結果存入 `diagnostics/test_verification_policy.log`。任一測試失敗都會停在 `exercise`。測試使用獨立資料，原始收據保持不變。

| 案例 | 程式核對項目 |
|---|---|
| CASE-07、CASE-10 | 原始讀值只有 15 筆或多至 17 筆時，優先報告總數錯誤，再以獨立案例檢查缺漏與重複。 |
| CASE-14 | 159 筆、161 筆或相互抵銷成 160 筆的缺件與重件都須被拒絕，並指出輪次、組別及樣本。 |

單獨執行完整的驗證規則測試可用下列指令。

~~~powershell
& $python -I -B -X utf8 -m unittest discover -s tests -p test_verification_policy.py -v
~~~

## 未通過時的處置

1. 先看主報告的 `stopped`、`fix` 與該段明細。工具未能啟動時查主控台或同目錄的日誌。保存第一個失敗位置、原始輸出及輸入摘要，保留所有舊資料夾。
2. 靜態差異只針對固定 Python 片段與 NO-MAIL，無法保證識別任意動態行為。先修新增問題、無法解析的程式、待查相依或失效的對照，再處理舊項。兩筆舊項按 `member/forbidden.py`、`retry/forbidden.py` 排序，都是題庫中的虛擬路徑，由工具維護者保留。將來若有非刻意的舊項，先補會失敗的回歸測試，改用允許的介面，確認該項消失且四個對照仍正常才結案。
3. 缺件、重複、換版、計分無效或來源異動都會中止驗證。修正後換新目錄重跑。程式自動核對 `inputs.json` 與 `end.json`，並確認主報告列出的原件未被改寫。
