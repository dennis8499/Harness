# 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令

**正式版 · VERIFIED**　Bug 修正　2026-12-27T08:56:36+00:00

本次驗證範圍以模型、來源版本及實證為限。驗證編號為 `b7d22d4d75eaa700122decf0844e8d252d5a1628ce98531469505f44bc5361de`。

## 1. 需求背景與目標

辨識明確要求將某個問題一起修正的中文指令，正確保留原話及來源。

## 2. 現況調查與證據

Harness 7.0.4 要求透過 @harness 後面接「來」且動詞在前，另有狹窄的「請把…修好」特例。兩次實際請求均在開工前被擋下。

- request.json
- evidence/baseline-app.json
- ../../../skills/harness/scripts/intake.py
- ../../../skills/harness/scripts/workflow.py
- ../../../skills/harness/tests/test_start_instruction.py
- ../empty-decisions/runner-intake.patch
- ../empty-decisions/request.json
- ../review12/request.json
- probes/baseline.py
- probes/test_chinese_instruction.py
- context.md

## 3. 功能範圍與排除事項

修正本機開工指令辨識，覆核來源、疑問、規劃與否定，補回歸測試、使用說明及 7.0.5 本機安裝包。

## 4. 業務規則與不變條件

- **REQ-1**　原始需求保留完整語句。逐字回傳原話，保留原始來源，不允許傳入替代引文（SRC-1）
- **REQ-2**　後續回覆與相同語序。明確請求可辨識，保留原有空白、大小寫與句末標點（SRC-1）
- **REQ-3**　保留意圖限制。拒絕開工，保留原本的規劃終點（SRC-1）
- **REQ-4**　隔離來源及標記。上述輸入不產生開工指示（SRC-1）
- **REQ-5**　舊句型維持相容。有效指令逐字保留，只有開始執行或詢問時仍拒絕（SRC-1）
- **REQ-6**　拒絕舊捷徑誤收的規劃文字。不登錄計畫書修訂、評估或暫緩文字為實作指令（SRC-1）
- **REQ-7**　拒絕引用修正動詞的舊捷徑。拒絕把引號內的修好或用作範例的句段當成開工指令（SRC-1）

### 原話與規則

- RULE-01　SRC-1「請幫我透過 @harness 將中文指令語序辨識的問題也一起修正」→ 逐字回傳原話，保留原始來源，不允許傳入替代引文　CLAIM-1
- RULE-02　SRC-1「請幫我透過 @harness 將中文指令語序辨識的問題也一起修正」→ 明確請求可辨識，保留原有空白、大小寫與句末標點　CLAIM-2
- RULE-03　SRC-1「請幫我透過 @harness 將中文指令語序辨識的問題也一起修正」→ 拒絕開工，保留原本的規劃終點　CLAIM-3
- RULE-04　SRC-1「請幫我透過 @harness 將中文指令語序辨識的問題也一起修正」→ 上述輸入不產生開工指示　CLAIM-4
- RULE-05　SRC-1「請幫我透過 @harness 將中文指令語序辨識的問題也一起修正」→ 有效指令逐字保留，只有開始執行或詢問時仍拒絕　CLAIM-5
- RULE-06　SRC-1「請幫我透過 @harness 將中文指令語序辨識的問題也一起修正」→ 不登錄計畫書修訂、評估或暫緩文字為實作指令　CLAIM-6
- RULE-07　SRC-1「請幫我透過 @harness 將中文指令語序辨識的問題也一起修正」→ 拒絕把引號內的修好或用作範例的句段當成開工指令　CLAIM-7

### 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令｜統一領域語言

工作快照基準　2dbf34ce51b812031bd470efa9bde32f8d48e1d7723198774bb4a32df3ae851f

業務核定 0 / 0 項。技術對照 1 項。原文及各層實際名稱保留供追溯。

此次調整既有開工文字的辨識，沒有新增業務名詞、介面或資料欄位。

#### 業務定義

| 編號 | 上下文 | 標準名稱 | 定義或對應 | 來源 | 核定紀錄 |
|---|---|---|---|---|---|

#### 別名

| 編號 | 上下文 | 標準名稱 | 定義或對應 | 來源 | 核定紀錄 |
|---|---|---|---|---|---|

#### 技術名稱

