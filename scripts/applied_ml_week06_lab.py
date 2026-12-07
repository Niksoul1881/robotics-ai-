"""Capstone for SQL and statistics: build release rows and score two rules."""

from contextlib import closing
import sqlite3

SCHEMA = """
CREATE TABLE calendar (
    sku TEXT NOT NULL, day INTEGER NOT NULL, cutoff INTEGER NOT NULL,
    complete INTEGER NOT NULL CHECK(complete IN (0,1)), target INTEGER,
    PRIMARY KEY (sku, day)
);
INSERT INTO calendar VALUES
 ('A',1,10,1,4), ('A',2,20,1,6), ('A',3,30,1,5), ('A',4,40,1,5),
 ('A',5,50,1,8), ('A',6,60,1,10), ('A',7,70,1,NULL), ('A',8,80,0,10);

CREATE TABLE prices (
    id INTEGER PRIMARY KEY, sku TEXT NOT NULL, effective INTEGER NOT NULL,
    published INTEGER NOT NULL, price INTEGER NOT NULL
);
INSERT INTO prices VALUES
 (1,'A',1,1,100), (2,'A',5,45,90), (3,'A',5,55,85);

CREATE TABLE stock (
    id INTEGER PRIMARY KEY, sku TEXT NOT NULL, measured INTEGER NOT NULL,
    published INTEGER NOT NULL, units INTEGER NOT NULL
);
INSERT INTO stock VALUES
 (1,'A',39,40,20), (2,'A',49,50,15), (3,'A',59,61,12), (4,'A',79,80,11);

CREATE TABLE orders (
    id INTEGER PRIMARY KEY, sku TEXT NOT NULL, day INTEGER NOT NULL,
    order_id TEXT NOT NULL, version INTEGER NOT NULL, received INTEGER NOT NULL,
    units INTEGER NOT NULL CHECK(units >= 0)
);
INSERT INTO orders VALUES
 (1,'A',5,'X',1,46,8), (2,'A',5,'X',1,47,8), (3,'A',5,'X',2,51,0),
 (4,'A',6,'Y',1,56,8), (5,'A',7,'Z',1,66,9), (6,'A',8,'W',1,76,10);
"""

VISIBLE = """
SELECT c.sku,c.day,o.order_id,o.version,o.id,o.units
FROM calendar AS c
JOIN orders AS o
  ON o.sku=c.sku AND o.day=c.day AND o.received <= c.cutoff
"""

QUERY = """
WITH visible AS ({visible}),
ranked AS (
  SELECT *, ROW_NUMBER() OVER (
    PARTITION BY sku,day,order_id ORDER BY version DESC,id DESC
  ) AS rn
  FROM visible
),
totals AS (
  SELECT sku,day,SUM(units) AS units FROM ranked
  WHERE rn=1 GROUP BY sku,day
)
SELECT c.sku,c.day,
  (SELECT p.price FROM prices AS p
   WHERE p.sku=c.sku AND p.effective <= c.day AND p.published <= c.cutoff
   ORDER BY p.effective DESC,p.published DESC,p.id DESC LIMIT 1) AS price,
  (SELECT s.units FROM stock AS s
   WHERE s.sku=c.sku AND s.published <= c.cutoff
     AND s.measured BETWEEN c.cutoff-12 AND c.cutoff
   ORDER BY s.measured DESC,s.published DESC,s.id DESC LIMIT 1) AS stock,
  CASE WHEN c.complete=1 THEN COALESCE(t.units,0) END AS orders,
  c.target
FROM calendar AS c LEFT JOIN totals AS t USING (sku,day)
ORDER BY c.sku,c.day
""".format(visible=VISIBLE)


def build(extra_sql=""):
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(SCHEMA)
        if extra_sql:
            db.executescript(extra_sql)
        conflicts = db.execute(f"""
            SELECT sku,day,order_id,version FROM ({VISIBLE})
            GROUP BY sku,day,order_id,version HAVING MIN(units) <> MAX(units)
        """).fetchall()
        if conflicts:
            raise ValueError(f"Conflicting order versions: {conflicts}")
        rows = db.execute(QUERY).fetchall()
    # Independent contract for this lab, not inferred from the rows we produced.
    expected = [("A", day) for day in range(1, 9)]
    if [row[:2] for row in rows] != expected:
        raise ValueError("Missing or repeated release key")
    return rows


def main():
    rows = build()
    assert build("INSERT INTO prices VALUES (4,'A',5,81,1);") == rows
    assert rows[4][2:] == (90, 15, 8, 8)
    assert rows[5][2:] == (85, 15, 8, 10)
    assert rows[6][2:] == (85, 12, 9, None)
    for sql, prefix in [
        ("DELETE FROM calendar WHERE day=8;", "Missing"),
        ("INSERT INTO orders VALUES (7,'A',5,'X',1,47,99);", "Conflicting"),
    ]:
        try:
            build(sql)
        except ValueError as exc:
            assert str(exc).startswith(prefix)
        else:
            raise AssertionError(f"Expected failure: {prefix}")

    history, future = rows[:4], rows[4:]
    known = [row[-1] for row in history if row[-1] is not None]
    baseline = sum(known) / len(known)
    print("sku, day, price, fresh_stock, open_orders, target")
    for row in future:
        print(row)
    for name, column in [("price", 2), ("stock", 3), ("orders", 4), ("target", 5)]:
        print(f"{name} coverage: {sum(row[column] is not None for row in future)}/{len(future)}")
    errors = [[], []]
    for _, _, _, _, orders, target in future:
        prediction = baseline if orders is None else orders
        if target is not None:
            errors[0].append(abs(target - baseline))
            errors[1].append(abs(target - prediction))
    for label, series in zip(("baseline", "orders with fallback"), errors):
        print(f"{label} MAE: {sum(series) / len(series):.2f} on {len(series)} days")
    print("Late price, key and conflicting version checks: OK")


if __name__ == "__main__":
    main()
