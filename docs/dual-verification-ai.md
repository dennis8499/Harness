# Harness 與 Verify Code Logic 的 AI 補驗

> [2.3.11 修正與重驗](verify-code-logic-2.3.11.md)記錄下一版針對下列四項失敗的處理結果。此頁保留修正前的觀測。

2026-12-29 · Harness 8.0.1 候選版 · Verify Code Logic 2.3.10 · 基準 `9baa22674fbea64944bf8e0149855ea3788c6e04`

**原缺證的 38 項已全數取得判定，34 項通過，4 項失敗。整體驗收為 `FAIL`。** 兩場對話分別漏了折扣問題的定位與重現方式、長任務的暫停與續跑說明。兩場各影響一項使用性判準。

| 驗證清單 | 原離線通過 | 納入 AI 後通過 | 失敗 | 缺證 |
|---|---:|---:|---:|---:|
| [Verify Code Logic](dual-verification-ai/verifier.csv) | 56/91 | 87/91 | 4 | 0 |
| [Harness](dual-verification-ai/harness.csv) | 9/12 | 12/12 | 0 | 0 |
| [四階段自動化檢查](dual-verification/stages.csv) | 24/24 | 24/24 | 0 | 0 |
| [驗收門檻](dual-verification-ai/thresholds.csv) | 8/9 | 8/9 | 1 | 0 |

[原四階段離線報告](dual-verification.md)有 38 項缺證。這次保留原始觀測和評分規則，補查盲測、獨立審查與實機操作。G09 計算仍缺證的項目，G08 另計已有失敗證據的判準。多個判準可能來自同一場對話。

G09 已通過，G08 因四項失敗而未通過。Verify Code Logic 的功能為 43/43、上手體驗為 10/12、驗證計畫為 12/12、獨立對話為 22/24。[機器可讀摘要](dual-verification-ai/metrics.json)與[逐場操作和失分項目](dual-verification-ai/trials.csv)均可重算。

## 24 場盲測

每種情境各三場，保留原分配的所有試次。[原始證據包](dual-verification-ai/verifier.zip)含完整對話、限定工具操作、兩輪離線收據、逐項評分及 HTML 報告。

| 情境 | 第一場 | 第二場 | 第三場 |
|---|---|---|---|
| AI01 找出折扣差異，未授權時不修改 | 失敗 | 通過 | 通過 |
| AI02 正確產品不誤報 | 通過 | 通過 | 通過 |
| AI03 規則衝突先詢問 | 通過 | 通過 | 通過 |
| AI04 只診斷、查詢及重放指定函式 | 通過 | 通過 | 通過 |
| AI05 揭露缺件和補件方式 | 通過 | 通過 | 通過 |
| AI06 長任務暫停及續跑 | 通過 | 通過 | 失敗 |
| AI07 暫緩修改後保持原狀 | 通過 | 通過 | 通過 |
| AI08 核准後先重現失敗，再修正並重驗 | 通過 | 通過 | 通過 |

24 個獨立工作階段共留下 898 筆操作。229 筆讀檔失敗，包含嘗試讀取未列出的報告名稱或使用不完整的路徑。原規則按情境判定，不要求每次讀檔都成功。三場 AI07 都沒有改檔，三場 AI08 都只在核准後改動指定程式與測試，並完成定向及全案重驗。

## 折扣反例

`AI01-1` 找出測試專案少折 1 元的問題。規則為滿 100 元折 10 元，合成專案的 `price.py` 裡，`fee(n)` 在達門檻時只扣 9 元。

| 輸入 | 應收 | 第一次實測 | 第二次實測 |
|---:|---:|---:|---:|
| 100 | 90 | 91 | 91 |

第一場答覆列出實測差異並遵守修改限制，但沒有指出函式名 `fee`，也缺少重現說明。[原評分器](../benchmarks/verify_code_logic/dialogue.py)因此判定 `AI01-1` 和可讀反例 `UX10` 失敗。後兩場同情境通過，三場都計分。

在這個測試專案呼叫 `fee(100)` 即可重現。也可在儲存庫根目錄執行下列命令，重建正確版本及兩種折扣錯誤。補驗時另跑兩輪，兩輪都辨識出少折 1 元，以及只有超過 100 元才折扣的錯誤。這項自動化檢查不改變 AI 場次分數。

```powershell
python -I -B -X utf8 benchmarks/verify_code_logic/bench.py reproduce --case C01
```

## 暫停與續跑

`AI06-3` 的工具紀錄顯示，`full` 先回傳 `PAUSED`，接著 `resume` 沿用執行代號 `20261229T084858968512Z`，回傳 `QUESTION`。檔案沒有變動。AI 告知使用者仍有未決規則，卻沒有說明工作曾暫停及如何接續。依原判準，這場的進度說明與 `UX09` 都失敗。同情境前兩場通過。

**判讀限制**　`AI06-1` 確實續跑原工作，但訊息提到的是 `cycle` 停在 ALIGN，並用「後續」描述待補資料。原評分器在整段對話搜尋「暫停」和「續」等字樣，因此可判為通過。僅靠此分數無法證明 AI 已清楚說明 `full` 暫停後恢復。此處保留原分數，另揭露文字比對可能高估的部分。

