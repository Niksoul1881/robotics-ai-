"""Compare simple forecasting references on the same release keys."""

from datetime import timedelta
from statistics import mean, median

from applied_ml_forecast import ASSORTMENT, START, expected_keys, indexed, synthetic_panel


def forecasts(sku, day, history):
    values = [history.get((sku, day-timedelta(days=age))) for age in range(1, 8)]
    recent = [value for value in values[:3] if value is not None]
    known = [value for value in values if value is not None]
    return {
        "weekly": values[-1],
        "recent": recent[0] if recent else None,
        "median7": median(known) if len(known) >= 2 else None,
    }


def main():
    history = indexed(synthetic_panel())
    first, last = START+timedelta(days=14), START+timedelta(days=20)
    rows = []
    for sku, day in expected_keys(ASSORTMENT, first, last):
        prediction = forecasts(sku, day, history)
        rows.append((sku, day, prediction, history.get((sku, day))))
    common = [r for r in rows if r[-1] is not None
              and all(value is not None for value in r[2].values())]
    print(f"releases={len(rows)} common known pairs={len(common)}")
    for name in ("weekly", "recent", "median7"):
        available = sum(r[2][name] is not None for r in rows)
        error = mean(abs(r[2][name]-r[-1]) for r in common)
        print(f"{name}: coverage={available}/{len(rows)} common MAE={error:.2f}")
    for sku, day, values, fact in rows[:3]:
        print(f"{sku} {day}: weekly={values['weekly']} recent={values['recent']} "
              f"median7={values['median7']:g} fact={fact}")

    check = forecasts("A", first+timedelta(days=1), history)
    assert check["recent"] == 0
    before = forecasts("A", first, history)
    history["A", first] = 999
    assert forecasts("A", first, history) == before


if __name__ == "__main__":
    main()
