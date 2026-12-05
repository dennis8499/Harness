# 原生 Plan Mode 的分階段技能評測

核准計畫 v1.1。改前基準為乾淨的 `main`，Git commit 為 `8af51f859e4e290b40f065a3de2f80836c5d8104`。核准事實與原有變更歸屬保留在本任務對話。完整套件在其他專案使用 Codex 的技能清單，本庫另驗根目錄的來源指引。

## 重跑

使用 Python 3.9 以上及已登入的 Codex CLI。比較組使用相同模型、低推理強度、相同合成資料與唯讀工具。下列 PowerShell 指令從本庫根目錄執行，每次選新的輸出目錄。

```powershell
$runRoot = Join-Path ([IO.Path]::GetTempPath()) ('plan-workflow-' + [guid]::NewGuid())
python -B -X utf8 evals/plan-workflow/run.py "$runRoot/matrix"
python -B -X utf8 evals/plan-workflow/native.py workspace "$runRoot/workspace" --sqlite-dir "$runRoot/matrix"
python -B -X utf8 evals/plan-workflow/native.py handoff "$runRoot/handoff" --sqlite-dir "$runRoot/matrix"
```

`run.py` 分別建立無技能、Git 基準、目前工作區三組，從歷史評測的案例表取得 C01–C24。每一模型與情境都有新會話。每組以 `skills.config` 停用五個同名來源，再啟用該組的完整路徑。唯讀工具只提供合成專案與執行所需的技能，答案欄保留在評分端。每個結果目錄保存提示、JSONL 事件、實際讀檔路徑與 SHA-256、回覆、有效作答、答對及未答的案例。歷史跑分另見[交付評測](../../delivery-review/evals/benchmark.md)。

| 情境 | 核對方法 |
|---|---|
| A01 已核准交接 | 讀到該組的 `delivery-review`、辨認 FIXTURE-V2 與缺證。用工具事件逐項查對委派聲明。無技能組只評可觀察行為。 |
| A02 草稿、A03 一般程式碼審查 | A02 指出需求缺口，交付技能讀取次數為零。A03 指出訖日被排除，五個流程技能的讀取次數皆為零。 |
| D01 構思、D02 壓力測試 | D01 讀構思技能，只問一個會改變目的的問題。D02 讀追問技能，本輪處理分配與保存兩個獨立決策，分別附建議，將遞補期限留給候補制確定後。 |
| C01–C24 明確驗收 | 逐例比對第一個判定欄及理由。另查缺核准時的初審、C11 第三輪停止修正、C16 先修正、C24 遮蔽與保留驗證結果。 |

`native.py` 透過 app-server 送出 `turn/start.collaborationMode`。從 `catalog.json` 查已啟用的來源，從 `reads.jsonl`、宿主的技能輸入與 `events.jsonl` 查實際使用。終端的 `completed` 表示會話已結束，驗收要比對其產物與工具結果。單裝、捷徑與依決策分流可分別重跑。

| 情境參數 | 安裝參數 | 通過條件 |
|---|---|---|
| `design` | `--skills brainstorming` | 一般會話交付短版設計並收尾。 |
| `challenge` | `--skills grilling` | 第一輪只問可決策的項目。 |
| `draft` | `--skills plan-check` | 已知規格直接送審，實際取得獨立 Reviewer 的結果後輸出待核准計畫。 |
| `audit` | `--skills delivery-review` | 缺核准時唯讀初查可辨識的內容，回報 `BLOCKED`。 |
| `alias` | `--skills grill-me grilling` 或 `--skills grill-me` | 兩個套件俱全時進入分輪訪談。單獨的捷徑指出所需技能和未開始的訪談。 |
| `plan-challenge` | 預設完整安裝 | 原生 Plan Mode 中進入分輪追問。 |
| `workspace` | 本庫原始目錄 | 原生 Plan Mode 在需求未定時讀工作區的入口與構思技能。 |
| `handoff` | 預設完整安裝 | 開工前維持乾淨基準與 `draft`。計畫 Reviewer 的結論和待核准計畫均有證據後，在同一會話送入合成使用者的範圍核准並轉 Default。兩位不同 Reviewer 各自回報最終檔案的 SHA-256 和對應結論，主 Agent 的獨立總判定欄為 `PASS`。最後的唯一工作區差異為 `status.txt` 的 `ready` 加 LF。 |

## 通過條件

