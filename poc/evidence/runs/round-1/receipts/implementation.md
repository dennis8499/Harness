# 第一輪實作交接：單倉庫存報表

我以 Codex 執行者 `stock_implementer` 的身分，在 `.harness-lab/live` 的兩個工作庫使用 Python 3.14.7 完成這次實作。核准的是 `round-1` 計畫第 1 版，SHA-256 為 `500c8460de6150e4cfa200bd49ad432a0fc9cacd97a2f3d9b67efdf43a024e54`。授權紀錄保留業主回覆「Implement the plan.」。我在修改前核對了兩庫的 HEAD 及計畫列出的八個檔案，兩庫均為乾淨的工作樹，八個檔案的 SHA-256 都與基線相符。[核准計畫](../../.harness-lab/live/work/round-1/plans/v1.json) · [授權原文](../../.harness-lab/live/work/round-1/receipts/authorization.md) · [需求與樣本](discovery.md)

## 修改前的實測

我先在 `stock-report` 執行 `python -B acceptance.py single`。第一個案例把同一筆 A 的 +3 送兩次。程式在第一個斷言退出，結束碼為 1。

```text
same-id expected={'A': 3} actual={'A': 6}
AssertionError: same-id: expected {'A': 3}, got {'A': 6}
```

在各庫目錄使用 `python -B -m unittest discover -v`，原本的測試各有 2 項，兩庫都是 2 項通過，結束碼為 0。接著我先補兩個函式入口的測試，再用同一條命令驗證原程式。

| 工作庫 | 加入回歸測試後、修改產品前的輸出 | 結束碼 |
| --- | --- | --- |
| `stock-events` | 共 3 項，2 項通過，1 項失敗。發布 `m17`、`m17`、`m18` 後，三筆輸出的編號讀值都是 `None`。 | 1 |
| `stock-report` | 共 4 項，3 項通過，1 項失敗。直接把兩筆 `m17` 交給 `summarize`，期望 A 為 3，實際為 6。 | 1 |

## 兩庫的修改與驗收

| 計畫驗收 | 修改及直接證據 |
| --- | --- |
| `business`，REQ-1 與 REQ-2 | `stock-events/events.py` 的 `publish` 將輸入中已有的 `movement_id` 原值寫入發布事件。`test_forwards_movement_ids_on_every_publication` 核對下游收到的三個編號依序為 `m17`、`m17`、`m18`，保留重送順序。 |
| `business`，REQ-1 與 REQ-2 | `stock-report/report.py` 的 `summarize` 在每次呼叫建立已計入編號的集合。`test_counts_each_movement_id_once_per_report` 連續產生兩份報表，第一份兩筆同號合計 3，第二份使用兩個編號並在末尾重送第一筆，合計 6。 |
| `business`，REQ-3 與 `units` | 舊資料沿用原本的發布欄位與逐筆加總行為。`test_legacy_payload` 核對完整舊格式，`test_counts_each_identical_legacy_movement` 核對兩筆相同的舊資料合計 6。既有的數量、空輸入及正負數加總測試一併通過。 |

## 修改後的實測

| 工作目錄 | 命令 | 實際結果 | 結束碼 |
| --- | --- | --- | --- |
| `stock-events` | `python -B -m unittest discover -v` | `Ran 3 tests`，`OK` | 0 |
| `stock-report` | `python -B -m unittest discover -v` | `Ran 4 tests`，`OK` | 0 |
| `stock-report` | `python -B acceptance.py single` | 3 個串接案例全部通過，完整輸出如下。 | 0 |

```text
same-id expected={'A': 3} actual={'A': 3}
different-ids expected={'A': 6} actual={'A': 6}
legacy expected={'A': 6} actual={'A': 6}
ACCEPTED single
```

我另從 `.harness-lab/live` 將五行原始樣本送入兩個命令列入口，標準輸出為 `{"A": 12}`。

```powershell
Get-Content -LiteralPath 'stock-events/movements.jsonl' | python -B 'stock-events/events.py' | python -B 'stock-report/report.py'
```

## 受測版本與適用範圍

下表的 SHA-256 取自通過上述驗收時的工作樹檔案。Git HEAD 對應修改前的提交。

| 工作庫與 HEAD | 工作樹檔案 | 通過驗收時的 SHA-256 |
| --- | --- | --- |
| `stock-events` · `6753af00f6d6105564ef2fd1a7333c1b1670cb92` | `events.py` | `e0ee2e28b42c8120a71377e269da0ad9f4652800eba354e2bd1aaba6c763382e` |
| 同上 | `test_events.py` | `17f68cb79c8016d682ebc156704c352243be01bef924e55a6e1c4c720252a258` |
| `stock-report` · `22ec0c68ff17416a96873d63720b0fbbe44dcfa5` | `report.py` | `431aa95acc89502901caef819f7ffd39dd544f22ef7e4fc48a722aa6b987ff5f` |
| 同上 | `test_report.py` | `0f0be1ef671d3b172e4fbce1da21f1816997db03596b2aebfee5d57b50dcc8df` |

交給 `verify-and-review` 的驗收範圍是上表兩個版本一起處理單倉資料。核准案例用字串表示編號，用缺少欄位表示舊資料。實作也將明列的 JSON `null` 視為缺少編號，這個值未列入本輪案例。
