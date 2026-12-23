# Harness 6.2 決策模型驗證規格

**正式版 · VERIFIED**　新功能　2026-12-23T13:14:32+00:00

本次驗證範圍以模型、來源版本及實證為限。驗證編號為 `e892ca7c2fafee48a6c43a6f11b3a331e71bef6a33ba85c949f518543bac4858`。

## 1. 需求背景與目標

驗證一筆修正怎樣取得可重用證據、何時可執行測試，以及 CI 如何依指定里程碑放行。使用者要求「請將 P0 和 P1 納入 Harness 6.2，規劃完整的實作與驗收方案。」

## 2. 現況調查與證據

基準 f3e5c5a。6.1 的通知範例靠漏審差異攔下額外行為，產品名稱在收據齊備後核對。待審工作執行 summary 可回 0。

- ../../plan-v6.2.md
- ../../acceptance-v6.2.md
- ../../../skills/harness/scripts/workflow.py
- ../../../skills/harness/scripts/glossary.py
- ../../../skills/harness/scripts/delivery.py
- ../../../skills/harness/scripts/insights.py
- ../../../skills/harness/scripts/tracing.py
- ../../../skills/harness/scripts/challenges.py
- ../../../skills/harness/scripts/changes.py
- ../../../skills/harness/scripts/workspace.py
- ../../../skills/harness/scripts/reviewing.py

## 3. 功能範圍與排除事項

只檢查 [實作計畫](../../plan-v6.2.md) 中可化成有限輸入的九項策略。對應的 [46 筆產品驗收](../../acceptance-v6.2.md) 另有實測紀錄。

## 4. 業務規則與不變條件

- **REQ-1**　合成通知缺陷要有能區分正確版與故障版的觀測。（R01–R04）
- **REQ-2**　測試型處置必須有本版有效證據。（R02–R05）
- **REQ-3**　共用目錄的寫入必須有獨立同意並避免重複覆寫。（R06–R09、R12）
- **REQ-4**　目錄後續更新不改寫既有工作的適用版本。（R03、R08、R10–R11）
- **REQ-5**　明確違規、動態待查及無法解析不能混為通過。（S01–S08、S11）
- **REQ-6**　前置檢查決定產品測試能否啟動。（S08–S10）
- **REQ-7**　實作驗證需有當前產品實證且已處理待查項目。（S06–S07、G05–G08）
- **REQ-8**　四個目標依序成立，後段證據不可跳過前段。（G01–G12）
- **REQ-9**　CI 只允許指定里程碑的有效結果通過。（G01–G13）

## 5. 雙向對帳表

| 需求 | 驗收 | 角色 | 驗證結果 |
|---|---|---|---|
| REQ-1 | AC-1 | target | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-2 | AC-2 | target | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-3 | AC-3 | target | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-4 | AC-4 | target | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-5 | AC-5 | target | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-6 | AC-6 | target | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-7 | AC-7 | target | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-8 | AC-8 | target | z3 PASS / hypothesis PASS / crosshair PASS |
| REQ-9 | AC-9 | target | z3 PASS / hypothesis PASS / crosshair PASS |

## 6. 系統設計與介面契約

依序核對通知行為、反例證據、發布前提與工作版本，再依掃描結果決定測試和驗證資格。CI 用連續完成的層數與指定目標求結束碼。輸入順序及數字代碼見各項驗收。固定算例由情境推導，性質測試另用集合與表格判斷。

## 7. 驗收條件與測試情境

### AC-1 · notification

- 前提　依序為原版、修正版、應通知的控制操作、重新植入錯誤四者的呼叫次數。2 代表兩次以上。
- 操作　核對四組觀測。
- 預期　依序為 1、0、1、1 才符合這個單次多送案例。
- 獨立依據　空記錄器會讓合法操作也沒有通知，無法證明禁止通知的斷言有效。
- `[1, 0, 1, 1]` → 預期 `True`
- `[1, 0, 0, 1]` → 預期 `False`
- `[1, 1, 1, 1]` → 預期 `False`
- `[1, 0, 1, 0]` → 預期 `False`

### AC-2 · proof

- 前提　四旗標依序為目前有效 final、唯一的同版對應、正確控制組通過、指定反例由預期斷言辨認。
- 操作　判斷能否作為自動防錯證據。
- 預期　每個條件都是必要條件。
- 獨立依據　逐一抽掉收據、連結、控制與故障偵測，任何一項缺少時都無法證明回歸測試有效。
- `[True, True, True, True]` → 預期 `True`
- `[False, True, True, True]` → 預期 `False`
- `[True, False, True, True]` → 預期 `False`
- `[True, True, False, True]` → 預期 `False`
- `[True, True, True, False]` → 預期 `False`

### AC-3 · publish

