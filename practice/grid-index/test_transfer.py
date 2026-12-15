import unittest
import pandas as pd
from hourly import audit, CALENDAR
from transfer import unavailable


class Transfer(unittest.TestCase):
    def check_hours(self, values, missing):
        grid = CALENDAR[:len(values)]
        raw = pd.DataFrame({"ts": grid.strftime("%Y-%m-%dT%H:%MZ"), "mw": values})
        self.assertEqual(unavailable(audit(raw, grid)), [grid[i] for i in missing])

    def test_constant(self):
        self.check_hours([0, 0, 0], [])

    def test_adjacent(self):
        self.check_hours([3, None, None, 5, 6], [1, 2, 3])

    def test_ends(self):
        self.check_hours([None, 4, 3, 0, None], [1, 4])