| 編號 | 上下文 | 標準名稱 | 定義或對應 | 來源 | 核定紀錄 |
|---|---|---|---|---|---|
| TECH-1 | 技術設計 | implementation_instruction | skills/harness/scripts/intake.py function implementation_instruction | ../../../skills/harness/scripts/intake.py def implementation_instruction( | 技術對照   |


### 可驗證承諾

- **CLAIM-1** （REQ-1）本次直接輸入「請幫我透過 @harness 將中文指令語序辨識的問題也一起修正」 → 逐字回傳原話，保留原始來源，不允許傳入替代引文。禁止 漏判原始指令或改寫原句。驗法 由 request.json 的直接輸入段落辨識指令（CASE-01）
- **CLAIM-2** （REQ-2）上次回覆「請幫我透過 @harness 將額外發現的空決議清單問題也一起修正」及直接修正變體 → 明確請求可辨識，保留原有空白、大小寫與句末標點。禁止 只接受一條固定字串或只支援一種來源。驗法 由 reply 傳入完整原句，覆核將或把、問題、也一起或一併及修正動詞的順序（CASE-02）
- **CLAIM-3** （REQ-3）相同語句帶有疑問、否定、討論、計畫書或暫緩限制 → 拒絕開工，保留原本的規劃終點。禁止 把問句、前置評估或否定文字當作直接開工指令。驗法 檢查問題名稱、後續文字和整段原始語意（CASE-03）
- **CLAIM-4** （REQ-4）輸入有相近的技能名稱、路徑後綴、引文、行內程式碼、附件或不完整指令 → 上述輸入不產生開工指示。禁止 借用附件、片段或其他技能的文字授權。驗法 分別檢查正文與引用資料，核對完整技能標記和動詞（CASE-04）
- **CLAIM-5** （REQ-5）先前直接要求「請幫我透過 @harness來修正這12個問題」及既有中英文開工語句 → 有效指令逐字保留，只有開始執行或詢問時仍拒絕。禁止 修正語序時改變既有指令的判斷。驗法 逐句比對既有動詞在前的請求及不明確的反例（CASE-05）
- **CLAIM-6** （REQ-6）直接輸入「請把計畫書中的問題修好」 → 不登錄計畫書修訂、評估或暫緩文字為實作指令。禁止 舊的請把修好捷徑略過意圖限制。驗法 從回覆讀取舊句型，覆核問題所在的文件與限制（CASE-06）
- **CLAIM-7** （REQ-7）使用者只是要求把「登入問題修好」列為待討論事項 → 拒絕把引號內的修好或用作範例的句段當成開工指令。禁止 從引文中取得開工授權。驗法 檢查被引用的動詞與後續實際要求（CASE-07）

## 5. 雙向對帳表

| 需求 | 驗收 | 角色 | 驗證結果 |
|---|---|---|---|
| REQ-1, REQ-2 | AC-1 | reproduce | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS / mutation PASS |
| REQ-3, REQ-4, REQ-5 | AC-2 | preserve | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS / mutation PASS / mutation PASS |
| REQ-6, REQ-7 | AC-3 | reproduce | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS / mutation PASS |

## 6. 系統設計與介面契約

先區分直接輸入和參考資料，再辨識完整技能標記與明確的問題修正句。動詞在後時限制目標、意圖與句尾，仍由共用檢查否決暫緩和問句。

## 7. 驗收條件與測試情境

### AC-1 · recognize

- 前提　使用相同版本的直接輸入或對照樣本
- 操作　重現兩種來源的漏判
- 預期　僅在明確要求時接受舊句型、原始新句型或回覆新句型
- 獨立依據　固定輸入依序為舊句型、直接需求的新句型、後續回覆的新句型、意圖明確。兩句原始要求都是直接修正，兩種來源應同樣生效。
- CASE-01 漏判原始指令或改寫原句　`[False, True, False, True]` → 原行為 False， 預期 `True`
- CASE-02 只接受一條固定字串或只支援一種來源　`[False, False, True, True]` → 原行為 False， 預期 `True`

### AC-2 · authorize

- 前提　使用相同版本的直接輸入或對照樣本
- 操作　保留開工限制
- 預期　來源合格、具備指令且無否決才開工
- 獨立依據　固定輸入依序為來源合格、具有直接動詞、存在否決。以 7.0.4 的三組基準和限制規則手算。
- CASE-03 把問句、前置評估或否定文字當作直接開工指令　`[True, True, True]` → 預期 `False`
- CASE-04 借用附件、片段或其他技能的文字授權　`[False, True, False]` → 預期 `False`
- CASE-05 修正語序時改變既有指令的判斷　`[True, True, False]` → 預期 `True`

### AC-3 · shortcut

- 前提　使用相同版本的直接輸入或對照樣本
- 操作　檢查舊版請把修好分支
- 預期　含規劃限制或引用的動詞不得授權，保留直接的修正請求
- 獨立依據　根據 ZH-PC-1，舊版只要命中捷徑就可能接受。固定參數依序為命中舊式表達、目標受限、引用或非指令。
- CASE-06 舊的請把修好捷徑略過意圖限制　`[True, True, False]` → 原行為 True， 預期 `False`
- CASE-07 從引文中取得開工授權　`[True, False, True]` → 原行為 True， 預期 `False`

## 8. 詰問及決策紀錄

無

### 待決問題

無

## 9. 驗證結果、反例與重跑方式

- ledger · reconcile · **PASS**　需求與驗收雙向連結完整
- AC-1 · z3 · **PASS**　兩種直接輸入具有相同效力 前提可滿足，否定性質無解。拒絕意圖優先 前提可滿足，否定性質無解。沒有直接要求時不得開工 前提可滿足，否定性質無解
- AC-2 · z3 · **PASS**　缺少合法來源或存在限制一律拒絕 前提可滿足，否定性質無解。保留既有明確指令 前提可滿足，否定性質無解。只有來源不能開工 前提可滿足，否定性質無解
- AC-3 · z3 · **PASS**　拒絕文件與引文 前提可滿足，否定性質無解。保留明確的舊修正句 前提可滿足，否定性質無解
- AC-1 · hypothesis · **PASS**　reproduce 固定算例 2 組，性質測試 16 次
- AC-2 · hypothesis · **PASS**　preserve 固定算例 3 組，性質測試 8 次
- AC-3 · hypothesis · **PASS**　reproduce 固定算例 2 組，性質測試 8 次
- AC-1 · crosshair · **PASS**　recognize L2 Confirmed over all paths.
- AC-2 · crosshair · **PASS**　authorize L11 Confirmed over all paths.
- AC-3 · crosshair · **PASS**　shortcut L20 Confirmed over all paths.
- MUT-1 · mutation · **PASS**　遺漏直接需求，辨認案例 CASE-01
- MUT-2 · mutation · **PASS**　遺漏後續回覆，辨認案例 CASE-02
- MUT-3 · mutation · **PASS**　略過否決，辨認案例 CASE-03
- MUT-4 · mutation · **PASS**　略過來源，辨認案例 CASE-04
- MUT-5 · mutation · **PASS**　完全拒絕舊指令，辨認案例 CASE-05
- MUT-6 · mutation · **PASS**　保留計畫書誤收，辨認案例 CASE-06
- MUT-7 · mutation · **PASS**　保留引文誤收，辨認案例 CASE-07
- FE-1 · contract · **PASS**　僅變更本機驗證命令的內部判定，沒有畫面元件或前端資料欄位。
- BE-1 · contract · **PASS**　修改，核對 0 個欄位，skills/harness/scripts/intake.py · implementation_instruction
- DB-1 · contract · **PASS**　沿用工作歷史及樣本結構，沒有新增或變更資料表、索引及欄位。
- ARCH-CASES · architecture · **PASS**　7 個代表情境，涵蓋各驗收、功能及承諾
- ARCH-C1 · architecture · **PASS**　Harness 開工流程 與 1 個角色或外部系統
- ARCH-C2 · architecture · **PASS**　1 個應用程式或資料儲存
- ARCH-C3 · architecture · **PASS**　1 個元件、1 條關係、1 項開發設計
- semantics · semantics · **PASS**　核對 7 條規則，0 組固定探索

[完整執行紀錄](verification/results.json) · [失敗與反例](verification/counterexamples.json) · [需求與驗收帳](verification/ledger.json)

在專案根目錄執行以下指令。若已移除專用環境，請用 Python 3.11～3.14 取代指令開頭的直譯器路徑，由啟動程式重建環境。修改需求、程式來源、驗收或模型後應重新驗證。

```sh
python -I -B .harness/cache/empty-decisions-704/scripts/bootstrap.py --timeout 90 .harness/specs/zh-instructions
```

## 10. 驗證限制、風險與結論

布林模型核對來源與判斷組合。字串、空白、路徑、附件和重播另用產品實測。CLI 無法驗證發言人身分。

本版必要驗收均取得範圍內有效證據。產品實作仍須依本文件驗收。