- 前提　依序為操作具備資格、明確同意、鎖內提案仍有效、練習工作、已發布的相同提案。
- 操作　判斷是否執行一次新寫入。
- 預期　合格且同意當前提案時可寫。練習或已完成的重送一律零寫入。
- 獨立依據　未同意、版本變更、練習、重送與未達發布條件各自是獨立的禁止原因。
- `[True, True, True, False, False]` → 預期 `True`
- `[False, True, True, False, False]` → 預期 `False`
- `[True, False, True, False, False]` → 預期 `False`
- `[True, True, False, False, False]` → 預期 `False`
- `[True, True, True, True, False]` → 預期 `False`
- `[True, True, True, False, True]` → 預期 `False`

### AC-4 · binding

- 前提　已建立有效快照。依序為凍結版 1–3、現行版 0–3、路徑相交、相符檢查數 0／1／2，現行 0 表示退役，2 筆含以上。
- 操作　重新規劃或開工前比對。
- 預期　無關為 0，命中卻非唯一為 −1，唯一時傳回凍結版。
- 獨立依據　用同一工作對照共用目錄退役或升版，原工作採用的版本應不變。
- `[1, 3, True, 1]` → 預期 `1`
- `[3, 0, True, 1]` → 預期 `3`
- `[2, 2, True, 0]` → 預期 `-1`
- `[2, 2, True, 2]` → 預期 `-1`
- `[1, 1, False, 0]` → 預期 `0`

### AC-5 · scan

- 前提　依序為掃描完整、有明確違規、有待查項。
- 操作　合併靜態檢查。
- 預期　內部類別 0 通過、1 違規、2 不完整、3 待查。類別 3 的 lint CLI 結束碼是 2。
- 獨立依據　無完整輸入不能作結論。可判斷時違規優先於待查。
- `[True, False, False]` → 預期 `0`
- `[True, True, True]` → 預期 `1`
- `[False, True, False]` → 預期 `2`
- `[True, False, True]` → 預期 `3`

### AC-6 · launch

- 前提　已先核對授權與工作版本。依序為內部掃描類別、是否 red。
- 操作　執行指定階段。
- 預期　正式測試只允許通過或待查。red 可額外執行明確違規的對照。
- 獨立依據　依 S09 的啟動次數，解析不完整時兩組都不得啟動。
- `[0, False]` → 預期 `True`
- `[1, False]` → 預期 `False`
- `[1, True]` → 預期 `True`
- `[2, True]` → 預期 `False`
- `[3, False]` → 預期 `True`

### AC-7 · verified

- 前提　依序為掃描類別、同版逐項人工判斷已通過、其餘產品證據完整有效。
- 操作　決定驗證層是否成立。
- 預期　人工核對只可處理類別 3。不得覆蓋違規或補造缺失的 final。
- 獨立依據　逐項核對動態行為與產品實證分屬兩個條件。
- `[0, False, True]` → 預期 `True`
- `[0, True, False]` → 預期 `False`
- `[1, True, True]` → 預期 `False`
- `[2, True, True]` → 預期 `False`
- `[3, False, True]` → 預期 `False`
- `[3, True, True]` → 預期 `True`

### AC-8 · milestone

- 前提　四旗標依序對應計畫、驗證、驗收、回顧各層自身條件。
- 操作　計算連續達成的層數。
- 預期　第一個缺口之前的層數為 0 至 4。
- 獨立依據　以 G04、G08、G11、G12 的首個未通過欄位推回可交付階段。
- `[False, True, True, True]` → 預期 `0`
- `[True, False, True, True]` → 預期 `1`
- `[True, True, False, True]` → 預期 `2`
- `[True, True, True, False]` → 預期 `3`
- `[True, True, True, True]` → 預期 `4`

### AC-9 · gate

- 前提　依序為目標 1–4、已達層數 0–4、資料可可靠查驗、目標內明確失敗、目標內待使用者決定。
- 操作　計算程序結束碼。
- 預期　不可靠回 2，否則依明確失敗 1、待決 3、未到達 2、已滿足 0 排序。
- 獨立依據　逐格對照獨立的 G 組程序結果，並額外檢查互相衝突旗標的優先序。
- `[1, 1, True, False, False]` → 預期 `0`
- `[2, 1, True, False, True]` → 預期 `3`
- `[4, 3, True, False, False]` → 預期 `2`
- `[4, 4, True, False, False]` → 預期 `0`
- `[2, 1, True, True, True]` → 預期 `1`
- `[1, 4, False, True, True]` → 預期 `2`

## 8. 詰問及決策紀錄

- 範圍沿用上一輪 P0 及兩個 P1 項目。通知為獨立合成需求，沒有替真實會員產品決定通知政策。
- 建議將共用同意與結案分離。驗收採用建立工作時的規則快照。
- 建議使用四個目標及四種結束碼。實作細節屬 6.2 提案。

### 待決問題

無

## 9. 驗證結果、反例與重跑方式

