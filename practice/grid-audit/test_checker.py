import unittest

from checker import first_change
from compare import CUT, CLOCK, read
from models import east, north, west


class Audit(unittest.TestCase):
    def setUp(self):
        self.y = read()
        self.hours = CLOCK[CLOCK >= CUT]
        self.at = self.hours[27]

    def test_calendar_guard(self):
        with self.assertRaises(ValueError):
            first_change(east, self.y, CLOCK[0])

    def test_present(self):
        self.assertEqual(first_change(north, self.y, self.at), self.at)

    def test_training(self):
        self.assertEqual(first_change(west, self.y, self.at), CUT)

    def test_honest(self):
        before = self.y.copy()
        for at in self.hours[[0, 27, 168, 335]]:
            self.assertIsNone(first_change(east, self.y, at))
        self.assertTrue(before.equals(self.y))

    def test_lookahead(self):
        def predict(y):
            return y.shift(-1).loc[CUT:]
        self.assertEqual(first_change(predict, self.y, self.at), self.hours[26])

    def test_changed_index(self):
        def predict(y):
            return y.shift(1).loc[CUT:].iloc[1:]
        with self.assertRaises(ValueError):
            first_change(predict, self.y, self.at)

    def test_holes(self):
        self.y.loc[self.hours[2]] = float("nan")
        self.assertIsNone(first_change(lambda y: y.shift(1).loc[CUT:], self.y, self.at))

    def test_small_change(self):
        def predict(y):
            return y.shift(1).loc[CUT:] + y.iloc[-1] * 1e-7
        self.assertEqual(first_change(predict, self.y, self.at), CUT)
