import unittest
from stock import receive


class Receiving(unittest.TestCase):
    def test_duplicate(self):
        self.assertEqual(receive(5, 3, 1, 1), [8, 1], "duplicate applied")

    def test_distinct(self):
        self.assertEqual(receive(5, 3, 1, 2), [11, 2], "different receipt lost")
