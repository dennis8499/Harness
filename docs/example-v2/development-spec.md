# 兩倉調撥

**正式版 · VERIFIED**　新功能　2026-12-15T14:13:44+00:00

本次驗證範圍以模型、來源版本及實證為限。驗證編號為 `21d505023b89e24966bdd5108ae1b2aee283e2d85f1667ee13d3287026e22c6b`。

## 1. 需求背景與目標

庫管員能將庫存由 A 倉移往 B 倉，且總量不變。

## 2. 現況調查與證據

獨立示例，只有兩倉的期初庫存，無既有程式。

無

## 3. 功能範圍與排除事項

一次正整數調撥，暫不含重送與並行請求。

## 4. 業務規則與不變條件

- **REQ-1**　足額時等量移轉，不足時拒絕整筆。（示例決議 D1）
- **REQ-2**　兩倉合計數量保持不變。（示例庫存規則）

## 5. 雙向對帳表

| 需求 | 驗收 | 角色 | 驗證結果 |
|---|---|---|---|
| REQ-1, REQ-2 | AC-1 | target | z3 PASS / hypothesis PASS / crosshair PASS / mutation PASS / mutation PASS / mutation PASS / mutation PASS |

## 6. 系統設計與介面契約

輸入兩倉庫存與調撥量，原子更新後傳回兩倉餘額。庫存不足則維持原值。

## 7. 驗收條件與測試情境

### AC-1 · transfer

- 前提　兩倉庫存非負
- 操作　申請由 A 至 B 的正整數調撥
- 預期　足額全數移轉，不足兩倉不變，合計守恆。
- 獨立依據　依決議 D1 計算 A 倉剩餘量，B 倉為期初總量扣去 A 倉剩餘量。
- CASE-01 足額未調撥　`[5, 1, 3]` → 預期 `[2, 4]`
- CASE-02 剛好足額被拒絕　`[3, 1, 3]` → 預期 `[0, 4]`
- CASE-03 不足時部分移轉　`[2, 1, 3]` → 預期 `[2, 1]`
- CASE-04 忽略空的目的倉　`[3, 0, 3]` → 預期 `[0, 3]`
- CASE-05 忽略最小調撥量　`[5, 1, 1]` → 預期 `[4, 2]`

## 8. 詰問及決策紀錄

- 示例決議 D1 同一筆調撥不允許部分出貨。

### 待決問題

無

## 9. 驗證結果、反例與重跑方式

- ledger · reconcile · **PASS**　需求與驗收雙向連結完整
- AC-1 · z3 · **PASS**　合規且守恆 前提可滿足，否定性質無解。足額 前提可滿足，否定性質無解。不足 前提可滿足，否定性質無解
- AC-1 · hypothesis · **PASS**　target 固定算例 5 組，性質測試 100 次
- AC-1 · crosshair · **PASS**　transfer L7 Confirmed over all paths. / transfer L8 Confirmed over all paths.
- MUT-1 · mutation · **PASS**　足額比較誤用嚴格大於，辨認案例 CASE-02, CASE-04
- MUT-2 · mutation · **PASS**　不足時允許部分移轉，辨認案例 CASE-03
- MUT-3 · mutation · **PASS**　把空倉當成不存在，辨認案例 CASE-04
- MUT-4 · mutation · **PASS**　排除最小調撥量，辨認案例 CASE-05

[完整執行紀錄](verification/results.json) · [失敗與反例](verification/counterexamples.json) · [需求與驗收帳](verification/ledger.json)

在專案根目錄執行以下指令。若已移除專用環境，請用 Python 3.11～3.14 取代指令開頭的直譯器路徑，由啟動程式重建環境。修改需求、程式來源、驗收或模型後應重新驗證。

```sh
python -I -B .agents/skills/harness/scripts/bootstrap.py --timeout 90 docs/specs/transfer-demo
```

## 10. 驗證限制、風險與結論

只驗證整數模型。資料庫交易與實際畫面不在此示例範圍。

本版必要驗收均取得範圍內有效證據。產品實作仍須依本文件驗收。
