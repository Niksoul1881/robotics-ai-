"""Audit promotion and supply slices on identical forecast keys."""

from collections import defaultdict
from datetime import timedelta
from statistics import mean

from applied_ml_week14_combined import fixture, forecast


def collect(rows):
    groups = defaultdict(list)
    for day, plans, readings, bounded, actual in rows:
        predictions, plan, route = forecast("A",day,10,4,plans,readings,bounded)
        if route == "capped":
            stock = "binding" if predictions[3] < predictions[1] else "nonbinding"
        else:
            stock = route
        groups[plan,stock].append((predictions,actual))
    return groups


def summarize(label, rows):
    common = [(p,y) for p,y in rows if y is not None and None not in p]
    if not common:
        print(f"{label}: releases={len(rows)} scored=0 MAE=unavailable")
        return []
    errors = [[abs(p[i]-y) for p,y in common] for i in range(4)]
    print(f"{label}: releases={len(rows)} scored={len(common)} "
          f"base={mean(errors[0]):.2f} promo={mean(errors[1]):.2f} "
          f"stock={mean(errors[2]):.2f} both={mean(errors[3]):.2f}")
    return errors[3]


def main():
    rows = list(fixture())
    # One extra expected release with a missing outcome. Do not silently drop it.
    rows.append((rows[-1][0]+timedelta(days=1),[],[],False,None))
    groups = collect(rows)
    all_rows = [r for group in groups.values() for r in group]
    overall = summarize("all",all_rows)
    combined = []
    for (plan, stock), group in sorted(groups.items()):
        combined.extend(summarize(f"{plan}/{stock}",group))
    assert sorted(overall) == sorted(combined) and len(combined) == 6
    print("Combined absolute error sum matches the sum across slices: OK")


if __name__ == "__main__":
    main()
