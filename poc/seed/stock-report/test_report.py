import unittest

from report import summarize


class ReportTotals(unittest.TestCase):
    def test_empty_input(self):
        self.assertEqual({}, summarize([]))

    def test_adds_legacy_movements(self):
        self.assertEqual({"A": 4}, summarize([{"sku": "A", "delta": 7}, {"sku": "A", "delta": -3}]))
