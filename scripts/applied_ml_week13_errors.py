"""Audit signed and absolute forecast errors on common dated releases."""

from datetime import timedelta
from statistics import mean

from applied_ml_forecast import START, expected_keys, indexed
from applied_ml_week13_backtest import build_series, replay
from applied_ml_week13_lags import PublishedSale


def report(label, rows):
    print(f"{label} common={len(rows)}")
    for name, col in [("weekly", 2), ("trend", 3)]:
        errors = [r[col]-r[-1] for r in rows]
        print(f"  {name}: MAE={mean(map(abs,errors)):.2f} bias={mean(errors):+.2f} "
              f"under={sum(e<0 for e in errors)} over={sum(e>0 for e in errors)}")


def main():
    rows = build_series()
    labels = indexed(rows)
    events = [PublishedSale(r.sku,r.day,r.day+timedelta(days=1),r.sold)
              for r in rows if r.sold is not None]
    first, last = START+timedelta(days=21), START+timedelta(days=48)
    assortment = {sku: (START,last) for sku in ("A","B")}
    keys = expected_keys(assortment,first,last)
    common = []
    for sku, day in keys:
        base, trend = replay(events,sku,day)
        actual = labels.get((sku,day))
        if None not in (base,trend,actual):
            common.append((sku,day,base,trend,actual))
    print(f"expected={len(keys)} matched={len(common)}")
    report("all",common)
    for sku in ("A","B"):
        report(sku,[r for r in common if r[0] == sku])
    turn = START+timedelta(days=35)
    report("first 3 days of decline",[r for r in common if turn <= r[1] < turn+timedelta(days=3)])
    worst = max(common,key=lambda r: abs(r[3]-r[-1]))
    print(f"largest trend error: {worst[0]} {worst[1]} prediction={worst[3]:g} fact={worst[-1]}")


if __name__ == "__main__":
    main()
