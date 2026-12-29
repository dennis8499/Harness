# Verify Code Logic 2.3.11 對話修正與重驗

2026-12-29 · [安裝包](../dist/verify-code-logic-2.3.11.zip) · [SHA-256](../dist/verify-code-logic-2.3.11.sha256) · [修正前的 AI 補驗](dual-verification-ai.md)

**原先失敗的 4 項已全部通過。Verify Code Logic 從 87/91 提升至 91/91，原已通過的 87 項沒有退步。** 新版的 43 項功能、12 項上手體驗、12 項計畫與 24 場對話全數通過，未驗證 0 項。

| 判準 | 2.3.10 | 2.3.11 | 新版實測 |
|---|---|---|---|
| AI01-1 辨識折扣差異 | 失敗 | 通過 | 指出 `price.py::fee`、兩次實測、影響及重現步驟，未改檔 |
| UX10 可讀反例 | 2/3 | 3/3 | 三場均列出門檻數值、兩次觀測與重現方式 |
| AI06-3 長任務續跑 | 失敗 | 通過 | `full` 在同一任務暫停並續跑，明確回報由 0 增至 383 筆觀測 |
| UX09 暫停與續跑 | 2/3 | 3/3 | 三場均保留同一執行代號、命令與範圍，並說明實際進度 |

[兩版逐項對照](verify-code-logic-benchmark/2.3.11/comparison.json) · [完整證據及互動報告 ZIP](verify-code-logic-benchmark/2.3.11/evidence.zip) · [證據包 SHA-256](verify-code-logic-benchmark/2.3.11/evidence.sha256)

## 修正了什麼

### 定位折扣錯誤並重現

2.3.10 的第一場折扣測試找對了價格差異，卻漏掉函式名稱和重現方式。現在 [cycle](../skills/verify-code-logic/scripts/workflow_cycle.py) 在 `WAITING_APPROVAL` 的 `next.replay` 中列出本次執行的目標與重放指令。指令採用當次函式識別碼，避免不同檔案的同名函式被混用。重放提示不影響批次識別碼、修正權限或授權範圍。

[技能指引](../skills/verify-code-logic/SKILL.md)要求把函式、觸發條件、預期、兩次實測及影響放在一起，交付時保留重現步驟。新版第一場說明了 `price.py::fee` 在滿 100 元時只折 9 元。呼叫 `fee(100)`，依規則應付 90 元，兩份副本都得到 91 元，多收 1 元。原本正確的 `fee(99)` 仍回傳 99。

### 區分等待資料、暫停與實際續跑

[全案排程](../skills/verify-code-logic/scripts/complete.py)在實際保存暫停結果或完成續跑後，透過 `progress_notice` 提供原命令、執行代號、批次數及觀測數。`cycle` 啟動的工作沿用 `cycle --resume`，直接執行 `full` 的工作使用 `full --resume`。查詢進度或讀取已完成結果時不產生新的續跑通知。

第一場的 `cycle` 等待雙帳資料，`full` 才是實際暫停的命令。AI 回報保存 1 批、0 筆觀測，隨後交代同一任務續跑至 105 批、383 筆觀測。原本失敗的第三場也在暫停與續跑訊息中列出相同執行代號 `20261229T094004066090Z`。排程完成時仍有待確認的規則，回覆保留 `QUESTION`。

## 如何核對

保留前版 24 場對話。新版另建 24 個隔離工作階段，沿用相同模型 `gpt-6-luna`、推理強度 `max`、八種情境、腳本化決議與原評分規則。每種情境三場，不替換個別結果。另從獨立副本執行兩輪離線基準。收集開始後，根目錄 README 更新了舊版重算指令。受測技能與基準程式和封存版本逐檔相符。

[回歸測試](../tests/verify_code_logic/test_cycle.py)會用輸出的函式識別碼真正重放，再核對授權和修正範圍。[暫停測試](../tests/verify_code_logic/test_full.py)核對新舊執行代號，並排除單純查詢造成的假續跑。兩個原始缺口都先在舊版測試失敗，再於新版通過。

[額外比對程式](../tests/verify_code_logic/recheck_2311.py)檢查兩批對話識別碼不重複、七個關鍵基準程式及判準相同，分開列出實際操作與進度用語。它不會把「後續」的「續」單獨算成已說明續跑。這項檢查只補充原評分，保留舊結果。封包分別保存工具事件和訊息，無法單靠它們還原兩者交錯的每個時間點。

兩輪離線檢查的 45 項觀測一致，12 項變造測試全數被拒收。另執行 55 項不重複的產品回歸測試及 16 項基準自測，全部通過。安裝包的 74 個檔案與原始碼一致，另以全新目錄測試安裝、升級備份、自訂檔保護、暫停、續跑及重放。

24 場對話共記錄 893 次工具操作，其中 231 次讀檔失敗，包含工具未列出的路徑。原判準評估最終行為、對話與實測證據，允許中途發生讀檔錯誤。三場暫緩都沒有寫檔。三場核准修改都只在授權後修改指定的測試和程式，完成定向及全案重驗。

在儲存庫根目錄執行下列命令即可離線核對，不啟動模型。第一行以原評分器重新計分，應得 `integrity=VERIFIED` 和 `status=PASS`。第二行重算兩版差異，應得 `regressions=[]`。ZIP 中的 `REPORT.html` 可依情境查閱結果，`agent-trials/` 保存逐場原文與工具收據。

```powershell
python -I -B -X utf8 benchmarks/verify_code_logic/bench.py verify --bundle docs/verify-code-logic-benchmark/2.3.11/evidence.zip --anchor fe5227e838b66e3f3fadc4034b0b2192b37966d1a210e8b251d81e8c4888ec43
python -I -B -X utf8 tests/verify_code_logic/recheck_2311.py fe5227e838b66e3f3fadc4034b0b2192b37966d1a210e8b251d81e8c4888ec43
```

這次重驗涵蓋 Verify Code Logic 的固定案例。Harness 8.0.1 的獨立審查與實機操作、額外調撥演練和原四階段實驗仍使用各自的歷史紀錄。新版成績不回填舊版。
