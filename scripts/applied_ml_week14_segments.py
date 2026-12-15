"""Audit promotion and supply slices on identical forecast keys."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from statistics import mean

from applied_ml_week14_combined import fixture, forecast


@dataclass(frozen=True)
class ReleaseResult:
    day: date
    plan: str
    stock: str
    predictions: tuple
    actual: int | None


def collect(rows):
    results = []
    for day, plans, readings, bounded, actual in rows:
        predictions, plan, route = forecast("A", day, 10, 4, plans, readings, bounded)
        if route == "capped":
            stock = "binding" if predictions[3] < predictions[1] else "nonbinding"
        else:
            stock = route
        results.append(ReleaseResult(day, plan, stock, predictions, actual))
    return results


def summarize(label, rows):
    known = sum(row.actual is not None for row in rows)
    common = [row for row in rows if row.actual is not None and None not in row.predictions]
    errors = [[abs(row.predictions[i] - row.actual) for row in common] for i in range(4)]
    forecasts = [sum(row.predictions[i] is not None for row in rows) for i in range(4)]
    scores = [f"{mean(series):.2f}" if series else "unavailable" for series in errors]
    print(f"{label}: releases={len(rows)} known={known} forecasts={tuple(forecasts)} "
          f"scored={len(common)} MAE={','.join(scores)}")
    return len(common), tuple(sum(series) for series in errors)


def main():
    rows = list(fixture())
    # One extra expected release with a missing outcome. Do not silently drop it.
    rows.append((rows[-1][0] + timedelta(days=1), [], [], False, None))
    results = collect(rows)
    assert len({row.day for row in results}) == len(rows) == len(results)
    groups = defaultdict(list)
    for row in results:
        groups[row.plan, row.stock].append(row)
    overall_count, overall_sums = summarize("all", results)
    group_counts = []
    group_sums = []
    for (plan, stock), group in sorted(groups.items()):
        count, totals = summarize(f"{plan}/{stock}", group)
        group_counts.append(count)
        group_sums.append(totals)
    assert sum(map(len, groups.values())) == len(results)
    assert sum(group_counts) == overall_count == 6
    assert tuple(map(sum, zip(*group_sums))) == overall_sums
    print(f"reconciled sum AE={overall_sums} common={overall_count}")
    missing = [row for row in results if row.actual is None]
    fabricated_errors = overall_sums[3] + sum(abs(row.predictions[3]) for row in missing)
    print(f"zero fill diagnostic: sum AE={fabricated_errors} scored={len(results)} "
          f"both MAE={fabricated_errors / len(results):.2f}")


if __name__ == "__main__":
    main()
