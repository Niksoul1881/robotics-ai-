"""Compare fixed gradient step sizes without picking from test labels."""

from applied_ml_vision import image
from applied_ml_week16_dot import contrast, dot
from applied_ml_week16_gradient import gradient, loss


def fit(rows, rate, count):
    weights = [0.0]*16
    bias = 0.0
    curve = [loss(rows,weights,bias)]
    for _ in range(count):
        grad, intercept = gradient(rows,weights,bias)
        weights = [w-rate*g for w,g in zip(weights,grad)]
        bias -= rate*intercept
        curve.append(loss(rows,weights,bias))
    return weights,bias,curve


def main():
    train = [(contrast(image(.8,.2,{(1,1),(1,2)})),1),
             (contrast(image(.8,.2,set())),0),
             (contrast(image(.8,.2,{(0,0),(3,3)})),0)]
    validation = [(contrast(image(.6,.15,{(1,1),(1,2)})),1),
                  (contrast(image(.6,.2,{(0,0),(2,3)})),0)]
    test = [(contrast(image(.7,.1,{(1,1),(1,2)})),1),
            (contrast(image(.7,.1,{(2,1),(2,2)})),1),
            (contrast(image(.7,.4,{(1,1),(1,2)})),0)]
    candidates = (.2,2,40)
    models = {}
    for rate in candidates:
        weights,bias,curve = fit(train,rate,6)
        models[rate] = (weights,bias)
        points = ",".join(f"{curve[i]:.3f}" for i in (0,1,2,6))
        print(f"rate={rate:g}: train steps 0/1/2/6={points} validation={loss(validation,weights,bias):.3f}")
    selected = min(candidates,key=lambda rate: (loss(validation,*models[rate]),rate))
    weights,bias = models[selected]
    guesses = [int(dot(weights,x)+bias > 0) for x,_ in test]
    errors = sum(guess != y for guess,(_,y) in zip(guesses,test))
    print(f"frozen rate={selected:g} initial errors=2/3 final errors={errors}/3 predictions={guesses}")


if __name__ == "__main__":
    main()
