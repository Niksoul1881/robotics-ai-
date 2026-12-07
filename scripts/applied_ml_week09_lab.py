"""Week 9 lab: audit publication time and freeze tree depth before test."""

from dataclasses import dataclass, replace
from fractions import Fraction


@dataclass(frozen=True)
class Order:
    km: int
    peak: int
    late: int
    archive_delay: int


TRAIN = [
    Order(2, 0, 0, -3), Order(2, 0, 0, -2),
    Order(2, 1, 0, 0), Order(2, 1, 0, -1),
    Order(6, 0, 0, -2), Order(6, 0, 1, 3),
    Order(6, 1, 1, 5), Order(6, 1, 1, 2),
]
VALIDATION = [Order(2, 1, 0, -1), Order(6, 0, 0, -1),
              Order(6, 0, 0, -2), Order(6, 1, 1, 1)]
TEST = [Order(2, 1, 0, -1), Order(6, 0, 0, -2),
        Order(6, 0, 1, 2), Order(6, 1, 1, 4),
        Order(2, 0, 1, 1), Order(6, 0, 0, 0)]

# Synthetic relative publication minutes. Production audits use per-row timestamps.
FEATURE_MINUTE = {"km": 0, "peak": -5, "archive_delay": 30}
LIVE = ("km", "peak")


def project(order, fields, cutoff=0):
    for field in fields:
        if FEATURE_MINUTE[field] > cutoff:
            raise ValueError(f"{field} unavailable at release")
    return tuple(getattr(order, field) for field in fields)


def dataset(orders, fields):
    return [(project(order, fields), order.late) for order in orders]


def gini(rows):
    p = Fraction(sum(y for _, y in rows), len(rows))
    return 2*p*(1-p)


def fit(rows, depth, min_leaf=2):
    majority = int(2*sum(y for _, y in rows) > len(rows))
    parent = gini(rows)
    if depth == 0 or parent == 0:
        return majority
    options = []
    for col in range(len(rows[0][0])):
        values = sorted({x[col] for x, _ in rows})
        for a, b in zip(values, values[1:]):
            t = (a+b)/2
            left = [r for r in rows if r[0][col] <= t]
            right = [r for r in rows if r[0][col] > t]
            if min(len(left), len(right)) >= min_leaf:
                score = (len(left)*gini(left) + len(right)*gini(right))/len(rows)
                options.append((score, col, t, left, right))
    best = min(options, default=None)
    if best is None or best[0] >= parent:
        return majority
    _, col, t, left, right = best
    return col, t, fit(left, depth-1, min_leaf), fit(right, depth-1, min_leaf)


def predict(tree, x):
    while not isinstance(tree, int):
        col, t, left, right = tree
        tree = left if x[col] <= t else right
    return tree


def metrics(tree, rows):
    pairs = [(predict(tree, x), y) for x, y in rows]
    tp, fp, fn, tn = [pairs.count(pair) for pair in [(1, 1), (1, 0), (0, 1), (0, 0)]]
    return tp, fp, fn, tn, fp + 5*fn


def main():
    try:
        project(TRAIN[0], LIVE + ("archive_delay",))
    except ValueError as exc:
        print(f"audit: {exc}")
    else:
        raise AssertionError("Future feature passed the audit")

    training = dataset(TRAIN, LIVE)
    validation = dataset(VALIDATION, LIVE)
    models = {d: fit(training, d) for d in (0, 1, 2)}
    for depth, model in models.items():
        print(f"validation depth={depth} cost={metrics(model, validation)[-1]}")
    chosen = min(models, key=lambda depth: (metrics(models[depth], validation)[-1], depth))
    assert chosen == 2
    print(f"frozen depth={chosen}")

    test = dataset(TEST, LIVE)
    assert test == dataset([replace(order, archive_delay=999) for order in TEST], LIVE)
    for name, model in [("baseline", models[0]), ("chosen", models[chosen])]:
        tp, fp, fn, tn, cost = metrics(model, test)
        print(f"test {name}: TP={tp} FP={fp} FN={fn} TN={tn} cost={cost}")
    print("Late archival update check: OK")


if __name__ == "__main__":
    main()
