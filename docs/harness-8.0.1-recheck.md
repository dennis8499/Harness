# Harness 8.0.1 候選版修正與逐項重驗

2026-12-29，使用 `verify-code-logic 2.3.8`，對照原診斷的 Harness 8.0.0。這是本機重驗，未發布套件、未改動已安裝的驗證器，未啟動新的 Codex 盲測。

**原診斷的四個可重現問題已修正。原先 70 筆未通過或跳過的紀錄都找到通過證據。全案仍缺乏足夠證據，無法判為通過。**

[逐筆證據](harness-8.0.1-evidence.json)列出輸入、原版與新版的兩次觀測、未通過項目的測試名稱、各環境結果及記錄檔雜湊。[固定案例](../tests/v8/entry_cases.json)與[獨立重驗程式](../tests/v8/recheck_entry.py)可直接對兩個發行壓縮包重跑。

## 逐項判定

| 依據與代表輸入 | 8.0.0 兩次觀測 | 8.0.1 兩次觀測 | 判定 |
|---|---|---|---|
| [入口](../skills/harness/SKILL.md)與[既有動作測試](../skills/harness/tests/test_v8.py)。「請重新驗證訂單狀態」 | 兩次都回傳 `status` | 兩次都回傳 `verify`，未寫入工作檔 | 36/36，修正 15 筆 |
| [工作手冊](../skills/harness/references/release-8.md)要求金流展開全部風險。「請修正信用卡重複扣款的問題」 | 兩次都顯示精簡，0 個階段 | 兩次都顯示詳細，11 個階段，結論維持 `UNVERIFIED` | 8/8，修正 4 筆 |
| 撤銷工作 `order` 後依提示操作。對照[解析器](../skills/harness/scripts/workflow.py)與[授權規則](../skills/harness/references/release-8.md) | `authorize order --source reply` 缺少版本，退出 2 | `status order --compact` 退出 0，保持 `WAITING_DECISION`，四個 gate 均退出 3 | 2/2，修正 1 筆 |
| [分檔契約](../skills/harness/tests/test_recovery65.py)。總量 1,048,649 位元組，先讀取 1 MiB 的空白檔 | 兩次都報無法讀取，反向讀取則報容量超限 | 兩種讀取順序都先判定容量超限 | 6/6 觀測，修正 1 種順序 |

- [入口與預設顯示](../skills/harness/scripts/phase_evidence.py)將欄位名稱與動作分開判定，保留明確查詢及既有授權判定。原 46 筆中有 20 筆差異，另外 26 筆維持正確。每份副本另跑 31 個 CLI 步驟，核對撤銷後的提示、四個 gate 與檔案內容。
- [分檔收集](../skills/harness/scripts/runtime_evidence.py)先計算合計容量，再解碼。有效分檔恰好 1,048,576 位元組可接受，多一個位元組就拒絕。兩種順序各測三筆，另外以回歸測試核對容量內的無效 JSON 仍報無法讀取。
- 在相同模型域內，三組檢查的 Z3、Hypothesis、CrossHair 都通過，九項引擎結果都為 `PASS`。實際產品另經 `run`、`status`、`replay` 核對，重放 46 筆無差異。這些結果適用於固定用句及列明的規則。
- 反證方式是在暫存副本分別將驗證誤導為續作、詳細顯示改成標準、恢復缺版本的授權指令、將容量錯誤改成解碼錯誤。四項原測試皆先通過，改錯後各有斷言失敗。原診斷漏掉的撤銷提示已有可偵測的回歸測試。
- Linux Python 3.11、3.12、3.13、3.14 各自重跑 46 筆案例及四個反證。四版均重現舊版的 20 筆差異，新版均為零差異並偵測 4/4 個變異。另以 Python 3.14 行追蹤執行 17 個定向測試，兩個產品檔案的異動可執行行命中 23/23 與 2/2。行命中無法證明每條分支或路徑都已執行。

## 前次缺證項目

