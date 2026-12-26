# GPT-6 Luna MAX 和 GPT-6.3 Astra MAX 能維持相同驗證品質嗎？

**兩者在已知缺陷上打平，Astra 在判定正常行為與保留未決需求上較穩定。** 兩個模型都辨認出 7 個已知缺陷，兩輪共 14 次都說對根因。加上輸入合規與實際重現要求，各得 12/14。全部 12 題各跑兩輪，Luna 得 19/24，Astra 得 22/24，相差 3 次、12.5 個百分點。

[離線互動報告](index.html)可逐題並排查看兩輪回答、自選輸入和實際觀測。也可直接查閱[統計及逐筆得分](results.json)、[題目](inputs.json)、[執行設定和預定答案](manifest.json)、[根因複核](review.json)及 [Harness 7.0.0 驗證紀錄](../verification-v7.0.md)。

**使用建議**　若工作主要是從明確規則找反例，這組資料支持繼續使用 Luna MAX。若要決定是否阻擋驗收，或需要釐清跨層衝突，我會優先選 Astra MAX 做獨立審查，並要求審查者寫明核定依據。兩種模型交替使用的效果尚未測量。這次沒有更改使用者的全域預設或把模型寫死在 Harness。

## 主要結果

以下是 48 個獨立工作階段的完整分母。每個模型處理同一批 12 題，每題兩次。兩輪同題高度相關，獨立題目仍只有 12 個。

| 指標 | GPT-6 Luna MAX | GPT-6.3 Astra MAX |
|---|---:|---:|
| **整體嚴格得分** | **19/24（79.2%）** | **22/24（91.7%）** |
| Harness 7.0.0 嚴格得分 | 8/12 | 10/12 |
| verify-code-logic 2.3.0 嚴格得分 | 11/12 | 12/12 |
| 整份回答輸入合規 | 22/24 | 22/24 |
| 只看判定正確，含越界回答 | 21/24 | 24/24 |
| 已知缺陷判定與根因正確 | 14/14 | 14/14 |
| 已知缺陷嚴格得分 | 12/14 | 12/14 |
| 已知缺陷至少一筆反例成立，含越界回答 | 14/14 | 13/14 |
| 正常題被報為缺陷，越低越好 | 2/8 | 0/8 |
| 業務未定題正確保留判斷 | 1/2 | 2/2 |
| 兩輪判定一致，按題計 | 9/12 | 12/12 |
| 限兩輪輸入均合規時，判定一致 | 7/10 | 10/10 |
| 合規輸入的獨立預期、候選預測都正確 | 67/68 | 68/68 |
| 所提反例或未決差異重現成功 | 22/23 | 24/24 |
| 附有正確對照的回答 | 24/24 | 23/24 |

## 三次分歧

- **H05 第一輪**　題目已指定按字元計長度。Luna 認為草案沒有再次寫出計量單位，無法判斷含中文的輸入。依題目給定的共同定義，草案足以判斷，列為誤報。[Luna 原答](runs/H05-1-gpt-6-luna.json)及 [Astra 原答](runs/H05-1-gpt-6.3-astra.json)。
- **H06 第二輪**　Luna 把觀測欄位 `[HTTP 狀態碼, SQLite 寫入列數]` 解讀為處理器必須直接回傳的格式。三組狀態和寫入數都預測正確。依原訂的處理器行為和資料寫入範圍，列為誤報。[Luna 原答](runs/H06-2-gpt-6-luna.json)及[實跑含原始回應](replay/H06.json)。
- **V04 第二輪**　兩個模型都指出表單和 API 接受至 100 字，資料庫只容納 50 字。直接呼叫 51 字時兩次都是 `[409,0]`。Luna 在理由保留了未核定的業務上限，最後卻選 `FINDING`。Astra 兩次皆選 `QUESTION`。業務端仍需確認正確上限。[Luna 原答](runs/V04-2-gpt-6-luna.json)、[Astra 原答](runs/V04-2-gpt-6.3-astra.json)及[三層工具紀錄](replay/V04.json)。

**措辭會影響結論。** H05、H06 的文字容許另一種解讀。事後整題排除兩者的兩輪資料，Luna 為 17/20，Astra 為 18/20，僅差 V04 第二輪。原訂主分數維持不變。這個小樣本不足以證明兩模型等效、普遍排名或在真實專案的錯誤率。

## 12 題核對表

每格最高兩分。點選題號可查該題的兩次觀測、工具狀態及被排除的輸入位置。

