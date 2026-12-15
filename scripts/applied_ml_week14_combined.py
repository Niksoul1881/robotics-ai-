"""Combine published promotions and usable supply constraints."""

from datetime import timedelta
from statistics import mean

from applied_ml_forecast import START
from applied_ml_week14_promo import Plan, plan_as_of, release
from applied_ml_week14_stock import Stock, capped_forecast


def forecast(sku, day, base, lift, plans, readings, no_replenishment):
    cutoff = release(day)
    plan = plan_as_of(plans, sku, day, cutoff)
    promo = base + lift if plan is not None and plan.active else base
    status = "unknown" if plan is None else "active" if plan.active else "cancelled"
    stock_only, _ = capped_forecast(base, readings, cutoff, no_replenishment)
    combined, route = capped_forecast(promo, readings, cutoff, no_replenishment)
    return (base, promo, stock_only, combined), status, route


def fixture():
    # Plan state, opening stock, measurement age, no inbound, observed sales.
    cases = [("active", 6, 20, True, 6), ("active", 20, 20, True, 14),
             ("late", 8, 20, True, 8), ("cancelled", 12, 20, True, 11),
             ("active", 2, 20, False, 13), ("absent", 0, 180, True, 10)]
    for i, (state, units, age, bounded, fact) in enumerate(cases, 28):
        day = START + timedelta(days=i)
        cutoff = release(day)
        plans = []
        if state != "absent":
            delay = 1 if state == "late" else -2
            plans.append(Plan("A", day, cutoff + timedelta(hours=delay), 1, True))
        if state == "cancelled":
            plans.append(Plan("A", day, cutoff - timedelta(hours=1), 2, False))
        readings = [Stock(units, cutoff - timedelta(minutes=age), cutoff - timedelta(minutes=5))]
        yield day, plans, readings, bounded, fact


def main():
    errors = [[], [], [], []]
    reverse_errors = []
    violations = 0
    for day, plans, readings, bounded, fact in fixture():
        predictions, status, route = forecast("A", day, 10, 4, plans, readings, bounded)
        base, promo, stock_only, combined = predictions
        reversed_order = stock_only + (promo - base)
        reverse_errors.append(abs(reversed_order - fact))
        feasible_reverse, _ = capped_forecast(reversed_order, readings, release(day), bounded)
        violations += reversed_order != feasible_reverse
        assert capped_forecast(combined, readings, release(day), bounded)[0] == combined
        for series, value in zip(errors,predictions):
            series.append(abs(value - fact))
        print(f"A {day}: plan={status} stock={route} forecasts={predictions} "
              f"fact={fact} reverse={reversed_order}")
    for label, series in zip(("base", "promo", "stock", "both"), errors):
        print(f"{label}: n={len(series)} sum AE={sum(series)} MAE={mean(series):.2f}")
    print(f"reverse order diagnostic: n={len(reverse_errors)} sum AE={sum(reverse_errors)} "
          f"MAE={mean(reverse_errors):.2f} cap violations={violations}")
    assert errors[3] == [0, 0, 0, 1, 1, 0] and violations == 1


if __name__ == "__main__":
    main()
