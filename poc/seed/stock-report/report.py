"""Read published stock events from stdin and print the totals by SKU."""

import json
import sys


def summarize(events):
    totals = {}
    for event in events:
        sku = event["sku"]
        totals[sku] = totals.get(sku, 0) + event["delta"]
    return totals


if __name__ == "__main__":
    print(json.dumps(summarize(json.loads(line) for line in sys.stdin if line.strip()), sort_keys=True))
