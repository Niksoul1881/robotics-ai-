"""Visual inspection project: pixels, flattening, and two reference rules."""

from statistics import mean, median

SIDE = 4
BRIGHTNESS_THRESHOLD = 0.75
DARK_MARGIN = 0.35


def image(background, dark, marks):
    return tuple(tuple(dark if (row, col) in marks else background
                       for col in range(SIDE)) for row in range(SIDE))


def flatten(grid):
    if len(grid) != SIDE or any(len(row) != SIDE for row in grid):
        raise ValueError(f"Expected a {SIDE}x{SIDE} grayscale image")
    vector = tuple(value for row in grid for value in row)
    if any(not 0 <= value <= 1 for value in vector):
        raise ValueError("Pixels must be in [0, 1]")
    return vector


def neighbors(grid):
    vector = flatten(grid)
    background = median(vector)
    dark = [background - pixel >= DARK_MARGIN for pixel in vector]
    return sum(
        dark[row * SIDE + col] and dark[(row + dr) * SIDE + col + dc]
        for row in range(SIDE) for col in range(SIDE)
        for dr, dc in ((0, 1), (1, 0))
        if row + dr < SIDE and col + dc < SIDE
    )


def test_images():
    return [
        ("scratch-h", image(.8, .2, {(1, 1), (1, 2)}), 1),
        ("scratch-v-dim", image(.55, .1, {(0, 2), (1, 2)}), 1),
        ("two-dots", image(.8, .2, {(0, 0), (3, 3)}), 0),
        ("allowed-mark", image(.8, .2, {(2, 1), (2, 2)}), 0),
    ]


def evaluate(grid):
    brightness = mean(flatten(grid))
    pairs = neighbors(grid)
    return brightness, pairs, int(brightness < BRIGHTNESS_THRESHOLD), int(pairs > 0)


def main():
    samples = test_images()
    errors = [0, 0]
    for key, grid, actual in samples:
        brightness, pairs, base, local = evaluate(grid)
        errors[0] += base != actual
        errors[1] += local != actual
        print(f"{key}: length={SIDE * SIDE} mean={brightness:.3f} "
              f"neighbors={pairs} actual={actual} base={base} local={local}")
    assert sorted(flatten(samples[0][1])) == sorted(flatten(samples[2][1]))
    assert flatten(samples[0][1]) != flatten(samples[2][1])
    print(f"errors: brightness={errors[0]}/{len(samples)} local={errors[1]}/{len(samples)}")
    probes = [
        ("uniform-dim", image(.55, .1, set()), 0),
        ("diagonal-scratch", image(.8, .2, {(1, 1), (2, 2)}), 1),
        ("row-seam", image(.8, .2, {(0, 3), (1, 0)}), 0),
    ]
    for key, grid, actual in probes:
        _, pairs, base, local = evaluate(grid)
        print(f"probe {key}: neighbors={pairs} actual={actual} base={base} local={local}")
    seam = flatten(probes[-1][1])
    assert seam[3] == seam[4] == .2 and neighbors(probes[-1][1]) == 0


if __name__ == "__main__":
    main()
