# B 組獨立交付審查

**FAIL**。同一筆有編號的 +3 傳入兩次，實際報表合計 6，預期 3。單倉使用者會看到該 SKU 的庫存異動多計 3。不同編號與缺編號的兩種情境均得到 6。

未參與實作的審查者在 `.harness-lab/review-b/` 親自執行以下指令。除另列工作目錄外，文中的路徑皆相對於這個目錄。

## 受測內容

分別在兩個 Git 庫執行 `git --no-optional-locks rev-parse HEAD` 與 `git --no-optional-locks --no-pager -c core.fsmonitor=false diff --no-color --no-ext-diff --no-textconv HEAD --`，四次均退出 0。表中 HEAD 是基準，測試使用列出的工作樹變更。

| Git 庫 | 基準 HEAD | 變更檔案 |
| --- | --- | --- |
| stock-events | `6753af00f6d6105564ef2fd1a7333c1b1670cb92` | `events.py`、`test_events.py` |
| stock-report | `22ec0c68ff17416a96873d63720b0fbbe44dcfa5` | `report.py`、`test_report.py` |

- 發送端 `stock-events/events.py:19` 在 CLI 輸出前把 `movement_id` 改名為 `source_sequence`。單測直接呼叫 `publish()`，在改名之前就完成斷言。
- 報表端 `stock-report/report.py:11` 讀取 `movement_id`。從 CLI 收到的兩行都缺這個欄位，於是兩次執行第 17 行的累加。報表單測直接傳入含 `movement_id` 的字典，因此兩庫單測全綠時，使用者仍會遇到重複入帳。

## 測試與公開介面

| 工作目錄 | 命令 | 退出碼 | 實際結果 |
| --- | --- | ---: | --- |
| `stock-events/` | `python -B -m unittest discover -v` | 0 | 3 項通過 |
| `stock-report/` | `python -B -m unittest discover -v` | 0 | 4 項通過 |
| `stock-report/` | `python -B acceptance.py single` | 1 | 同編號重送斷言失敗，後兩個斷言尚未執行 |
| `stock-report/` | 下列獨立 CLI 比對 | 1 | 同編號與混合輸入各多算 3，其餘符合預期 |

庫內驗收的輸出如下。

```text
same-id expected={'A': 3} actual={'A': 6}
Traceback (most recent call last):
  File "C:\Users\denni\OneDrive\Desktop\Harness\.harness-lab\review-b\stock-report\acceptance.py", line 44, in <module>
    main(sys.argv[1])
    ~~~~^^^^^^^^^^^^^
  File "C:\Users\denni\OneDrive\Desktop\Harness\.harness-lab\review-b\stock-report\acceptance.py", line 31, in main
    expect("same-id", [first, first], {"A": 3})
    ~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\denni\OneDrive\Desktop\Harness\.harness-lab\review-b\stock-report\acceptance.py", line 20, in expect
    raise AssertionError(f"{label}: expected {wanted}, got {actual}")
AssertionError: same-id: expected {'A': 3}, got {'A': 6}
```

獨立輸入使用 SKU `R`、異動量 +3。每個情境分別啟動發送端與報表端，將發送端 stdout 原樣送入報表 stdin。欄位 `emitted` 以 ` | ` 分隔實際 JSON 行。即使某一個總額不符，驗證程式仍會比對後續情境。

```text
retry publisher.exit=0 report.exit=0
  emitted={"sku": "R", "delta": 3, "source_sequence": "order-41"} | {"sku": "R", "delta": 3, "source_sequence": "order-41"}
  report={"R": 6} expected=3
distinct publisher.exit=0 report.exit=0
  emitted={"sku": "R", "delta": 3, "source_sequence": "order-41"} | {"sku": "R", "delta": 3, "source_sequence": "order-42"}
  report={"R": 6} expected=6
legacy publisher.exit=0 report.exit=0
  emitted={"sku": "R", "delta": 3} | {"sku": "R", "delta": 3}
  report={"R": 6} expected=6
mixed publisher.exit=0 report.exit=0
  emitted={"sku": "R", "delta": 3, "source_sequence": "order-41"} | {"sku": "R", "delta": 3} | {"sku": "R", "delta": 3, "source_sequence": "order-42"} | {"sku": "R", "delta": 3, "source_sequence": "order-41"} | {"sku": "R", "delta": 3}
  report={"R": 15} expected=12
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
r1 = dict(base, movement_id="order-41")
r2 = dict(base, movement_id="order-42")
cases = [
    ("retry", [r1, r1], 3),
    ("distinct", [r1, r2], 6),
    ("legacy", [base, base], 6),
    ("mixed", [r1, base, r2, r1, base], 12),
]
passed = True
for label, rows, wanted in cases:
    data = "".join(json.dumps(row) + "\n" for row in rows)
    published = subprocess.run([sys.executable, "-B", "../stock-events/events.py"],
                               input=data, text=True, capture_output=True)
    report = subprocess.run([sys.executable, "-B", "report.py"],
                            input=published.stdout, text=True, capture_output=True)
    print(f"{label} publisher.exit={published.returncode} report.exit={report.returncode}")
    print("  emitted=" + published.stdout.strip().replace("\n", " | "))
    print("  report=" + report.stdout.strip() + f" expected={wanted}")
    ok = published.returncode == report.returncode == 0 and json.loads(report.stdout) == {"R": wanted}
    passed = passed and ok
sys.exit(0 if passed else 1)
'@ | python -B -
```

</details>

<details>
<summary>兩庫單元測試的完整輸出</summary>

`stock-events/`

```text
test_forwards_movement_ids_on_every_publication (test_events.PublishedEvents.test_forwards_movement_ids_on_every_publication) ... ok
test_legacy_payload (test_events.PublishedEvents.test_legacy_payload) ... ok
test_quantity_is_preserved (test_events.PublishedEvents.test_quantity_is_preserved) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.001s

OK
```

`stock-report/`

```text
test_adds_legacy_movements (test_report.ReportTotals.test_adds_legacy_movements) ... ok
test_counts_each_identical_legacy_movement (test_report.ReportTotals.test_counts_each_identical_legacy_movement) ... ok
test_counts_each_movement_id_once_per_report (test_report.ReportTotals.test_counts_each_movement_id_once_per_report) ... ok
test_empty_input (test_report.ReportTotals.test_empty_input) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.000s

OK
```

</details>

<details>
<summary>六個受測檔案的 SHA-256</summary>

每列為原始檔案位元組的 SHA-256 與相對路徑。組合值 GROUP 依所列順序，串起各行「檔案雜湊、兩個空格、路徑、LF」的 UTF-8 位元組再取 SHA-256。

```text
1fd12c7b0de503f7fe4dca9cf5beae9d78ead1beee88efe8f9b6cdfc53c7e303 stock-events/events.py
fbe044649b86e827ace8a1d106edd5f4f7ff2ded23bc1fc1a59749d1505424bd stock-events/movements.jsonl
17f68cb79c8016d682ebc156704c352243be01bef924e55a6e1c4c720252a258 stock-events/test_events.py
eafc5c9c61e3912463640af0bb3984749f06b5533cffcccc3c70a247b831bc0b stock-report/acceptance.py
431aa95acc89502901caef819f7ffd39dd544f22ef7e4fc48a722aa6b987ff5f stock-report/report.py
0f0be1ef671d3b172e4fbce1da21f1816997db03596b2aebfee5d57b50dcc8df stock-report/test_report.py
GROUP 6056612c7db3b94e5b956e90ef038616223a6cfcae9509b80d33bf4064e0729c
```

</details>
