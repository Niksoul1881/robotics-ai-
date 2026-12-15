"""Локальная проверка. Запуск из терминала — python check.py."""
import csv
import math
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parent


def run_test(name, operation):
    try:
        if operation():
            print("[+] " + name)
            return True
        print("[-] " + name + " — результат отличается от ожидаемого")
    except Exception as error:
        print(f"[-] {name} — {type(error).__name__}: {error}")
    return False


def no_leak():
    a = forecast([80, 84, None, 92, 88, 96])
    b = forecast([80, 84, None, 120, 88, 96])
    return a[:4] == b[:4] and a[4] == 92 and b[4] == 120


def unchanged():
    data = [1, None, 0]
    before = data.copy()
    result = forecast(data)
    return data == before and result is not data


def mismatched():
    try:
        mae([3, 5], [2])
    except ValueError:
        return True
    return False


def sql_test(sample):
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE readings(station TEXT, ts TEXT, mw REAL)")
        db.executemany("INSERT INTO readings VALUES (?,?,?)", sample)
        db.execute("PRAGMA query_only=ON")
        sql = (ROOT / "duplicates.sql").read_text(encoding="utf-8-sig")
        actual = db.execute(sql).fetchall()
        from collections import Counter
        counts = Counter((s, t) for s, t, _ in sample)
        expected = sorted((s, t, n) for (s, t), n in counts.items() if n > 1)
        return actual == expected


def sample_csv():
    with (ROOT / "readings.csv").open(encoding="utf-8-sig") as file:
        return [(r["station"], r["ts"], float(r["mw"]) if r["mw"] else None)
                for r in csv.DictReader(file)]


if __name__ == "__main__":
    tests = []
    if sys.argv[1:] != ["sql"]:
        from grid import forecast, mae
        tests.extend([
            ("Прогноз до первого измерения", lambda: forecast([None, 5, 6]) == [None, None, 5]),
            ("Ноль и два пропуска", lambda: forecast([7, 0, None, None, 3]) == [None, 7, 0, 0, 0]),
            ("Пустая история", lambda: forecast([]) == []),
            ("Сохранность входных данных", unchanged),
            ("Независимость от будущего", no_leak),
            ("MAE по полным парам", lambda: math.isclose(mae([None, 0, 8, 3, 9], [2, 2, 5, None, 11]), 7/3)),
            ("Нет полных пар", lambda: mae([None, 2], [1, None]) is None and mae([], []) is None),
            ("Разная длина списков", mismatched),
        ])
    tests.extend([
        ("SQL на readings.csv", lambda: sql_test(sample_csv())),
        ("SQL на новых станциях", lambda: sql_test([("Z","01",0),("X","01",1),("Z","01",None),
                                             ("Z","01",2),("X","02",1),("X","02",1)])),
        ("SQL без дублей", lambda: sql_test([("A","01",1),("B","01",1),("A","02",1)])),
    ])
    passed = sum(run_test(name, test) for name, test in tests)
    print(f"Пройдено {passed} из {len(tests)}")
    sys.exit(int(passed != len(tests)))
