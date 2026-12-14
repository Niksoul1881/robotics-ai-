"""Course capstone: recover release-time inputs and score fixed forecast windows."""

from contextlib import closing
from fractions import Fraction
import sqlite3

SCHEMA = """
CREATE TABLE calendar (
    sku TEXT NOT NULL, day INTEGER NOT NULL, cutoff INTEGER NOT NULL,
    PRIMARY KEY (sku, day)
);
CREATE TABLE sales (
    sku TEXT NOT NULL, day INTEGER NOT NULL, known INTEGER NOT NULL,
    units INTEGER NOT NULL, PRIMARY KEY (sku, day)
);
CREATE TABLE prices (
    id INTEGER PRIMARY KEY, sku TEXT NOT NULL, effective INTEGER NOT NULL,
    published INTEGER NOT NULL, price INTEGER NOT NULL
);
CREATE TABLE stock (
    id INTEGER PRIMARY KEY, sku TEXT NOT NULL, measured INTEGER NOT NULL,
    published INTEGER NOT NULL, units INTEGER NOT NULL
);
CREATE TABLE orders (
    id INTEGER PRIMARY KEY, sku TEXT NOT NULL, day INTEGER NOT NULL,
    order_id TEXT NOT NULL, version INTEGER NOT NULL, received INTEGER NOT NULL,
    units INTEGER NOT NULL CHECK (units >= 0)
);
CREATE TABLE order_feed (
    sku TEXT NOT NULL, day INTEGER NOT NULL, known INTEGER NOT NULL,
    complete INTEGER NOT NULL CHECK (complete IN (0,1)),
    PRIMARY KEY (sku, day, known)
);

INSERT INTO calendar VALUES
 ('A',1,10),('A',2,20),('A',3,30),('A',4,40),
 ('A',5,50),('A',6,60),('A',7,70),('A',8,80);
INSERT INTO sales VALUES
 ('A',1,18,4),('A',2,28,6),('A',3,38,5),('A',4,48,5),
 ('A',5,58,8),('A',6,73,10),('A',7,95,12),('A',8,90,10);
INSERT INTO prices VALUES
 (1,'A',1,1,100),(2,'A',5,45,90),(3,'A',5,55,85);
INSERT INTO stock VALUES
 (1,'A',39,40,20),(2,'A',49,50,15),(3,'A',59,61,12),
 (4,'A',79,80,11),(5,'A',65,58,99);
INSERT INTO orders VALUES
 (1,'A',5,'X',1,46,8),(2,'A',5,'X',1,47,8),(3,'A',5,'X',2,51,0),
 (4,'A',6,'Y',1,56,8),(5,'A',7,'Z',1,66,9),(6,'A',8,'W',1,76,10);
INSERT INTO order_feed VALUES
 ('A',5,49,1),('A',6,59,1),('A',7,69,1),('A',8,79,0),('A',8,82,1);
"""

VISIBLE = """
SELECT c.sku, c.day, o.order_id, o.version, o.units
FROM calendar AS c
JOIN orders AS o
  ON o.sku=c.sku AND o.day=c.day AND o.received <= c.cutoff
WHERE c.cutoff <= :report_hour
"""

QUERY = """
WITH visible AS ({visible}),
versions AS (
    SELECT sku, day, order_id, version, MIN(units) AS units
    FROM visible GROUP BY sku, day, order_id, version
),
ranked AS (
    SELECT *, ROW_NUMBER() OVER (
        PARTITION BY sku, day, order_id ORDER BY version DESC
    ) AS position
    FROM versions
),
totals AS (
    SELECT sku, day, SUM(units) AS observed
    FROM ranked WHERE position=1 GROUP BY sku, day
),
chosen AS (
    SELECT c.*,
        (SELECT p.id FROM prices AS p
         WHERE p.sku=c.sku AND p.effective <= c.day AND p.published <= c.cutoff
         ORDER BY p.effective DESC, p.published DESC, p.id DESC LIMIT 1) AS price_id,
        (SELECT s.id FROM stock AS s
         WHERE s.sku=c.sku AND s.measured <= c.cutoff
           AND s.measured <= s.published AND s.published <= c.cutoff
         ORDER BY s.measured DESC, s.published DESC, s.id DESC LIMIT 1) AS stock_id,
        (SELECT f.complete FROM order_feed AS f
         WHERE f.sku=c.sku AND f.day=c.day AND f.known <= c.cutoff
         ORDER BY f.known DESC LIMIT 1) AS complete
    FROM calendar AS c WHERE c.cutoff <= :report_hour
)
SELECT c.sku, c.day, c.cutoff, c.price_id, p.price, c.stock_id,
       c.cutoff-s.measured AS stock_age, s.units AS raw_stock,
       CASE WHEN c.cutoff-s.measured <= :max_age THEN s.units END AS fresh_stock,
       c.complete, COALESCE(t.observed,0) AS observed_orders,
       CASE WHEN c.complete=1 THEN COALESCE(t.observed,0) END AS open_orders,
       actual.units AS target
FROM chosen AS c
LEFT JOIN prices AS p ON p.id=c.price_id
LEFT JOIN stock AS s ON s.id=c.stock_id
LEFT JOIN totals AS t ON t.sku=c.sku AND t.day=c.day
LEFT JOIN sales AS actual
  ON actual.sku=c.sku AND actual.day=c.day AND actual.known <= :report_hour
ORDER BY c.sku, c.day
""".format(visible=VISIBLE)