| 範圍 | 前次待核對紀錄 | 本次證據 |
|---|---:|---|
| Harness | 32 失敗、11 錯誤、6 跳過 | Windows 369 通過，跳過的 POSIX 權限和符號連結另由 Linux 驗證。Linux 371 通過，0 跳過。包括新加的 4 項回歸測試 |
| verify-requirements | 13 失敗、1 錯誤 | Windows 56 通過、1 項平台跳過，Linux 57 通過 |
| verify-code-logic 五個模組 | 6 個類別初始化失敗 | 逐一核對類別內的全部測試。五個模組合計 220 項，Windows 與 Linux 各通過 220 項。Windows 的 148 項匯入順序檢查在逾時前完成 118 項，其他 30 項另跑。Linux 補齊相依套件後同一輪分 9 組跑完 |
| VS Code 指令與執行器 | 1 失敗 | Windows、Linux 分別 10/10。透過 Node 測試及模擬對話框執行，未啟動 VS Code 視窗 |

前次索引的 63 筆 Python 失敗或錯誤、6 筆跳過及 1 筆 Node 失敗共 70 筆。類別初始化以一筆計算。不同平台、重跑與子集合不重複加總。先按鎖檔準備相依套件、C# 解析器與可用的 SSH 驗證工具，再執行實際測試。Linux 驗證器的 JavaScript 相依性測試先後指出缺少 Node 與 TypeScript 離線快取。加入 Node 24.21.0 及通過 SHA-512 核對的 TypeScript 5.9.3 後，在斷網環境重跑完整五個模組。原先未獨立定位的錯誤以重跑結果說明，未推斷皆由缺套件造成。

## 套件與證據檢查

- [8.0.1 Skill](../dist/harness-skill-8.0.1.zip)、[VSIX](../dist/harness-workflow-8.0.1.vsix)及[範例](../dist/harness-example-8.0.1.zip)已加入[雜湊清單](../dist/SHA256SUMS.txt)。70 個發行檔核對通過。Skill 與 VSIX 各有 156 個技能檔案和來源相符。既有 8.0.0 套件、[驗收收據](verification-v8.0.md)與[補充觀測](verification-v8.0-local.md)均保留原版本。
- Linux 與 Windows 分別從同一份 ZIP 執行 11 階段共 66 個情境、52 個 gate 結果、14 個驗證器負例、2 次完整重放。獨立讀取器接受原始與還原的收據，拒絕全部 15 種破壞。另驗證 8.0.0 歷史收據的 15 種破壞，歷史副本若用新版模式送驗會被拒絕。
- 本地 CI 範本 10 項、12 條 CLI 操作路徑共 32 次呼叫、發行完整性 10 項、獨立基準離線測試 16 項通過。練習封包中的會員、轉帳、重試及通知範例均完成驗證，在輸入改變後回到待驗證。另核對舊版升級、拒絕覆寫及備份還原。未執行遠端 CI。
- 8.0.1 驗收使用模擬審查身分。這些證據不授予發行權限。未將舊版的宿主審查、真人測試或其他版本的盲測成績移入本版。

## 全案驗證界限

原始診斷涵蓋含未提交變動的工作區。重驗在專案外保留原有 1,892 個受測檔案的路徑與原來的規則，只更新了兩個修正檔與兩個回歸測試檔。這份快照的 323 個產品類檔案也包含 Reference 和 docs 下的範例。靜態列出 3,414 個函式、155 個模組、38,472 個分支選項及 95 筆解析缺口，其中 37 筆僅適用契約檢查。這是清單，不能據此推算執行覆蓋率。另以完全符合 8.0.1 ZIP 的 156 個檔案重跑定向檢查及重放。

原範圍 `cycle --resume` 在 700 秒內未完成，`coverage --blockers --delta --hotspots` 在 185 秒內也未取得全案數字。取樣顯示花費時間在 Python 匯入解析，包含從 `docs/receipt-skips/host_live.py` 追到工作流程的相依關係。這些逾時無法證明存在無限迴圈。另一份封裝階段的盤點快照共 1,897 個可收錄檔案，加上 20 個可能的輔助檔，Linux 隔離掃描在 600 秒內未完成。分開掃描 Reference/Megin 可核對其中 19 個，未找到另一個 `explore-functions.py` 的直接引用，動態載入仍未排除。

只對 Harness 套件執行的補充分析在 294 批後為 `PAUSED`。迴圈及遞迴界限各為 3，已取得 426 筆回傳值，尚有 326 個單元待列舉、84 筆輸入待處理。部分檔案需要從腳本目錄匯入同層模組，另有 Git 和 tree-sitter 依賴未能在驗證器的隔離映像解析。以實際腳本目錄為根重新掃描時收錄 52 個產品類檔案、1 個測試和 3 個組態。其後的完整分析在 690 秒內、覆蓋查詢在 150 秒內均未完成。