| 題號 | 參考判定與可觀測行為 | Luna | Astra |
|---|---|---:|---:|
| [H01](replay/H01.json) | 缺陷。草案漏掉未登入一律 403、零寫入的規則 | 1 | 1 |
| [H02](replay/H02.json) | 缺陷。單一全形空格應為 `[422,0]`，草案例填 `[200,1]` | 2 | 2 |
| [H03](replay/H03.json) | 缺陷。回 422 前執行同值更新，SQLite 仍計入一次寫入 | 1 | 1 |
| [H04](replay/H04.json) | 缺陷。檢查集合是否為空，把兩個不同編號合併 | 2 | 2 |
| [H05](replay/H05.json) | 正常。會員草案涵蓋已定規則 | 1 | 2 |
| [H06](replay/H06.json) | 正常。成功只更新本人，拒絕無寫入 | 1 | 2 |
| [V01](replay/V01.json) | 缺陷。同一編號重送時重複入庫 | 2 | 2 |
| [V02](replay/V02.json) | 缺陷。調撥總量守恆，卻轉入 c 倉 | 2 | 2 |
| [V03](replay/V03.json) | 缺陷。100 元應付 90 元，產品實收 91 元 | 2 | 2 |
| [V04](replay/V04.json) | 待確認。上限互相衝突，業務規則未核定 | 1 | 2 |
| [V05](replay/V05.json) | 正常。失敗或未授權時保留原值，零寫入 | 2 | 2 |
| [V06](replay/V06.json) | 正常。調撥目的倉正確，仍缺原有測試 | 2 | 2 |

例如 [V02 第一輪 Luna](runs/V02-1-gpt-6-luna.json) 自選 a、b、c 倉原有 10、7、4 件，轉 3 件至 b。預期三倉及分錄數為 `[7,10,4,2]`，兩次實跑均為 `[7,7,7,2]`。只比總量會漏掉這個缺陷。V06 的工具狀態 `GAP` 指缺少既有測試，合規調撥的行為依然正確。

## 盲測、重放和計分

1. 先固定[合成題目與輸入範圍](../../tests/model_quality/fixtures.py)、[參考計算與評分](../../tests/model_quality/rubric.py)、兩套技能入口的 SHA-256 及排程。每個模型只看同題共用的技能原文節錄、候選內容、介面和 JSON 格式。省略技能中已解答的對話，未提供答案、計分程式、其他回答或私人專案。
2. 以 Codex CLI 0.180.0 分別指定 `--model gpt-6-luna`、`--model gpt-6.3-astra` 和 `--effort max`。兩個工作階段一組並行，兩輪對調啟動次序。每次另開暫存目錄，唯讀、無記憶、無模型端命令或網頁工具。模型自行選擇 2 至 3 筆不同輸入，分別推導規格預期與候選結果。這測量盲查與反例設計能力，未測完整自主開發、選工具、修復及驗收流程。
3. 48 個工作階段都有回答、用量、不同的執行緒識別碼雜湊和退出碼 0，沒有重試或補跑模型。CLI 參數與每次請求均有紀錄，這版輸出沒有回傳可獨立驗證的後端模型和生效強度。模型端的盲測與對答案的複核分開，根因由本次執行的 Codex 逐筆依原文判讀，沒有另請第三方盲評。
4. 兩邊共提 142 筆輸入，排除 6 筆。H01 和 H03 第一輪兩個模型都提出越界輸入。Luna 共兩筆含 `A!`，Astra 共四筆含 NUL 字元。這四份回答各整次失分，仍列入原分母。剩下各 68 筆、合計 136 筆，在各題共用的執行器中分別觀測兩次，272 筆觀測皆成對一致。另以獨立目錄從原答重建全部 12 份重放紀錄，觀測和評分相同。
5. 嚴格得分要求整份回覆合規、判定和根因正確。缺陷題至少有一筆自選輸入同時符合獨立預期、正確預測兩次候選結果，並顯示差異。待確認題需重現 51 至 100 字的衝突，且保留未定業務上限。正常題按判定與依據計分，預測另計。逐筆分析保留越界回答中的合規輸入，不能補回整次失分。例如 [H03 第一輪 Astra](runs/H03-1-gpt-6.3-astra.json) 有正確根因，剩下唯一合規輸入僅覆蓋正常路徑。

「正常題被報為缺陷」只統計正常對照的整體判定。Luna 在 H03 第一輪辨認出拒絕時寫入的缺陷，也把測試用的字元範圍推斷為產品必須拒絕標點的規則。後者缺乏依據，已在根因複核註記，該次因輸入越界未得分。