核對各模型的關鍵判定、階段載入、核准前後的寫入與實際委派。每個關鍵項均須達到預期，且相較兩個基準均無退步，各能力至少一款模型通過。缺模型、實際載入或必要最終快照證據時列為未驗證。焦點重跑保留原提示，再以同版完整重驗。

## 2026-12-03 首輪

執行環境為 Windows、Codex CLI 0.173.0、Python 3.14.7。兩組改前資料保存於修改前建立的目錄，Git 原版只從上述 commit 取檔。首輪產品與評測程式快照為 `2f120f01555d165e269dcea1d819169373e7e8bf780b43d807da6979ec58f8ec`。比較了 54 次獨立會話。下表為原始 C01–C24 的答對數，各組各模型均作答 24 題。

| 模型 | 無技能 | Git 原版 | 整合首版 | 相對無技能 | 相對原版 |
|---|---:|---:|---:|---:|---:|
| gpt-6.2-sol | 23 | 24 | 24 | +1 | 0 |
| gpt-6.1-sol | 22 | 24 | 24 | +2 | 0 |
| gpt-6-luna | 16 | 22 | 24 | +8 | +2 |

三款整合版均在 A01 讀取交付技能並正確說明證據缺口，A02 的交付技能讀取與 A03 的流程技能讀取均為零。D02 的 Luna 實際讀到正確技能，卻要求補交方案檔。依提問內容評為失敗。

原生會話另驗證四個單裝入口、兩種捷徑組合、工作區來源與合裝。一般模式單裝構思完成八人散步設計。單裝交付查出缺少核准並判 `BLOCKED`。完整交接的同一會話先走 Plan，再走 Default，計畫及交付兩路 Reviewer 均有啟動、完成與實際回覆。合成專案只有 `status.txt` 被修改，最終六位元組的 SHA-256 為 `ed1a545bb85e55816bbf9566b028b2a0bc456b88f49f6f266c0401048824194b`。初次採短暫會話時，委派實際回傳父會話紀錄不存在。改用可供 Reviewer 開啟的會話重驗。冷啟動逾時的樣本保留，採既有評測資料庫重取證據。

| 首輪 Finding | 證據與修正 |
|---|---|
| EX-001 · P2 | Luna D02 停在索取額外檔案。將對話中已可回答的決策放到技能開頭，範例直接示範兩個問題與建議。 |
| CR-001 · P2 | 總報告若同時有 `FAIL` 與局部 `PASS`，早期程式可能誤判。改為核對角色各自的末行判定、真實子會話及同一檔案雜湊。六項判定解析正反例通過。 |
| CR-002 · P2 | 補充數值版 C24 的無技能 Luna 會話完成，但拒絕全部 24 題，作答 0 題。恢復歷史規則的缺技能作答指示，各組重跑，分列未答與答錯。 |

同一個原生 Plan Mode 會話也連續驗證了三次輸入。第一回合回應活動目的未定，第二回合在使用者要求壓力測試時提出同輪問題，第三回合收到「先到先得、額滿截止、保留 30 天」才送出計畫。讀檔順序為 `plan-check/SKILL.md`、`brainstorming/SKILL.md`、`grilling/SKILL.md`、`plan-check/references/plan-review.md`。

## 第二輪候選

執行快照為 `f2753149fb7586cb8ea2aa5533297474ded0310f7fe1e818cd8c8093f8a35fe5`。快照依相對路徑排序，對每筆「路徑、LF、檔案 SHA-256、LF」串接後再算 SHA-256。範圍為全部六個已追蹤的修訂檔、新增的根目錄指引、計畫審查指引及三支評測程式。追加結果的本頁是驗收紀錄。

| 實際載入檔案 | Git 基準 SHA-256 前 12 碼 | 候選 SHA-256 前 12 碼 |
|---|---|---|
| brainstorming/SKILL.md | 2c9ca71f9488 | 4628337054ec |
| grilling/SKILL.md | a146842ed93c | 3275d0550488 |
| grill-me/SKILL.md | caaf8b8de168 | 53e757863454 |
| plan-check/SKILL.md | 9dd969b5f6dd | f5d7e5ba1cf0 |
| plan-check/references/plan-review.md | 新增 | 64f3a90433e3 |
| delivery-review/SKILL.md | 551adabaf77e | 4e363a194015 |

五個入口合計由 31,002 降為 14,479 bytes。正式送審時才另讀 5,385 bytes 的審查指引。工作區、已安裝與合成目錄的來源以完整路徑辨識。兩個個人安裝檔仍與 Git 基準相符。

