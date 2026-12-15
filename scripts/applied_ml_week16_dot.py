"""A fixed spatial template for synthetic grayscale inspection frames."""

from statistics import mean, median

from applied_ml_vision import BRIGHTNESS_THRESHOLD, SIDE, flatten, image


TEMPLATE_THRESHOLD = 1.0


def dot(left, right):
    if len(left) != len(right):
        raise ValueError("Vector lengths must match")
    return sum(a * b for a, b in zip(left, right))


def contrast(grid):
    pixels = flatten(grid)
    background = median(pixels)
    return tuple(background - pixel for pixel in pixels)


def template(positions):
    return tuple(int((row, col) in positions) for row in range(SIDE) for col in range(SIDE))


def main():
    positions = {(1, 1), (1, 2)}
    weights = template(positions)
    samples = [
        ("center", image(.8, .2, positions), 1),
        ("shifted", image(.8, .2, {(2, 1), (2, 2)}), 1),
        ("separate", image(.8, .2, {(1, 1), (3, 3)}), 0),
        ("faint-mark", image(.8, .32, positions), 0),
    ]
    false_alarms = [0, 0]
    misses = [0, 0]
    for key, grid, actual in samples:
        score = dot(contrast(grid), weights)
        base = int(mean(flatten(grid)) < BRIGHTNESS_THRESHOLD)
        candidate = int(score >= TEMPLATE_THRESHOLD)
        for i, prediction in enumerate((base, candidate)):
            false_alarms[i] += prediction == 1 and actual == 0
            misses[i] += prediction == 0 and actual == 1
        print(f"{key}: score={score:.2f} actual={actual} brightness={base} template={candidate}")
    assert flatten(samples[0][1]) != flatten(samples[1][1])
    assert sorted(flatten(samples[0][1])) == sorted(flatten(samples[1][1]))
    for i, name in enumerate(("brightness", "template")):
        errors = false_alarms[i] + misses[i]
        cost = false_alarms[i] + 5 * misses[i]
        print(f"{name}: errors={errors}/{len(samples)} FP={false_alarms[i]} "
              f"FN={misses[i]} illustrative cost={cost}")

    probes = [
        ("uniform-offset", image(.65, .05, positions)),
        ("bright-mark", image(.6, .9, positions)),
        ("exact-threshold", image(.75, .25, positions)),
        ("just-below", image(.75, .251, positions)),
    ]
    for key, grid in probes:
        score = dot(contrast(grid), weights)
        print(f"probe {key}: score={score:.3f} template={int(score >= TEMPLATE_THRESHOLD)}")


if __name__ == "__main__":
    main()
