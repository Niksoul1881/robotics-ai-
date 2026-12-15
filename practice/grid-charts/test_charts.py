import unittest

from run import select_day, plt
from charts import draw_load, draw_errors
import numpy as np


class Charts(unittest.TestCase):
    def setUp(self):
        self.fig, self.ax = plt.subplots()
        self.addCleanup(plt.close, self.fig)
        self.day = select_day("2024-01-05")

    def test_load(self):
        draw_load(self.ax, self.day.copy())
        self.assertEqual(len(self.ax.lines), 2)
        for line, col in zip(self.ax.lines, ["mw", "forecast"]):
            np.testing.assert_array_equal(line.get_xdata(), np.arange(24))
            np.testing.assert_allclose(line.get_ydata(), self.day[col], equal_nan=True)

    def test_legend(self):
        draw_load(self.ax, self.day.copy())
        first, second = self.ax.lines
        self.assertEqual(self.ax.get_legend_handles_labels()[1], ["Факт", "Прогноз"])
        self.assertNotEqual(first.get_linestyle(), second.get_linestyle())
        self.assertNotEqual(first.get_marker(), second.get_marker())
        for line in (first, second):
            self.assertNotIn(line.get_marker(), ["None", "", " "])

    def check_bars(self, day):
        draw_errors(self.ax, day.copy())
        expected = day.error.dropna()
        bars = self.ax.patches
        self.assertEqual(len(bars), len(expected))
        np.testing.assert_allclose([b.get_x()+b.get_width()/2 for b in bars], expected.index.hour)
        np.testing.assert_allclose([b.get_height() for b in bars], expected)
        np.testing.assert_allclose([b.get_y() for b in bars], 0)
        self.assertIn("Ошибка", self.ax.get_legend_handles_labels()[1])

    def test_gap(self):
        self.check_bars(self.day)

    def test_other_date(self):
        self.check_bars(select_day("2024-01-15"))

    def test_zero(self):
        self.day.iloc[0, self.day.columns.get_loc("error")] = 0
        self.check_bars(self.day)
        self.assertTrue(any(np.all(np.asarray(line.get_ydata()) == 0) for line in self.ax.lines))

    def test_midnight(self):
        self.assertEqual(self.day.forecast.iloc[0], 26188)
        self.assertEqual(self.day.error.iloc[0], -687.5)
