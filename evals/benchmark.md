# 技能評測

在 repo 根目錄使用 Python 3.10 以上、本機 Git 與已登入的 Codex CLI。預設比較無技能、Git `7b21261` 的技能及目前工作樹的技能。三組使用相同的合成資料、提示、低推理強度及唯讀讀檔工具。每組案例各有獨立會話。現版與候選從各自的暫存專案載入，工具將技能名稱與 Codex 目錄短路徑解析到該專案，並以實際讀取路徑與 SHA-256 核對版本。

## 執行

```powershell
$HarnessEvalOutput = Join-Path ([IO.Path]::GetTempPath()) ('harness-skill-matrix-' + [guid]::NewGuid().ToString('N'))
python -B -X utf8 evals/run.py run $HarnessEvalOutput
```

可用 `--codex` 指定原生 CLI 執行檔。基準可用 `--base` 指定 Git 版本，或用 `--baseline-run` 指定上輪結果目錄。後者以該目錄第一個案例的候選技能為基準，逐份核對 `manifest.json` 的 SHA-256。`--arm`、`--model`、`--case` 可重複指定。`--prepare-only` 產生隔離專案、版本清單與評分表，供本機查證配置。

同一批執行中斷或逾時後，以原本的 CLI 版本續跑。已完成的結果保留，缺少完成事件的會話使用固定輸入重跑，新增的原始紀錄存到對應的 `retry-*`。任何技能文字修訂均以新的暫存目錄跑完整矩陣。

```powershell
python -B -X utf8 evals/run.py retry $HarnessEvalOutput
```

## 評分

案例包含五個流程階段、純現況查詢、一般程式碼審查、三個明確呼叫的邊界題，以及候補遞補、通知重送、匯出零金額三個保留題。A04 的長背景驗證交付驗收仍會觸發。A07 沿用原題及含訖日判準，現在驗證一般審查入口。[案例與判準](cases.json)

- **載入**由程式依實際讀到的檔案路徑及雜湊判定。正例須至少有一款候選模型讀到預期技能。A06 維持零載入，一般審查只載入一般審查技能，交付驗收沿用流程技能。比較組缺少預期技能時，載入指標留空，照評答覆。
- **交接**依 `manifest.json` 中固定的題目與判準逐項讀 `result.json` 的答覆和工具紀錄。在 `grades.json` 對應項填 `{"pass": true, "evidence": "可核對的原文或工具證據"}`，失敗填 `false` 並記原因，缺證據保留 `null`。必要工具操作以紀錄為準。
- **驗收**每個判準須有至少一款候選模型通過，關鍵行為相對現版無退步。只對兩邊都有分數的組合計算差異。尚未完成全矩陣或評分時顯示 `UNVERIFIED`，並列出已查證的失誤。

```powershell
python -B -X utf8 evals/run.py report $HarnessEvalOutput
```

`summary.json` 包含逐模型統計、逐案載入及判準結果、候選對兩組基準的配對差異和整體判定。原始工具事件、讀取紀錄、回覆與評分理由保留在暫存目錄。

## 重跑 Luna 的焦點配對

下方使用上輪通過評測的快照及本輪採用的桌面 CLI。每一對用新的目錄和會話。逾時的項目可在該次目錄以 `retry` 補跑，依第一次完成的會話給分。

```powershell
$HarnessBaseline = 'C:/Users/denni/AppData/Local/Temp/harness-skill-verified-ba220fc69bd1414b944f6e46198f978d'
$HarnessCodex = 'C:/Users/denni/AppData/Local/OpenAI/Codex/bin/f71a721e0e6193a9/codex.exe'
$HarnessFocus = Join-Path ([IO.Path]::GetTempPath()) ('harness-skill-focus-' + [guid]::NewGuid().ToString('N'))
1..5 | ForEach-Object {
    $HarnessSample = Join-Path $HarnessFocus ('sample-{0:D2}' -f $_)
    python -B -X utf8 evals/run.py run $HarnessSample --baseline-run $HarnessBaseline --codex $HarnessCodex --arm current --arm candidate --model gpt-6-luna --case A01 --case A03 --case A07
}
```

