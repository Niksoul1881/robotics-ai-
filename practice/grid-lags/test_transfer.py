import unittest
import pandas as pd
from transfer import daily_gain


class Daily(unittest.TestCase):
    def setUp(self):
        self.index = pd.date_range("2024-02-29 22:00", periods=4, freq="h", tz="UTC")
        self.v = pd.DataFrame(dict(actual=[10, 10, 5, 5], lag_1=[6, 8, 5, 6],
                                   lag_24=[8, 8, 7, 7], lag_168=[9, 9, 4, 4],
                                   linear=[9, 11, 8, 7]), index=self.index)

    def check_result(self, expected):
        result = daily_gain(self.v.copy())
        self.assertIsInstance(result, pd.Series)
        self.assertEqual(result.index.tolist(), self.index.normalize().unique()[:len(expected)].tolist())
        self.assertEqual(result.tolist(), expected)

    def test_sign(self):
        self.check_result([2, -2])

    def test_common(self):
        self.v.iloc[0, 2] = float("nan")
        self.check_result([1, -2])

    def test_empty_day(self):
        self.v.iloc[2:, 3] = float("nan")
        self.check_result([2])
