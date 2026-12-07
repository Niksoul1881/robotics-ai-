"""Replay the frozen sales forecast protocol on its synthetic holdout."""

from datetime import timedelta
from statistics import mean

from applied_ml_forecast import START
from applied_ml_week13_lags import PublishedSale
from applied_ml_week14_lab import evaluate_window, fixture
from applied_ml_week14_promo import Plan, release
from applied_ml_week14_stock import Stock
from applied_ml_week15_protocol import POLICIES, load_protocol


def holdout_data(last):
    labels, events, plans, stock, bounded = fixture(days=(last-START).days+1)
    # Declared stress cases for the new synthetic period, never used for fitting.
    # sku, day offset, active uplift, publication delay (minutes), stock cap
    scenarios = [
        ("A",57,4,-60,5), ("B",58,4,-60,None),
        ("B",60,4,30,None), ("A",63,0,None,0),
        ("A",65,4,-60,None), ("B",67,0,None,6),
    ]
    for sku, index, uplift, delay, cap in scenarios:
        day = START+timedelta(days=index)
        key = sku,day
        cutoff = release(day)
        value = labels[key]+uplift
        if delay is not None:
            plans.append(Plan(*key,cutoff+timedelta(minutes=delay),1,True))
        if cap is not None:
            stock[key] = [Stock(cap,cutoff-timedelta(minutes=20),cutoff-timedelta(minutes=5))]
            bounded[key] = True
            value = min(value,cap)
        labels[key] = value
        # Replace the fixture's original next-day publication with the settled fact.
        events = [e for e in events if (e.sku,e.day) != key]
        events.append(PublishedSale(*key,day+timedelta(days=1),value))
    missing = "B",START+timedelta(days=66)
    labels[missing] = None
    events = [e for e in events if (e.sku,e.day) != missing]
    return labels,events,plans,stock,bounded


def replay_final():
    settings,_,(first,last) = load_protocol()
    data = holdout_data(last)
    expected = {(sku,first+timedelta(days=i)) for sku in settings["sku"]
                for i in range((last-first).days+1)}
    rows = evaluate_window(first,last,data,settings["promotion_adjustment"])
    if len(rows) != len(expected) or {r[:2] for r in rows} != expected:
        raise ValueError("Final release keys do not match frozen protocol")
    baseline = 2+POLICIES.index(settings["baseline"])
    candidate = 2+POLICIES.index(settings["candidate"])
    return first,last,rows,baseline,candidate


def common_rows(rows, baseline, candidate):
    return [r for r in rows if None not in (r[baseline],r[candidate],r[-1])]


def main():
    first,last,rows,baseline,candidate = replay_final()
    common = common_rows(rows,baseline,candidate)
    print(f"final={first}..{last} releases={len(rows)} common={len(common)}")
    for name,col in [("weekly",baseline),("combined",candidate)]:
        coverage = sum(r[col] is not None for r in rows)
        value = mean(abs(r[col]-r[-1]) for r in common)
        print(f"{name}: forecasts={coverage}/{len(rows)} MAE={value:.2f}")
    improved = sum(abs(r[candidate]-r[-1]) < abs(r[baseline]-r[-1]) for r in common)
    worse = sum(abs(r[candidate]-r[-1]) > abs(r[baseline]-r[-1]) for r in common)
    print(f"paired: improved={improved} tied={len(common)-improved-worse} worse={worse}")
    for sku,index in [("A",57),("B",60),("A",64)]:
        day = START+timedelta(days=index)
        row = next(r for r in rows if r[:2] == (sku,day))
        print(f"{sku} {day}: weekly={row[baseline]:g} combined={row[candidate]:g} "
              f"fact={row[-1]} plan={row[6]} stock={row[7]}")


if __name__ == "__main__":
    main()
