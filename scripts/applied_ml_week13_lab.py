"""Export an auditable sales forecast replay with per-release error details."""

import argparse
import csv
from datetime import timedelta
from pathlib import Path
from statistics import mean

from applied_ml_forecast import START, expected_keys, indexed
from applied_ml_week13_backtest import build_series, replay_details
from applied_ml_week13_lags import PublishedSale


FIELDS = (
    "sku", "release", "source", "route", "median_drift", "drift_applied",
    "weekly", "trend", "actual", "comparable", "weekly_error", "trend_error",
)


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
            "comparable": comparable,
            "weekly_error": baseline - actual if comparable else None,
            "trend_error": trend - actual if comparable else None,
        })
    return rows


def export_csv(rows, path):
    with path.open("x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, help="Optional new CSV file for row-level forecasts")
    args = parser.parse_args()
    facts = build_series()
    labels = indexed(facts)
    events = [PublishedSale(row.sku, row.day, row.day + timedelta(days=1), row.sold)
              for row in facts if row.sold is not None]
    first, last = START + timedelta(days=21), START + timedelta(days=48)
    assortment = {sku: (START, last) for sku in ("A", "B")}
    rows = audit_rows(events, labels, assortment, first, last)
    assert len({(row["sku"], row["release"]) for row in rows}) == len(rows) == 56
    same_day = audit_rows(events, {**labels, ("A", first): 999}, assortment, first, first)
    for field in ("weekly", "trend", "source", "route", "median_drift", "drift_applied"):
        assert same_day[0][field] == rows[0][field]
    assert same_day[0]["trend_error"] == rows[0]["trend"] - 999
    late = PublishedSale("A", first - timedelta(days=7), first + timedelta(days=1), 999)
    assert audit_rows(events + [late], labels, assortment, first, first)[0] == rows[0]
    missing_key = ("A", first)
    missing_label = audit_rows(
        events, {key: value for key, value in labels.items() if key != missing_key},
        assortment, first, first,
    )[0]
    assert missing_label["weekly"] == 0 and not missing_label["comparable"]
    assert missing_label["weekly_error"] is missing_label["trend_error"] is None

    comparable = [row for row in rows if row["comparable"]]
    print(f"releases={len(rows)} comparable={len(comparable)}")
    for field in ("weekly_error", "trend_error"):
        print(f"{field}: MAE={mean(abs(r[field]) for r in comparable):.2f} "
              f"bias={mean(r[field] for r in comparable):+.2f}")
    worst = max(comparable, key=lambda row: abs(row["trend_error"]))
    print(f"largest trend miss: {worst['sku']} {worst['release']} "
          f"source={worst['source']} weekly={worst['weekly']:g} "
          f"drift={worst['median_drift']:g} trend={worst['trend']:g} "
          f"actual={worst['actual']} error={worst['trend_error']:+g}")
    fallback = next(r for r in rows if r["route"] == "last_known")
    print(f"fallback example: {fallback['sku']} {fallback['release']} "
          f"source={fallback['source']} drift={fallback['median_drift']:g} "
          f"trend_applied={fallback['drift_applied']} trend={fallback['trend']:g} "
          f"actual={fallback['actual']} error={fallback['trend_error']:+g}")
    print("Release keys, label separation, missing label, late correction: OK")
    if args.csv:
        try:
            export_csv(rows, args.csv)
        except FileExistsError:
            parser.error(f"CSV already exists: {args.csv}")
        print(f"CSV rows={len(rows)}")


if __name__ == "__main__":
    main()
