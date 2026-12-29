"""Independent regression tests for the Harness inventory exercise and its models."""
import itertools
from pathlib import Path
import runpy
import unittest

ASSETS = Path(__file__).resolve().parents[2] / "skills/harness/assets"


def load(name, symbol):
    return runpy.run_path(str(ASSETS / name))[symbol]


class InventoryExercise(unittest.TestCase):
    def test_transfer_threshold(self):
        transfer = load("model-template.py", "transfer")
        self.assertEqual(transfer(5, 1, 5), [0, 6])
        self.assertEqual(transfer(5, 2, 6), [5, 2])
        self.assertEqual(transfer(5, 2, 4), [1, 6])
        self.assertEqual(transfer(0, 0, 1), [0, 0])

    def test_spare_stock_and_conservation(self):
        transfer = load("model-template.py", "transfer")
        for a, b, requested in itertools.product(range(9), range(9), range(1, 11)):
            with self.subTest(a=a, b=b, n=requested):
                result = transfer(a, b, requested)
                self.assertIs(type(result), list)
                self.assertEqual(len(result), 2)
                self.assertTrue(all(type(n) is int and n >= 0 for n in result))
                self.assertEqual(sum(result), a + b)
                self.assertEqual(result[1] - b, requested if a >= requested else 0)

    def test_receipt_decision(self):
        receive = load("retry/stock.py", "receive")
        self.assertEqual(receive(5, 3, 1, 1), [8, 1])
        self.assertEqual(receive(5, 3, 1, 2), [11, 2])
        self.assertEqual(receive(5, 3, 2, 1), [11, 2])
        self.assertEqual(receive(5, 3, 2, 2), [8, 1])

    def test_mutants_distinguish_retry_from_merge(self):
        receive = load("retry/stock.py", "receive")
        repeat = load("retry/mutants.py", "repeat")
        merge = load("retry/mutants.py", "merge")
        differences = [0, 0]
        for args in itertools.product((0, 1, 5, 10, 25), (1, 3, 9, 12, 30), (1, 2, 3), (1, 2, 3)):
            a, n, first, second = args
            number = len({first, second})
            expected = [a + n * number, number]
            result = receive(*args)
            self.assertEqual(result, expected, args)
            self.assertTrue(all(type(value) is int for value in result))
            differences[0] += repeat(*args) != expected
            differences[1] += merge(*args) != expected
        self.assertEqual(differences, [75, 150])


if __name__ == "__main__":
    unittest.main()