| 補充分析範圍 | 檢查結果 |
|---|---|
| 執行完整性 | 24/552 |
| 結構完整性 | 4/549 |
| 商業邏輯 | 0/549 |
| 測試防護 | 0/549 |
| 函式、分支、函式內路徑、跨層流程 | 各命中 28、27、15、0，完整分母未定 |
| 適用規則、核對依據、變異 | 分別為 0、0、0，完整分母未定 |

這些數字只屬於暫停中的自動分析。三條定向規則、四項反證及原生套件測試各自保留結果，未併入自動分析的分子。549 個單元尚缺各自適用的核定預期，無法直接解讀為 549 個程式錯誤。

其中優先級最高的兩筆差異指向[庫存重送範例的變異版本](../skills/harness/assets/retry/mutants.py)。[範例帳本](../skills/harness/assets/retry/ledger.json)已列出 `merge` 與 `repeat` 作為錯誤對照。以期初量 0、5、10,000，入庫量 1、3、500，兩次交易編號各自取 1 到 5，兩輪各 225 組。實作與模型都符合按不同編號數計算的預期。把不同編號誤合併的版本在 180 組被抓到，把相同編號重算的版本在 45 組被抓到。

後續需先完成跨目錄 Python 匯入追蹤，再補上獨立入口與相依環境，最後逐組核對適用規則和變異防護。未完成這三項前，保留全案未驗證的判定。

## 重跑與反證

從專案根目錄使用 PowerShell。前兩個命令只需要 Python 與現有壓縮包。第一個命令應列出 20 筆差異且退出 1，第二個應列出零差異與四個被偵測的變異且退出 0。若原版也顯示零差異，請先核對測試輸入及壓縮包雜湊。

~~~powershell
python -I -B -X utf8 tests/v8/recheck_entry.py --baseline
python -I -B -X utf8 tests/v8/recheck_entry.py --mutations
~~~

完整重跑需要 Docker、Git、Node 24 和鎖檔中的相依套件。第一次準備套件或映像時可能需要網路。以下將新紀錄分開保存，歷史查驗命令不帶 `--automated`。

~~~powershell
$out = Join-Path ([System.IO.Path]::GetTempPath()) ("harness-check-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $out | Out-Null
python -I -B -X utf8 tests/v8/run.py --workers 3 --out "$out/automated"
python -I -B -X utf8 tests/v8/check_receipts.py --automated "$out/automated"
python -I -B -X utf8 tests/v8/challenge_receipts.py --automated "$out/automated" --out "$out/reader.json"
python -I -B -X utf8 tests/v8/check_receipts.py
python -I -B -X utf8 tests/v8/challenge_receipts.py --out "$out/history.json"
python -I -B -X utf8 tests/v8/ux_probe.py --out "$out/ux.json"
python -I -B -X utf8 tests/v8/reproduce_linux.py --out "$out/docker"
node --test vscode-extension/test/commands.test.js vscode-extension/test/runner.test.js
python -I -B -X utf8 tests/test_release_integrity.py -v
python -I -B -X utf8 tests/verify_code_logic/package_skill.py --check
python -I -B -X utf8 -m unittest discover -s benchmarks/verify_code_logic -p test_benchmark.py -v
~~~

其餘測試分別使用 Harness 與 verify-requirements 的專用環境。準備命令應回傳 `READY` 與直譯器路徑。

~~~powershell
$h = python -I -B -X utf8 skills/harness/scripts/bootstrap.py --setup-only
if ($LASTEXITCODE -ne 0 -or $h -notmatch '^READY (.+)$') { throw $h }
$hpy = $h.Substring(6)
& $hpy -I -B -X utf8 tests/verify_release.py
& $hpy -I -B -X utf8 tests/v8/ci_probe.py --out "$out/ci.json"
$r = python -I -B -X utf8 legacy/verify-requirements/scripts/bootstrap.py --setup-only
if ($LASTEXITCODE -ne 0 -or $r -notmatch '^READY (.+)$') { throw $r }
& ($r.Substring(6)) -I -B -X utf8 -m unittest discover -s legacy/verify-requirements/tests -v
foreach ($name in 'dependency_regressions','import_order','python_dependencies','migrations','evidence_flow') {
    python -I -B -X utf8 -m unittest discover -s tests/verify_code_logic -p "test_$name.py" -v
    if ($LASTEXITCODE -ne 0) { throw $name }
}
~~~
