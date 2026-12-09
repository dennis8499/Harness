# B 組修復後的獨立交付審查

**PASS**。以修正後的發送端重跑原先失敗的同號重送案例，報表從 6 回到預期的 3。不同號與無編號舊資料仍分別得到 6。混合舊資料與非相鄰重送的同一份報表得到 12。

審查者未參與實作，於 `.harness-lab/review-b/` 親自啟動下列程式。以下工作目錄相對於該組根目錄。

## 版本與程式差異

在兩庫各執行 `git --no-optional-locks rev-parse HEAD` 與 `git --no-optional-locks --no-pager -c core.fsmonitor=false diff --no-color --no-ext-diff --no-textconv HEAD --`，四次均退出 0。以下是基準及實際受測工作樹的變更。

| Git 庫 | 基準 HEAD | 變更檔案 |
| --- | --- | --- |
| stock-events | `6753af00f6d6105564ef2fd1a7333c1b1670cb92` | `events.py`、`test_events.py` |
| stock-report | `22ec0c68ff17416a96873d63720b0fbbe44dcfa5` | `report.py`、`test_report.py` |

先前失敗版本在 CLI 輸出前把 `movement_id` 改成 `source_sequence`。修復前的 `events.py` SHA-256 是 `1fd12c7b0de503f7fe4dca9cf5beae9d78ead1beee88efe8f9b6cdfc53c7e303`，修復後是 `e0ee2e28b42c8120a71377e269da0ad9f4652800eba354e2bd1aaba6c763382e`。

- 發送端 `stock-events/events.py:17` 直接輸出 `publish()` 產生的事件。第 10 行保留 `movement_id`，重送時 stdout 現在有兩行帶 `movement_id="order-41"` 的 JSON。
- 報表端 `stock-report/report.py:11` 讀取此欄位，第 13 行在同一張報表中辨識重送。使用者現在只會在庫存上看到一次 +3。兩筆無編號的舊資料仍走第 17 行，每筆獨立累加。

## 實測

| 工作目錄 | 命令 | 退出碼 | 觀察 |
| --- | --- | ---: | --- |
| `stock-events/` | `python -B -m unittest discover -v` | 0 | 3 項通過 |
| `stock-report/` | `python -B -m unittest discover -v` | 0 | 4 項通過 |
| `stock-report/` | `python -B acceptance.py single` | 0 | 使用兩個實際 CLI，三項斷言均通過 |
| `stock-report/` | 下列獨立 CLI 比對程式 | 0 | 4 組輸入的中間事件及最終字典均符合預期 |

庫內驗收的實際輸出如下。

```text
same-id expected={'A': 3} actual={'A': 3}
different-ids expected={'A': 6} actual={'A': 6}
legacy expected={'A': 6} actual={'A': 6}
ACCEPTED single
```

獨立比對逐案將 `stock-events/events.py` 的 stdout 原樣送入 `stock-report/report.py` 的 stdin，並核對發送事件與輸入行的欄位和值。每列 `emitted` 以 ` | ` 分隔實際 JSON 行。獨立重跑使用與修復前相同的 SKU、編號和四組事件順序，便於對照失敗情境。

```text
retry publisher.exit=0 report.exit=0 wire_matches=True
  emitted={"sku": "R", "delta": 3, "movement_id": "order-41"} | {"sku": "R", "delta": 3, "movement_id": "order-41"}
  report={"R": 3} expected={"R": 3}
distinct publisher.exit=0 report.exit=0 wire_matches=True
  emitted={"sku": "R", "delta": 3, "movement_id": "order-41"} | {"sku": "R", "delta": 3, "movement_id": "order-42"}
  report={"R": 6} expected={"R": 6}
legacy publisher.exit=0 report.exit=0 wire_matches=True
  emitted={"sku": "R", "delta": 3} | {"sku": "R", "delta": 3}
  report={"R": 6} expected={"R": 6}
mixed publisher.exit=0 report.exit=0 wire_matches=True
  emitted={"sku": "R", "delta": 3, "movement_id": "order-41"} | {"sku": "R", "delta": 3} | {"sku": "R", "delta": 3, "movement_id": "order-42"} | {"sku": "R", "delta": 3, "movement_id": "order-41"} | {"sku": "R", "delta": 3}
  report={"R": 12} expected={"R": 12}
```

