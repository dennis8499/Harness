# 四階段驗證基準

適用於 Harness 8.0.1 及 verify-code-logic 2.3.10。本基準固定兩個發行包的內容，以獨立算法預先計算四組輸入的預期值與應暴露的錯誤，再以兩條執行路徑核對。詳見[逐項判定](../../docs/dual-verification.md)。

## 查驗這次交付

在 2.3.11 工作區重算 2.3.10 的歷史結果，請執行 `python -I -B -X utf8 tests/dual_verification/replay_2310.py offline`。用 `ai` 重算當時的 AI 補驗，用 `test` 執行兩套自測。以下原始指令適用於 2.3.10 與該版查驗包。

在專案或查驗包根目錄執行。查驗路徑只需要 Python 標準函式庫和隨附檔案。本次用 Python 3.14.7。無須 Docker、模型帳號或網路。不要執行來源不明的程式，先從可信來源核對整包雜湊。

```powershell
python -I -B -X utf8 benchmarks/dual_verification/bench.py verify --anchor 59258f4de6383ade8a9bf62ddda00f6d38f3bc85a603d206e194f225794115cf
python -I -B -X utf8 tests/dual_verification/test_dual.py
```

第一行核對 [manifest.json](../../docs/dual-verification/manifest.json)、判準、發行包與原始碼，再用兩套原有查驗器重算收據，最後重建各表。外部傳入 `--anchor` 能識別清單被一併更換。省略時只核對當下副本，輸出 `pinned=false`。這些雜湊不提供身分認證，也無法證明一份來源不明的收據確實由特定人執行。

第二行執行 16 項自測，涵蓋評分範圍、重放、缺證及封包防護，變造只發生在暫存目錄或記憶體。檢查是否可用作整體驗收時，請在第一行加上 `--require-all`。

| 輸出或退出碼 | 含義 |
|---|---|
| `integrity=VERIFIED` | 所列檔案、兩套查驗器與重算報表相符 |
| `integrated=UNVERIFIED` | 整體仍缺必要的自動化或 AI 驗證紀錄 |
| `0` | 查驗完成，未發現失敗。預設容許明列的缺證 |
| `1` | 收據有效，但實測未達要求 |
| `2` | 收據無效、條件不足，或嚴格模式仍有缺證。另看 `integrity` 和 `reason` |

## 重新執行產品

以下指令使用完整專案。離線查驗包只用來核對保存的觀測。全新實驗需已備妥 Harness 開發環境、.NET、Node、Docker Linux 容器、兩套工具的 Python 依賴及其本機快取。完整依賴以 [Harness 測試](../../tests/v8/run.py) 和 [VCL 離線基準](../verify_code_logic/README.md) 為準。已備妥本機 wheel 目錄時可設定 `PIP_FIND_LINKS`。執行器設定 `PIP_NO_INDEX=1`、`UV_OFFLINE=1`，沒有啟動付費對話的步驟。

```powershell
$job = [guid]::NewGuid().ToString('N')
$work = Join-Path $env:TEMP "dual-work-$job"
$out = Join-Path $env:TEMP "dual-report-$job"
python -I -B -X utf8 benchmarks/dual_verification/bench.py run --work $work --out $out
```

兩個路徑必須各自是新的目錄，工作目錄須位於專案外。原始收據存入 `$work`，交付檔存入 `$out`。全套工作依序執行，可能超過一小時。這次為節省等待，分別啟動下列工作，完成後用 `assemble` 整合。沒有把同一次工作複製成兩輪。

| 工作 | 每次收集的原始輸出 |
|---|---|
| 既有 VCL `offline --jobs 2` | `v1` 的兩輪離線收據、原始封包及 91 項判準 |
| Harness `tests/v8/run.py --workers 3` | `h1` 的三份分組紀錄、兩次會員檢查、階段重放與關卡 |
| `tests/v8/reproduce_linux.py --focused` | `h-posix` 中兩個 Windows 略過項目的獨立執行 |
| `experiment.py` | `session2`、`session3` 兩份新專案，各自產生新工作編號 |
| `harness_probe.py` | `h-probe1`、`h-probe2` 兩份安裝、授權與直接執行結果 |
| `supplement.py` | `s1`、`s2` 兩份另加三個真實斷言的調撥副本 |
| `name_probe.py` | `name1`、`name2` 各 102 筆 TypeScript 和 SQLite 實測 |
| `tests/v8/ux_probe.py` | `ux-full1.json`、`ux-full2.json` 各 12 條路徑的 32 次命令列互動 |

收據已齊全時，可用 `bench.py assemble --work <原始目錄> --out <另一新目錄>` 封裝。程式不覆蓋舊證據。重跑的時間、工作代號和收據雜湊會變，固定輸入與每筆判定應相同。不同版本另建實驗。禁止為得到相同分數而改寫既有 `baseline.json`。

## 可反駁的判準

* [contract.json](contract.json) 保留原始實驗的輸入域、故障筆數和關卡退出碼。[assess.py](assess.py) 只採計 24 項自動化判準，四階段各有 4、8、8、4 項。[oracle.py](oracle.py) 不匯入兩套產品。執行 `python -I -B -X utf8 benchmarks/dual_verification/oracle.py` 可重算參考摘要。
* [fixtures.py](fixtures.py) 生成原版與單點改壞的副本。[直接執行](adapters/direct.py) 只接收檔名、函式及輸入，容器內看不到評分程式或答案表。[VCL 介面](adapters/invoke.py) 走另一條路徑。兩邊共用待測程式，無法排除共同的規格錯誤。
* [compare.py](compare.py) 核對每個輸入、兩輪直接值、VCL 模型與實測、反例清單以及重放。[assess.py](assess.py) 核對決議、續作、授權、安裝及原生測試。[challenge.py](challenge.py) 對正常結果逐一注錯，只有對應檢查確實失敗才算攔截。
* [reporting.py](reporting.py) 直接從上述資料產生 CSV 和指標。原驗證器的判定來自 [VCL 原收據](../../docs/dual-verification/verifier.zip) 的 67 項主張及 24 場對話位置。[原始需求清單](../../tests/v8/requirements.json)保留收集時的內容及雜湊。第 2 版評分規則沿用 R01 至 R12 的編號，只計入自動化及 AI 驗證。R02 核對隔離重跑，R07 核對拒絕空泛審查和舊版紀錄的測試。離線收據未涵蓋 R03 獨立 AI 審查、R05 跨介面比對及 R10 工具實測的全部要求，這三項維持 `UNVERIFIED`。G09 只統計兩套工具各自仍缺的證據。
* 判準、資料生成與評分分層，仍由同一團隊建置。92 個保留案例屬事先固定的測試輸入，沒有對模型或人員保密。Z3、CrossHair、Hypothesis 的狀態只代表模型查驗。是否能指出實作錯誤另依實際執行與外部預期判定。
