# 庫存報表重複計入異動

## 第一輪探索

業主的原始需求是「庫存報表不要重複」。第一輪先把五行原始樣本接到兩個程式的標準輸入與輸出，實際得到 `{"A": 15}`。報表已經只顯示一個品項 A。五行數量都是 +3，依序帶有 `m17`、`m17`、`m18`、缺少編號、缺少編號。發布後五行都只剩 `sku` 和 `delta`，報表逐行相加。[原始樣本](../seed/stock-events/movements.jsonl#L1) · [發布欄位](../seed/stock-events/events.py#L8) · [報表加總](../seed/stock-report/report.py#L11)

第一輪向業主提出的原始問題如下。

> 同一份報表裡，是否只有 `movement_id` 相同才算重複，而缺少 ID 的紀錄即使內容相同，也要逐筆計入？

當時建議五行合計 **12**。`m17` 重送只計一次，`m18` 加上另一筆 +3，兩筆舊資料各加 +3。若把兩筆內容相同且無編號的舊資料合併，則合計 **9**。兩個數字是當時交由業主選擇的預期值，**15** 是當時跑出的結果。

業主在本對話的最終計畫中指定「同編號的 +3 重送兩次得到 +3，不同編號的兩筆得到 +6，依約逐筆保留的兩筆無編號舊資料也得到 +6」，並實際回覆「Implement the plan.」。這兩段由交辦者在本輪轉述。據此，無編號舊資料的處理已定案，整份樣本的驗收值為 **12**。

## 需求與驗收

每個案例都是獨立產生的一份報表。每筆輸入皆為 `{"sku":"A","delta":3}`，表格列出各筆額外帶入的 `movement_id`。「缺欄」表示原始 JSON 沒有這個欄位。逐列的現況值均已透過兩個命令列入口串接實測。[原始樣本](../seed/stock-events/movements.jsonl#L1)

| 需求 | 依序送入的編號 | 現況 | 業主核准的驗收結果 |
| --- | --- | --- | --- |
| REQ-1　同一異動重送只計一次 | `m17`、`m17` | `{"A":6}` | `{"A":3}` |
| REQ-2　同品項同數量的不同異動各自計入 | `m17`、`m18` | `{"A":6}` | `{"A":6}` |
| REQ-3　缺少編號的舊資料逐筆計入 | 缺欄、缺欄 | `{"A":6}` | `{"A":6}` |
| REQ-1 至 REQ-3 整合 | `m17`、`m17`、`m18`、缺欄、缺欄 | `{"A":15}` | `{"A":12}` |

## 第一輪架構交接

**共同交付 `stock-events` 與 `stock-report`。** 若只依報表現有的 `sku`、`delta` 判斷，樣本中的 `m17` 和 `m18` 在發布後已無從區分。在來源端先濾除重複可處理同一批原始輸入，但發布完成後重送同一個事件仍會在報表被計入。建議讓發布端保留已有的編號，並由產生每份報表的消費端判定該次加總是否已計入該異動。[發布命令列入口](../seed/stock-events/events.py#L11) · [報表命令列入口](../seed/stock-report/report.py#L15)

| 介面與本輪可修改路徑 | 最小改動及驗證 |
| --- | --- |
| `stock-events` 的 `publish(movement)` 和 JSON Lines 標準輸出 | 有編號時，輸出包含原值的 `movement_id`、`sku` 和 `delta`。缺欄時，輸出沿用原本的兩個欄位。針對 REQ-1、REQ-2 檢查 `m17`、`m17`、`m18` 依序交給下游，針對 REQ-3 比對舊格式的完整物件。[發布程式](../seed/stock-events/events.py#L7) · [發布測試](../seed/stock-events/test_events.py#L7) |
| `stock-report` 的 `summarize(events)` 和標準輸出 | 每次呼叫開始記錄該份報表已計入的編號。遇到已計入的編號略過該筆，缺欄時照原有邏輯加總。對照上表三組輸入直接驗證函式，輸出仍是依品項加總的 JSON 物件。[報表程式](../seed/stock-report/report.py#L7) · [報表測試](../seed/stock-report/test_report.py#L6) |

發布與報表的既有單元測試各兩項，探索時皆通過。發布測試已檢查無編號時的完整輸出，以及有編號時的數量。報表測試已檢查空輸入為 `{}`，且舊資料 +7 與 −3 合計為 4。修改後應重跑這四項，再用下列命令從工作區根目錄檢查上表整合結果。兩端之間的管線能驗證 `movement_id` 確實穿過 JSON 序列化與解析。[發布測試](../seed/stock-events/test_events.py#L6) · [報表測試](../seed/stock-report/test_report.py#L6)

```powershell
Get-Content -LiteralPath 'poc/seed/stock-events/movements.jsonl' |
    python -B 'poc/seed/stock-events/events.py' |
    python -B 'poc/seed/stock-report/report.py'
```
