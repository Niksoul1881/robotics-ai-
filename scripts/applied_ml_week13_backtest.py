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
        i = (row.day-START).days
        # From week 6 the weekly level declines by 2 instead of rising by 1.
        rows.append(replace(row, sold=row.sold-3*(i//7-4)) if i >= 35 else row)
    return rows


def replay_details(events, sku, day):
    history = snapshot(events, day)
    base, path, source_day = weekly_with_fallback(sku, day, history)
    drift = weekly_drift(sku, day, history)
    trend = max(0,base+drift) if path == "weekly" and drift is not None else base
    return base, trend, path, source_day, drift


def replay(events, sku, day):
    base, trend, _, _, _ = replay_details(events, sku, day)
    return base, trend


def main():
    rows = build_series()
    labels = indexed(rows)
    events = [PublishedSale(r.sku,r.day,r.day+timedelta(days=1),r.sold)
              for r in rows if r.sold is not None]
    assortment = {sku: (START, START+timedelta(days=48)) for sku in ("A","B")}
    all_errors = [[], []]
    for week in (4,5,6,7):
        first = START+timedelta(days=(week-1)*7)
        keys = expected_keys(assortment,first,first+timedelta(days=6))
        local = [[], []]
        for sku, day in keys:
            actual = labels.get((sku,day))
            predictions = replay(events,sku,day)
            if actual is not None and all(p is not None for p in predictions):
                for i, prediction in enumerate(predictions):
                    local[i].append(abs(prediction-actual))
        print(f"week={week} common={len(local[0])}/{len(keys)} "
              f"weekly={mean(local[0]):.2f} trend={mean(local[1]):.2f}")
        for combined, group in zip(all_errors, local):
            combined.extend(group)
    print(f"pooled n={len(all_errors[0])} weekly={mean(all_errors[0]):.2f} "
          f"trend={mean(all_errors[1]):.2f}")
    focus = START+timedelta(days=35)
    late = PublishedSale("A",focus-timedelta(days=7),focus+timedelta(days=1),99)
    assert replay(events+[late],"A",focus) == replay(events,"A",focus)
    print("Future publication cannot change a past release: OK")


if __name__ == "__main__":
    main()
