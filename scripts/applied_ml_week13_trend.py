"""Compare repeat-last-week with a same-weekday trend correction."""

from dataclasses import replace
from datetime import timedelta
from statistics import mean, median

from applied_ml_forecast import START, expected_keys, indexed, synthetic_panel, weekly_with_fallback


def weekly_differences(sku, release_day, history):
    differences = []
    for age in range(1, 8):
        recent = history.get((sku, release_day - timedelta(days=age)))
        previous = history.get((sku, release_day - timedelta(days=age + 7)))
        if recent is not None and previous is not None:
            differences.append(recent - previous)
    return differences


def weekly_drift(sku, release_day, history):
    differences = weekly_differences(sku, release_day, history)
    return median(differences) if len(differences) >= 3 else None


def build_report(history, first, last):
    assortment = {sku: (START, last) for sku in ("A", "B")}
    results = []
    for sku, day in expected_keys(assortment, first, last):
        base, route, source = weekly_with_fallback(sku, day, history)
        change = weekly_drift(sku, day, history)
        adjusted = max(0, base + change) if route == "weekly" and change is not None else base
        results.append((sku, day, base, change, adjusted, history.get((sku, day)), route, source))
    return results


def report(label, results):
    common = [row for row in results if all(row[i] is not None for i in (2, 4, 5))]
    print(f"{label}: expected={len(results)} common={len(common)}")
    for name, col in [("weekly policy", 2), ("with trend", 4)]:
        errors = [abs(row[col] - row[5]) for row in common]
        mae = f"{mean(errors):.2f}" if errors else "undefined"
        print(f"  {name}: sum AE={sum(errors):g} MAE={mae}")


def show_row(row):
    sku, day, base, change, adjusted, actual, route, source = row
    print(f"{sku} {day}: route={route} source={source} base={base} "
          f"drift={change} adjusted={adjusted} fact={actual}")


def main():
    first, last = START + timedelta(days=28), START + timedelta(days=34)
    panel = synthetic_panel(days=35)
    source = [replace(row, sold=row.sold + 4) if (row.sku, row.day) == ("B", last)
              else row for row in panel]
    history = indexed(source)
    results = build_report(history, first, last)
    report("growth plus one-day shock", results)
    differences = weekly_differences("A", first, history)
    print(f"A {first}: weekday differences={differences}")
    show_row(results[0])
    show_row(results[-1])

    before_first = {key: value for key, value in history.items() if key[1] < first}
    assert weekly_drift("A", first, before_first) == weekly_drift("A", first, history) == 1
    assert [row[:5] + row[6:] for row in build_report(before_first, first, first)] == [
        row[:5] + row[6:] for row in results if row[1] == first
    ]

    # From the start of the test window the true level declines by 2, instead of rising by 1.
    reversed_history = indexed([replace(row, sold=row.sold - 3) if row.day >= first else row
                                for row in panel])
    reversed_results = build_report(reversed_history, first, last)
    report("reversal without shock", reversed_results)
    show_row(reversed_results[0])
    show_row(reversed_results[-1])


if __name__ == "__main__":
    main()
