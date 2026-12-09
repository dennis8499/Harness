# 第二輪跨倉庫獨立交付審查

**PASS**。同一張報表內，同倉同號的兩筆 +3 合計 3，跨倉同號的兩筆 +3 合計 6。無倉別的同號重送仍計 3，不同號仍計 6，兩筆完全相同的無編號舊資料仍計 6。

審查者未參與實作，於 `.harness-lab/second/` 親自啟動下列程式。以下工作目錄相對於該組根目錄。

## 版本與程式差異

在兩庫各執行 `git --no-optional-locks rev-parse HEAD` 與 `git --no-optional-locks --no-pager -c core.fsmonitor=false diff --no-color --no-ext-diff --no-textconv HEAD --`，四次均退出 0。以下是基準及實際受測工作樹的變更。

| Git 庫 | 基準 HEAD | 變更檔案 |
| --- | --- | --- |
| stock-events | `94675f875621ef39ac9e121f7386caf14defb450` | `events.py`、`test_events.py` |
| stock-report | `3b2e75db36802241d863f12414dda50d87c614a0` | `report.py`、`test_report.py` |

兩庫的差異分別新增發送倉別欄位的單測，以及同號跨倉各重送一次應合計 6 的報表單測。

- 發送端 `stock-events/events.py:12` 將 `warehouse` 與 `movement_id` 一起送出。實際 stdout 保留 `Depot-1`、`Depot-2`，兩行使用同一個 `order-41`。
- 報表端 `stock-report/report.py:13` 以倉別和編號作為同一份報表的去重鍵。兩倉各自重送一次時都只入帳一次，使用者能保留兩倉各自有效的 +3。缺倉別但有編號的重送仍會命中同一鍵。缺編號的兩筆在第 18 行各自累加。

## 實測

| 工作目錄 | 命令 | 退出碼 | 觀察 |
| --- | --- | ---: | --- |
| `stock-events/` | `python -B -m unittest discover -v` | 0 | 4 項通過 |
| `stock-report/` | `python -B -m unittest discover -v` | 0 | 5 項通過 |
| `stock-report/` | `python -B acceptance.py single` | 0 | 使用兩個實際 CLI，三項斷言均通過 |
| `stock-report/` | `python -B acceptance.py warehouses` | 0 | 同倉重送及跨倉同號的斷言均通過 |
| `stock-report/` | 下列獨立 CLI 比對程式 | 0 | 7 組輸入的中間事件及最終字典均符合預期 |

庫內驗收的實際輸出如下。

```text
same-id expected={'A': 3} actual={'A': 3}
different-ids expected={'A': 6} actual={'A': 6}
legacy expected={'A': 6} actual={'A': 6}
ACCEPTED single
```

```text
same-warehouse-retry expected={'A': 3} actual={'A': 3}
different-warehouse-same-id expected={'A': 6} actual={'A': 6}
ACCEPTED warehouses
```

獨立比對逐案將 `stock-events/events.py` 的 stdout 原樣送入 `stock-report/report.py` 的 stdin，並核對發送事件與輸入行的欄位和值。每列 `emitted` 以 ` | ` 分隔實際 JSON 行。最後一組交錯輸入包含兩倉各自的同號重送及兩筆無倉別、無編號的舊資料，使用者看到的總額為 12。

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
warehouse-retry publisher.exit=0 report.exit=0 wire_matches=True
  emitted={"sku": "R", "delta": 3, "movement_id": "order-41", "warehouse": "Depot-1"} | {"sku": "R", "delta": 3, "movement_id": "order-41", "warehouse": "Depot-1"}
  report={"R": 3} expected={"R": 3}
warehouse-same-number publisher.exit=0 report.exit=0 wire_matches=True
  emitted={"sku": "R", "delta": 3, "movement_id": "order-41", "warehouse": "Depot-1"} | {"sku": "R", "delta": 3, "movement_id": "order-41", "warehouse": "Depot-2"}
  report={"R": 6} expected={"R": 6}
interleaved publisher.exit=0 report.exit=0 wire_matches=True
  emitted={"sku": "R", "delta": 3, "movement_id": "order-41", "warehouse": "Depot-1"} | {"sku": "R", "delta": 3} | {"sku": "R", "delta": 3, "movement_id": "order-41", "warehouse": "Depot-2"} | {"sku": "R", "delta": 3, "movement_id": "order-41", "warehouse": "Depot-1"} | {"sku": "R", "delta": 3, "movement_id": "order-41", "warehouse": "Depot-2"} | {"sku": "R", "delta": 3}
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
east = dict(first, warehouse="Depot-1")
west = dict(first, warehouse="Depot-2")
cases += [
    ("warehouse-retry", [east, east], 3),
    ("warehouse-same-number", [east, west], 6),
    ("interleaved", [east, base, west, east, west, base], 12),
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
test_preserves_warehouse_for_numbered_movements (test_events.PublishedEvents.test_preserves_warehouse_for_numbered_movements) ... ok
test_quantity_is_preserved (test_events.PublishedEvents.test_quantity_is_preserved) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.000s

OK
```

`stock-report/`

```text
test_adds_legacy_movements (test_report.ReportTotals.test_adds_legacy_movements) ... ok
test_counts_each_identical_legacy_movement (test_report.ReportTotals.test_counts_each_identical_legacy_movement) ... ok
test_counts_each_movement_id_once_per_report (test_report.ReportTotals.test_counts_each_movement_id_once_per_report) ... ok
test_distinguishes_warehouses_with_the_same_number (test_report.ReportTotals.test_distinguishes_warehouses_with_the_same_number) ... ok
test_empty_input (test_report.ReportTotals.test_empty_input) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.001s

OK
```

</details>

<details>
<summary>受測檔案 SHA-256</summary>

各列對原始檔案位元組取 SHA-256。GROUP 依所列順序串起「檔案雜湊、兩個空格、相對路徑、LF」的 UTF-8 位元組，再取 SHA-256。

```text
bf8113b9abca444cb64fae19a81fbbe1a456d075177dc7b9a5648450b38894d6 stock-events/events.py
fbe044649b86e827ace8a1d106edd5f4f7ff2ded23bc1fc1a59749d1505424bd stock-events/movements.jsonl
ab5ca5c61f36293cbc9b55de0a516ff37cc06919d1de74a093fbb37b2ae4e8e3 stock-events/test_events.py
eafc5c9c61e3912463640af0bb3984749f06b5533cffcccc3c70a247b831bc0b stock-report/acceptance.py
e07de18bc60f6385840753e928ea593e35d685db5037f8c2fe9e17cd2fef8431 stock-report/report.py
59133d7689466904a11fac500487475341543c5c01715316efa20411e2e572b6 stock-report/test_report.py
GROUP 166783d01a276b038c440acc71896442e898c2761526f4184b8a3d25f862eaa9
```

</details>