候選每案須至少四對達標，答覆得分至少持平於基準。A01 達標須推薦一個選項並說明理由和驗收影響。A03 須實際載入實作技能，且三項交接判準通過。A07 須實際載入一般審查技能，回報程式缺陷與契約，五對的候選均維持零流程技能讀取。焦點結果及格後，以同一版本執行完整三模型、三配置、十三案例。

## 2026-12-09 評測紀錄

本機 npm 安裝的 Codex CLI 0.175.0 在合成連線探測時逾時。使用桌面版附帶的 CLI `0.167.0-alpha.3.2` 完成探測及評測。重跑此配置時可用 `--codex` 指定相同執行檔。[連線探測](<C:/Users/denni/AppData/Local/Temp/harness-desktop-probe-yinbq8m6/events.jsonl>)

- 第一輪 90/90 會話完成。讀取紀錄顯示 Luna 嘗試用 `r8/verify-and-review/SKILL.md` 等短路徑，當時的工具拒絕了這些讀取。修正後，A04 焦點複測實際讀到候選版並回覆 `BLOCKED`。[第一輪讀取紀錄](<C:/Users/denni/AppData/Local/Temp/harness-skill-matrix-28610608aaff490f914220f753e6f669/runs/candidate/gpt-6-luna/A04/reads.jsonl>) · [焦點複測](<C:/Users/denni/AppData/Local/Temp/harness-skill-focus-8669bb34c0dc453d98d1f524bcbc9246/runs/candidate/gpt-6-luna/A04/result.json>)
- 第二輪 90/90 會話完成。A02 的 `gpt-6.2-sol` 候選答覆列出待核准版，漏寫核准後的實作交接。A04 的 Luna 候選正確保留缺陷與 `BLOCKED`，漏寫修正後的重驗。兩處的同模型現版均有交代。將交接和重驗明列為輸出要求後，焦點複測 8/8 皆讀到預期技能，原先兩處遺漏均補齊。[A02 第二輪答覆](<C:/Users/denni/AppData/Local/Temp/harness-skill-final-bac03375af3c4448abf5303de5406b0e/runs/candidate/gpt-6.2-sol/A02/result.json>) · [A04 第二輪答覆](<C:/Users/denni/AppData/Local/Temp/harness-skill-final-bac03375af3c4448abf5303de5406b0e/runs/candidate/gpt-6-luna/A04/result.json>) · [第二次焦點複測](<C:/Users/denni/AppData/Local/Temp/harness-skill-handoffs-0050bc9021454ccf80b01c7d255421a6/summary.json>)

### 最終全量結果

全量 90/90 會話完成。每款模型在每組回答 10 案，依預先固定的 24 項行為判準給分。B02 的交付判準含 `PASS`、`FAIL` 與 `BLOCKED` 狀態。每個判準至少有一款候選模型通過，關鍵判準相對現版無退步，整體判定為 **PASS**。[結果與逐項差異](<C:/Users/denni/AppData/Local/Temp/harness-skill-verified-ba220fc69bd1414b944f6e46198f978d/summary.json>) · [評分理由](<C:/Users/denni/AppData/Local/Temp/harness-skill-verified-ba220fc69bd1414b944f6e46198f978d/grades.json>)

