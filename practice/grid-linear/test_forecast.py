import unittest

import numpy as np

from forecast import POWER, forecast, mae


class ForecastTests(unittest.TestCase):
    def test_fit(self):
        model, actual, base, pred = forecast(POWER)
        self.assertAlmostEqual(model.coef_[0], 0.6)
        self.assertAlmostEqual(model.intercept_, 37.6)
        np.testing.assert_array_equal(actual, POWER[6:])
        np.testing.assert_array_equal(base, POWER[5:-1])
        np.testing.assert_allclose(pred, [92.8, 90.4, 88, 89.2, 94, 97.6])
        self.assertAlmostEqual(mae(actual, base), 26 / 6)
        self.assertAlmostEqual(mae(actual, pred), 24.4 / 6)

    def test_no_future_information(self):
        for first in (5, 6, 8):
            ref, _, base, pred = forecast(POWER, first)
            for t in range(first, len(POWER)):
                changed = POWER.copy()
                changed[t] += 500
                model, _, b, p = forecast(changed, first)
                np.testing.assert_allclose(model.coef_, ref.coef_)
                self.assertAlmostEqual(model.intercept_, ref.intercept_)
                end = t - first + 1
                np.testing.assert_array_equal(b[:end], base[:end])
                np.testing.assert_allclose(p[:end], pred[:end])
                if t + 1 < len(POWER):
                    self.assertAlmostEqual(b[end] - base[end], 500)

    def test_zero_and_constant_series(self):
        _, actual, _, pred = forecast([0] * 8)
        self.assertEqual(mae(actual, pred), 0)

    def test_bad_rows(self):
        for bad in ([1, 2], [1, 2, None, 4, 5, 6, 7], [[1]] * 9):
            with self.assertRaises(ValueError):
                forecast(bad)

    def test_no_broadcasting(self):
        with self.assertRaises(ValueError):
            mae(np.arange(6), np.arange(6)[:, None])


if __name__ == "__main__":
    unittest.main()
