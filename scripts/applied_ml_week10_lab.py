"""Week 10 lab: compare trees with OOB and temporal validation."""

from fractions import Fraction
from random import Random

train = [(2,0,0), (2,0,0), (2,1,0), (2,1,0),
         (6,0,0), (6,0,1), (6,1,1), (6,1,1), (6,1,1), (6,0,0)]
development = [(2,0,0), (2,1,0), (6,0,0), (6,1,1), (6,1,1), (2,0,0)]
test = [(2,0,0), (2,1,1), (6,0,0), (6,0,1), (6,1,1), (6,1,1)]
names = ("km", "peak")

def gini(rows):
    p = Fraction(sum(row[-1] for row in rows), len(rows))
    return 2*p*(1-p)

def fit(rows, depth, width, rng):
    majority = int(2*sum(row[-1] for row in rows) > len(rows))
    parent = gini(rows)
    if depth == 0 or parent == 0:
        return majority
    options = []
    columns = range(2) if width == 2 else sorted(rng.sample(range(2), width))
    for col in columns:
        values = sorted({row[col] for row in rows})
        for a, b in zip(values, values[1:]):
            t = (a+b)/2
            left = [r for r in rows if r[col] <= t]
            right = [r for r in rows if r[col] > t]
            if min(len(left), len(right)) >= 2:
                imp = (len(left)*gini(left) + len(right)*gini(right))/len(rows)
                options.append((imp, col, t, left, right))
    best = min(options, default=None)
    if best is None or best[0] >= parent:
        return majority
    _, col, t, left, right = best
    return col, t, fit(left, depth-1, width, rng), fit(right, depth-1, width, rng)

def predict(tree, row):
    while not isinstance(tree, int):
        col, t, left, right = tree
        tree = left if row[col] <= t else right
    return tree


def vote(trees, row):
    return int(2*sum(predict(tree, row) for tree in trees) > len(trees))


def errors(trees, rows):
    return sum(vote(trees, row) != row[-1] for row in rows)


def oob(ensemble, samples, rows):
    covered = mistakes = 0
    for i, row in enumerate(rows):
        eligible = [tree for tree, seen in zip(ensemble, samples) if i not in seen]
        if eligible:
            covered += 1
            mistakes += vote(eligible, row) != row[-1]
    return covered, mistakes


def permute(rows, col, order):
    return [tuple(rows[src][j] if j == col else row[j] for j in range(len(row)))
            for row, src in zip(rows, order)]


def main():
    bootstrap = Random(21)
    indices = [[bootstrap.randrange(len(train)) for _ in train] for _ in range(9)]
    samples = [[train[i] for i in bag] for bag in indices]
    positions = [set(bag) for bag in indices]
    selectors = Random(11)
    models = {
        "single": [fit(train, 2, 2, Random(11))],
        "bagging": [fit(bag, 2, 2, Random(11)) for bag in samples],
        "forest": [fit(bag, 2, 1, selectors) for bag in samples],
    }
    for name in ("bagging", "forest"):
        covered, mistakes = oob(models[name], positions, train)
        print(f"{name} OOB coverage={covered}/{len(train)} errors={mistakes}/{covered}")

    for name, trees in models.items():
        print(f"{name} development errors={errors(trees, development)}/{len(development)}")
    chosen = min(models, key=lambda name: (errors(models[name], development), len(models[name])))
    print(f"frozen model={chosen}")

    forest = models["forest"]
    origin = errors(forest, development)
    rng = Random(9)
    orders = []
    for _ in range(3):
        order = list(range(len(development)))
        rng.shuffle(order)
        orders.append(order)
    for col, field in enumerate(names):
        perturbed = [permute(development, col, order) for order in orders]
        assert all([r[-1] for r in rows] == [r[-1] for r in development]
                   for rows in perturbed)
        delta = [errors(forest, rows) - origin for rows in perturbed]
        print(f"forest development {field}: extra errors={delta}")

    assert chosen == "single"
    for name in models:
        print(f"{name} future errors={errors(models[name], test)}/{len(test)}")


if __name__ == "__main__":
    main()
