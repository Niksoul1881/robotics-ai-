import unittest

import pandas as pd
from hourly import audit, summary, CALENDAR


class IndexTests(unittest.TestCase):
    def setUp(self):
        self.hours = CALENDAR[:5]
        self.raw = pd.DataFrame({
            "ts": self.hours.strftime("%Y-%m-%dT%H:%MZ"),
            "mw": [0, 3, 5, 6, 10],
        })

    def run_case(self, raw):
        return audit(raw, self.hours)

    def test_order(self):
        table = self.run_case(self.raw.iloc[::-1])
        self.assertEqual(summary(table), (4, 2.5))
        self.assertEqual(table["mw"].iloc[0], 0)

    def test_missing(self):
        table = self.run_case(self.raw.drop(2))
        self.assertEqual(table["size"].tolist(), [1, 1, 0, 1, 1])
        self.assertEqual(table["error"].isna().tolist(), [True, False, True, True, False])
        self.assertEqual(summary(table), (2, 3.5))

    def test_repeat(self):
        table = self.run_case(pd.concat([self.raw, self.raw.iloc[[2]]]))
        self.assertEqual(table["size"].iloc[2], 2)
        self.assertTrue(pd.isna(table["mw"].iloc[2]))
        self.assertEqual(summary(table), (2, 3.5))

    def test_empty(self):
        self.raw.loc[2, "mw"] = float("nan")
        table = self.run_case(self.raw)
        self.assertEqual((table["size"].iloc[2], table["count"].iloc[2]), (1, 0))

    def test_future(self):
        before = self.run_case(self.raw)
        self.raw.loc[3:, "mw"] = 777
        after = self.run_case(self.raw)
        pd.testing.assert_series_equal(before.forecast.iloc[:4], after.forecast.iloc[:4])

    def test_bad_values(self):
        for value in [-1, float("inf")]:
            with self.assertRaises(ValueError):
                self.run_case(self.raw.assign(mw=value))

    def test_outside(self):
        self.raw.loc[0, "ts"] = "2024-01-01T00:01Z"
        with self.assertRaises(ValueError):
            self.run_case(self.raw)

    def test_no_pairs(self):
        with self.assertRaises(ValueError):
            summary(self.run_case(self.raw.iloc[::2]))
