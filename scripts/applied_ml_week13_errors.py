"""Audit signed and absolute forecast errors on common dated releases."""

from datetime import timedelta
from statistics import mean

from applied_ml_forecast import START, expected_keys, indexed
from applied_ml_week13_backtest import build_series, replay_details
from applied_ml_week13_lags import PublishedSale


def report(label, rows):
    print(f"{label} common={len(rows)}")
    for name, col in (("weekly", 2), ("trend", 3)):
        errors = [row[col] - row[4] for row in rows]
        under = [abs(error) for error in errors if error < 0]
        over = [error for error in errors if error > 0]
        exact = len(errors) - len(under) - len(over)
        mae = f"{mean(map(abs, errors)):.2f}" if errors else "undefined"
        bias = f"{mean(errors):+.2f}" if errors else "undefined"
        print(f"  {name}: MAE={mae} bias={bias} under={len(under)} over={len(over)} "
              f"exact={exact} under units={sum(under):g} over units={sum(over):g}")


def main():
    rows = build_series()
    labels = indexed(rows)
    events = [PublishedSale(row.sku, row.day, row.day + timedelta(days=1), row.sold)
              for row in rows if row.sold is not None]
    first, last = START + timedelta(days=21), START + timedelta(days=48)
    assortment = {sku: (START, last) for sku in ("A", "B")}
    keys = expected_keys(assortment, first, last)
    common = []
    known = base_available = trend_available = 0
    for sku, day in keys:
        base, trend, path, source_day, drift = replay_details(events, sku, day)
        actual = labels.get((sku, day))
        known += actual is not None
        base_available += base is not None
        trend_available += trend is not None
        if None not in (base, trend, actual):
            common.append((sku, day, base, trend, actual, path, source_day, drift))
    print(f"expected={len(keys)} known={known} weekly forecasts={base_available} "
          f"trend forecasts={trend_available} matched={len(common)}")
    report("all", common)
    for sku in ("A", "B"):
        report(sku, [row for row in common if row[0] == sku])
    turn = START + timedelta(days=35)
    report("first 3 days of decline",
           [row for row in common if turn <= row[1] < turn + timedelta(days=3)])
    if common:
        sku, day, base, trend, actual, path, source_day, drift = max(
            common, key=lambda row: abs(row[3] - row[4])
        )
        print(f"largest trend error: {sku} {day} route={path} from={source_day} "
              f"base={base} drift={drift} prediction={trend} fact={actual} "
              f"signed={trend - actual:+g}")


if __name__ == "__main__":
    main()
