"""Week 9 lab: audit feature versions and freeze tree depth before test."""

from dataclasses import dataclass, replace
from fractions import Fraction


@dataclass(frozen=True)
class Version:
    value: int
    effective_at: int
    available_at: int
    revision: int


@dataclass(frozen=True)
class Order:
    key: str
    issued_at: int
    label_at: int
    late: int
    features: dict


def make_orders(prefix, issued_at, records, delayed=None):
    orders = []
    for i, (km, peak, late, archive_delay) in enumerate(records, 1):
        label_at = delayed[1] if delayed is not None and i == delayed[0] else issued_at + 30
        features = {
            "km": (Version(km, issued_at, issued_at, 1),),
            "peak": (Version(peak, issued_at, issued_at - 5, 1),),
            "archive_delay": (Version(archive_delay, label_at, label_at, 1),),
        }
        orders.append(Order(f"{prefix}{i}", issued_at, label_at, late, features))
    return orders


TRAIN = make_orders("L", 100, [
    (2, 0, 0, -3), (2, 0, 0, -2), (2, 1, 0, 0), (2, 1, 0, -1),
    (6, 0, 0, -2), (6, 0, 1, 3), (6, 1, 1, 5), (6, 1, 1, 2),
    (2, 1, 1, 1),
], delayed=(9, 170))
VALIDATION = make_orders("V", 200, [
    (2, 1, 0, -1), (6, 0, 0, -1), (6, 0, 0, -2), (6, 1, 1, 1),
])
TEST = make_orders("T", 300, [
    (2, 1, 0, -1), (6, 0, 0, -2), (6, 0, 1, 2),
    (6, 1, 1, 4), (2, 0, 1, 1), (6, 0, 0, 0),
], delayed=(3, 380))

LIVE = ("km", "peak")
FN_COST = 5


def project(order, fields):
    cutoff = order.issued_at
    values = []
    for field in fields:
        visible = [
            version for version in order.features.get(field, ())
            if version.effective_at <= cutoff and version.available_at <= cutoff
        ]
        if not visible:
            raise ValueError(f"{order.key}: {field} unavailable at release")
        version = max(visible, key=lambda version: (version.effective_at, version.revision))
        values.append(version.value)
    return tuple(values)


def snapshot(orders, fields, cutoff):
    return [
        (order, project(order, fields))
        for order in orders if order.issued_at <= cutoff
    ]


def mature_rows(snapshot_rows, cutoff):
    return [(x, order.late) for order, x in snapshot_rows if order.label_at <= cutoff]


def gini(rows):
    p = Fraction(sum(y for _, y in rows), len(rows))
    return 2 * p * (1 - p)


def fit(rows, depth, min_leaf=2):
    if not rows or depth < 0 or min_leaf < 1:
        raise ValueError("Check training data, depth and minimum leaf size")
    majority = int(2 * sum(y for _, y in rows) > len(rows))
    parent = gini(rows)
    if depth == 0 or parent == 0:
        return majority
    options = []
    for col in range(len(rows[0][0])):
        values = sorted({x[col] for x, _ in rows})
        for a, b in zip(values, values[1:]):
            threshold = Fraction(a + b, 2)
            left = [r for r in rows if r[0][col] <= threshold]
            right = [r for r in rows if r[0][col] > threshold]
            if min(len(left), len(right)) >= min_leaf:
                score = (len(left) * gini(left) + len(right) * gini(right)) / len(rows)
                options.append((score, col, threshold, left, right))
    best = min(options, key=lambda option: option[:3], default=None)
    if best is None or best[0] >= parent:
        return majority
    _, col, threshold, left, right = best
    return col, threshold, fit(left, depth - 1, min_leaf), fit(right, depth - 1, min_leaf)


def predict(tree, x):
    while not isinstance(tree, int):
        col, threshold, left, right = tree
        tree = left if x[col] <= threshold else right
    return tree


def metrics(tree, rows):
    pairs = [(predict(tree, x), y) for x, y in rows]
    tp, fp, fn, tn = [pairs.count(pair) for pair in [(1, 1), (1, 0), (0, 1), (0, 0)]]
    return tp, fp, fn, tn, fp + FN_COST * fn


def choose_depth(models, rows):
    if not rows:
        raise ValueError("No validation labels")
    return min(models, key=lambda depth: (metrics(models[depth], rows)[-1], depth))


def report(name, tree, issued, cutoff):
    closed = mature_rows(issued, cutoff)
    alerts = sum(predict(tree, x) for _, x in issued)
    tp, fp, fn, tn, cost = metrics(tree, closed)
    print(
        f"{name}: known={len(closed)}/{len(issued)} alerts={alerts} "
        f"TP={tp} FP={fp} FN={fn} TN={tn} cost={cost}"
    )


def late_changes(order):
    features = dict(order.features)
    # Corrections apply to the original assignment but appear after release.
    for field, value in (("km", 2), ("peak", 0)):
        features[field] += (Version(value, order.issued_at, order.issued_at + 12, 2),)
    # The label and its publication stay fixed for this counterfactual.
    features["archive_delay"] += (Version(999, order.label_at, order.label_at + 1, 2),)
    return replace(order, features=features)


def main():
    try:
        project(TRAIN[0], LIVE + ("archive_delay",))
    except ValueError as exc:
        print(f"audit: {exc}")
    else:
        raise AssertionError("Future feature passed the audit")

    training = snapshot(TRAIN, LIVE, 150)
    training_rows = mature_rows(training, 150)
    validation_rows = mature_rows(snapshot(VALIDATION, LIVE, 250), 250)
    print(f"training known={len(training_rows)}/{len(training)}")
    models = {d: fit(training_rows, d) for d in (0, 1, 2)}
    for depth, model in models.items():
        tp, fp, fn, tn, cost = metrics(model, validation_rows)
        print(f"validation depth={depth}: TP={tp} FP={fp} FN={fn} TN={tn} cost={cost}")
    chosen = choose_depth(models, validation_rows)
    print(f"frozen depth={chosen}")

    issued = snapshot(TEST, LIVE, 300)
    revised = snapshot([late_changes(order) for order in TEST], LIVE, 300)
    assert [x for _, x in issued] == [x for _, x in revised]
    assert mature_rows(issued, 400) == mature_rows(revised, 400)
    assert [predict(models[chosen], x) for _, x in issued] == [
        predict(models[chosen], x) for _, x in revised
    ]
    report("early chosen", models[chosen], issued, 350)
    report("test baseline", models[0], issued, 400)
    report("test chosen", models[chosen], issued, 400)
    print("Late revisions and archive correction: snapshots and predictions match")


if __name__ == "__main__":
    main()
