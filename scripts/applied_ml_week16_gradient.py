"""One batch gradient step for a pixel-based binary classifier."""

from math import exp, log1p
from statistics import mean

from applied_ml_vision import image
from applied_ml_week16_dot import contrast, dot


def sigmoid(z):
    e = exp(-abs(z))
    return 1 / (1 + e) if z >= 0 else e / (1 + e)


def loss(rows, weights, bias):
    terms = []
    for vector, y in rows:
        z = dot(weights, vector) + bias
        terms.append(max(z, 0) - y * z + log1p(exp(-abs(z))))
    return mean(terms)


def gradient(rows, weights, bias):
    errors = [(vector, sigmoid(dot(weights, vector) + bias) - y) for vector, y in rows]
    return ([mean(vector[j] * error for vector, error in errors) for j in range(len(weights))],
            mean(error for _, error in errors))


def main():
    train = [(contrast(image(.8,.2,{(1,1),(1,2)})),1),
             (contrast(image(.8,.2,{(0,0),(3,3)})),0)]
    test = [
        ("dim center",image(.55,.1,{(1,1),(1,2)}),1),
        ("shifted",image(.8,.2,{(2,1),(2,2)}),1),
        ("far dots",image(.8,.2,{(0,0),(2,3)}),0),
        ("faint mark",image(.8,.32,{(1,1),(1,2)}),0),
    ]
    start = [0.0] * len(train[0][0])
    slope, intercept = gradient(train, start, 0)
    epsilon = 1e-5
    rate = 2
    weights = [w - rate * g for w, g in zip(start, slope)]
    bias = 0.0 - rate * intercept
    for j in (0, 5, 6, 15):
        plus, minus = start.copy(), start.copy()
        plus[j], minus[j] = epsilon, -epsilon
        numeric = (loss(train, plus, 0) - loss(train, minus, 0)) / (2 * epsilon)
        assert abs(numeric - slope[j]) < 1e-6
        print(f"gradient[{j}]={slope[j]:+.2f} numeric={numeric:+.2f} weight[{j}]={weights[j]:+.2f}")
    numeric_bias = (loss(train, start, epsilon) - loss(train, start, -epsilon)) / (2 * epsilon)
    assert abs(numeric_bias - intercept) < 1e-6
    print(f"bias gradient={intercept:.2f} numeric={numeric_bias:.2f} bias={bias:.2f}")
    print(f"train log loss: before={loss(train, start, 0):.3f} after={loss(train, weights, bias):.3f}")
    false_alarms = misses = 0
    for name, grid, actual in test:
        z = dot(weights, contrast(grid)) + bias
        p = sigmoid(z)
        alert = int(p > .5)
        false_alarms += alert == 1 and actual == 0
        misses += alert == 0 and actual == 1
        print(f"{name}: logit={z:+.3f} risk={p:.3f} actual={actual} alert={alert}")
    print(f"test errors: constant={sum(y for _, _, y in test)}/4 learned={false_alarms + misses}/4 "
          f"learned FP={false_alarms} FN={misses}")


if __name__ == "__main__":
    main()
