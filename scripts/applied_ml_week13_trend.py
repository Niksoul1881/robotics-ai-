"""Compare repeat-last-week with a same-weekday trend correction."""

from dataclasses import replace
from datetime import timedelta
from statistics import mean, median

from applied_ml_forecast import START, expected_keys, indexed, synthetic_panel, weekly_with_fallback


def weekly_drift(sku, release_day, history):
    differences = []
    for age in range(1, 8):
        recent = history.get((sku, release_day-timedelta(days=age)))
        previous = history.get((sku, release_day-timedelta(days=age+7)))
        if recent is not None and previous is not None:
            differences.append(recent-previous)
    return median(differences) if len(differences) >= 3 else None


def main():
    first, last = START+timedelta(days=28), START+timedelta(days=34)
    source = [replace(row, sold=row.sold+4) if (row.sku, row.day) == ("B",last)
              else row for row in synthetic_panel(days=35)]
    history = indexed(source)
    assortment = {sku: (START,last) for sku in ("A","B")}
    results = []
    for sku, day in expected_keys(assortment, first, last):
        base, route, _ = weekly_with_fallback(sku, day, history)
        change = weekly_drift(sku, day, history)
        adjusted = max(0,base+change) if route == "weekly" and change is not None else base
        results.append((sku,day,base,change,adjusted,history.get((sku,day))))
    common = [r for r in results if all(r[i] is not None for i in (2,4,5))]
    assert len(common) == 14
    print(f"common releases={len(common)}")
    for name, col in [("weekly",2),("with trend",4)]:
        print(f"{name} MAE={mean(abs(r[col]-r[-1]) for r in common):.2f}")
    for sku, day, base, change, adjusted, actual in (results[0],results[-1]):
        print(f"{sku} {day}: weekly={base} drift={change:g} adjusted={adjusted:g} fact={actual}")
    before = weekly_drift("A",first,history)
    history["A",first] = 999
    assert weekly_drift("A",first,history) == before == 1


if __name__ == "__main__":
    main()
