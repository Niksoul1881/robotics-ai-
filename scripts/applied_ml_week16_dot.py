"""A fixed spatial template for synthetic grayscale inspection frames."""

from statistics import mean, median

from applied_ml_vision import SIDE, flatten, image


def dot(left, right):
    if len(left) != len(right):
        raise ValueError("Vector lengths must match")
    return sum(a*b for a,b in zip(left,right))


def contrast(grid):
    pixels = flatten(grid)
    background = median(pixels)
    return tuple(background-pixel for pixel in pixels)


def template(positions):
    return tuple(int((r,c) in positions) for r in range(SIDE) for c in range(SIDE))


def main():
    weights = template({(1,1),(1,2)})
    samples = [
        ("center",image(.8,.2,{(1,1),(1,2)}),1),
        ("shifted",image(.8,.2,{(2,1),(2,2)}),1),
        ("separate",image(.8,.2,{(1,1),(3,3)}),0),
        ("faint-mark",image(.8,.32,{(1,1),(1,2)}),0),
    ]
    errors = [0,0]
    for key, grid, actual in samples:
        score = dot(contrast(grid),weights)
        base = int(mean(flatten(grid)) < .75)
        candidate = int(score >= 1)
        errors[0] += base != actual
        errors[1] += candidate != actual
        print(f"{key}: score={score:.2f} actual={actual} brightness={base} template={candidate}")
    assert flatten(samples[0][1]) != flatten(samples[1][1])
    assert sorted(flatten(samples[0][1])) == sorted(flatten(samples[1][1]))
    print(f"errors: brightness={errors[0]}/4 template={errors[1]}/4")


if __name__ == "__main__":
    main()
