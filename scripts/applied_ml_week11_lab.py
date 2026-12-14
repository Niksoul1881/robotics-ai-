"""Week 11 lab: train, stop, tune alert policies, and score one future batch."""

from dataclasses import dataclass, replace
from math import exp, isclose, log, log1p
from statistics import mean


@dataclass(frozen=True)
class Order:
    key: str
    km: int
    assigned_at: int
    label_at: int
    late: int


def batch(prefix, start, records, delayed=None):
    rows = []
    for i, (km, late) in enumerate(records, 1):
        assigned = start + i
        label_at = delayed[1] if delayed is not None and i == delayed[0] else assigned + 30
        rows.append(Order(f"{prefix}{i}", km, assigned, label_at, late))
    return rows


train = batch("L", 100, [(1, 0), (2, 0), (3, 1), (4, 0), (5, 1), (6, 1)])
validation = batch("V", 200, [(1, 0), (2, 0), (3, 0), (4, 0), (5, 0), (6, 1)])
policy_window = batch("P", 300, [(2, 0), (3, 1), (4, 0), (5, 1), (6, 1)])
test = batch("T", 400, [(1, 0), (2, 0), (5, 1), (5, 1), (6, 0)], delayed=(4, 480))
rate = 1.0
capacity = 2


def known_at(rows, cutoff):
    return [row for row in rows if row.assigned_at <= cutoff and row.label_at <= cutoff]


def sigmoid(z):
    if z >= 0:
        return 1 / (1 + exp(-z))
    e = exp(z)
    return e / (1 + e)


def loss_at(z, y):
    margin = -z if y == 1 else z
    return max(0.0, margin) + log1p(exp(-abs(margin)))


def logit_at(x, initial, trees):
    return initial + rate * sum(low if x <= t else high for t, low, high in trees)


def fit_step(targets):
    values = sorted({x for x, _ in targets})
    options = []
    for a, b in zip(values, values[1:]):
        threshold = (a + b) / 2
        left = [r for x, r in targets if x <= threshold]
        right = [r for x, r in targets if x > threshold]
        low, high = mean(left), mean(right)
        sse = sum((r - low) ** 2 for r in left) + sum((r - high) ** 2 for r in right)
        options.append((sse, threshold, low, high))
    best = min(option[0] for option in options)
    return next(
        (threshold, low, high) for sse, threshold, low, high in options
        if isclose(sse, best, rel_tol=0, abs_tol=1e-12)
    )


def log_loss(rows, predict_logit):
    return mean(loss_at(predict_logit(row.km), row.late) for row in rows)


def choose_steps(training, development, patience=2, max_steps=20):
    if {row.late for row in training} != {0, 1} or not development:
        raise ValueError("Both training classes and a nonempty development window are required")
    prior = mean(row.late for row in training)
    initial = log(prior) - log1p(-prior)
    trees = []
    history = [log_loss(development, lambda x: initial)]
    best_step = stale = 0
    for step in range(1, max_steps + 1):
        targets = [(row.km, row.late - sigmoid(logit_at(row.km, initial, trees)))
                   for row in training]
        trees.append(fit_step(targets))
        loss = log_loss(development, lambda x: logit_at(x, initial, trees))
        history.append(loss)
        if loss < history[best_step]:
            best_step, stale = step, 0
        else:
            stale += 1
            if stale >= patience:
                break
    return initial, tuple(trees[:best_step]), history


def fit_logistic(rows):
    bias = weight = 0.0
    for _ in range(120):
        errors = [(row.km - 3.5, sigmoid(bias + weight * (row.km - 3.5)) - row.late)
                  for row in rows]
        bias -= .2 * mean(error for _, error in errors)
        weight -= .2 * mean(x * error for x, error in errors)
    return lambda x: bias + weight * (x - 3.5)


def ranked_alerts(rows, predict_logit, threshold, max_reviews=capacity):
    # The known label is not an input. Ties use arrival time, then stable key.
    if max_reviews < 0:
        raise ValueError("Review budget cannot be negative")
    eligible = []
    for row in rows:
        probability = sigmoid(predict_logit(row.km))
        if probability >= threshold:
            eligible.append((-probability, row.assigned_at, row.key))
    return tuple(key for _, _, key in sorted(eligible)[:max_reviews])


def outcomes(rows, alerts):
    pairs = [(row.key in alerts, row.late) for row in rows]
    return tuple(pairs.count(pair) for pair in ((True, 1), (True, 0), (False, 1), (False, 0)))


def costs(rows, alerts):
    return {row.key: (int(row.key in alerts) if row.late == 0 else
                      5 * int(row.key not in alerts))
            for row in rows}


def threshold_for(rows, predict_logit):
    options = [
        (sum(costs(rows, ranked_alerts(rows, predict_logit, t)).values()), -t)
        for t in (.35, .50, .65, .80, float("inf"))
    ]
    optimum, negative = min(options)
    return -negative, optimum


def report(rows, alerts, models, cutoff):
    known = known_at(rows, cutoff)
    print(f"minute={cutoff} known={len(known)}/{len(rows)} no-alert cost={sum(costs(known, ()).values())}")
    by_key = {}
    for name, predict_logit in models.items():
        tp, fp, fn, tn = outcomes(known, alerts[name])
        by_key[name] = costs(known, alerts[name])
        loss = f"{log_loss(known, predict_logit):.4f}" if known else "undefined"
        print(f"  {name}: loss={loss} sent={len(alerts[name])} "
              f"TP={tp} FP={fp} FN={fn} TN={tn} cost={sum(by_key[name].values())}")
    delta = {key: by_key["boosting"][key] - cost for key, cost in by_key["logistic"].items()}
    print(f"  boosting-logistic={sum(delta.values()):+d} changed={[(k, v) for k, v in delta.items() if v]}")


def main():
    training = known_at(train, 150)
    stopping = known_at(validation, 250)
    tuning = known_at(policy_window, 350)
    initial, trees, history = choose_steps(training, stopping)
    print(f"boosting explored={len(history)-1} frozen trees={len(trees)}")
    print("stopping losses=" + ",".join(f"{loss:.4f}" for loss in history))
    models = {
        "logistic": fit_logistic(training),
        "boosting": lambda x: logit_at(x, initial, trees),
    }
    thresholds = {}
    for name, predict_logit in models.items():
        thresholds[name], cost = threshold_for(tuning, predict_logit)
        print(f"policy {name}: threshold={thresholds[name]:.2f} cost={cost}")

    # The full batch has arrived at minute 405, before any test label is ready.
    alerts = {name: ranked_alerts(test, model, thresholds[name]) for name, model in models.items()}
    for name, queue in alerts.items():
        print(f"frozen {name} queue={','.join(queue)}")
    report(test, alerts, models, 450)
    report(test, alerts, models, 500)

    # Sensitivity only: move T5 ahead of the other equal-risk orders.
    tie_case = [replace(row, assigned_at=400) if row.key == "T5" else row for row in test]
    tie_alerts = ranked_alerts(tie_case, models["boosting"], thresholds["boosting"])
    print(f"tie diagnostic boosting queue={','.join(tie_alerts)} cost={sum(costs(tie_case, tie_alerts).values())}")


if __name__ == "__main__":
    main()
