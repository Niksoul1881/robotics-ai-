"""Build calendar lag features from versions available at each release."""

from dataclasses import dataclass
from datetime import date, timedelta
from statistics import mean

from applied_ml_forecast import ASSORTMENT, START, expected_keys, indexed, synthetic_panel


@dataclass(frozen=True)
class PublishedSale:
    sku: str
    day: date
    published: date  # Available before this day's morning release in the fixture.
    sold: int | None


def snapshot(events, release):
    seen = set()
    latest = {}
    for event in events:
        if event.day >= release or event.published > release:
            continue
        key = event.sku, event.day
        identity = (*key, event.published)
        if identity in seen:
            raise ValueError(f"Duplicate publication: {identity}")
        seen.add(identity)
        if key not in latest or event.published > latest[key].published:
            latest[key] = event
    return {key: event.sold for key, event in latest.items()}


def lag_features(history, sku, release):
    def lag(age):
        return history.get((sku, release-timedelta(days=age)))

    recent = [value for age in (1, 2, 3) if (value := lag(age)) is not None]
    return {
        "lag1": lag(1), "lag7": lag(7), "lag14": lag(14),
        "mean3": mean(recent) if len(recent) >= 2 else None,
        "known3": len(recent),
    }


def main():
    rows = synthetic_panel()
    labels = indexed(rows)  # Keep the evaluation label snapshot fixed in this lab.
    events = [PublishedSale(r.sku, r.day, r.day+timedelta(days=1),r.sold)
              for r in rows if r.sold is not None]
    focus = START+timedelta(days=16)
    correction = PublishedSale("A", focus-timedelta(days=2),
                               focus+timedelta(days=1), 4)
    changed = events + [correction]
    original = lag_features(snapshot(events, focus), "A", focus)
    safe = lag_features(snapshot(changed, focus), "A", focus)
    archive = lag_features(snapshot(changed, focus+timedelta(days=2)), "A", focus)
    assert safe == original
    assert snapshot(changed, correction.published)["A",correction.day] == 4
    print(f"A {focus}: {safe}")
    print(f"early mean3={safe['mean3']} rebuilt from latest snapshot={archive['mean3']}")

    errors = [[], []]
    first, last = START+timedelta(days=14), START+timedelta(days=20)
    for sku, day in expected_keys(ASSORTMENT, first, last):
        report = lag_features(snapshot(changed,day), sku, day)
        a, b = report["lag7"], report["lag14"]
        actual = labels.get((sku,day))
        if a is not None and b is not None and actual is not None:
            errors[0].append(abs(a-actual))
            errors[1].append(abs(mean((a,b))-actual))
    print(f"common={len(errors[0])} lag7 MAE={mean(errors[0]):.2f} "
          f"average lags MAE={mean(errors[1]):.2f}")


if __name__ == "__main__":
    main()
