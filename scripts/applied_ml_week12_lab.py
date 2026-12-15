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
    coverage = []
    for i, name in enumerate(NAMES):
        available = sum(row[2][i] is not None for row in rows)
        errors = [abs(row[2][i] - row[3]) for row in common]
        score = mean(errors)
        coverage.append(available)
        scores.append(score)
        print(f"  {name}: forecasts={available}/{len(rows)} "
              f"sum AE={sum(errors):g} MAE={score:.2f}")
    return scores, coverage


def main():
    history = indexed(synthetic_panel(days=28))
    last = START + timedelta(days=27)
    assortment = {sku: (START, last) for sku in ("A", "B")}
    development = build_report(
        history, assortment, START + timedelta(days=14), START + timedelta(days=20)
    )
    scores, coverage = summarize("development", development)
    eligible = [i for i, count in enumerate(coverage) if count == len(development)]
    if not eligible:
        raise ValueError("No policy covers all development releases")
    chosen = min(eligible, key=lambda i: (scores[i], i))
    print(f"frozen={NAMES[chosen]} development coverage requirement={len(development)}/{len(development)}")

    first = START + timedelta(days=21)
    future = build_report(history, assortment, first, last)
    strictly_past = {key: value for key, value in history.items() if key[1] < first}
    first_day = [row for row in future if row[1] == first]
    without_targets = build_report(strictly_past, assortment, first, first)
    assert [(row[:3], row[4:]) for row in first_day] == [
        (row[:3], row[4:]) for row in without_targets
    ]
    scores, coverage = summarize("future", future)
    print(f"frozen future: {NAMES[chosen]} forecasts={coverage[chosen]}/{len(future)} "
          f"common MAE={scores[chosen]:.2f}")
    for sku, day, predictions, actual, route, used in future:
        if route == "last_known" or predictions[0] == 0:
            print(f"{sku} {day}: {route} from {used} weekly_policy={predictions[0]} "
                  f"recent={predictions[1]} median7={predictions[2]} fact={actual}")


if __name__ == "__main__":
    main()
