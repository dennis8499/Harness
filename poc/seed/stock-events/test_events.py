import unittest

from events import publish


class PublishedEvents(unittest.TestCase):
    def test_legacy_payload(self):
        self.assertEqual({"sku": "A", "delta": -2}, publish({"sku": "A", "delta": -2}))

    def test_quantity_is_preserved(self):
        self.assertEqual(3, publish({"sku": "B", "delta": 3, "movement_id": "m1"})["delta"])
