"""Compare availability and errors with an explicit seasonal-lag fallback."""

from collections import Counter
from datetime import timedelta
from statistics import mean

from applied_ml_forecast import (
    ASSORTMENT, START, expected_keys, indexed, synthetic_panel,
    weekly_reference, weekly_with_fallback,
)


def describe_errors(errors):
    mae = f"{mean(errors):.2f}" if errors else "undefined"
    return f"scored={len(errors)} sum AE={sum(errors)} MAE={mae}"


def main():
    first, last = START + timedelta(days=14), START + timedelta(days=20)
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
    assert (prediction, route, used, actual) == (17, "last_known", first - timedelta(days=1), 0)
    assert len(rows) == len({row[:2] for row in rows}) == 14
    assert weekly_with_fallback("A", first, {("A", removed): 0}) == (0, "weekly", removed)
    assert weekly_with_fallback("B", first, {("A", first - timedelta(days=1)): 99}) == (
        None, "no_history", None,
    )
    print(f"expected releases={len(rows)} known facts={sum(r[-1] is not None for r in rows)}")
    for name, col in [("weekly only", 2), ("with fallback", 3)]:
        available = sum(r[col] is not None for r in rows)
        errors = [abs(r[col] - r[-1]) for r in rows
                  if r[col] is not None and r[-1] is not None]
        print(f"{name}: forecasts={available} {describe_errors(errors)}")
    paired = [r for r in rows if r[2] is not None and r[3] is not None and r[-1] is not None]
    assert all(row[2] == row[3] for row in paired)
    print(f"common keys: {describe_errors([abs(r[2] - r[-1]) for r in paired])} for both")
    added = [abs(r[3] - r[-1]) for r in rows
             if r[2] is None and r[3] is not None and r[-1] is not None]
    routes = Counter(r[4] for r in rows)
    print(f"routes: weekly={routes['weekly']} last_known={routes['last_known']} "
          f"no_history={routes['no_history']}")
    print(f"added keys: {describe_errors(added)}")
    print(f"{sku} {day}: {route} from {used} forecast={prediction} actual={actual}")

    # Independent example: yesterday is unclosed, day -3 is a verified zero.
    recent = {
        ("A", first - timedelta(days=1)): None,
        ("A", first - timedelta(days=3)): 0,
        ("A", first - timedelta(days=4)): 4,
    }
    for limit in (2, 3):
        prediction, route, used = weekly_with_fallback("A", first, recent, max_age=limit)
        print(f"age check limit={limit}: {route} from {used} forecast={prediction}")


if __name__ == "__main__":
    main()
