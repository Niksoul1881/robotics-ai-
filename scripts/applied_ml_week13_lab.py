"""Export an auditable sales forecast replay with per-release error details."""

import argparse
import csv
from datetime import timedelta
from pathlib import Path
from statistics import mean

from applied_ml_forecast import START, expected_keys, indexed
from applied_ml_week13_backtest import build_series, replay_details
from applied_ml_week13_lags import PublishedSale


def audit_rows(events, labels, assortment, first, last):
    rows = []
    for sku, day in expected_keys(assortment, first, last):
        baseline, trend, route, source, drift = replay_details(events, sku, day)
        actual = labels.get((sku, day))
        comparable = None not in (baseline, trend, actual)
        rows.append({
            "sku": sku, "release": day.isoformat(),
            "source": source.isoformat() if source is not None else None,
            "route": route, "median_drift": drift,
            "drift_applied": route == "weekly" and drift is not None,
            "weekly": baseline, "trend": trend, "actual": actual,
            "weekly_error": baseline-actual if comparable else None,
            "trend_error": trend-actual if comparable else None,
        })
    return rows


def export_csv(rows, path):
    with path.open("x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, help="Optional new CSV file for row-level forecasts")
    args = parser.parse_args()
    facts = build_series()
    labels = indexed(facts)
    events = [PublishedSale(r.sku,r.day,r.day+timedelta(days=1),r.sold)
              for r in facts if r.sold is not None]
    first, last = START+timedelta(days=21), START+timedelta(days=48)
    assortment = {sku: (START,last) for sku in ("A","B")}
    rows = audit_rows(events, labels, assortment, first, last)
    assert len({(r["sku"],r["release"]) for r in rows}) == len(rows) == 56
    same_day = audit_rows(events,{**labels,("A",first): 999},assortment,first,first)
    assert same_day[0]["weekly"] == rows[0]["weekly"]
    assert same_day[0]["trend"] == rows[0]["trend"]
    late = PublishedSale("A",first-timedelta(days=7),first+timedelta(days=1),999)
    assert audit_rows(events+[late],labels,assortment,first,first)[0] == rows[0]
    comparable = [r for r in rows if r["trend_error"] is not None]
    print(f"releases={len(rows)} comparable={len(comparable)}")
    for field in ("weekly_error", "trend_error"):
        print(f"{field}: MAE={mean(abs(r[field]) for r in comparable):.2f} "
              f"bias={mean(r[field] for r in comparable):+.2f}")
    worst = max(comparable,key=lambda r: abs(r["trend_error"]))
    print(f"largest trend miss: {worst['sku']} {worst['release']} "
          f"source={worst['source']} weekly={worst['weekly']:g} "
          f"drift={worst['median_drift']:g} trend={worst['trend']:g} "
          f"actual={worst['actual']} error={worst['trend_error']:+g}")
    fallback = next(r for r in rows if r["route"] == "last_known")
    print(f"fallback example: {fallback['sku']} {fallback['release']} "
          f"source={fallback['source']} trend_applied={fallback['drift_applied']}")
    print("Release keys, label separation, late correction: OK")
    if args.csv:
        export_csv(rows, args.csv)
        print(f"CSV rows={len(rows)}")


if __name__ == "__main__":
    main()
