import unittest
import numpy as np
import pandas as pd
from run import load, forecast, TRAIN_END
from solution import features, metrics, worst


class Project(unittest.TestCase):
    def setUp(self):
        self.hours = pd.date_range("2024-01-01", periods=170, freq="h", tz="UTC")
        self.y = pd.Series(range(170), index=self.hours, dtype=float)
        self.frame = pd.DataFrame(dict(actual=[10, 5, 20, 9, 0],
                                       baseline=[7, 5, 22, np.nan, 1],
                                       candidate=[15, 2, 15, 100, 1]), index=self.hours[:5])

    def test_calendar(self):
        self.assertEqual(len(load()), 1680)

    def test_lags(self):
        frame = features(self.y)
        self.assertEqual(frame.iloc[168].tolist(), [168, 167, 144, 0])
        self.assertEqual(frame.lag_168.count(), 2)

    def test_gap(self):
        self.y.iloc[1] = np.nan
        f = features(self.y)
        self.assertTrue(f.index.equals(self.hours))
        self.assertTrue(pd.isna(f.lag_24.iloc[25]))
        self.assertTrue(pd.isna(f.lag_168.iloc[169]))

    def test_common(self):
        self.assertEqual(tuple(metrics(self.frame)), (4, 1.5, 3.5))

    def test_empty(self):
        with self.assertRaises(ValueError):
            metrics(self.frame.iloc[:0])

    def test_order(self):
        out = worst(self.frame.iloc[::-1])
        self.assertEqual(out.index.tolist(), list(self.hours[:3][[0, 2, 1]]))
        self.assertEqual(out.tolist(), [-5, 5, 3])

    def test_short(self):
        self.assertEqual(worst(self.frame.iloc[:1]).tolist(), [-5])

    def test_future(self):
        power = load().mw
        for model in ["linear", "lag_24", "lag_168"]:
            first = forecast(power, TRAIN_END, model)
            time = first.index[40]
            other = power.copy()
            other.loc[time:] += 5000
            second = forecast(other, TRAIN_END, model)
            np.testing.assert_allclose(first.candidate.loc[:time], second.candidate.loc[:time],
                                       rtol=0, atol=1e-8)

    def test_validation(self):
        result = forecast(load().mw, TRAIN_END, "linear")
        n, base, model = metrics(result)
        self.assertEqual(n, 336)
        self.assertAlmostEqual(base, 1487.546, places=3)
        self.assertAlmostEqual(model, 1093.361, places=3)
