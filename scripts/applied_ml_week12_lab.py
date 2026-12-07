"""Freeze a reference policy on one week and evaluate it on the next."""

from datetime import timedelta
from statistics import mean

from applied_ml_forecast import START, expected_keys, indexed, synthetic_panel, weekly_with_fallback
from applied_ml_week12_references import forecasts


NAMES = ("weekly_policy", "recent", "median7")


def build_report(history, assortment, first, last):
    rows = []
    for sku, day in expected_keys(assortment, first, last):
        values = forecasts(sku, day, history)
        weekly, route, used = weekly_with_fallback(sku, day, history)
        rows.append((sku, day, (weekly, values["recent"], values["median7"]),
                     history.get((sku, day)), route, used))
    return rows


def summarize(label, rows):
    known = sum(row[3] is not None for row in rows)
    common = [row for row in rows if row[3] is not None
              and all(value is not None for value in row[2])]
    print(f"{label}: releases={len(rows)} known={known} common={len(common)}")
    if not common:
        raise ValueError("No comparable forecasts")
    scores = []
    for i, name in enumerate(NAMES):
        coverage = sum(row[2][i] is not None for row in rows)
        error = mean(abs(row[2][i]-row[3]) for row in common)
        scores.append(error)
        print(f"  {name}: forecasts={coverage}/{len(rows)} MAE={error:.2f}")
    return scores


def main():
    history = indexed(synthetic_panel(days=28))
    assortment = {sku: (START, START+timedelta(days=27)) for sku in ("A", "B")}
    development = build_report(history, assortment, START+timedelta(days=14),
                               START+timedelta(days=20))
    scores = summarize("development", development)
    chosen = min(range(len(NAMES)), key=lambda i: (scores[i], i))
    assert NAMES[chosen] == "weekly_policy"
    print(f"frozen={NAMES[chosen]}")

    first, last = START+timedelta(days=21), START+timedelta(days=27)
    future = build_report(history, assortment, first, last)
    changed = {**history, ("A", first): 999}
    assert build_report(changed, assortment, first, first)[0][2] == future[0][2]
    summarize("future", future)
    for sku, day, predictions, actual, route, used in future:
        if route == "last_known" or predictions[0] == 0:
            print(f"{sku} {day}: {route} from {used} forecast={predictions[0]} fact={actual}")


if __name__ == "__main__":
    main()
