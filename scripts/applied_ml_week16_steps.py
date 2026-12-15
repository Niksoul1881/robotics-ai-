"""Compare fixed gradient step sizes without picking from test labels."""

from applied_ml_vision import image
from applied_ml_week16_dot import contrast, dot
from applied_ml_week16_gradient import gradient, loss


def fit(rows, rate, count):
    weights = [0.0] * len(rows[0][0])
    bias = 0.0
    curve = [loss(rows, weights, bias)]
    for _ in range(count):
        grad, intercept = gradient(rows, weights, bias)
        weights = [w - rate * g for w, g in zip(weights, grad)]
        bias -= rate * intercept
        curve.append(loss(rows, weights, bias))
    return weights, bias, curve


def main():
    train = [(contrast(image(.8,.2,{(1,1),(1,2)})),1),
             (contrast(image(.8,.2,set())),0),
             (contrast(image(.8,.2,{(0,0),(3,3)})),0)]
    validation = [(contrast(image(.6,.15,{(1,1),(1,2)})),1),
                  (contrast(image(.6,.2,{(0,0),(2,3)})),0)]
    test = [(contrast(image(.7,.1,{(1,1),(1,2)})),1),
            (contrast(image(.7,.1,{(2,1),(2,2)})),1),
            (contrast(image(.7,.4,{(1,1),(1,2)})),0)]
    candidates = (.2, 2, 40)
    models = {}
    validation_losses = {}
    for rate in candidates:
        weights, bias, curve = fit(train, rate, 6)
        models[rate] = (weights,bias)
        validation_losses[rate] = loss(validation, weights, bias)
        points = ",".join(f"{value:.3f}" for value in curve)
        print(f"rate={rate:g}: steps 0..6={points} validation={validation_losses[rate]:.6f}")
    for step in (1, 2):
        weights, bias, _ = fit(train, 40, step)
        logits = ", ".join(f"{dot(weights, x) + bias:+.3f}" for x, _ in train)
        print(f"trace rate=40 step={step}: bias={bias:+.3f} train logits=[{logits}]")

    selected = min(candidates, key=lambda rate: (validation_losses[rate], rate))
    weights, bias = models[selected]
    logits = [dot(weights, x) + bias for x, _ in test]
    guesses = [int(z > 0) for z in logits]
    targets = [y for _, y in test]
    errors = sum(guess != y for guess, y in zip(guesses, targets))
    print(f"frozen rate={selected:g} initial errors={sum(targets)}/{len(test)} "
          f"final errors={errors}/{len(test)} predictions={guesses}")
    print(f"test logits=[{', '.join(f'{z:+.3f}' for z in logits)}] targets={targets}")


if __name__ == "__main__":
    main()
