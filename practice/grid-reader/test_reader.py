import unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from reader import parse_hour, parse_mw, load_series


class Power(unittest.TestCase):
    def test_numeric(self):
        self.assertEqual(parse_mw(" 2.75 "), 2.75)
        self.assertEqual(parse_mw("0"), 0)

    def test_invalid(self):
        for x in ("", " ", "nan", "-inf", "inf", "-1", "3,5"):
            with self.subTest(x=x), self.assertRaises(ValueError):
                parse_mw(x)


class Clock(unittest.TestCase):
    def test_offset(self):
        expected = datetime(2023, 12, 31, 23, tzinfo=timezone.utc)
        self.assertEqual(parse_hour("2024-01-01T02:00+03:00"), expected)
        self.assertIs(parse_hour("2024-01-01T02:00+03:00").tzinfo, timezone.utc)

    def test_fractional_zone(self):
        self.assertEqual(parse_hour("2024-01-01T05:30+05:30"), parse_hour("2024-01-01T00:00Z"))

    def test_invalid(self):
        for x in ("2024-01-01T00:00", "2024-01-01T00:01Z", "2024-01-01T00:00:01Z",
                  "2024-01-01T00:00:00.001Z", "2024-01-01T05:00+05:30", "bad"):
            with self.subTest(x=x), self.assertRaises(ValueError):
                parse_hour(x)


class Series(unittest.TestCase):
    start = "2024-01-01T00:00Z"
    first = "A,2024-01-01T00:00Z,0"
    second = "A,2024-01-01T01:00Z,5"

    def read(self, *rows, count=2):
        with TemporaryDirectory(dir=Path(__file__).parent) as d:
            f = Path(d) / "data.csv"
            f.write_text("station,ts,mw\n" + "\n".join(rows), encoding="utf-8-sig")
            return load_series(f, "A", self.start, count)

    def test_order_and_station(self):
        self.assertEqual(self.read(self.second, "B,bad,no", self.first), [0, 5])

    def test_window(self):
        self.assertEqual(self.read("A,2023-12-31T23:00Z,4", self.first, self.second,
                                   "A,2024-01-01T02:00Z,broken"), [0, 5])

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            self.read(self.first, self.second, "A,2024-01-01T04:00+03:00,9")

    def test_identical_repeat(self):
        with self.assertRaises(ValueError):
            self.read(self.first, self.first, self.second)

    def test_missing(self):
        for rows in [(self.first,), (self.second,), (), (self.first, "A,2024-01-01T02:00Z,9")]:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                self.read(*rows)

    def test_invalid_value(self):
        with self.assertRaises(ValueError):
            self.read(self.first, "A,2024-01-01T01:00Z,nan")

    def test_invalid_time(self):
        with self.assertRaises(ValueError):
            self.read(self.first, self.second, "A,bad,7")

    def test_actual_file(self):
        result = load_series(Path(__file__).with_name("meters.csv"), "RIVER", self.start, 12)
        self.assertEqual(result, [80, 84, 88, 92, 96, 92, 88, 84, 86, 94, 100, 98])


if __name__ == "__main__":
    unittest.main()
