import unittest

import numpy as np
from compare import CUT, FEATURES, compare, read, score


class ForecastTests(unittest.TestCase):
    def setUp(self):
        self.power = read()
        self.train, self.valid, self.model = compare(self.power)

    def test_calendar(self):
        self.assertEqual(len(self.power), 1680)
        self.assertEqual(self.power.index[-1].isoformat(), "2024-03-10T23:00:00+00:00")
        with self.assertRaises(ValueError):
            compare(self.power.iloc[::-1])

    def test_split(self):
        self.assertEqual(len(self.train), 1176)
        self.assertEqual(self.train.index[0], self.power.index[168])
        self.assertTrue((self.train.index < CUT).all())
        self.assertEqual(self.valid.index[0], CUT)
        self.assertEqual(len(self.valid), 336)

    def test_first_row(self):
        np.testing.assert_array_equal(self.valid.iloc[0][FEATURES], [23657.5, 26055, 21654.5])
        self.assertEqual(self.valid.iloc[1].lag_1, 23307)

    def test_no_future(self):
        for i in [0, 27, 168, 335]:
            with self.subTest(i=i):
                changed = self.power.copy()
                changed.loc[self.valid.index[i]:] += 5000
                _, other, fitted = compare(changed)
                np.testing.assert_allclose(fitted.coef_, self.model.coef_)
                np.testing.assert_allclose(other.linear.iloc[:i+1], self.valid.linear.iloc[:i+1])

    def test_missing(self):
        changed = self.power.copy()
        changed.loc[CUT] = np.nan
        _, other, _ = compare(changed)
        self.assertTrue(np.isfinite(other.linear.iloc[0]))
        self.assertEqual(other.dropna().shape[0], 332)
        self.assertEqual(np.flatnonzero(other.linear.isna()).tolist(), [1, 24, 168])

    def test_score(self):
        np.testing.assert_allclose(score(self.valid), [1487.546, 1710.345, 1864.948, 1093.361], atol=.001)
        with self.assertRaises(ValueError):
            score(self.valid.iloc[:0])

    def test_common(self):
        broken = self.valid.copy()
        broken.loc[CUT, "lag_24"] = np.nan
        broken.loc[CUT, "actual"] = 1e6
        np.testing.assert_allclose(score(broken), score(self.valid.iloc[1:]))
