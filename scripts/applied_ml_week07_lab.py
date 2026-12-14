"""Fit delivery minutes, freeze an alert rule, and score later orders."""

from dataclasses import dataclass
from fractions import Fraction
from math import inf
from statistics import mean
from typing import Optional


@dataclass(frozen=True)
class Order:
    id: str
    assigned: int
    km: int
    peak: Optional[int]
    promised: int
    actual: Optional[int]
    known: Optional[int]


@dataclass(frozen=True)
class Forecast:
    id: str
    base_minutes: Fraction
    model_minutes: Fraction
    score: Fraction


FIT_AT = 70
FREEZE_AT = 150
CHOICES = (-2, 0, 3, inf)
CAPACITY = 3

ORDERS = [
    Order("T1", 10, 1, 0, 15, 12, 22),
    Order("T2", 20, 3, 0, 20, 16, 36),
    Order("T3", 30, 1, 1, 23, 20, 50),
    Order("T4", 40, 3, 1, 25, 24, 64),
    Order("P0", 65, 3, 1, 24, 26, 91),
    Order("V1", 70, 2, 1, 18, 24, 94),
    Order("V2", 80, 2, 0, 12, 12, 92),
    Order("V3", 90, 3, 1, 24, 26, 116),
    Order("V4", 100, 3, 0, 18, 21, 121),
    Order("V5", 110, 1, 1, 24, 23, 133),
    Order("V6", 120, 1, 0, 13, 12, 132),
    Order("C1", 150, 2, 1, 20, 23, 173),
    Order("C2", 160, 2, 0, 14, 13, 173),
    Order("C3", 170, 3, 1, 26, 29, 199),
    Order("C4", 180, 3, 0, 18, 16, 196),
    Order("C5", 190, 1, 1, 25, 24, 214),
    Order("C6", 200, 2, 1, 21, 25, 245),
]


def actual_at(order, report_at):
    if order.actual is None or order.known is None or order.known > report_at:
        return None
    return order.actual


def split(orders, fit_at, freeze_at):
    if len({r.id for r in orders}) != len(orders):
        raise ValueError("Duplicate order ID")
    if fit_at >= freeze_at:
        raise ValueError("Score training must end before threshold selection ends")
    before_fit = [r for r in orders if r.assigned < fit_at]
    train = [r for r in before_fit if actual_at(r, fit_at) is not None]
    validation = [r for r in orders if fit_at <= r.assigned < freeze_at]
    test = [r for r in orders if r.assigned >= freeze_at]
    return train, validation, test, len(before_fit) - len(train)


def fit(rows):
    if {r.peak for r in rows} != {0, 1}:
        raise ValueError("Both peak groups are required")
    centers = {}
    for peak in (0, 1):
        group = [r for r in rows if r.peak == peak]
        centers[peak] = (
            mean(Fraction(r.km) for r in group),
            mean(Fraction(r.actual) for r in group),
        )
    cross = spread = 0
    for order in rows:
        center_km, center_minutes = centers[order.peak]
        dx = order.km - center_km
        cross += dx * (order.actual - center_minutes)
        spread += dx ** 2
    if not spread:
        raise ValueError("Need distance variation within a group")
    slope = cross / spread
    intercepts = {peak: y - slope*x for peak, (x, y) in centers.items()}
    return slope, intercepts


def predict(rows, model, base_minutes):
    slope, intercepts = model
    base_minutes = Fraction(base_minutes)
    results = {}
    for order in rows:
        minutes = base_minutes if order.peak is None else intercepts[order.peak] + slope*order.km
        results[order.id] = Forecast(order.id, base_minutes, minutes, minutes - order.promised)
    return results


def evaluate(rows, forecasts, threshold, report_at):
    expected = [r for r in rows if r.assigned <= report_at]
    issued = known = tp = fp = fn = tn = 0
    base_error = model_error = 0
    for order in expected:
        forecast = forecasts[order.id]
        alert = forecast.score >= threshold
        issued += alert
        actual = actual_at(order, report_at)
        if actual is None:
            continue
        known += 1
        late = actual > order.promised
        tp += alert and late
        fp += alert and not late
        fn += not alert and late
        tn += not alert and not late
        base_error += abs(actual - forecast.base_minutes)
        model_error += abs(actual - forecast.model_minutes)
    assert tp + fp + fn + tn == known
    return {
        "expected": len(expected), "known": known, "issued": issued,
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "cost": fp + 5*fn if known else None,
        "base_mae": base_error / known if known else None,
        "model_mae": model_error / known if known else None,
    }


def choose(validation, forecasts, choices, capacity, freeze_at):
    if not validation or any(r.assigned >= freeze_at or actual_at(r, freeze_at) is None for r in validation):
        raise ValueError("Threshold selection requires a nonempty closed validation window")
    feasible = []
    for threshold in choices:
        result = evaluate(validation, forecasts, threshold, freeze_at)
        if result["issued"] <= capacity:
            feasible.append((result["cost"], -threshold))
    if not feasible:
        raise ValueError("No threshold fits the validation capacity")
    return -min(feasible)[1]


def main():
    train, validation, test, pending_train = split(ORDERS, FIT_AT, FREEZE_AT)
    model = fit(train)
    slope, intercepts = model
    constant = mean(Fraction(r.actual) for r in train)
    selection_forecasts = predict(validation, model, constant)
    threshold = choose(validation, selection_forecasts, CHOICES, CAPACITY, FREEZE_AT)
    assert (slope, intercepts) == (2, {0: 10, 1: 18})
    assert threshold == 0
    assert choose(validation, selection_forecasts, CHOICES, 6, FREEZE_AT) == -2

    print(f"Training: {len(train)} closed, {pending_train} pending before fit")
    print(f"Minutes = {intercepts[0]} + {slope}*km + {intercepts[1]-intercepts[0]}*peak")
    for candidate in CHOICES:
        metrics = evaluate(validation, selection_forecasts, candidate, FREEZE_AT)
        print(f"Selection t={candidate}: alerts={metrics['issued']} cost={metrics['cost']}")
    print(f"Frozen threshold={threshold}, limit={CAPACITY}")

    forecasts = predict(test, model, constant)
    for order in test:
        row = forecasts[order.id]
        print(f"{row.id}: pred={row.model_minutes} promised={order.promised} score={row.score} alert={row.score >= threshold}")
    for report_at in (225, 250):
        chosen = evaluate(test, forecasts, threshold, report_at)
        off = evaluate(test, forecasts, inf, report_at)
        print(f"Report {report_at}: known={chosen['known']}/{chosen['expected']} alerts={chosen['issued']}")
        print(f"  MAE constant={float(chosen['base_mae']):.2f} regression={float(chosen['model_mae']):.2f}")
        print(f"  Chosen TP={chosen['tp']} FP={chosen['fp']} FN={chosen['fn']} TN={chosen['tn']} cost={chosen['cost']}; off cost={off['cost']}")

    early = evaluate(test, forecasts, threshold, 225)
    late = evaluate(test, forecasts, threshold, 250)
    assert (early["known"], early["tp"], late["known"], late["tp"]) == (5, 1, 6, 2)
    assert early["issued"] == late["issued"] == 3
    assert early["cost"] == late["cost"] == 6


if __name__ == "__main__":
    main()
