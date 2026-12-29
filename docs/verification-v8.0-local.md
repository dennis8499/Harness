# Harness 8.0.0 補充驗收

2026-12-28，依使用者指示略過 CI。沿用同一個 [Skill ZIP](../dist/harness-skill-8.0.0.zip)，SHA-256 為 `6d16fdf282a33d0f29362de76a67ea502604b2969cdad725cc2d78d9176bbc4b`。保留[上一輪基準與原始限制](verification-v8.0.md)及原來 57 份證據。

**已通過本機宿主核對、Linux 套件、受限工具操作及同一工作跨環境重跑。Codex 原生 Shell 路徑仍未驗證。** 這份報告沒有核准正式發布。詳見[本輪判定](acceptance-v8-local/decision.json)。

|先前缺口|本次實測與證據|
|---|---|
|第 06、09 階段的獨立性|向原 Codex 宿主重新讀取兩個不同的審查執行緒，五次派工及回覆逐筆相符。換成無關對話會拒絕。[原文與派工識別](acceptance-v8-local/host-reviews.json) · [正反例](acceptance-v8-local/host-check.json)|
|Windows 兩項跳過|同版 ZIP 在無網路、唯讀容器跑過[兩項指定測試](acceptance-v8-local/linux-targeted.log)。Linux 完整套件 367/367，0 失敗、0 跳過。[完整執行輸出](acceptance-v8-local/linux/run.log) · [分組結果](acceptance-v8-local/linux/automated/run.json)|
|同事能否重現|保存一份 Windows 工作，在兩個全新的 Linux 容器內各自重跑到 06、11，兩次都通過四個 Gate 和獨立查驗。原始證據連結及所有觀測值一致。[第一次](acceptance-v8-local/windows-to-linux/transfer/result.json) · [第二次](acceptance-v8-local/second-replay/transfer/result.json)|
|Codex 即時查詢|[直接 Shell 重試](acceptance-v8-local/codex-retest.json)仍被拒絕。另以本機測試工具實測，Codex 主動呼叫 guide 與 audit，找出工作代號、缺件、階段和補件指令，查詢前後檔案內容相同。[即時查詢紀錄](acceptance-v8-local/live-status.json)|
|一次授權走到回顧|兩次獨立 Codex 工作各呼叫工具 18 次。兩次都只從原始需求登錄一次授權，經紅燈、綠燈、驗收、回顧與完整重跑後由獨立程序驗證 11 階段。[第一次](acceptance-v8-local/live-transfer.json) · [第二次](acceptance-v8-local/live-transfer-2.json)|
|可證偽性|刪除舊失敗、重算遭改寫的審查摘要、替換審查者、授權來源、工具操作、產品版本或重跑代號，8/8 被阻擋。[逐項拒絕原因](acceptance-v8-local/challenges.json)|

## 宿主紀錄與簽署有什麼用

這次的宿主是保存對話和派工的 Codex。它能回答主工作把任務交給哪位審查者、何時完成、最終回覆是什麼。第 06 階段看規劃，第 09 階段看實作。如果宿主無法核實，另一種做法是由獨立真人審查同一版後自行簽署，再用公司或專案信任的公開金鑰查核。私鑰始終由簽署人持有。

本輪使用 [host_reviews.py](../tests/v8/host_reviews.py) 直接向原 Codex app-server 唯讀查詢。它核對父子執行緒、不同審查者、派工與完成事件、回覆時間、原始結論與版本。保留公開的最終審查回覆和派工識別，將對話及訊息識別值轉為摘要。完整歷程如下。

1. 06 原始規劃審查通過，列出放行前必驗的反例。
2. 09 首審失敗，包含失效收據、錯誤顯示例外、空專案及撤銷問題。
3. 09 第一次複核仍失敗，隔離執行時無法匯入報告模組。
4. 09 修正後複核通過，審查者明確列出與本輪一致的 ZIP 完整摘要。
5. 06 本輪補查通過，重新核對 Git 基準與需求清單完整摘要。這筆後來的核對不能證明過去精確的凍結時點。

**儲存的 JSON 本身沒有數位簽章。** 能連上原宿主時，可以獨立回查原文，即使有人改過匯出檔並重算雜湊也會被識別。拿到檔案但無權讀取原對話的同事可以檢查檔案一致性及重跑產品檢查。這份匯出沒有回填為原工作不存在的 v8 放行收據，也不得直接指定為 `HARNESS_HOST_EVENTS`。

## 跨環境實際比對