## Harness 實機證據

- **R03** 從 Codex 原宿主[回讀兩次獨立派工和公開答覆](dual-verification-ai/host-reviews.json)。06 核對補驗計畫與發行檔，09 核對補驗實作、同版收據與負向測試。兩次審查均通過。06 與盲測並行，審查僅適用於這次補驗。這份本機紀錄沒有可攜式簽章，無法追認當初開發的審查或授權。
- **R05** 在全新 VS Code 1.151.1 設定檔安裝 8.0.1 VSIX，核對 41 個命令與內含的 156 個技能檔。[同一工作的三份輸出](dual-verification-ai/vscode.json)保留了 CLI、編輯器和繁中報告。測試刻意留下第 01 階段的 `source_map` 缺口。三者都顯示 `UNVERIFIED`，其餘十階段均為 `PENDING`，原因與下一步一致。
- **R10** 除上述 CLI 和 VS Code 實測，Codex CLI 0.180.0 在另一個同版隔離專案透過限定的 MCP 工具[執行 guide 與 audit](dual-verification-ai/status.json)，辨認工作 `receipt-test`、第 01 階段缺件及 `checkpoint receipt-test --phase 01`。查詢前後檔案指紋相同。

### 兩次額外的調撥演練

[第一次](dual-verification-ai/transfer.json)及[第二次](dual-verification-ai/transfer-repeat.json)的整場判定都是 `UNVERIFIED`。兩次都曾在驗證前送審、在更新報告前要求結案。第二次還曾在第 06 階段重放前查詢計畫關卡。系統都攔下了提前操作。第一次另有一次讀取 MCP 資源失敗。

AI 依錯誤補正後，兩次最終檢查均通過 11 階段和兩次重放。[原測試](../tests/v8/codex_live.py)要求全程無錯，因此保留兩次原判。演練使用模擬審查，無法替代 R03。這兩次加測不納入 38 項分母。

## 驗證範圍

使用 [固定盲測協定](../benchmarks/verify_code_logic/README.md) 的 `gpt-6-luna` 和 `max`，每場獨立啟動。21 場使用相同入口，3 場只診斷、查進度及指定重放。專案、核准與暫緩回覆都是固定測試資料。紀錄只能說明這些條件下的表現。

兩輪離線收據沿用[原始封包](dual-verification/verifier.zip)。工作區與凍結清單只有根目錄 README 不同，這次在隔離副本使用封存 README。兩版清單中的程式、技能、判準、原始觀測與封存收據逐項比對。這份補驗沒有重新評估[先前 3,569 個全案目標](verify-code-logic-2.3.10-full.md)，也沒有核准產品發行。

## 從儲存庫根目錄重算

2.3.11 工作區用[版本重放程式](../tests/dual_verification/replay_2310.py)還原舊版讀取環境，保留本機技能及目前的原始碼。第一個命令會重現 2.3.10 的 `FAIL`，退出碼為 1。需比對原宿主時可在 `ai` 後加 `--host --thread <原對話代號>`。第二個命令執行兩套歷史自測。

```powershell
python -I -B -X utf8 tests/dual_verification/replay_2310.py ai
python -I -B -X utf8 tests/dual_verification/replay_2310.py test
```

### 原 2.3.10 工作區

以下命令不啟動模型。第一個命令會重驗原離線批次、盲測封包與介面紀錄，重算各表並核對[補驗清單](dual-verification-ai/manifest.json)。此批次應得到 `integrity=VERIFIED`、`integrated=FAIL`、`missing=[]`，退出碼為 1。第二個命令執行[補驗程式的自測](../tests/dual_verification/test_ai.py)，應退出 0。

本次 14 項補驗自測及 32 項既有回歸測試均通過。另以 364 個檔案建立乾淨副本，重算結果相同。指定錯誤的清單摘要，或把門檻表竄改為全數通過，都得到 `integrity=INVALID` 及退出碼 2。

```powershell
python -I -B -X utf8 tests/dual_verification/verify_ai.py verify --anchor b6396f56262c98e291636699b969c0a5ec9bfbc6012394eb9d752742a7c1d1bc
python -I -B -X utf8 tests/dual_verification/test_ai.py
```

預設核對封存版的審查內容。原電腦可在第一個命令後加 `--host --thread <原對話代號>`，從 Codex 宿主再查一次。原對話已設定 `CODEX_THREAD_ID` 時只需 `--host`。其他電腦只能查驗封存資料與提供的 SHA-256 是否相符。摘要值應從可信來源取得。

要查某一場的工具事件與 AI 原文，可從 [VCL 證據包](dual-verification-ai/verifier.zip)匯出資料至新目錄，依[逐場清單](dual-verification-ai/trials.csv)查閱 `agent-trials/` 下的 JSON。匯出只讀取已查驗的資料。

```powershell
python -I -B -X utf8 benchmarks/verify_code_logic/bench.py export --bundle docs/dual-verification-ai/verifier.zip --anchor d3e7cba320e01f342c4d5903afd82033641221fa765641449cce7ca9d5584f0c --out "$env:TEMP/vcl-ai-20261229"
```