WINDOWS = {5: (5, 6), 7: (7, 8)}
PRINT_FIELDS = ("sku", "day", "price", "stock_age", "fresh_stock", "observed_orders", "open_orders", "target")
FEATURE_FIELDS = (
    "sku", "day", "cutoff", "price_id", "price", "stock_id", "stock_age",
    "raw_stock", "fresh_stock", "complete", "observed_orders", "open_orders",
)


def values(rows, fields):
    return [tuple(row[field] for field in fields) for row in rows]


def build(report_hour, max_age=12, extra_sql=""):
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        db.executescript(SCHEMA)
        if extra_sql:
            db.executescript(extra_sql)
        calendar = [tuple(row) for row in db.execute("SELECT sku, day, cutoff FROM calendar ORDER BY sku, day")]
        expected = [("A", day, day * 10) for day in range(1, 9)]
        if calendar != expected:
            raise ValueError("Missing or repeated release key, or changed cutoff")

        params = {"report_hour": report_hour, "max_age": max_age}
        conflicts = db.execute(f"""
            SELECT sku,day,order_id,version FROM ({VISIBLE})
            GROUP BY sku,day,order_id,version HAVING MIN(units) <> MAX(units)
        """, params).fetchall()
        if conflicts:
            raise ValueError(f"Conflicting order versions: {[tuple(row) for row in conflicts]}")
        rows = db.execute(QUERY, params).fetchall()
        if values(rows, ("sku", "day", "cutoff")) != [row for row in expected if row[2] <= report_hour]:
            raise ValueError("Output keys differ from expected releases")

        baselines = {}
        for origin in WINDOWS:
            if origin * 10 > report_hour:
                continue
            total, count = db.execute("""
                SELECT SUM(units), COUNT(*) FROM sales
                WHERE sku='A' AND day < ? AND known <= ?
            """, (origin, origin * 10)).fetchone()
            if not count:
                raise ValueError(f"No available history at origin {origin}")
            baselines[origin] = Fraction(total, count)
        return rows, baselines


def predict(rows, baselines):
    predictions = {}
    for origin, target_days in WINDOWS.items():
        if origin not in baselines:
            continue
        baseline = baselines[origin]
        for row in rows:
            if row["day"] in target_days:
                orders = row["open_orders"]
                orders_or_baseline = baseline if orders is None else Fraction(orders)
                predictions[row["sku"], row["day"]] = (origin, baseline, orders_or_baseline)
    return predictions


def score(rows, predictions, origin=None):
    errors = []
    for row in rows:
        key = row["sku"], row["day"]
        if key not in predictions or row["target"] is None:
            continue
        release, baseline, candidate = predictions[key]
        if origin is None or release == origin:
            errors.append((abs(row["target"] - baseline), abs(row["target"] - candidate)))
    count = len(errors)
    if not count:
        return 0, None, None
    return count, sum(e[0] for e in errors) / count, sum(e[1] for e in errors) / count


def main():
    early, early_bases = build(91)
    late, late_bases = build(96)
    predictions = predict(early, early_bases)
    assert early_bases == late_bases == {5: Fraction(5), 7: Fraction(28, 5)}
    assert predictions == predict(late, late_bases)
    assert values(early, FEATURE_FIELDS) == values(late, FEATURE_FIELDS)
    assert score(early, predictions) == (3, Fraction(62, 15), Fraction(32, 15))
    assert score(late, predictions) == (4, Fraction(47, 10), Fraction(47, 20))

    mutated, mutated_bases = build(96, extra_sql="""
        INSERT INTO prices VALUES (4,'A',5,81,1);
        INSERT INTO stock VALUES (6,'A',79,81,2);
        INSERT INTO orders VALUES (7,'A',5,'X',1,50,8),(8,'A',8,'W',2,81,0);
    """)
    assert values(mutated, FEATURE_FIELDS) == values(late, FEATURE_FIELDS)
    assert predict(mutated, mutated_bases) == predictions
    for sql, prefix in [
        ("DELETE FROM calendar WHERE day=8;", "Missing"),
        ("UPDATE calendar SET cutoff=61 WHERE day=6;", "Missing"),
        ("INSERT INTO orders VALUES (7,'A',5,'X',1,47,99);", "Conflicting"),
    ]:
        try:
            build(96, extra_sql=sql)
        except ValueError as exc:
            assert str(exc).startswith(prefix)
        else:
            raise AssertionError(f"Expected failure: {prefix}")

    print(", ".join(PRINT_FIELDS))
    for row in values([row for row in late if row["day"] >= 5], PRINT_FIELDS):
        print(row)
    for origin, base in late_bases.items():
        print(f"Origin {origin}: frozen baseline {float(base):.2f}")
    for report, rows in [(91, early), (96, late)]:
        future = [row for row in rows if row["day"] >= 5]
        available_orders = sum(row["open_orders"] is not None for row in future)
        print(f"Report {report}: usable orders {available_orders}/{len(future)}")
        for label, origin in [("days 5–6", 5), ("days 7–8", 7), ("all held-out", None)]:
            count, base, candidate = score(future, predictions, origin)
            print(f"  {label}: {count} targets, base MAE {float(base):.2f}, orders MAE {float(candidate):.2f}")
    print("Release inputs unchanged; late edits, duplicates, keys and conflicts tested.")


if __name__ == "__main__":
    main()
