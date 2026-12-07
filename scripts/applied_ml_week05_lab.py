"""Week 5 lab: build one row per release with point-in-time features."""

import sqlite3
from contextlib import closing

DATA = """
CREATE TABLE calendar (
    sku TEXT NOT NULL,
    day INTEGER NOT NULL,
    cutoff INTEGER NOT NULL,
    orders_complete INTEGER NOT NULL CHECK (orders_complete IN (0,1)),
    target INTEGER,
    PRIMARY KEY (sku, day)
);
INSERT INTO calendar VALUES
    ('A',1,10,1,3), ('A',2,20,1,0),
    ('A',3,30,0,NULL), ('A',4,40,1,5);

CREATE TABLE receipts (
    receipt_id INTEGER PRIMARY KEY,
    sku TEXT NOT NULL,
    order_id TEXT NOT NULL,
    version INTEGER NOT NULL,
    received INTEGER NOT NULL,
    units INTEGER NOT NULL CHECK (units >= 0)
);
INSERT INTO receipts VALUES
    (1,'A','X',1,7,3), (2,'A','X',1,8,3),
    (3,'A','X',2,25,0), (4,'A','Y',1,36,2);
"""

# Reject contradictions only if they were visible at a requested cutoff.
CONFLICTS = """
SELECT c.sku, c.day, r.order_id, r.version
FROM calendar AS c
JOIN receipts AS r ON c.sku = r.sku AND r.received <= c.cutoff
GROUP BY c.sku, c.day, r.order_id, r.version
HAVING MIN(r.units) <> MAX(r.units)
ORDER BY c.sku, c.day, r.order_id, r.version
LIMIT 1
"""

QUERY = """
WITH ranked AS (
    SELECT c.sku, c.day, r.units,
           ROW_NUMBER() OVER (
               PARTITION BY c.sku, c.day, r.order_id
               ORDER BY r.version DESC, r.receipt_id DESC
           ) AS rn
    FROM calendar AS c
    JOIN receipts AS r ON c.sku = r.sku AND r.received <= c.cutoff
),
totals AS (
    SELECT sku, day, SUM(units) AS units
    FROM ranked WHERE rn = 1
    GROUP BY sku, day
),
lags AS (
    SELECT sku, day, target, orders_complete,
           LAG(target) OVER (PARTITION BY sku ORDER BY day) AS yesterday
    FROM calendar
)
SELECT l.sku, l.day, l.yesterday, l.orders_complete,
       CASE WHEN l.orders_complete = 1 THEN COALESCE(t.units,0) END AS orders,
       l.target
FROM lags AS l LEFT JOIN totals AS t USING (sku, day)
ORDER BY l.sku, l.day
"""


def build(extra_sql=""):
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(DATA)
        if extra_sql:
            db.executescript(extra_sql)
        expected = db.execute(
            "SELECT sku, day FROM calendar ORDER BY sku, day"
        ).fetchall()
        for (sku_a, day_a), (sku_b, day_b) in zip(expected, expected[1:]):
            if sku_a == sku_b and day_b != day_a + 1:
                raise ValueError(f"Calendar gap after {(sku_a, day_a)}")
        conflict = db.execute(CONFLICTS).fetchone()
        if conflict:
            raise ValueError(f"Conflicting order version: {conflict}")
        rows = db.execute(QUERY).fetchall()
        if [row[:2] for row in rows] != expected:
            raise ValueError("Output keys differ from expected releases")
        return rows


def coverage(rows):
    return sum(row[4] is not None for row in rows), len(rows)


def main():
    rows = build()
    assert rows == [
        ("A", 1, None, 1, 3, 3),
        ("A", 2, 3, 1, 3, 0),
        ("A", 3, 0, 0, None, None),
        ("A", 4, None, 1, 2, 5),
    ]
    assert build("INSERT INTO receipts VALUES (5,'A','X',3,41,9);") == rows
    for sql, prefix in [
        ("INSERT INTO receipts VALUES (5,'A','X',1,19,9);", "Conflicting"),
        ("DELETE FROM calendar WHERE day=2;", "Calendar gap"),
    ]:
        try:
            build(sql)
        except ValueError as exc:
            assert str(exc).startswith(prefix)
        else:
            raise AssertionError(f"Expected failure: {prefix}")

    print("sku, day, yesterday, orders_complete, orders, target")
    for row in rows:
        print(row)
    for name, section in [("early", rows[:2]), ("late", rows[2:])]:
        known, total = coverage(section)
        print(f"{name} orders coverage: {known}/{total}")
    print("Late event, conflict and calendar checks: OK")


if __name__ == "__main__":
    main()
