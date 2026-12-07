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
    eligible = [r for r in readings
                if cutoff-timedelta(hours=2) <= r.measured <= cutoff
                and r.published <= cutoff]
    reading = max(eligible,key=lambda r: (r.measured,r.published),default=None)
    if reading is None:
        return base,"stock_unknown"
    if not no_replenishment:
        return base,"supply_not_bounded"
    return min(base,reading.units),"capped"


def main():
    cases = [(0,-1,True,0), (4,-5,True,4), (2,1,True,8), (2,-3,False,7)]
    errors = [[], []]
    for i, (stock,published,no_replenishment,actual) in enumerate(cases,28):
        day = START+timedelta(days=i)
        cutoff = release(day)
        reading = Stock(stock,cutoff-timedelta(minutes=20),cutoff+timedelta(minutes=published))
        base = 10
        forecast, route = capped_forecast(base,[reading],cutoff,no_replenishment)
        errors[0].append(abs(base-actual))
        errors[1].append(abs(forecast-actual))
        print(f"A {day}: route={route} base={base} forecast={forecast} sold={actual}")
    print(f"common={len(cases)} base MAE={mean(errors[0]):.2f} stock MAE={mean(errors[1]):.2f}")
    cutoff = release(START)
    assert capped_forecast(10,[Stock(0,cutoff,cutoff)],cutoff,True) == (0,"capped")
    stale = Stock(0,cutoff-timedelta(hours=3),cutoff-timedelta(hours=2))
    assert capped_forecast(10,[stale],cutoff,True) == (10,"stock_unknown")


if __name__ == "__main__":
    main()