同一台 Windows 電腦上的 Docker Desktop 提供隔離的 Linux 環境。這次沒有第二位同事在另一台實體機器上操作。Windows 使用 Python 3.14.7，Linux 使用 3.14.11。兩邊的 367 個測試名稱、66 格階段矩陣、11 次輸入變異、14 組驗收器反例、兩次會員觀測、模型與產品測試結果均一致。Windows 的 POSIX 權限及符號連結檢查仍照實記錄為跳過，分別在 Linux [權限測試](acceptance-v8-local/linux/automated/python-1.log)及[符號連結測試](acceptance-v8-local/linux/automated/python-0.log)通過。

另外把第二次 Codex 執行的 [Windows 隔離工作](acceptance-v8-local/stock-demo.zip)原樣移到 Linux。兩邊計畫版本同為 `e8b5b5f9425b4ab467158ceb697c4b64387eb823a0cb0829d2464b52d2aa1114`，產品版本同為 `e4efe9b2e011a987dd3ed476cfde51a83c03f8994efe65d3f214561edb22f09d`。

|範圍|原 Windows 執行代號前八碼|Linux 第一次|Linux 第二次|
|---|---|---|---|
|01～06|d3fe9106|[4688157b](acceptance-v8-local/windows-to-linux/transfer/replay-06.json)|[1ac3cb7a](acceptance-v8-local/second-replay/transfer/replay-06.json)|
|01～11|34d0c7a2|[099cbe84](acceptance-v8-local/windows-to-linux/transfer/replay-11.json)|[79deb258](acceptance-v8-local/second-replay/transfer/replay-11.json)|

每次都使用新的執行代號。查驗程式從 ZIP 讀出 Windows 原件，逐項比較兩組 Linux 收據的內容、版本及實際觀測。沒有沿用先前執行結果充當新的重跑。

## Codex 實測界線

原命令列路徑的本機自動審批拒絕了唯讀查詢，沒有提供具體原因。本次保留失敗紀錄，未關閉核准保護。另以 [Codex 測試程式](../tests/v8/codex_live.py)提供只能操作隔離範例的 MCP 工具。查詢模式只接受兩個固定查詢，實作模式使用[固定的兩倉調撥範例](../tests/v8/transfer_probe.py)，沒有任意路徑、指令或程式碼參數。

兩次實測都由 Codex 選擇步驟，沒有預先把查驗結果放進提示詞。需求、測試、範例實作與測試審查者均預置。實測涵蓋單次授權、流程選擇及真實執行結果，不能推出 Codex 對任意專案都能自動撰寫正確實作。範例 ZIP 的 `synthetic-test-events.jsonl` 只用於重放隔離工作，禁止用作真實審查來源。

## 如何重跑歷史查驗

以下指令適用於 [8.0.0 原始實驗的程式版本](https://github.com/dennis8499/Harness/tree/1022f318d34c23aadf8f9ede2f602888857540d1)。請在該版本的獨立副本中執行。收據綁定當時的套件和查驗工具，8.0.1 工作區會回報版本不符。

在原對話的 Codex 工作區根目錄執行下列指令。程式會核對[檔案清單](acceptance-v8-local/SHA256SUMS.txt)、兩邊原始資料、審查回覆及八種刻意破壞的副本。找不到原宿主或對話便退出 2。

```powershell
python -I -B -X utf8 tests/v8/verify_local.py
```

只有專案檔案時改用 `--files-only`。在原宿主其他對話中可以指定 `--thread <原對話識別碼>`。原對話存取權不會隨專案複製。若要實際重跑，請在每次執行指定全新的輸出目錄，Docker 需能取得指定 Python 映像、Git、OpenSSH 及鎖定的測試相依。

```powershell
python -I -B -X utf8 tests/v8/verify_local.py --files-only
python -I -B -X utf8 tests/v8/reproduce_linux.py --focused --out .harness/cache/v8-focused-01
python -I -B -X utf8 tests/v8/reproduce_linux.py --transfer --out .harness/cache/v8-cross-01
python -I -B -X utf8 tests/v8/reproduce_linux.py --out .harness/cache/v8-linux-01
```

要重做即時查詢與實作情境，需已有登入的 Codex CLI。兩次都會執行模型，回覆文字與工具呼叫次數可以不同。

```powershell
$ready = python -I -B -X utf8 skills/harness/scripts/bootstrap.py --setup-only
if ($LASTEXITCODE -ne 0 -or -not $ready.StartsWith('READY ')) { throw '模型環境尚未就緒' }
$python = $ready.Substring(6)
& $python -I -B -X utf8 tests/v8/codex_live.py --mode status --out .harness/cache/v8-status-01.json
& $python -I -B -X utf8 tests/v8/codex_live.py --mode transfer --out .harness/cache/v8-transfer-01.json
```
