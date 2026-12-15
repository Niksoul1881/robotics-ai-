"""Use the promotion plan known at release, not its final version."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from statistics import mean, median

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
    candidates = [plan for plan in plans
                  if (plan.sku, plan.target) == (sku, day) and plan.published <= cutoff]
    ids = [(plan.published, plan.version) for plan in candidates]
    if len(set(ids)) != len(ids):
        raise ValueError("Repeated promotion version key")
    return max(candidates, key=lambda plan: (plan.published, plan.version), default=None)


def example():
    d = lambda i: START + timedelta(days=i)
    history = indexed(synthetic_panel(days=35))
    # Toy reference is lag7 plus the known-for-the-lab weekly drift of 1.
    keys = [("B", d(i)) for i in (21, 22, 28, 29, 30, 31)]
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
    residuals = [actual[key] - base[key] for key in development
                 if (plan := plan_as_of(plans, *key, release(key[1]))) is not None and plan.active]
    lift = median(residuals)
    print(f"development promotions={len(residuals)} residuals={residuals} adjustment={lift:g}")
    errors = [[], [], []]
    archive_cutoff = max(plan.published for plan in plans)
    for sku, day in future:
        key = sku, day
        visible = plan_as_of(plans, sku, day, release(day))
        archived = plan_as_of(plans, sku, day, archive_cutoff)
        adjusted = base[key] + lift if visible is not None and visible.active else base[key]
        archive_forecast = base[key] + lift if archived is not None and archived.active else base[key]
        status = "unknown" if visible is None else "active" if visible.active else "cancelled"
        version = visible.version if visible is not None else "-"
        for group, prediction in zip(errors, (base[key], adjusted, archive_forecast)):
            group.append(abs(prediction - actual[key]))
        print(f"{sku} {day}: plan={status} version={version} base={base[key]} "
              f"forecast={adjusted:g} fact={actual[key]} archive={archive_forecast:g}")
    assert plan_as_of(plans, *future[1], release(future[1][1])) is None
    assert plan_as_of(plans, *future[1], release(future[1][1]) + timedelta(hours=1)).active
    print(f"future common={len(future)} base MAE={mean(errors[0]):.2f} promo MAE={mean(errors[1]):.2f}")
    print(f"leaked final archive MAE={mean(errors[2]):.2f}")


if __name__ == "__main__":
    main()