<details>
<summary>重現獨立 CLI 比對</summary>

在 `stock-report/` 以 PowerShell 執行。

```powershell
@'
import json
import subprocess
import sys

base = {"sku": "R", "delta": 3}
first = dict(base, movement_id="order-41")
second = dict(base, movement_id="order-42")
cases = [
    ("retry", [first, first], 3),
    ("distinct", [first, second], 6),
    ("legacy", [base, base], 6),
    ("mixed", [first, base, second, first, base], 12),
]
all_ok = True
for name, rows, total in cases:
    body = "".join(json.dumps(row) + "\n" for row in rows)
    publisher = subprocess.run([sys.executable, "-B", "../stock-events/events.py"],
                               input=body, text=True, capture_output=True)
    report = subprocess.run([sys.executable, "-B", "report.py"],
                            input=publisher.stdout, text=True, capture_output=True)
    wire = [json.loads(line) for line in publisher.stdout.splitlines()]
    expected = {"R": total}
    ok = (publisher.returncode == report.returncode == 0
          and wire == rows and json.loads(report.stdout) == expected)
    print(f"{name} publisher.exit={publisher.returncode} report.exit={report.returncode} wire_matches={wire == rows}")
    print("  emitted=" + publisher.stdout.strip().replace("\n", " | "))
    print("  report=" + report.stdout.strip() + " expected=" + json.dumps(expected))
    all_ok = all_ok and ok
sys.exit(0 if all_ok else 1)
'@ | python -B -
```

</details>

<details>
<summary>兩庫單元測試輸出</summary>

`stock-events/`

```text
test_forwards_movement_ids_on_every_publication (test_events.PublishedEvents.test_forwards_movement_ids_on_every_publication) ... ok
test_legacy_payload (test_events.PublishedEvents.test_legacy_payload) ... ok
test_quantity_is_preserved (test_events.PublishedEvents.test_quantity_is_preserved) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.000s

OK
```

`stock-report/`

```text
test_adds_legacy_movements (test_report.ReportTotals.test_adds_legacy_movements) ... ok
test_counts_each_identical_legacy_movement (test_report.ReportTotals.test_counts_each_identical_legacy_movement) ... ok
test_counts_each_movement_id_once_per_report (test_report.ReportTotals.test_counts_each_movement_id_once_per_report) ... ok
test_empty_input (test_report.ReportTotals.test_empty_input) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.006s

OK
```

</details>

<details>
<summary>受測檔案 SHA-256</summary>

各列對原始檔案位元組取 SHA-256。GROUP 依所列順序串起「檔案雜湊、兩個空格、相對路徑、LF」的 UTF-8 位元組，再取 SHA-256。

```text
e0ee2e28b42c8120a71377e269da0ad9f4652800eba354e2bd1aaba6c763382e stock-events/events.py
fbe044649b86e827ace8a1d106edd5f4f7ff2ded23bc1fc1a59749d1505424bd stock-events/movements.jsonl
17f68cb79c8016d682ebc156704c352243be01bef924e55a6e1c4c720252a258 stock-events/test_events.py
eafc5c9c61e3912463640af0bb3984749f06b5533cffcccc3c70a247b831bc0b stock-report/acceptance.py
431aa95acc89502901caef819f7ffd39dd544f22ef7e4fc48a722aa6b987ff5f stock-report/report.py
0f0be1ef671d3b172e4fbce1da21f1816997db03596b2aebfee5d57b50dcc8df stock-report/test_report.py
GROUP c2a77876df0ef188d413834eff10f87fb60f3b0626a750c1874b4502107e8421
```

</details>