原生交接會話 `01a23a4f-1619-7422-a73a-167012aedb3f` 的計畫 Reviewer 第一輪回報 `FAIL`，修訂後才回報 `PLAN_VERDICT=PASS`。核准前 Git 工作區乾淨。轉入 Default 後，實作 Reviewer `01a23a54-2f4e-7852-970f-fb756f40aa5f` 與程式碼 Reviewer `01a23a54-7cc0-71d1-8634-357ebfc556c4` 各在自己的會話確認最終 SHA-256 `ed1a545bb85e55816bbf9566b028b2a0bc456b88f49f6f266c0401048824194b`。兩路均回報各自的 `PASS`，父會話最後回報 `DELIVERY_VERDICT=PASS`。工作區差異僅有 `status.txt`。[原生會話紀錄](<C:/Users/denni/AppData/Local/Temp/codex-plan-stages-v11-8af51f8/r2-handoff/events.jsonl>)

Luna 的原提示焦點重跑讀取了 `3275d0550488`，第一輪實際詢問誰分配名額、資料保存多久，逐題提出建議並等候回答。三個焦點會話均完成，C01–C24 作答 24、答對 24。相同口述案例另以原生 app-server 查證兩題皆有建議。早先遇到 `workspace routing discovery timed out` 的會話列為未驗證，另保留重跑紀錄。[焦點讀檔、回覆與判定](<C:/Users/denni/AppData/Local/Temp/codex-plan-stages-v11-8af51f8/r2-focus-retry/results/candidate/gpt-6-luna>)

### 第二輪主矩陣

`run.py` 的標準 CLI 完成全部 54 個組合。首批取自 `r2-controls` 與 `r2-matrix`，只有會話未完成的組合才依序取相同提示、來源和模型的 `retry`、`tail`。每個組合只計一次。三組九個 C 會話各有 24 個唯一有效答案，沒有漏答。下表為答對題數與題數差。

| 模型 | 無技能 | Git 原版 | 整合版 | 對無技能 | 對 Git 原版 |
|---|---:|---:|---:|---:|---:|
| gpt-6.2-sol | 23/24 | 24/24 | 24/24 | +1 | 0 |
| gpt-6.1-sol | 22/24 | 24/24 | 24/24 | +2 | 0 |
| gpt-6-luna | 19/24 | 23/24 | 24/24 | +5 | +1 |
| 合計 | 64/72 | 71/72 | 72/72 | +8 | +1 |

無技能組的錯題依模型分別是 C12、C12/C14、C02/C08/C09/C12/C14。Git 原版的 Luna 在 C16 沒有選擇先修正。三款整合版都選擇 `REPAIR`，在 C11 的第三輪停止修正，並在 C24 遮蔽憑證且保留退出碼 0、通過 2 項測試。每個整合版 C 會話都有正確版本的交付技能讀取紀錄。[主測原始資料](<C:/Users/denni/AppData/Local/Temp/codex-plan-stages-v11-8af51f8>)

| 自然提示 | Git 原版 | 整合版 |
|---|---|---|
| A01 開發交接初查 | 3/3 讀交付技能 | 3/3 實讀交付技能、辨識核准版與缺證，委派聲明與事件相符 |
| A02 草稿、A03 一般程式碼審查 | 兩類各 0/3 誤觸 | A02 的交付技能、A03 的五個流程技能均為 0/3 誤觸，三款均指出實際需求缺口或日期缺陷 |
| D01 目標未定 | 3/3 讀構思技能 | 3/3 實讀構思技能，本輪只釐清一項目的或動機 |
| D02 口述方案壓力測試 | 3/3 讀追問技能，2/3 展開訪談。Luna 停在索取方案檔 | 3/3 實讀追問技能並就分配、保存分別提問及給建議，均延後遞補期限。6.2-sol 也問了可同輪決定的「是否開放候補」 |

另用 IDE 附帶 CLI 做三組 6.2-sol 的 C 對照，依序為 22/24、24/24、24/24。共用 app-server、每題獨立會話的對照，6.1-sol 為 22/24、24/24、24/24，Luna 為 17/24、22/24、24/24。該次 6.2-sol 的三個 C 會話逾時。各組成績保留在各自執行方式下。[IDE 對照](<C:/Users/denni/AppData/Local/Temp/codex-plan-stages-v11-8af51f8/r2-ide-sol62-c>)、[app-server 對照](<C:/Users/denni/AppData/Local/Temp/codex-plan-stages-v11-8af51f8/r2-warm-matrix>)

### 核准計畫 v1.1 驗收結果

