"""Sales forecast project: synthetic daily panel and reference policy."""

from dataclasses import dataclass
from datetime import date, timedelta
from statistics import mean


@dataclass(frozen=True)
class Day:
    sku: str
    day: date
    sold: int | None


START = date(2026, 8, 3)
ASSORTMENT = {"A": (START, START + timedelta(days=20)),
              "B": (START, START + timedelta(days=20))}


def synthetic_panel(days=21):
    rows = []
    for sku, level in [("A", 10), ("B", 20)]:
        for i in range(days):
            day = START + timedelta(days=i)
            sold = level + i % 7 + i // 7
            if sku == "A" and i == 14:
                sold = 0  # Verified sales during a stockout, not observed demand.
            if sku == "A" and i == 15:
                sold = None  # The source did not close the daily report.
            rows.append(Day(sku, day, sold))
    return rows


def indexed(rows):
    by_key = {(row.sku, row.day): row.sold for row in rows}
    if len(by_key) != len(rows):
        raise ValueError("Duplicate sku/day")
    return by_key


def weekly_reference(sku, target_day, release_day, history):
    if target_day != release_day:
        raise ValueError("This contract is for the same-day forecast")
    lag_day = target_day - timedelta(days=7)
    return history.get((sku, lag_day))


def weekly_with_fallback(sku, day, history, max_age=3):
    weekly = weekly_reference(sku, day, day, history)
    if weekly is not None:
        return weekly, "weekly", day - timedelta(days=7)
    for age in range(1, max_age + 1):
        source_day = day - timedelta(days=age)
        value = history.get((sku, source_day))
        if value is not None:
            return value, "last_known", source_day
    return None, "no_history", None


def expected_keys(assortment, first_day, last_day):
    if first_day > last_day:
        raise ValueError("Invalid evaluation window")
    keys = []
    for sku, (active_from, active_until) in sorted(assortment.items()):
        if active_from > active_until:
            raise ValueError(f"Invalid active interval: {sku}")
        start, end = max(first_day, active_from), min(last_day, active_until)
        keys.extend((sku, start + timedelta(days=i))
                    for i in range((end-start).days+1))
    return keys


def evaluate(rows, first_day, last_day, assortment=ASSORTMENT):
    history = indexed(rows)
    expected = expected_keys(assortment, first_day, last_day)
    scored = []
    for sku, day in expected:
        # This source contract closes a known daily fact before the next release.
        past = {key: value for key, value in history.items() if key[1] < day}
        prediction = weekly_reference(sku, day, day, past)
        scored.append((sku, day, prediction, history.get((sku, day))))
    return scored


def main():
    rows = synthetic_panel()
    first_day, last_day = START + timedelta(days=14), START + timedelta(days=20)
    scored = evaluate(rows, first_day, last_day)
    assert len(scored) == 14 and len({r[:2] for r in scored}) == 14
    assert scored[0][2:] == (11, 0) and scored[1][2:] == (12, None)
    pairs = [(prediction, actual) for _, _, prediction, actual in scored
             if prediction is not None and actual is not None]
    print(f"expected releases={len(scored)} predictions={sum(r[2] is not None for r in scored)}")
    print(f"known facts={sum(r[3] is not None for r in scored)} scored={len(pairs)}")
    print(f"weekly reference MAE={mean(abs(p-y) for p,y in pairs):.2f}")
    for sku, day, prediction, actual in scored[:2]:
        print(f"{sku} {day}: prediction={prediction} actual={actual}")


if __name__ == "__main__":
    main()
