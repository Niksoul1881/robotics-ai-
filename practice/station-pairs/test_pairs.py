import unittest

from observations import ROWS
from solution import select_station, hourly_changes


class TestPairs(unittest.TestCase):
    def test_select(self):
        rows = [("a", 1, 0), ("b", 1, 20), ("a", 3, -1)]
        self.assertEqual(select_station(rows, "a"), [(1, 0), (3, -1)])
        self.assertEqual(select_station(rows, "x"), [])

    def test_short(self):
        self.assertEqual(hourly_changes([]), [])
        self.assertEqual(hourly_changes([(2, 0)]), [])

    def test_direction(self):
        self.assertEqual(hourly_changes([(7, 6), (8, 2)]), [(8, -4)])

    def test_overlap(self):
        self.assertEqual(hourly_changes([(1, -2), (2, 0), (3, 0)]),
                         [(2, 2), (3, 0)])

    def test_gap_and_recovery(self):
        self.assertEqual(hourly_changes([(4, 1), (6, 7), (7, 9)]), [(7, 2)])

    def test_bad_order(self):
        for hours in [(1, 1), (2, 1), (1, 3, 2)]:
            with self.subTest(hours=hours), self.assertRaises(ValueError):
                hourly_changes([(h, 5) for h in hours])

    def test_pure(self):
        rows = ROWS.copy()
        points = select_station(rows, "south")
        before = points.copy()
        result = hourly_changes(points)
        self.assertEqual(rows, ROWS)
        self.assertEqual(before, points)
        result.append((100, 8))
        self.assertNotEqual(result, hourly_changes(points))
        self.assertEqual(before, points)

    def test_interleaving(self):
        other = [r for r in ROWS if r[0] == "south"]
        chosen = [r for r in ROWS if r[0] == "north"]
        for rows in [ROWS, other + chosen, chosen + other]:
            self.assertEqual(hourly_changes(select_station(rows, "north")),
                             [(7, 3), (8, -2), (11, -3)])


if __name__ == "__main__":
    unittest.main()