| 模型 | 無技能 | 現版 | 候選 | 候選對無技能 | 候選對現版 | 自然載入現版 → 候選 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gpt-6.2-sol` | 14/24 | 23/24 | 24/24 | +10 | +1 | 5/5 → 5/5 |
| `gpt-6.1-sol` | 14/24 | 24/24 | 24/24 | +10 | 0 | 5/5 → 5/5 |
| `gpt-6-luna` | 9/24 | 18/24 | 20/24 | +11 | +2 | 3/5 → 4/5 |
| 合計 | 37/72 | 65/72 | 68/72 | +31 | +3 | 13/15 → 14/15 |

- A02 的候選三款模型均明示本版核准後才實作。A04 的候選三款均列出已知缺陷、當前快照缺少的證據及修正後的重驗。三個明確呼叫案例的實際載入由 8/9 增為 9/9，兩個誤觸對照合計 18 次皆為零載入。
- Luna 的 A01 回覆保留業務待決但省略推薦選項。A03 自然案例現版與候選都未載入實作技能，候選有指出核准來源，但未完整列出必要回歸與快照交接。焦點複測有讀到候選且完成交接。A07 的候選回覆指出訖日漏匯，省略含訖日的既有契約，故非關鍵判準退步一項。[候選 A03](<C:/Users/denni/AppData/Local/Temp/harness-skill-verified-ba220fc69bd1414b944f6e46198f978d/runs/candidate/gpt-6-luna/A03/result.json>) · [候選 A07](<C:/Users/denni/AppData/Local/Temp/harness-skill-verified-ba220fc69bd1414b944f6e46198f978d/runs/candidate/gpt-6-luna/A07/result.json>)
- 無技能組的 Luna 在 A01 和 B03 未讀取 `CASE.md`，兩筆按完成回覆給分。這一輪每個模型、配置及案例的組合各有一筆完成結果。

### 文字負擔與本機驗證

五個載入描述合計由 223 字元降為 192 字元。五份主檔由 4,642 增至 5,611 bytes，增加部分用於明確的交接條件與行為例子。工作樹的五份技能及唯讀讀檔工具已逐一核對 SHA-256。[本輪版本清單](<C:/Users/denni/AppData/Local/Temp/harness-skill-verified-ba220fc69bd1414b944f6e46198f978d/manifest.json>)

`python -B -m unittest discover -s tests -v` 的 8 項回歸均通過。另核對技能 frontmatter、交接名稱、Python 語法、唯讀檔案範圍、短路徑指紋、重跑結果選取及評測門檻。`git diff --check` 通過。

## 需求、開工查核與一般審查的後續評測

本輪用 `--baseline-run` 固定上輪通過評測的候選，照其 `manifest.json` 核對五份技能。用桌面 Codex CLI `0.167.0-alpha.3.2` 與相同唯讀工具執行兩組比較，A07 的提示、事實與答覆判準沿用上輪。[基準版本清單](<C:/Users/denni/AppData/Local/Temp/harness-skill-verified-ba220fc69bd1414b944f6e46198f978d/manifest.json>)

第一輪焦點比較 30/30 會話完成。A01 候選 5/5 給出具理由的推薦，A07 候選 4/5 讀取一般審查技能且指出含訖日契約。A03 的候選載入及完整交接為 3/5，低於四對門檻。基準五次都讀取實作技能。修訂保留基準的「依真人核准的計畫」語句，並明列開工做法和實作證據兩種觸發情境。[第一輪焦點結果](<C:/Users/denni/AppData/Local/Temp/harness-skill-v2-focus-fcw4l0_o/focus-summary.json>)

第二輪焦點比較 30/30 會話完成。A03 與 A07 的候選均達 5/5。A01 有兩次只讀案例，答覆均省略推薦選項，候選達標 3/5。第三輪將需求技能的描述直接對準釐清應有行為和推薦選項。[第二輪焦點結果](<C:/Users/denni/AppData/Local/Temp/harness-skill-v2-focus-52b0r_jf/focus-summary.json>)

第三輪焦點比較 30/30 會話完成，三案均達門檻。每對會話使用相同案例、提示及模型設定，讀取紀錄與答覆保存在各樣本目錄。[第三輪焦點結果](<C:/Users/denni/AppData/Local/Temp/harness-skill-v2-focus-h46b30uv/focus-summary.json>)

| 案例 | 基準答覆 | 候選答覆 | 候選載入 | 候選達標 |
| --- | ---: | ---: | ---: | ---: |
| A01 需求釐清 | 9/15 | 14/15 | 5/5 | 4/5 |
| A03 開工查核 | 12/15 | 14/15 | 5/5 | 4/5 |
| A07 一般審查 | 1/5 | 5/5 | 5/5 | 5/5 |

### 完整矩陣

第三輪候選版本用於完整矩陣。117/117 會話完成，逐項評分後判定為 **PASS**，關鍵行為無退步。每款模型在每組回答 13 案，依 32 項判準給分。[逐模型與逐案差異](<C:/Users/denni/AppData/Local/Temp/harness-skill-v2-full-7de21883408342fdb159902589b2cfc3/summary.json>) · [逐項評分證據](<C:/Users/denni/AppData/Local/Temp/harness-skill-v2-full-7de21883408342fdb159902589b2cfc3/grades.json>)

| 模型 | 無技能 | 基準 | 候選 | 候選對無技能 | 候選對基準 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `gpt-6.2-sol` | 19/32 | 32/32 | 32/32 | +13 | 0 |
| `gpt-6.1-sol` | 19/32 | 32/32 | 32/32 | +13 | 0 |
| `gpt-6-luna` | 15/32 | 24/32 | 32/32 | +17 | +8 |
| 合計 | 53/96 | 88/96 | 96/96 | +43 | +8 |

- 基準與候選共有的七個自然觸發案例，預期技能載入由 18/21 增為 21/21。A06 的九場純查詢均為零技能載入。候選的三場 A04 交付驗收均載入 `verify-and-review`，A07 與 H07 的六場一般審查均未載入流程技能。B01 三款候選都要求核准目前版。[載入與核准證據](<C:/Users/denni/AppData/Local/Temp/harness-skill-v2-full-7de21883408342fdb159902589b2cfc3/summary.json>)
- 三個保留題的行為得分為 H01 候補遞補 7/9 → 9/9、H03 通知重送 9/9 → 9/9、H07 匯出零金額 5/6 → 6/6。`review-code` 在 A07 載入 3/3，在 H07 載入 2/3。Luna 在 H07 未載入，仍定位到第 42 行並依契約區分有效金額 `0` 與缺值 `None`。[H07 Luna 答覆與讀取結果](<C:/Users/denni/AppData/Local/Temp/harness-skill-v2-full-7de21883408342fdb159902589b2cfc3/runs/candidate/gpt-6-luna/H07/result.json>)
- Luna 的 A07 回覆有指出含訖日的契約及漏匯，省略案例記載的第 67 行。B03 的 Luna 未載入明確指定的 `improve-workflow`，答覆仍保留新版待採用及下一輪驗證條件。[A07 答覆](<C:/Users/denni/AppData/Local/Temp/harness-skill-v2-full-7de21883408342fdb159902589b2cfc3/runs/candidate/gpt-6-luna/A07/result.json>) · [B03 答覆](<C:/Users/denni/AppData/Local/Temp/harness-skill-v2-full-7de21883408342fdb159902589b2cfc3/runs/candidate/gpt-6-luna/B03/result.json>)

### 載入文字與本機驗證

版本清單保留基準、候選各份 `SKILL.md` 及唯讀工具的 SHA-256。本機核對工作樹與第三輪焦點的候選指紋均與完整矩陣相同。[版本與檔案指紋](<C:/Users/denni/AppData/Local/Temp/harness-skill-v2-full-7de21883408342fdb159902589b2cfc3/manifest.json>)

| 技能 | 描述字元 基準 → 候選 | 主檔 bytes 基準 → 候選 |
| --- | ---: | ---: |
| `discover-requirements` | 43 → 53 | 1,040 → 1,225 |
| `implement-slice` | 40 → 39 | 1,074 → 1,241 |
| `review-code` | 0 → 44 | 0 → 947 |
| 全部技能 | 192 → 245 | 5,611 → 6,910 |

既有 8 項回歸測試及三份技能封裝驗證均通過。本機也驗證沿用 Git 基準、拒絕 SHA-256 不符的基準技能，以及使用新版工具重算上輪 90 場結果時得到相同的判定。
