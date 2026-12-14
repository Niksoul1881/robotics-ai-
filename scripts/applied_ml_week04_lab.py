"""Build two views of the same forecast releases using standard Python and SQLite."""

import sqlite3

SCHEMA_AND_DATA = """
CREATE TABLE calendar (day INTEGER PRIMARY KEY, cutoff INTEGER NOT NULL);
CREATE TABLE active (sku TEXT PRIMARY KEY, first_day INTEGER, last_day INTEGER);
CREATE TABLE orders (
    id INTEGER PRIMARY KEY, day INTEGER, sku TEXT, seen INTEGER, units INTEGER
);
CREATE TABLE feed (
    day INTEGER, seen INTEGER, complete INTEGER CHECK (complete IN (0, 1)),
    PRIMARY KEY (day, seen)
);
CREATE TABLE prices (
    id INTEGER PRIMARY KEY, sku TEXT, effective_day INTEGER,
    known INTEGER, price INTEGER
);
CREATE TABLE stock (
    id INTEGER PRIMARY KEY, sku TEXT, measured INTEGER, known INTEGER, units INTEGER
);

INSERT INTO calendar VALUES (1,24),(2,48),(3,72);
INSERT INTO active VALUES ('A',1,3),('B',2,3);

INSERT INTO orders VALUES
    (1,1,'A',34,2),(2,1,'A',50,3),(3,2,'B',65,2),
    (4,3,'A',89,4),(5,3,'A',100,3),(6,3,'B',101,1);
INSERT INTO feed VALUES
    (1,46,0),(1,55,1),(2,70,0),(2,78,1),(3,88,0),(3,106,1);
INSERT INTO prices VALUES
    (1,'A',1,20,100),(2,'A',2,45,90),(3,'A',2,60,85);
INSERT INTO stock VALUES
    (1,'A',21,22,10),(2,'A',46,49,3),(3,'A',70,70,2),(4,'B',47,47,0);
"""

QUERY = """
WITH expected AS (
    SELECT a.sku, c.day, c.cutoff
    FROM active AS a
    JOIN calendar AS c ON c.day BETWEEN a.first_day AND a.last_day
),
price_rank AS (
    SELECT e.sku, e.day, p.id, p.price,
           ROW_NUMBER() OVER (
               PARTITION BY e.sku, e.day
               ORDER BY p.effective_day DESC, p.known DESC, p.id DESC
           ) AS rn
    FROM expected AS e LEFT JOIN prices AS p ON p.sku = e.sku
      AND p.effective_day <= e.day AND p.known <= e.cutoff
),
stock_rank AS (
    SELECT e.sku, e.day, s.id, s.measured, s.units,
           ROW_NUMBER() OVER (
               PARTITION BY e.sku, e.day
               ORDER BY s.measured DESC, s.known DESC, s.id DESC
           ) AS rn
    FROM expected AS e LEFT JOIN stock AS s ON s.sku = e.sku
      AND s.measured <= e.cutoff AND s.known <= e.cutoff
      AND s.measured <= s.known
),
daily AS (
    SELECT sku, day, SUM(units) AS observed
    FROM orders WHERE seen <= :report_hour
    GROUP BY sku, day
),
feed_rank AS (
    SELECT day, seen, complete,
           ROW_NUMBER() OVER (PARTITION BY day ORDER BY seen DESC) AS rn
    FROM feed WHERE seen <= :report_hour
)
SELECT e.sku, e.day, e.cutoff, p.id AS price_id, p.price,
       s.id AS stock_id, e.cutoff - s.measured AS stock_age, s.units AS raw_stock,
       CASE WHEN e.cutoff - s.measured <= :max_age THEN s.units END AS fresh_stock,
       d.observed,
       CASE WHEN f.seen IS NULL THEN 'no_feed'
            WHEN f.complete = 0 THEN 'pending'
            ELSE 'complete' END AS target_status,
       CASE WHEN f.complete = 1 THEN COALESCE(d.observed, 0) END AS target
FROM expected AS e
LEFT JOIN price_rank AS p ON e.sku = p.sku AND e.day = p.day AND p.rn = 1
LEFT JOIN stock_rank AS s ON e.sku = s.sku AND e.day = s.day AND s.rn = 1
LEFT JOIN daily AS d ON e.sku = d.sku AND e.day = d.day
LEFT JOIN feed_rank AS f ON e.day = f.day AND f.rn = 1
WHERE e.cutoff <= :report_hour
ORDER BY e.day, e.sku
"""

RELEASE_FIELDS = (
    "sku", "day", "cutoff", "price_id", "price",
    "stock_id", "stock_age", "raw_stock", "fresh_stock",
)
FEATURES = ("price", "fresh_stock")
PRINT_FIELDS = ("sku", "day", "price", "raw_stock", "fresh_stock",
                "observed", "target_status", "target")


def build(report_hour, max_age=4, extra_sql=""):
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    try:
        db.executescript(SCHEMA_AND_DATA)
        if extra_sql:
            db.executescript(extra_sql)
        return db.execute(
            QUERY, {"report_hour": report_hour, "max_age": max_age}
        ).fetchall()
    finally:
        db.close()


def values(rows, fields):
    return [tuple(row[field] for field in fields) for row in rows]


def predict(features):
    price = features["price"]
    stock = features["fresh_stock"]
    baseline = 3
    challenger = baseline + 2 if price is not None and price < 95 else baseline
    if stock is not None:
        challenger = min(challenger, stock)
    return baseline, challenger


def evaluate(rows):
    predictions = [
        predict({field: row[field] for field in FEATURES})
        for row in rows
    ]
    closed = [(row["target"], pair) for row, pair in zip(rows, predictions)
              if row["target"] is not None]
    count = len(closed)
    if not count:
        return 0, None, None
    baseline_mae = sum(abs(actual - baseline) for actual, (baseline, _) in closed) / count
    challenger_mae = sum(abs(actual - challenger) for actual, (_, challenger) in closed) / count
    return count, baseline_mae, challenger_mae


def main():
    early, late = build(90), build(110)
    expected_keys = [("A", 1), ("A", 2), ("B", 2), ("A", 3), ("B", 3)]
    assert values(early, ("sku", "day")) == expected_keys
    assert values(late, ("sku", "day")) == expected_keys
    assert values(early, RELEASE_FIELDS) == values(late, RELEASE_FIELDS)
    assert [r["target"] for r in early] == [5, 0, 2, None, None]
    assert [r["target"] for r in late] == [5, 0, 2, 7, 1]

    corrections = """
    INSERT INTO prices VALUES (4,'A',2,95,40);
    INSERT INTO stock VALUES (5,'A',70,95,8);
    """
    revised = build(110, extra_sql=corrections)
    assert values(late, PRINT_FIELDS) == values(revised, PRINT_FIELDS)
    assert values(late, RELEASE_FIELDS) == values(revised, RELEASE_FIELDS)

    print(", ".join(PRINT_FIELDS))
    for report_hour, rows in [(90, early), (110, late)]:
        print(f"Report {report_hour}")
        for row in values(rows, PRINT_FIELDS):
            print(row)
        print(f"Expected rows: {len(rows)}, known labels: {evaluate(rows)[0]}")

    print("Release features after late input revisions: unchanged")
    held_out = [row for row in late if row["day"] == 3]
    assert evaluate([row for row in early if row["day"] == 3]) == (0, None, None)
    count, baseline_mae, challenger_mae = evaluate(held_out)
    print(f"Held-out day 3: {count} labels, baseline MAE {baseline_mae:.2f}, challenger MAE {challenger_mae:.2f}")


if __name__ == "__main__":
    main()
