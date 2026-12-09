"""Run the real JSON Lines producer and consumer. Run in the report repository."""

import json
from pathlib import Path
import subprocess
import sys


def cli(path, stdin):
    return subprocess.run([sys.executable, "-B", str(path)], input=stdin, text=True,
                          capture_output=True, check=True).stdout


def expect(label, rows, wanted):
    data = "".join(json.dumps(row) + "\n" for row in rows)
    emitted = cli(Path("../stock-events/events.py"), data)
    actual = json.loads(cli(Path("report.py"), emitted))
    print(f"{label} expected={wanted} actual={actual}")
    if actual != wanted:
        raise AssertionError(f"{label}: expected {wanted}, got {actual}")


def main(mode):
    item = {"sku": "A", "delta": 3}
    first = dict(item, movement_id="m1")
    second = dict(item, movement_id="m2")
    if mode == "empty":
        if json.loads(cli(Path("report.py"), "")) != {}:
            raise AssertionError("empty report")
    elif mode == "single":
        expect("same-id", [first, first], {"A": 3})
        expect("different-ids", [first, second], {"A": 6})
        expect("legacy", [item, item], {"A": 6})
    elif mode == "warehouses":
        east, west = dict(first, warehouse="east"), dict(first, warehouse="west")
        expect("same-warehouse-retry", [east, east], {"A": 3})
        expect("different-warehouse-same-id", [east, west], {"A": 6})
    else:
        raise ValueError(mode)
    print(f"ACCEPTED {mode}")


if __name__ == "__main__":
    main(sys.argv[1])
