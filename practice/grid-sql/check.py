"""Run one student query against the file and small independent fixtures."""
import csv
from datetime import datetime, timedelta
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parent


def read_file():
    with (ROOT / "readings.csv").open(encoding="utf-8-sig", newline="") as stream:
        return [(r["ts"], float(r["mw"]) if r["mw"] else None) for r in csv.DictReader(stream)]


def query(calendar, readings, sql):
    db = sqlite3.connect(":memory:")
    try:
        db.executescript("CREATE TABLE hours(ts TEXT PRIMARY KEY); CREATE TABLE readings(ts TEXT, mw REAL);")
        db.executemany("INSERT INTO hours VALUES (?)", [(t,) for t in calendar])
        db.executemany("INSERT INTO readings VALUES (?, ?)", readings)
        db.execute("PRAGMA query_only=ON")
        cursor = db.execute(sql)
        if [x[0] for x in cursor.description] != ["ts", "n_rows", "n_values"]:
            raise ValueError("Нужны столбцы ts, n_rows, n_values по порядку")
        return cursor.fetchall()
    finally:
        db.close()


def cases():
    hours = [(datetime(2024, 1, 1) + timedelta(hours=i)).strftime("%Y-%m-%dT%H:00Z")
             for i in range(1344)]
    a, b, c = hours[:3]
    yield "ноль допустим", [a], [(a, 0)], []
    yield "пустая таблица", [a], [], [(a, 0, 0)]
    yield "нет числа", [a], [(a, None)], [(a, 1, 0)]
    yield "полный повтор", [b], [(b, 7), (b, 7)], [(b, 2, 2)]
    yield "разные записи", [b], [(b, 7), (b, None)], [(b, 2, 1)]
    yield "края и порядок", [c, b, a], [(b, 2), (hours[3], 8)], [(a, 0, 0), (c, 0, 0)]
    yield "восемь недель", hours, read_file(), [(hours[61], 2, 2), (hours[98], 0, 0), (hours[194], 1, 0)]


if __name__ == "__main__":
    sql = (ROOT / "audit.sql").read_text(encoding="utf-8-sig")
    passed = 0
    for name, hours, rows, expected in cases():
        result = query(hours, rows, sql)
        if expected == result:
            print("OK", name)
            passed += 1
        else:
            print("FAIL", name, "получено", result[:4], "строк", len(result))
        if name == "восемь недель":
            print("вход", len(rows), "строк,", len(set(t for t, _ in rows)), "разных часов")
    print(f"{passed}/7")
    raise SystemExit(int(passed != 7))
