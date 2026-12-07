"""Use the promotion plan known at release, not its final version."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from statistics import median, mean

from applied_ml_forecast import START, indexed, synthetic_panel


@dataclass(frozen=True)
class Plan:
    sku: str
    target: date
    published: datetime
    version: int
    active: bool


def release(day):
    # All timestamps in this synthetic experiment use the same local clock.
    return datetime.combine(day, time(8))


def plan_as_of(plans, sku, day, cutoff):
    candidates = [p for p in plans
                  if (p.sku,p.target) == (sku,day) and p.published <= cutoff]
    ids = [(p.published,p.version) for p in candidates]
    if len(set(ids)) != len(ids):
        raise ValueError("Repeated promotion version key")
    return max(candidates,key=lambda p: (p.published,p.version),default=None)


def example():
    d = lambda i: START + timedelta(days=i)
    history = indexed(synthetic_panel(days=35))
    # Toy reference is lag7 plus the known-for-the-lab weekly drift of 1.
    keys = [("B",d(i)) for i in (21,22,28,29,30,31)]
    base = {key: history[key[0],key[1]-timedelta(days=7)]+1 for key in keys}
    actual = {key: base[key]+delta
              for key, delta in zip(keys,(3,5,4,4,0,0))}
    plans = [
        Plan("B",d(21),release(d(21))-timedelta(hours=1),1,True),
        Plan("B",d(22),release(d(22))-timedelta(hours=1),1,True),
        Plan("B",d(28),release(d(28)),1,True),
        Plan("B",d(29),release(d(29))+timedelta(hours=1),1,True),
        Plan("B",d(30),release(d(30))-timedelta(days=1),1,True),
        Plan("B",d(30),release(d(30))-timedelta(hours=1),2,False),
    ]
    return keys[:2],keys[2:],base,actual,plans


def main():
    development, future, base, actual, plans = example()
    residuals = [actual[key]-base[key] for key in development
                 if (p := plan_as_of(plans,*key,release(key[1]))) is not None and p.active]
    lift = median(residuals)
    print(f"development promotions={len(residuals)} adjustment={lift:g}")
    errors = [[], []]
    for key in future:
        p = plan_as_of(plans,*key,release(key[1]))
        adjusted = base[key]+lift if p is not None and p.active else base[key]
        status = "unknown" if p is None else "active" if p.active else "cancelled"
        errors[0].append(abs(base[key]-actual[key]))
        errors[1].append(abs(adjusted-actual[key]))
        print(f"{key[0]} {key[1]}: plan={status} base={base[key]} forecast={adjusted:g} fact={actual[key]}")
    assert plan_as_of(plans,*future[1],release(future[1][1])) is None
    assert plan_as_of(plans,*future[1],release(future[1][1])+timedelta(hours=1)).active
    print(f"future common={len(future)} base MAE={mean(errors[0]):.2f} promo MAE={mean(errors[1]):.2f}")


if __name__ == "__main__":
    main()
