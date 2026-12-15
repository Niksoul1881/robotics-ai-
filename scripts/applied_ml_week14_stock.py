"""Use a known supply cap only when replenishment is ruled out."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from statistics import mean

from applied_ml_forecast import START
from applied_ml_week14_promo import release


@dataclass(frozen=True)
class Stock:
    units: int
    measured: datetime
    published: datetime


def capped_forecast(base, readings, cutoff, no_replenishment):
    eligible = [reading for reading in readings
                if cutoff - timedelta(hours=2) <= reading.measured <= cutoff
                and reading.published <= cutoff]
    reading = max(eligible, key=lambda reading: (reading.measured, reading.published), default=None)
    if reading is None:
        return base, "stock_unknown"
    if not no_replenishment:
        return base, "supply_not_bounded"
    return min(base, reading.units), "capped"


def main():
    # The third reading matches a feasible day with no replenishment, but arrives late.
    cases = [(0, -1, True, 0), (4, -5, True, 4), (8, 1, True, 8), (2, -3, False, 7)]
    errors = [[], [], []]
    for i, (stock, delay, no_replenishment, actual) in enumerate(cases, 28):
        day = START + timedelta(days=i)
        cutoff = release(day)
        reading = Stock(stock, cutoff - timedelta(minutes=20), cutoff + timedelta(minutes=delay))
        base = 10
        forecast, route = capped_forecast(base, [reading], cutoff, no_replenishment)
        # Deliberately invalid: ignore both publication time and replenishment.
        forced = min(base, reading.units)
        for group, prediction in zip(errors, (base, forecast, forced)):
            group.append(abs(prediction - actual))
        print(f"A {day}: stock={stock} published={reading.published:%H:%M} "
              f"route={route} base={base} forecast={forecast} sold={actual} forced={forced}")
    print(f"common={len(cases)} base MAE={mean(errors[0]):.2f} stock MAE={mean(errors[1]):.2f}")
    print(f"forced cap diagnostic: sum AE={sum(errors[2])} MAE={mean(errors[2]):.2f}")
    cutoff = release(START)
    assert capped_forecast(10, [Stock(0, cutoff, cutoff)], cutoff, True) == (0, "capped")
    stale = Stock(0, cutoff - timedelta(hours=3), cutoff - timedelta(hours=2))
    assert capped_forecast(10, [stale], cutoff, True) == (10, "stock_unknown")


if __name__ == "__main__":
    main()