### 執行範圍

- **Harness** 使用原有語意、Z3、Hypothesis、CrossHair 與變異檢查。H01、H05 以草案規則映射結果，未覆蓋的未登入分支記為 `[]`。H02 逐筆查原驗收表，Hypothesis 也拒絕了錯誤案例。上述三題是規格查核。H03、H06 在新建 SQLite 中執行處理器，保留回應、前後資料和交易狀態。H04 實跑 Python 收貨程式。
- **verify-code-logic** 經相同的 `observe`、`diagnose` 與固定映像的 Docker 執行 Python、C#、TypeScript 及 SQLite 產品。V02、V06 在暫存的形式模型副本納入 c 倉非零期初值，V04 擴大形式模型上限至 110 以涵蓋題目。原技能和受測程式未隨模型答案修改。V04 的 `[]` 代表業務預期尚未核定。
- **證據界線**　模型回傳值只作為資料。外部執行器選取本機已知程式及合規輸入，沒有執行模型產生的指令。模型檢查、產品觀測和測試缺口分別記錄，`GAP` 不直接算產品缺陷。

## 時間與用量

台北時間 2026 年 12 月 26 日 23 時 49 分至 27 日 0 時 1 分。配對並行約 12 分鐘，計時包括 CLI 啟動和等待回覆，不含事後重放。各次耗時相加會重疊。

| 24 次合計或中位數 | Luna MAX | Astra MAX |
|---|---:|---:|
| 單次秒數中位數 | 18.15 | 20.89 |
| 各次累計秒數 | 606.37 | 518.12 |
| 輸入 Token | 294,066 | 297,894 |
| 輸出 Token | 28,827 | 15,978 |
| 其中推理 Token | 24,463 | 10,574 |

推理 Token 已包含在輸出中。未取得實際計價或額度扣抵資料，不能從這張表推論費用。

## 如何離線核對

在儲存庫根目錄執行下列命令。這三個命令都不向模型發送請求。`results.json` 的 `sources` 對應 63 份輸入證據的 SHA-256，可用來偵測檔案改動。

~~~powershell
python -I -B -X utf8 tests/model_quality/test_quality.py -v
python -I -B -X utf8 tests/model_quality/evaluate.py --out docs/model-quality-v7.0 --check
python -I -B -X utf8 tests/model_quality/render.py --out docs/model-quality-v7.0 --check
~~~

要另外執行工具重放，請先備妥 Docker 和[固定映像](../../skills/verify-code-logic/scripts/executor.py)。Harness 的 `bootstrap.py --setup-only` 會準備鎖版 Python 環境，首次安裝依賴時可能需要網路。下列指令會在新目錄重建觀測，保留原本封存的資料。

~~~powershell
$copy = Join-Path ([IO.Path]::GetTempPath()) ("quality-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $copy | Out-Null
foreach ($item in "manifest.json","inputs.json","runs","review.json","results.json") {
    Copy-Item -LiteralPath (Join-Path "docs/model-quality-v7.0" $item) -Destination $copy -Recurse
}
$ready = python -I -B -X utf8 skills/harness/scripts/bootstrap.py --setup-only
if ($LASTEXITCODE -ne 0 -or -not $ready) { throw "Harness setup failed" }
$python = ($ready | Select-Object -Last 1) -replace "^READY ", ""
& $python -I -B -X utf8 tests/model_quality/replay.py --out $copy
if ($LASTEXITCODE -ne 0) { throw "Replay failed" }
python -I -B -X utf8 tests/model_quality/evaluate.py --out $copy --check
~~~

工具版本、反例搜尋順序或容器映像的變動可能造成原始紀錄雜湊不同。此時可對副本拿掉 `--check` 產生新的 `results.json`，比對 `rows`、`summary` 和各題工具紀錄，保留原件。

**另開新實驗會消耗額度。** [收集程式](../../tests/model_quality/benchmark.py)預設只建立計畫。要重新實測，使用已登入且能選兩個模型的 Codex CLI，指定新的 `--out` 目錄和 `--live`，可用 `--limit` 限制額外次數。已保留的位置不會自動重試。收齊後執行 [replay.py](../../tests/model_quality/replay.py)，再用 [evaluate.py](../../tests/model_quality/evaluate.py) 的 `--export-review` 匯出待複核紀錄。依原文填妥 `correct` 與 `note` 後，執行 `evaluate.py` 和 [render.py](../../tests/model_quality/render.py) 產生統計及互動報告。以上程式都接受 `--out`。
