"""Week 4 lab: build a point-in-time sales table in SQLite."""
import sqlite3

SCHEMA_AND_DATA = """
CREATE TABLE calendar (day INTEGER PRIMARY KEY, cutoff INTEGER NOT NULL);
CREATE TABLE active (sku TEXT PRIMARY KEY, first_day INTEGER, last_day INTEGER);
CREATE TABLE orders (id INTEGER PRIMARY KEY, day INTEGER, sku TEXT, units INTEGER);
CREATE TABLE feed (day INTEGER PRIMARY KEY, complete INTEGER);
CREATE TABLE prices (id INTEGER PRIMARY KEY, sku TEXT, effective_day INTEGER,
                     known_hour INTEGER, price INTEGER);
CREATE TABLE stock (id INTEGER PRIMARY KEY, sku TEXT, measured INTEGER,
                    known_hour INTEGER, units INTEGER);
INSERT INTO calendar VALUES (1, 24), (2, 48), (3, 72);
INSERT INTO active VALUES ('A', 1, 3), ('B', 2, 3);
INSERT INTO orders VALUES (1,1,'A',2),(2,1,'A',3),(3,3,'A',4),(4,2,'B',2);
INSERT INTO feed VALUES (1,1),(2,1),(3,0);
INSERT INTO prices VALUES (1,'A',1,20,100),(2,'A',2,45,90),(3,'A',2,60,85);
INSERT INTO stock VALUES
 (1,'A',21,22,10),(2,'A',46,49,3),(3,'A',70,70,2),(4,'B',47,47,0);
"""

QUERY = """
WITH expected AS (
    SELECT a.sku, c.day, c.cutoff
    FROM active AS a JOIN calendar AS c ON c.day BETWEEN a.first_day AND a.last_day
),
daily AS (
    SELECT sku, day, SUM(units) AS observed
    FROM orders GROUP BY sku, day
),
price_rank AS (
    SELECT e.sku, e.day, p.price,
           ROW_NUMBER() OVER (
              PARTITION BY e.sku, e.day
              ORDER BY p.effective_day DESC, p.known_hour DESC, p.id DESC
           ) AS rn
    FROM expected AS e LEFT JOIN prices AS p ON p.sku = e.sku
       AND p.effective_day <= e.day AND p.known_hour <= e.cutoff
),
stock_rank AS (
    SELECT e.sku, e.day, s.measured, s.units,
           ROW_NUMBER() OVER (
              PARTITION BY e.sku, e.day
              ORDER BY s.measured DESC, s.known_hour DESC, s.id DESC
           ) AS rn
    FROM expected AS e LEFT JOIN stock AS s ON s.sku = e.sku
       AND s.measured <= e.cutoff AND s.known_hour <= e.cutoff
)
SELECT e.sku, e.day, p.price,
       CASE WHEN e.cutoff - s.measured <= 4 THEN s.units END AS fresh_stock,
       d.observed,
       CASE WHEN f.complete = 1 THEN COALESCE(d.observed, 0) END AS target
FROM expected AS e
LEFT JOIN price_rank AS p ON e.sku = p.sku AND e.day = p.day AND p.rn = 1
LEFT JOIN stock_rank AS s ON e.sku = s.sku AND e.day = s.day AND s.rn = 1
LEFT JOIN daily AS d ON e.sku = d.sku AND e.day = d.day
LEFT JOIN feed AS f ON e.day = f.day
ORDER BY e.sku, e.day
"""

def build(extra_sql=""):
    db = sqlite3.connect(":memory:")
    try:
        db.executescript(SCHEMA_AND_DATA)
        if extra_sql:
            db.executescript(extra_sql)
        return db.execute(QUERY).fetchall()
    finally:
        db.close()

def main():
    rows = build()
    assert len(rows) == len({row[:2] for row in rows}) == 5
    lookup = {row[:2]: row[2:] for row in rows}
    assert lookup["A", 2] == (90, None, None, 0)
    assert lookup["B", 2] == (None, 0, 2, 2)
    assert lookup["A", 3] == (85, 2, 4, None)

    # A revision published after every cutoff must not rewrite earlier features.
    later = build("INSERT INTO prices VALUES (4,'A',1,80,40);")
    assert rows == later

    print("sku, day, price, fresh_stock, observed, target")
    for row in rows:
        print(row)
    print(f"Expected rows: {len(rows)}, known labels: {sum(row[-1] is not None for row in rows)}")
    print("Late revision check: OK")

if __name__ == "__main__":
    main()