- ledger · reconcile · **PASS**　需求與驗收雙向連結完整
- AC-1 · z3 · **PASS**　四組具有區辨力 前提可滿足，否定性質無解。記錄器失效不可通過 前提可滿足，否定性質無解。修正後再犯不可通過 前提可滿足，否定性質無解
- AC-2 · z3 · **PASS**　四項證據可同時成立 前提可滿足，否定性質無解。缺任一證據拒絕 前提可滿足，否定性質無解
- AC-3 · z3 · **PASS**　獨立核定可發布 前提可滿足，否定性質無解。未同意或過期不寫 前提可滿足，否定性質無解。練習與重送不寫 前提可滿足，否定性質無解。未具資格不寫 前提可滿足，否定性質無解
- AC-4 · z3 · **PASS**　版本改變仍只用工作快照 前提可滿足，否定性質無解。適用但無唯一對應 前提可滿足，否定性質無解。不相交不要求重驗 前提可滿足，否定性質無解
- AC-5 · z3 · **PASS**　明確通過 前提可滿足，否定性質無解。輸入不完整優先 前提可滿足，否定性質無解。已知違規優先於待查 前提可滿足，否定性質無解。動態宣告需核對 前提可滿足，否定性質無解
- AC-6 · z3 · **PASS**　不完整禁止啟動 前提可滿足，否定性質無解。非 red 只允許通過或待查 前提可滿足，否定性質無解。可重現已知違規 前提可滿足，否定性質無解
- AC-7 · z3 · **PASS**　人工不能覆寫違規或無法解析 前提可滿足，否定性質無解。證據不足停止 前提可滿足，否定性質無解。待查僅於核對後成立 前提可滿足，否定性質無解。明確通過可先完成產品驗證 前提可滿足，否定性質無解
- AC-8 · z3 · **PASS**　無法跳過計畫 前提可滿足，否定性質無解。產品驗證以前置條件為限 前提可滿足，否定性質無解。未驗收不可完成 前提可滿足，否定性質無解。只缺回顧時保留驗收 前提可滿足，否定性質無解。完整交付可達 前提可滿足，否定性質無解
- AC-9 · z3 · **PASS**　只有目標成立才放行 前提可滿足，否定性質無解。不可靠時不接受其他結果 前提可滿足，否定性質無解。失敗優先於待決 前提可滿足，否定性質無解。需要使用者決定 前提可滿足，否定性質無解。未到達及回顧邊界 前提可滿足，否定性質無解
- AC-1 · hypothesis · **PASS**　target 固定算例 4 組，性質測試 81 次
- AC-2 · hypothesis · **PASS**　target 固定算例 5 組，性質測試 16 次
- AC-3 · hypothesis · **PASS**　target 固定算例 6 組，性質測試 32 次
- AC-4 · hypothesis · **PASS**　target 固定算例 5 組，性質測試 72 次
- AC-5 · hypothesis · **PASS**　target 固定算例 4 組，性質測試 8 次
- AC-6 · hypothesis · **PASS**　target 固定算例 5 組，性質測試 8 次
- AC-7 · hypothesis · **PASS**　target 固定算例 6 組，性質測試 16 次
- AC-8 · hypothesis · **PASS**　target 固定算例 5 組，性質測試 16 次
- AC-9 · hypothesis · **PASS**　target 固定算例 6 組，性質測試 100 次
- AC-1 · crosshair · **PASS**　notification L7 Confirmed over all paths.
- AC-2 · crosshair · **PASS**　proof L14 Confirmed over all paths.
- AC-3 · crosshair · **PASS**　publish L21 Confirmed over all paths.
- AC-4 · crosshair · **PASS**　binding L31 Confirmed over all paths.
- AC-5 · crosshair · **PASS**　scan L40 Confirmed over all paths. / scan L41 Confirmed over all paths. / scan L42 Confirmed over all paths. / scan L43 Confirmed over all paths.
- AC-6 · crosshair · **PASS**　launch L55 Confirmed over all paths.
- AC-7 · crosshair · **PASS**　verified L65 Confirmed over all paths.
- AC-8 · crosshair · **PASS**　milestone L74 Confirmed over all paths. / milestone L75 Confirmed over all paths. / milestone L76 Confirmed over all paths. / milestone L77 Confirmed over all paths. / milestone L78 Confirmed over all paths.
- AC-9 · crosshair · **PASS**　gate L92 Confirmed over all paths. / gate L93 Confirmed over all paths. / gate L94 Confirmed over all paths. / gate L95 Confirmed over all paths.

[完整執行紀錄](verification/results.json) · [失敗與反例](verification/counterexamples.json) · [需求與驗收帳](verification/ledger.json)

在專案根目錄執行以下指令。若已移除專用環境，請用 Python 3.11～3.14 取代指令開頭的直譯器路徑，由啟動程式重建環境。修改需求、程式來源、驗收或模型後應重新驗證。

```sh
python -I -B verify-requirements/scripts/bootstrap.py --timeout 90 docs/specs/harness-62-policy
```

## 10. 驗證限制、風險與結論

模型假定上游已正確解析語法、驗明觀測與授權來源、計算路徑交集和版本一致性。共用模型只判斷能否寫入，不證明鎖或檔案操作的原子性。6.2 程式、解析器整合、VSIX 與遠端 CI 的產品結果另記於發行驗證紀錄。

本版必要驗收均取得範圍內有效證據。產品實作仍須依本文件驗收。
