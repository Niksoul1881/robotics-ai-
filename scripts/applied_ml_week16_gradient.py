"""One batch gradient step for a pixel-based binary classifier."""

from math import exp, log1p
from statistics import mean

from applied_ml_vision import image
from applied_ml_week16_dot import contrast, dot


def sigmoid(z):
    e = exp(-abs(z))
    return 1/(1+e) if z >= 0 else e/(1+e)


def loss(rows, weights, bias):
    terms = []
    for vector, y in rows:
        z = dot(weights,vector)+bias
        terms.append(max(z,0)-y*z+log1p(exp(-abs(z))))
    return mean(terms)


def gradient(rows, weights, bias):
    errors = [(vector,sigmoid(dot(weights,vector)+bias)-y) for vector,y in rows]
    return ([mean(vector[j]*error for vector,error in errors) for j in range(len(weights))],
            mean(error for _,error in errors))


def main():
    train = [(contrast(image(.8,.2,{(1,1),(1,2)})),1),
             (contrast(image(.8,.2,{(0,0),(3,3)})),0)]
    test = [
        ("dim center",image(.55,.1,{(1,1),(1,2)}),1),
        ("shifted",image(.8,.2,{(2,1),(2,2)}),1),
        ("far dots",image(.8,.2,{(0,0),(2,3)}),0),
        ("faint mark",image(.8,.32,{(1,1),(1,2)}),0),
    ]
    start = [0.0]*16
    slope, intercept = gradient(train,start,0)
    plus, minus = start.copy(),start.copy()
    epsilon = 1e-5
    plus[5], minus[5] = epsilon,-epsilon
    numeric = (loss(train,plus,0)-loss(train,minus,0))/(2*epsilon)
    assert abs(numeric-slope[5]) < 1e-6
    weights = [w-2*g for w,g in zip(start,slope)]
    bias = -2*intercept
    print(f"gradient[5]={slope[5]:+.2f} numeric={numeric:+.2f} weight[5]={weights[5]:+.2f}")
    print(f"train log loss: before={loss(train,start,0):.3f} after={loss(train,weights,bias):.3f}")
    mistakes = 0
    for name, grid, actual in test:
        p = sigmoid(dot(weights,contrast(grid))+bias)
        alert = int(p > .5)
        mistakes += alert != actual
        print(f"{name}: risk={p:.3f} actual={actual} alert={alert}")
    print(f"test errors: constant={sum(y for _,_,y in test)}/4 learned={mistakes}/4")


if __name__ == "__main__":
    main()
