"""Week 5 lab: audit release-time features and later evaluation data."""

import sqlite3
from contextlib import closing

DATA = """
CREATE TABLE active (
    sku TEXT PRIMARY KEY, first_day INTEGER NOT NULL, last_day INTEGER NOT NULL
);
CREATE TABLE calendar (
    sku TEXT NOT NULL, day INTEGER NOT NULL, cutoff INTEGER NOT NULL,
    PRIMARY KEY (sku, day)
);
CREATE TABLE sales (
    sku TEXT NOT NULL, day INTEGER NOT NULL, known INTEGER NOT NULL,
    units INTEGER NOT NULL CHECK (units >= 0),
    PRIMARY KEY (sku, day)
);
CREATE TABLE receipts (
    receipt_id INTEGER PRIMARY KEY,
    sku TEXT NOT NULL, order_id TEXT NOT NULL, version INTEGER NOT NULL,
    received INTEGER NOT NULL, units INTEGER NOT NULL CHECK (units >= 0)
);
CREATE TABLE journal_status (
    sku TEXT NOT NULL, day INTEGER NOT NULL, known INTEGER NOT NULL,
    complete INTEGER NOT NULL CHECK (complete IN (0, 1)),
    PRIMARY KEY (sku, day, known)
);

INSERT INTO active VALUES ('A',1,6),('B',3,6);
INSERT INTO calendar VALUES
    ('A',1,10),('A',2,20),('A',3,30),('A',4,40),('A',5,50),('A',6,60),
    ('B',3,30),('B',4,40),('B',5,50),('B',6,60);
INSERT INTO sales VALUES
    ('A',1,17,3),('A',2,28,0),('A',3,44,4),('A',4,47,5),
    ('A',5,59,7),('A',6,70,4),
    ('B',3,34,1),('B',4,49,2),('B',5,56,3),('B',6,72,5);
INSERT INTO receipts VALUES
    (1,'A','X',1,7,3),(2,'A','X',1,8,3),(3,'A','X',2,25,0),
    (4,'A','Y',1,36,2),(5,'A','Z',1,48,4),(6,'A','Y',2,52,0),
    (7,'B','W',1,34,1),(8,'B','J',1,55,3);
INSERT INTO journal_status VALUES
    ('A',1,9,1),('A',2,19,1),('A',3,29,0),('A',3,33,1),
    ('A',4,39,1),('A',5,49,1),('A',6,59,1),
    ('B',3,29,1),('B',5,49,0),('B',6,59,1);
"""

CONFLICTS = """
SELECT c.sku, c.day, r.order_id, r.version
FROM calendar AS c
JOIN receipts AS r ON c.sku = r.sku AND r.received <= c.cutoff
WHERE c.cutoff <= :report_hour
GROUP BY c.sku, c.day, r.order_id, r.version
HAVING MIN(r.units) <> MAX(r.units)
ORDER BY c.cutoff, c.sku, c.day, r.order_id, r.version
LIMIT 1
"""

QUERY = """
WITH releases AS (
    SELECT * FROM calendar WHERE cutoff <= :report_hour
),
versions AS (
    SELECT c.sku, c.day, r.order_id, r.version, MIN(r.units) AS units
    FROM releases AS c JOIN receipts AS r
      ON c.sku = r.sku AND r.received <= c.cutoff
    GROUP BY c.sku, c.day, r.order_id, r.version
),
ranked AS (
    SELECT *, ROW_NUMBER() OVER (
        PARTITION BY sku, day, order_id ORDER BY version DESC
    ) AS position
    FROM versions
),
totals AS (
    SELECT sku, day, SUM(units) AS observed_orders
    FROM ranked WHERE position = 1 GROUP BY sku, day
),
status_rank AS (
    SELECT c.sku, c.day, j.complete,
           ROW_NUMBER() OVER (PARTITION BY c.sku, c.day ORDER BY j.known DESC) AS position
    FROM releases AS c JOIN journal_status AS j
      ON c.sku = j.sku AND c.day = j.day AND j.known <= c.cutoff
)
SELECT c.sku, c.day, prev.units AS yesterday,
       CASE WHEN s.complete = 1 THEN 'complete'
            WHEN s.complete = 0 THEN 'incomplete'
            ELSE 'no_status' END AS order_status,
       COALESCE(t.observed_orders, 0) AS observed_orders,
       CASE WHEN s.complete = 1 THEN COALESCE(t.observed_orders, 0) END AS orders,
       actual.units AS target
FROM releases AS c
LEFT JOIN sales AS prev
  ON prev.sku = c.sku AND prev.day = c.day - 1 AND prev.known <= c.cutoff
LEFT JOIN totals AS t ON t.sku = c.sku AND t.day = c.day
LEFT JOIN status_rank AS s ON s.sku = c.sku AND s.day = c.day AND s.position = 1
LEFT JOIN sales AS actual
  ON actual.sku = c.sku AND actual.day = c.day AND actual.known <= :report_hour
ORDER BY c.day, c.sku
"""

