import unittest
from run import read
from solution import predict, evaluate


class TestClock(unittest.TestCase):
    def test_empty(self):
        self.assertIsNone(predict([], 0))
        self.assertIsNone(predict([(1, 4, 33)], 3))

    def test_boundary(self):
        self.assertEqual(predict([(0, 1, 0)], 1), 0)

    def test_two_clocks(self):
        rows = [(0, 6, 70), (2, 4, 80), (4, 7, 95)]
        self.assertEqual(predict(rows, 6), 80)
        self.assertEqual(predict(rows[::-1], 6), 80)

    def test_future(self):
        rows = read()
        changed = [(h, p, x + 500 if p > 4 else x) for h, p, x in rows]
        self.assertEqual(predict(rows, 4), 92)
        self.assertEqual(predict(changed, 4), 92)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            predict([(0, 1, 80), (2, 2, 85)], 1)

    def test_no_pairs(self):
        self.assertEqual(evaluate([], [1]), (0, 0, None))
        self.assertEqual(evaluate([(0, 1, 80)], [1]), (1, 0, None))

    def test_score(self):
        rows = [(0, 1, 0), (1, 2, 8), (2, 3, 5)]
        self.assertEqual(evaluate(rows, [0, 1, 2, 3]), (3, 2, 5.5))

    def test_perfect(self):
        self.assertEqual(evaluate([(0, 1, 4), (1, 2, 4)], [1]), (1, 1, 0))


if __name__ == "__main__":
    unittest.main()
