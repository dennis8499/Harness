"""Publish stock movements from JSON Lines on stdin."""

import json
import sys


def publish(movement):
    return {"sku": movement["sku"], "delta": movement["delta"]}


if __name__ == "__main__":
    for line in sys.stdin:
        if line.strip():
            print(json.dumps(publish(json.loads(line))))
