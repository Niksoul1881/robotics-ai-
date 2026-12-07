"""Week 7 lab: forecast delivery minutes, then select an alert threshold."""

from dataclasses import dataclass
from statistics import mean


@dataclass(frozen=True)
class Order:
    km: int
    peak: int
    promised: int
    actual: int


TRAIN = [
    Order(1, 0, 15, 12), Order(3, 0, 20, 16),
    Order(1, 1, 23, 20), Order(3, 1, 25, 24),
]
VALIDATION = [
    Order(2, 1, 18, 24), Order(2, 0, 12, 12),
    Order(3, 1, 24, 26), Order(3, 0, 18, 21),
    Order(1, 1, 24, 23), Order(1, 0, 13, 12),
]
TEST = [
    Order(2, 1, 20, 23), Order(2, 0, 14, 13), Order(3, 1, 26, 29),
    Order(3, 0, 18, 16), Order(1, 1, 25, 24),
]


def fit(rows):
    centers = {}
    for peak in (0, 1):
        group = [r for r in rows if r.peak == peak]
        if not group:
            raise ValueError("Both peak groups are required")
        centers[peak] = (mean(r.km for r in group), mean(r.actual for r in group))
    offsets = [(r.km - centers[r.peak][0], r.actual - centers[r.peak][1])
               for r in rows]
    spread = sum(x*x for x, _ in offsets)
    if not spread:
        raise ValueError("Need distance variation within a group")
    slope = sum(x*y for x, y in offsets) / spread
    intercepts = {peak: y - slope*x for peak, (x, y) in centers.items()}
    return slope, intercepts


def predict(km, peak, model):
    slope, intercepts = model
    return intercepts[peak] + slope*km


def metrics(rows, predictions, threshold):
    if len(rows) != len(predictions):
        raise ValueError("Every order needs one prediction")
    tp = fp = fn = tn = 0
    for order, prediction in zip(rows, predictions):
        alert = prediction - order.promised >= threshold
        late = order.actual > order.promised
        tp += alert and late
        fp += alert and not late
        fn += not alert and late
        tn += not alert and not late
    return tp, fp, fn, tn, fp + 5*fn


def choose_threshold(rows, predictions, choices, capacity):
    eligible = []
    for threshold in choices:
        tp, fp, _, _, cost = metrics(rows, predictions, threshold)
        if tp + fp <= capacity:
            eligible.append((cost, -threshold, threshold))
    if not eligible:
        raise ValueError("No threshold fits the validation capacity")
    return min(eligible)[2]


def main():
    model = fit(TRAIN)
    slope, intercepts = model
    valid_predictions = [predict(r.km, r.peak, model) for r in VALIDATION]
    choices = (-2, 0, 3, float("inf"))
    threshold = choose_threshold(VALIDATION, valid_predictions, choices, 3)
    assert threshold == 0
    assert choose_threshold(VALIDATION, valid_predictions, choices, 6) == -2
    assert metrics([Order(2, 0, 14, 14)], [14], 0) == (0, 1, 0, 0, 1)

    print(f"minutes={intercepts[0]:.0f}+{slope:.0f}*km+{intercepts[1]-intercepts[0]:.0f}*peak")
    for t in choices:
        tp, fp, _, _, cost = metrics(VALIDATION, valid_predictions, t)
        print(f"validation t={t}: alerts={tp+fp} cost={cost}")
    print(f"frozen threshold={threshold}")

    predictions = [predict(r.km, r.peak, model) for r in TEST]
    constant = mean(r.actual for r in TRAIN)
    base_mae = mean(abs(r.actual - constant) for r in TEST)
    model_mae = mean(abs(r.actual - y) for r, y in zip(TEST, predictions))
    print(f"test MAE: constant={base_mae:.2f} regression={model_mae:.2f}")
    for label, t in [("chosen", threshold), ("never alert", float("inf"))]:
        tp, fp, fn, tn, cost = metrics(TEST, predictions, t)
        print(f"test {label}: TP={tp} FP={fp} FN={fn} TN={tn} cost={cost}")


if __name__ == "__main__":
    main()