INPUT_FIELDS = ("sku", "day", "yesterday", "order_status", "observed_orders", "orders")


def build(report_hour, extra_sql=""):
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        db.executescript(DATA)
        if extra_sql:
            db.executescript(extra_sql)

        expected = {
            (sku, day) for sku, first, last in db.execute("SELECT * FROM active")
            for day in range(first, last + 1)
        }
        calendar = set(key_tuples(db.execute("SELECT sku, day FROM calendar")))
        if calendar != expected:
            raise ValueError(f"Calendar mismatch: missing {sorted(expected - calendar)}, extra {sorted(calendar - expected)}")

        bindings = {"report_hour": report_hour}
        conflict = db.execute(CONFLICTS, bindings).fetchone()
        if conflict:
            raise ValueError(f"Conflicting order version: {tuple(conflict)}")

        rows = db.execute(QUERY, bindings).fetchall()
        expected_releases = key_tuples(db.execute("""
            SELECT sku, day FROM calendar WHERE cutoff <= :report_hour ORDER BY day, sku
        """, bindings))
        if key_tuples(rows) != expected_releases:
            raise ValueError("Output keys differ from expected releases")
        return rows


def key_tuples(rows):
    return [(row[0], row[1]) for row in rows]


def inputs(rows):
    return [tuple(row[field] for field in INPUT_FIELDS) for row in rows]


def coverage(rows):
    return len(rows), sum(row["orders"] is not None for row in rows), sum(row["target"] is not None for row in rows)


def predict(yesterday, orders):
    if orders is not None:
        return orders
    return 3 if yesterday is None else yesterday


def score(rows):
    evaluated = [row for row in rows if row["day"] >= 5 and row["target"] is not None]
    count = len(evaluated)
    if not count:
        return 0, None, None
    base_error = sum(abs(row["target"] - 3) for row in evaluated)
    candidate_error = sum(
        abs(row["target"] - predict(row["yesterday"], row["orders"])) for row in evaluated
    )
    return count, base_error / count, candidate_error / count


def main():
    early, late = build(65), build(75)
    assert inputs(early) == inputs(late)
    assert coverage(early) == (10, 7, 8)
    assert coverage(late) == (10, 7, 10)
    assert score(early) == (2, 2.0, 1.0)
    assert score(late) == (4, 1.75, 0.75)

    by_key = {(r["sku"], r["day"]): tuple(r) for r in late}
    assert by_key["A", 3] == ("A", 3, 0, "incomplete", 0, None, 4)
    assert by_key["A", 4] == ("A", 4, None, "complete", 2, 2, 5)
    assert by_key["B", 3] == ("B", 3, None, "complete", 0, 0, 1)
    assert by_key["B", 4] == ("B", 4, 1, "no_status", 1, None, 2)

    mutated = build(75, """
        INSERT INTO receipts VALUES (9,'A','X',1,20,3),(10,'A','X',3,61,9);
    """)
    assert [tuple(row) for row in mutated] == [tuple(row) for row in late]

    failures = [
        ("DELETE FROM calendar WHERE sku='A' AND day=1;", "Calendar mismatch"),
        ("DELETE FROM calendar WHERE sku='A' AND day=3;", "Calendar mismatch"),
        ("INSERT INTO calendar VALUES ('B',2,20);", "Calendar mismatch"),
        ("INSERT INTO receipts VALUES (9,'A','X',1,19,9);", "Conflicting order version"),
    ]
    for mutation, prefix in failures:
        try:
            build(75, mutation)
        except ValueError as exc:
            assert str(exc).startswith(prefix)
        else:
            raise AssertionError(f"Expected failure: {prefix}")

    print("sku, day, yesterday, order_status, observed_orders, orders, target")
    for row in late:
        print(tuple(row))
    for report, rows in [(65, early), (75, late)]:
        releases, orders, targets = coverage(rows)
        print(f"Report {report}: releases {releases}, known orders {orders}/{releases}, targets {targets}/{releases}")
        count, base, candidate = score(rows)
        print(f"Days 5–6: {count} targets, base MAE {base:.2f}, candidate MAE {candidate:.2f}")
    print("Original releases unchanged; duplicates, late events, conflicts and calendar tested.")


if __name__ == "__main__":
    main()
