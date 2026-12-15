"""Compare simple forecasting references on the same release keys."""

from datetime import timedelta
from statistics import mean, median

from applied_ml_forecast import ASSORTMENT, START, expected_keys, indexed, synthetic_panel


def forecasts(sku, day, history):
    values = [history.get((sku, day - timedelta(days=age))) for age in range(1, 8)]
    recent = [value for value in values[:3] if value is not None]
    known = [value for value in values if value is not None]
    return {
        "weekly": values[-1],
        "recent": recent[0] if recent else None,
        "median7": median(known) if len(known) >= 2 else None,
    }


def build_rows(history, first, last):
    rows = []
    for sku, day in expected_keys(ASSORTMENT, first, last):
        prediction = forecasts(sku, day, history)
        rows.append((sku, day, prediction, history.get((sku, day))))
    return rows


def describe_errors(errors):
    return f"{mean(errors):.2f}" if errors else "undefined"


def summarize(label, rows):
    known = sum(fact is not None for _, _, _, fact in rows)
    common = [
        row for row in rows
        if row[3] is not None and all(value is not None for value in row[2].values())
    ]
    print(f"{label}: releases={len(rows)} known facts={known} common pairs={len(common)}")
    for name in ("weekly", "recent", "median7"):
        available = sum(values[name] is not None for _, _, values, _ in rows)
        own = [abs(values[name] - fact) for _, _, values, fact in rows
               if values[name] is not None and fact is not None]
        errors = [abs(values[name] - fact) for _, _, values, fact in common]
        print(f"{name}: coverage={available}/{len(rows)} own pairs={len(own)} "
              f"own MAE={describe_errors(own)} common sum AE={sum(errors)} "
              f"common MAE={describe_errors(errors)}")


def main():
    history = indexed(synthetic_panel())
    first, last = START + timedelta(days=14), START + timedelta(days=20)
    rows = build_rows(history, first, last)
    summarize("original", rows)
    for sku, day, values, fact in rows[:3]:
        print(f"{sku} {day}: weekly={values['weekly']} recent={values['recent']} "
              f"median7={values['median7']:g} fact={fact}")

    check = forecasts("A", first + timedelta(days=1), history)
    assert check["recent"] == 0
    before = forecasts("A", first, history)
    changed = {**history, ("A", first): 999}
    assert forecasts("A", first, changed) == before

    sparse = history.copy()
    del sparse["A", first - timedelta(days=7)]
    damaged = build_rows(sparse, first, last)
    assert [row[:2] for row in rows] == [row[:2] for row in damaged]
    summarize("missing A lag", damaged)
    assert forecasts("A", first, {("A", first - timedelta(days=1)): 0}) == {
        "weekly": None, "recent": 0, "median7": None,
    }


if __name__ == "__main__":
    main()
