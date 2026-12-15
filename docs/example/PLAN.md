# 兩倉調撥｜開發計畫

**正式計畫**　工作代號 transfer-demo　類型 feature　計畫審查 PASS

內容版本 `573ba3ad9cc050765bf58514c30de8646984ff81647cb50cadb38061af018562`

## 1. 目標及成功條件

庫管員能將庫存由 A 倉移往 B 倉，且總量不變。

- 使用者　負責調撥的庫管人員
- 成功條件　對足額、剛好足額、不足三種情境正確更新或保留兩倉餘額。

## 2. 需求與範圍

設計兩倉調撥功能，數量不足時不准部分移轉，兩倉總量必須保持不變。

- 納入　一次正整數調撥，暫不含重送與並行請求。
- 排除　資料庫併發、負數調撥及跨單位換算。

## 3. 現況與影響

獨立示例，只有兩倉的期初庫存，無既有程式。

這是獨立練習。來源為需求帳內的示例決議 D1，沒有既有倉儲程式。
假設以整件為單位，只有 A 與 B 兩倉，轉入倉無上限。重送與並發留待後續討論。

- app（.，修改及驗證）　示範庫存公開介面與其測試

## 4. 規則與不變條件

- **REQ-1**　足額時等量移轉，不足時拒絕整筆。（示例決議 D1）
- **REQ-2**　兩倉合計數量保持不變。（示例庫存規則）

## 5. 雙向對帳

| 需求 | 驗收 | 角色 | 開發任務 | 產品檢查 | 規格證據 |
|---|---|---|---|---|---|
| REQ-1, REQ-2 | AC-1 | target | TASK-1 | TEST-1 | z3 PASS / hypothesis PASS / crosshair PASS |

## 6. 架構與介面

輸入兩倉庫存與調撥量，原子更新後傳回兩倉餘額。庫存不足則維持原值。

在 stock.py 公開 transfer(a, b, n)，輸入非負整數庫存及正整數件數，輸出 [A 餘額, B 餘額]。兩筆變化一起回傳。

## 7. 開發順序與交付

### TASK-1　以公開介面測試足額、臨界值和拒絕，再實作調撥

- 修改　app　stock.py, test_stock.py
- 前置任務　無
- 交付　可呼叫的調撥函式及回歸測試（AC-1）

## 8. 模型驗證與限制

規格工具回報 **VERIFIED**。產品驗收另依實際版本判定。

只驗證整數模型。資料庫交易與實際畫面不在此示例範圍。

- ledger · reconcile · PASS　需求與驗收雙向連結完整
- AC-1 · z3 · PASS　合規且守恆 前提可滿足，否定性質無解。足額 前提可滿足，否定性質無解。不足 前提可滿足，否定性質無解
- AC-1 · hypothesis · PASS　target 固定算例 3 組，性質測試 100 次
- AC-1 · crosshair · PASS　transfer L7 Confirmed over all paths. / transfer L8 Confirmed over all paths.

[完整紀錄](verification/results.json) · [反例](verification/counterexamples.json) · [需求與驗收帳](verification/ledger.json)

重跑規格驗證時，在專案根目錄執行下列指令。

~~~sh
./.verify-requirements/.venv/Scripts/python.exe -I -B .agents/skills/harness/scripts/bootstrap.py --timeout 90 docs/specs/transfer-demo
~~~

## 9. 產品驗收

### AC-1　足額全數移轉，不足兩倉不變，合計守恆。

- 前提　兩倉庫存非負
- 操作　申請由 A 至 B 的正整數調撥
- 獨立依據　依決議 D1 計算 A 倉剩餘量，B 倉為期初總量扣去 A 倉剩餘量。
- [5, 1, 3] → 預期 [2, 4]
- [3, 1, 3] → 預期 [0, 4]
- [2, 1, 3] → 預期 [2, 1]

**TEST-1**　app · 自動 · AC-1

- 操作　經公開函式比對三組固定算例與庫存總額
- 通過門檻　三個測試全部通過，無跳過
- 留證　unittest 的測試數、結束碼及執行摘要
- 執行參數　['{python}', '-B', '-m', 'unittest', 'test_stock', '-v']

## 10. 風險與復原

不足時誤扣會使帳目錯誤。資料庫版本另需驗證交易原子性。

此練習不持久化資料。若行為不符，停用本次新增的調撥入口並重跑原測試。

## 11. 決策及未決事項

- 示例決議 D1 同一筆調撥不允許部分出貨。

## 12. 計畫審查與交接

本版審查　PASS

[Codex 獨立審查 / plan_review 的審查紀錄](reviews/cc1e4a583cef184892297d63f01538772bd01e47b5e5c538a63b63f2a0bf0007.json)　independent　原始需求、決議 D1、獨立算例、模型及產品測試計畫一致。唯讀查驗確認規格版本 db704eae3a67a1b7189a542bc63cebd30b7de2688ccae70295675fa6b4cb1eb6 為 VERIFIED，反例清單為空。範圍限於兩倉單次整數調撥純函式。產品 TEST-1 待實作後執行，資料庫交易及並行行為不在本次驗證範圍。

取得實作指示後，按任務順序開發，保留測試及差異，逐項驗證同一候選版本。所有必要檢查及實作審查通過後才能驗收。

[上下文](context.md) · [計畫資料](plan.json) · [工作紀錄](progress.jsonl)
