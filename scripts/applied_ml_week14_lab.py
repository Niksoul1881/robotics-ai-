"""Replay trend, promotion, and supply constraints on one dated panel."""

from dataclasses import replace
from datetime import timedelta
from statistics import mean, median

from applied_ml_forecast import START, expected_keys, indexed, synthetic_panel
from applied_ml_week13_backtest import replay
from applied_ml_week13_lags import PublishedSale
from applied_ml_week14_combined import forecast
from applied_ml_week14_promo import Plan, plan_as_of, release
from applied_ml_week14_stock import Stock


def fixture(days=56):
    edits = {("B",21): 3, ("B",23): 5, ("B",35): 4, ("B",42): 4, ("B",44): 4}
    limits = {("A",36): 6, ("A",43): 0}
    plans, stock, bounded, rows = [], {}, {}, []
    for row in synthetic_panel(days=days):
        i = (row.day-START).days
        code = row.sku,i
        key = row.sku,row.day
        cutoff = release(row.day)
        value = row.sold
        if code in edits:
            value += edits[code]
        if code in limits:
            value = limits[code]
        if code == ("B",46):
            value = None
        rows.append(replace(row,sold=value))
        if code in edits or code == ("A",36):
            publication = cutoff+timedelta(hours=1 if code==("B",42) else -1)
            plans.append(Plan(*key,publication,1,True))
        if code in limits or code in (("B",44),("A",45)):
            units = limits.get(code,2 if row.sku == "B" else 0)
            age = 180 if code == ("A",45) else 20
            stock[key] = [Stock(units,cutoff-timedelta(minutes=age),cutoff-timedelta(minutes=5))]
            bounded[key] = code != ("B",44)
    labels = indexed(rows)
    events = [PublishedSale(r.sku,r.day,r.day+timedelta(days=1),r.sold)
              for r in rows if r.sold is not None]
    return labels,events,plans,stock,bounded


def estimate_lift(labels,events,plans):
    residuals = []
    for i in (21,23):
        day = START+timedelta(days=i)
        key = ("B",day)
        plan = plan_as_of(plans,*key,release(day))
        _, trend = replay(events,*key)
        if plan is not None and plan.active and trend is not None and labels[key] is not None:
            residuals.append(labels[key]-trend)
    return median(residuals),len(residuals)


def evaluate_window(first,last,data,lift):
    labels,events,plans,stock,bounded = data
    assortment = {sku: (START,last) for sku in ("A","B")}
    rows = []
    for sku, day in expected_keys(assortment,first,last):
        key = sku,day
        weekly, trend = replay(events,*key)
        possibilities,status,route = forecast(*key,trend,lift,plans,stock.get(key,[]),
                                              bounded.get(key,False))
        rows.append((sku,day,weekly,trend,possibilities[1],possibilities[3],
                     status,route,labels.get(key)))
    return rows


def main():
    data = fixture()
    lift, n = estimate_lift(*data[:3])
    first, last = START + timedelta(days=35), START + timedelta(days=55)
    rows = evaluate_window(first, last, data, lift)
    common = [row for row in rows if None not in (*row[2:6], row[-1])]
    print(f"past active promotions={n} adjustment={lift:g}")
    known = sum(row[-1] is not None for row in rows)
    print(f"future releases={len(rows)} known={known} common={len(common)}")
    for col, name in enumerate(("weekly", "trend", "trend+promo", "combined"), 2):
        errors = [abs(row[col] - row[-1]) for row in common]
        available = sum(row[col] is not None for row in rows)
        print(f"{name}: forecasts={available}/{len(rows)} sum AE={sum(errors):g} MAE={mean(errors):.2f}")
    focus = {("A", 36), ("B", 42), ("A", 43), ("B", 44), ("A", 45), ("B", 46)}
    for sku, day, weekly, trend, promo, combined, status, route, fact in rows:
        if (sku, (day - START).days) in focus:
            print(f"{sku} {day}: plan={status} stock={route} weekly={weekly:g} trend={trend:g} "
                  f"promo={promo:g} combined={combined:g} fact={fact}")
    assert len(rows) == len({row[:2] for row in rows}) == 42 and len(common) == 41
    cutoff_key = ("A", START + timedelta(days=36))
    labels, events, plans, stock, bounded = data
    day = cutoff_key[1]
    post = Plan(*cutoff_key, release(day) + timedelta(hours=1), 9, False)
    assert evaluate_window(day, day, (labels, events, plans + [post], stock, bounded), lift) == (
        evaluate_window(day, day, data, lift)
    )
    print("Late cancellation cannot change an earlier release: OK")
    changed_labels = {**labels, cutoff_key: 999}
    assert estimate_lift(changed_labels, events, plans) == (lift, n)
    original = evaluate_window(day, day, data, lift)[0]
    changed = evaluate_window(day, day, (changed_labels, events, plans, stock, bounded), lift)[0]
    assert changed[:-1] == original[:-1] and changed[-1] == 999
    print("Future target cannot change calibration or same-day prediction: OK")


if __name__ == "__main__":
    main()
