"""Replay a fixed daily policy on successive forecast windows."""

from dataclasses import replace
from datetime import timedelta
from statistics import mean

from applied_ml_forecast import START, expected_keys, indexed, synthetic_panel, weekly_with_fallback
from applied_ml_week13_lags import PublishedSale, snapshot
from applied_ml_week13_trend import weekly_drift


def build_series():
    rows = []
    for row in synthetic_panel(days=49):
        i = (row.day - START).days
        # From week 6 the weekly level declines by 2 instead of rising by 1.
        rows.append(replace(row, sold=row.sold - 3 * (i // 7 - 4)) if i >= 35 else row)
    return rows


def replay_details(events, sku, day):
    history = snapshot(events, day)
    base, path, source_day = weekly_with_fallback(sku, day, history)
    drift = weekly_drift(sku, day, history)
    trend = max(0, base + drift) if path == "weekly" and drift is not None else base
    return base, trend, path, source_day, drift


def replay(events, sku, day):
    base, trend, _, _, _ = replay_details(events, sku, day)
    return base, trend


def mae(errors):
    return f"{mean(errors):.2f}" if errors else "undefined"


def main():
    rows = build_series()
    labels = indexed(rows)
    events = [PublishedSale(row.sku, row.day, row.day + timedelta(days=1), row.sold)
              for row in rows if row.sold is not None]
    assortment = {sku: (START, START + timedelta(days=48)) for sku in ("A", "B")}
    all_errors = [[], []]
    for week in (4, 5, 6, 7):
        first = START + timedelta(days=(week - 1) * 7)
        keys = expected_keys(assortment, first, first + timedelta(days=6))
        local = [[], []]
        coverage = [0, 0]
        known = 0
        for sku, day in keys:
            actual = labels.get((sku, day))
            predictions = replay(events, sku, day)
            known += actual is not None
            for i, prediction in enumerate(predictions):
                coverage[i] += prediction is not None
            if actual is not None and all(p is not None for p in predictions):
                for i, prediction in enumerate(predictions):
                    local[i].append(abs(prediction - actual))
        print(f"week={week} start={first} expected={len(keys)} known={known} "
              f"weekly forecasts={coverage[0]} trend forecasts={coverage[1]} common={len(local[0])}")
        print(f"  weekly sum AE={sum(local[0]):g} MAE={mae(local[0])} "
              f"trend sum AE={sum(local[1]):g} MAE={mae(local[1])}")
        for combined, group in zip(all_errors, local):
            combined.extend(group)
    print(f"pooled n={len(all_errors[0])} weekly sum AE={sum(all_errors[0]):g} MAE={mae(all_errors[0])} "
          f"trend sum AE={sum(all_errors[1]):g} MAE={mae(all_errors[1])}")
    focus = START + timedelta(days=35)
    for day in (focus, focus + timedelta(days=3), focus + timedelta(days=4)):
        base, trend, path, source_day, drift = replay_details(events, "A", day)
        actual = labels["A", day]
        print(f"A {day}: {path} from {source_day} base={base} drift={drift} "
              f"trend={trend} actual={actual} AE={abs(base - actual):g}/{abs(trend - actual):g}")

    late = PublishedSale("A", focus - timedelta(days=7), focus + timedelta(days=1), 99)
    assert replay_details(events + [late], "A", focus) == replay_details(events, "A", focus)
    assert snapshot(events + [late], late.published)["A", late.day] == 99
    print("Future publication cannot change a past release: OK")


if __name__ == "__main__":
    main()
