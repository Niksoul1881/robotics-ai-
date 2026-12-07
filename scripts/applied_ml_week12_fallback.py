"""Compare availability and errors with an explicit seasonal-lag fallback."""

from datetime import timedelta
from statistics import mean

from applied_ml_forecast import (
    ASSORTMENT, START, expected_keys, indexed, synthetic_panel,
    weekly_reference, weekly_with_fallback,
)


def main():
    first, last = START+timedelta(days=14), START+timedelta(days=20)
    removed = first - timedelta(days=7)
    source = indexed([row for row in synthetic_panel()
                      if (row.sku, row.day) != ("A", removed)])
    rows = []
    for sku, day in expected_keys(ASSORTMENT, first, last):
        before = {key: value for key, value in source.items() if key[1] < day}
        weekly = weekly_reference(sku, day, day, before)
        fallback, route, used = weekly_with_fallback(sku, day, before)
        rows.append((sku, day, weekly, fallback, route, used, source.get((sku, day))))

    sku, day, _, prediction, route, used, actual = rows[0]
    assert (prediction, route, actual) == (17, "last_known", 0)
    assert weekly_with_fallback("A", first, {("A", removed): 0})[0] == 0
    assert weekly_with_fallback("B", first, {("A", first): 99}) == (None, "no_history", None)
    print(f"expected releases={len(rows)} known facts={sum(r[-1] is not None for r in rows)}")
    for name, col in [("weekly only", 2), ("with fallback", 3)]:
        available = sum(r[col] is not None for r in rows)
        err = [abs(r[col]-r[-1]) for r in rows
               if r[col] is not None and r[-1] is not None]
        print(f"{name}: forecasts={available} scored={len(err)} MAE={mean(err):.2f}")
    paired = [r for r in rows if r[2] is not None and r[3] is not None and r[-1] is not None]
    print(f"common days={len(paired)} MAE={mean(abs(r[2]-r[-1]) for r in paired):.2f},"
          f"{mean(abs(r[3]-r[-1]) for r in paired):.2f}")
    print(f"{sku} {day}: {route} from {used} forecast={prediction} actual={actual}")


if __name__ == "__main__":
    main()