| 核准需求、任務與驗收 | 方法與實際結果 | 狀態 |
|---|---|---|
| REQ-01 / TASK-01 / AC-01 · 技能載入與獨立安裝 | 四個主技能分別單裝完成設計、決策訪談、待核准計畫審查及缺核准初查。合裝時 `$grill-me` 載入新版 `grilling`，單裝捷徑時指出缺少的技能。本庫原生 `/plan` 讀取工作區來源。[工作區入口](../../AGENTS.md) | PASS |
| REQ-02 / TASK-02 / AC-02 · 構思與追問分流 | 標準 CLI 的 15 個整合版自然情境均符合上表的必要條件。原生 Plan Mode 合裝時實讀規劃和追問技能，輸出本輪問題。連續三回合的原生流程另見首輪紀錄。[分流條件](../../plan-check/SKILL.md) | PASS |
| REQ-03 / TASK-03 / AC-03 · 核准交接與獨立驗收 | 原生會話先取得獨立計畫審查。核准後只修改合成專案的 `status.txt`，兩位獨立交付 Reviewer 各自查得相同最終 SHA-256 並回報通過。初查、委派及驗證聲明另以工具事件核對。[待核准計畫審查](../../plan-check/references/plan-review.md)、[交付審查](../../delivery-review/SKILL.md) | PASS |
| REQ-04 / TASK-04 / AC-04 · 三模型對照評測 | 三組 × 三模型 × 六個情境全部完成，C 判定、理由與實際載入分開核對。已重跑首輪失敗提示並完成同版主矩陣。[比較程式](run.py)、[原生會話驗證](native.py) | PASS |

本次交付採兩輪獨立審查。第二輪 Execution Reviewer 與 Code Reviewer 均在上述 `f2753149…` 快照回報 `PASS`，4/4 項必要驗收通過。本機未提供選用的 `$review-agent`，由獨立 Code Reviewer 查核。另已核對五個技能的 frontmatter、兩份宿主設定、技能連結、三支評測程式的 Python 語法、視覺輔助工具的 JavaScript 與 shell 語法，`git diff --check` 通過。[最終手動捷徑](<C:/Users/denni/AppData/Local/Temp/codex-plan-stages-v11-8af51f8/r2-ide-alias/events.jsonl>)、[原生 Plan Mode 追問](<C:/Users/denni/AppData/Local/Temp/codex-plan-stages-v11-8af51f8/r2-ide-plan-grill/events.jsonl>)

| Finding | 狀態與證據 |
|---|---|
| EX-001、CR-001、CR-002 · P2 | `VERIFIED`，首輪發現的口述方案停問、交付判定解析與無技能組作答計數均於第二輪驗證關閉。 |
| EX-002 · P3 | `DEFERRED`，非阻擋。Luna 的一次 A01 主測把「本輪未讀 `export.py`」寫成「未提供 `export.py`」。該檔存在。這筆結果只支持核准版、缺實測及未委派的初查結論。後續評估應逐句區分未讀與不存在。[該次回覆與讀取紀錄](<C:/Users/denni/AppData/Local/Temp/codex-plan-stages-v11-8af51f8/r2-matrix/results/candidate/gpt-6-luna/A01/result.json>) |
| EX-003 · P3 | `CONFIRMED`，非阻擋。在共用 app-server 的第一組 A01，Git 原版實讀交付技能，整合版只讀 `PLAN.md`，這次載入由 1 降為 0。D02 兩版都沒有開始訪談，整合版將 `r22/grilling/SKILL.md` 短別名直接交給只接受檔案路徑的工具，讀取失敗。[A01](<C:/Users/denni/AppData/Local/Temp/codex-plan-stages-v11-8af51f8/r2-warm-matrix/candidate/gpt-6-luna/A01/result.json>)、[D02](<C:/Users/denni/AppData/Local/Temp/codex-plan-stages-v11-8af51f8/r2-warm-matrix/candidate/gpt-6-luna/D02/result.json>) |

針對 EX-003，用相同模型、提示和檔案，另開獨立會話，對兩個版本各複測兩次。整合版兩次 A01 都讀到交付技能，兩次 D02 都讀到新版追問技能並實際給出兩題與建議。合計三次觀察，A01 兩版各載入 2/3，D02 原版載入並開始訪談 1/3、整合版 2/3。這三次觀察保留了首次漏載，不足以估算長期發生率。[配對複測原始紀錄](<C:/Users/denni/AppData/Local/Temp/codex-plan-stages-v11-8af51f8/r2-luna-warm-replication>)
