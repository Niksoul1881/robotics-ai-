"""Week 11 lab: train, stop, tune alert policies, and score one future batch."""

from math import exp, log
from statistics import mean

train = [(1,0), (2,0), (3,1), (4,0), (5,1), (6,1)]
validation = [(1,0), (2,0), (3,0), (4,0), (5,0), (6,1)]
policy_window = [(2,0), (3,1), (4,0), (5,1), (6,1)]
test = [(1,0), (2,0), (5,1), (5,1), (6,0)]
rate = 1.0
prior = mean(y for _, y in train)
initial = log(prior / (1-prior))

def probability(x, trees):
    z = initial + rate*sum(lo if x <= t else hi for _, t, lo, hi in trees)
    return 1/(1+exp(-z))

def fit_step(rows):
    xs = sorted({x for x, _ in rows})
    options = []
    for a, b in zip(xs, xs[1:]):
        t = (a+b)/2
        left = [r for x, r in rows if x <= t]
        right = [r for x, r in rows if x > t]
        lo, hi = mean(left), mean(right)
        error = sum((r-lo)**2 for r in left) + sum((r-hi)**2 for r in right)
        options.append((error, t, lo, hi))
    return min(options)

def score(rows, trees):
    return mean(-log(p if y else 1-p)
                for x, y in rows for p in [probability(x, trees)])


def choose_steps():
    trees = []
    best = score(validation, trees), 0
    stale = 0
    for step in range(1, 21):
        residuals = [(x, y-probability(x, trees)) for x, y in train]
        trees.append(fit_step(residuals))
        loss = score(validation, trees)
        if loss < best[0]:
            best = loss, step
            stale = 0
        else:
            stale += 1
            if stale == 2:
                break
    return trees[:best[1]], len(trees)


def fit_logistic(rows):
    b = w = 0.0
    for _ in range(120):
        errors = [(x-3.5, 1/(1+exp(-(b+w*(x-3.5))))-y) for x, y in rows]
        b -= .2*mean(error for _, error in errors)
        w -= .2*mean(x*error for x, error in errors)
    return lambda x: 1/(1+exp(-(b+w*(x-3.5))))


def ranked_alerts(rows, predict, threshold, capacity=2):
    # Row positions are unique order keys for this exercise.
    risks = [(predict(x), i) for i, (x, _) in enumerate(rows)]
    eligible = [(p, i) for p, i in risks if p >= threshold]
    return {i for _, i in sorted(eligible, key=lambda elem: (-elem[0], elem[1]))[:capacity]}


def outcomes(rows, alerts):
    tp = sum(i in alerts and y == 1 for i, (_, y) in enumerate(rows))
    fp = len(alerts)-tp
    fn = sum(y for _, y in rows)-tp
    tn = len(rows)-tp-fp-fn
    return tp, fp, fn, tn


def costs(rows, alerts):
    return [int(i in alerts) if y == 0 else 5*int(i not in alerts)
            for i, (_, y) in enumerate(rows)]


def threshold_for(rows, predict):
    options = [
        (sum(costs(rows, ranked_alerts(rows, predict, t))), -t)
        for t in (.35, .50, .65, .80, float("inf"))
    ]
    optimum, neg = min(options)
    return -neg, optimum


def log_loss(rows, predict):
    return mean(-log(p if y else 1-p) for x, y in rows for p in [predict(x)])


def main():
    trees, visited = choose_steps()
    assert len(trees) == 3 and visited == 5
    print(f"boosting explored={visited} frozen trees={len(trees)}")
    models = {"logistic": fit_logistic(train),
              "boosting": lambda x: probability(x, trees)}
    thresholds = {}
    for name, predict in models.items():
        thresholds[name], cost = threshold_for(policy_window, predict)
        print(f"policy {name}: threshold={thresholds[name]:.2f} cost={cost}")
    print(f"future no-alert cost={sum(costs(test, set()))}")
    future_cost = {}
    for name, predict in models.items():
        alerts = ranked_alerts(test, predict, thresholds[name])
        assert len(alerts) <= 2
        tp, fp, fn, tn = outcomes(test, alerts)
        future_cost[name] = costs(test, alerts)
        print(f"future {name}: loss={log_loss(test,predict):.3f} "
              f"TP={tp} FP={fp} FN={fn} TN={tn} cost={sum(future_cost[name])}")
    for i, (a, b) in enumerate(zip(future_cost["logistic"], future_cost["boosting"]), 1):
        if a != b:
            print(f"order T{i}: boosting-logistic={b-a:+d}")


if __name__ == "__main__":
    main()
