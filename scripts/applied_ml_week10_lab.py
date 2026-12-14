"""Week 10 lab: compare trees with OOB and temporal validation."""

from collections import Counter
from fractions import Fraction
from random import Random


# Ordered synthetic snapshots. All facts are mature within their window.
train = [
    (2, 0, 0), (2, 0, 0), (2, 1, 0), (2, 1, 0),
    (6, 0, 0), (6, 0, 1), (6, 1, 1), (6, 1, 1),
    (6, 1, 1), (6, 0, 0),
]
development = [
    (2, 0, 0), (2, 1, 0), (6, 0, 0),
    (6, 1, 1), (6, 1, 1), (2, 0, 0),
]
test = [(2, 0, 0), (2, 1, 1), (6, 0, 0), (6, 0, 1), (6, 1, 1), (6, 1, 1)]
names = ("km", "peak")


def gini(rows):
    p = Fraction(sum(row[-1] for row in rows), len(rows))
    return 2 * p * (1 - p)


def fit(rows, depth, width, rng):
    majority = int(2 * sum(row[-1] for row in rows) > len(rows))
    parent = gini(rows)
    if depth == 0 or parent == 0:
        return majority
    options = []
    columns = range(2) if width == 2 else sorted(rng.sample(range(2), width))
    for col in columns:
        values = sorted({row[col] for row in rows})
        for a, b in zip(values, values[1:]):
            threshold = Fraction(a + b, 2)
            left = [r for r in rows if r[col] <= threshold]
            right = [r for r in rows if r[col] > threshold]
            if min(len(left), len(right)) >= 2:
                score = (len(left) * gini(left) + len(right) * gini(right)) / len(rows)
                options.append((score, col, threshold, left, right))
    best = min(options, key=lambda option: option[:3], default=None)
    if best is None or best[0] >= parent:
        return majority
    _, col, threshold, left, right = best
    return col, threshold, fit(left, depth - 1, width, rng), fit(right, depth - 1, width, rng)


def predict(tree, x):
    while not isinstance(tree, int):
        col, threshold, left, right = tree
        tree = left if x[col] <= threshold else right
    return tree


def vote(trees, x):
    if not trees:
        raise ValueError("Voting needs at least one tree")
    return int(2 * sum(predict(tree, x) for tree in trees) > len(trees))


def decisions(trees, rows):
    return [vote(trees, row[:2]) for row in rows]


def errors(trees, rows):
    return sum(pred != row[-1] for pred, row in zip(decisions(trees, rows), rows))


def oob(ensemble, samples, rows, min_votes=1):
    if len(ensemble) != len(samples) or min_votes < 1:
        raise ValueError("Check ensemble, bootstrap sets or minimum votes")
    covered = []
    misses = []
    counts = Counter()
    for i, row in enumerate(rows):
        eligible = [tree for tree, seen in zip(ensemble, samples) if i not in seen]
        counts[len(eligible)] += 1
        if len(eligible) >= min_votes:
            covered.append(i)
            if vote(eligible, row[:2]) != row[-1]:
                misses.append(i)
    return covered, misses, counts


def permute(rows, col, order):
    if col not in range(len(names)) or sorted(order) != list(range(len(rows))):
        raise ValueError("Permute a feature with one use of each row index")
    return [tuple(rows[src][j] if j == col else value for j, value in enumerate(row))
            for row, src in zip(rows, order)]


def train_models(rows):
    bootstrap = Random(21)
    indices = [[bootstrap.randrange(len(rows)) for _ in rows] for _ in range(9)]
    samples = [[rows[i] for i in bag] for bag in indices]
    positions = [set(bag) for bag in indices]
    selectors = Random(11)
    models = {
        "single": [fit(rows, 2, 2, Random(11))],
        "bagging": [fit(bag, 2, 2, Random(11)) for bag in samples],
        "forest": [fit(bag, 2, 1, selectors) for bag in samples],
    }
    return models, positions


def choose_model(models, rows):
    if not rows:
        raise ValueError("No development orders")
    return min(models, key=lambda name: (errors(models[name], rows), len(models[name])))


def report_oob(name, trees, positions, rows, min_votes=1):
    covered, misses, counts = oob(trees, positions, rows, min_votes)
    frequency = ",".join(f"{n}:{counts[n]}" for n in sorted(counts))
    error = f"{len(misses)}/{len(covered)}" if covered else "undefined"
    print(f"{name} OOB min={min_votes} coverage={len(covered)}/{len(rows)} "
          f"errors={error} wrong={misses} votes={frequency}")


def report_future(name, trees, rows):
    preds = decisions(trees, rows)
    pairs = list(zip(preds, (row[-1] for row in rows)))
    fp = pairs.count((1, 0))
    fn = pairs.count((0, 1))
    wrong = [f"T{i}" for i, (pred, y) in enumerate(pairs, 1) if pred != y]
    print(f"{name} future errors={fp+fn}/{len(rows)} FP={fp} FN={fn} "
          f"cost={fp+5*fn} wrong={','.join(wrong)}")


def main():
    models, positions = train_models(train)
    for name in ("bagging", "forest"):
        report_oob(name, models[name], positions, train)
        report_oob(name, models[name], positions, train, min_votes=3)

    for name, trees in models.items():
        print(f"{name} development errors={errors(trees, development)}/{len(development)}")
    chosen = choose_model(models, development)
    print(f"frozen model={chosen}")

    forest = models["forest"]
    origin = errors(forest, development)
    original_decisions = decisions(forest, development)
    rng = Random(9)
    orders = []
    for _ in range(3):
        order = list(range(len(development)))
        rng.shuffle(order)
        orders.append(order)
    for col, field in enumerate(names):
        perturbed = [permute(development, col, order) for order in orders]
        delta = [errors(forest, rows) - origin for rows in perturbed]
        changed = [
            sum(a != b for a, b in zip(original_decisions, decisions(forest, rows)))
            for rows in perturbed
        ]
        print(f"forest development {field}: extra errors={delta} changed decisions={changed}")

    for name, trees in models.items():
        report_future(name, trees, test)


if __name__ == "__main__":
    main()
