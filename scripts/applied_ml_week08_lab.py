"""Week 8 lab: evaluate saved probabilities and a capacity-limited queue."""

from dataclasses import dataclass
from statistics import mean


@dataclass(frozen=True)
class ScoredOrder:
    key: str
    late: int
    probability: float


VALIDATION = [
    ScoredOrder(f"V{i}", late, p)
    for i, (late, p) in enumerate(
        [(1, .9), (0, .55), (1, .7), (0, .4), (1, .3), (0, .1)], 1
    )
]
DATA = [
    ("O1", 0, .95, .70), ("O2", 1, .90, .95),
    ("O3", 1, .85, .90), ("O4", 1, .80, .15),
    ("O5", 0, .60, .60), ("O6", 0, .50, .50),
    ("O7", 0, .40, .40), ("O8", 0, .30, .30),
]


def ranked(rows):
    return sorted(rows, key=lambda row: (-row.probability, row.key))


def shortlist(rows, threshold, limit=None):
    eligible = ranked([row for row in rows if row.probability >= threshold])
    return eligible if limit is None else eligible[:limit]


def outcomes(rows, selected):
    keys = {row.key for row in rows}
    picked = {row.key for row in selected}
    if len(keys) != len(rows) or len(picked) != len(selected) or not picked <= keys:
        raise ValueError("Check order keys")
    tp = sum(row.late for row in rows if row.key in picked)
    fp = len(picked) - tp
    fn = sum(row.late for row in rows) - tp
    return tp, fp, fn


def choose_threshold(rows, candidates, capacity):
    options = []
    for threshold in candidates:
        selected = shortlist(rows, threshold)
        if len(selected) <= capacity:
            _, fp, fn = outcomes(rows, selected)
            options.append((fp + 5*fn, -threshold, threshold))
    return min(options)[2]


def auc(rows):
    pos = [r.probability for r in rows if r.late]
    neg = [r.probability for r in rows if not r.late]
    if not pos or not neg:
        raise ValueError("AUC needs both classes")
    return sum((p > n) + 0.5*(p == n) for p in pos for n in neg) / (len(pos)*len(neg))


def calibration(rows):
    for lo, hi in [(0, .4), (.4, .8), (.8, 1)]:
        group = [r for r in rows
                 if lo <= r.probability < hi or (hi == 1 and r.probability == 1)]
        if group:
            print(f"B bin {lo:g}-{hi:g}: n={len(group)} "
                  f"predicted={mean(r.probability for r in group):.2f} "
                  f"observed={mean(r.late for r in group):.2f}")
        else:
            print(f"B bin {lo:g}-{hi:g}: n=0 rate=unavailable")


def main():
    candidates = (.4, .6, .8, float("inf"))
    threshold = choose_threshold(VALIDATION, candidates, capacity=2)
    assert threshold == .6
    print(f"frozen B threshold={threshold:.2f}")

    base = [ScoredOrder(key, late, .5) for key, late, _, _ in DATA]
    a = [ScoredOrder(key, late, p) for key, late, p, _ in DATA]
    b = [ScoredOrder(key, late, p) for key, late, _, p in DATA]
    for name, rows in [("baseline", base), ("A", a), ("B", b)]:
        brier = mean((r.probability-r.late)**2 for r in rows)
        print(f"{name}: AUC={auc(rows):.3f} Brier={brier:.3f}")
    calibration(b)

    eligible = shortlist(b, threshold)
    selected = shortlist(b, threshold, limit=2)
    assert [r.key for r in eligible] == ["O2", "O3", "O1", "O5"]
    assert [r.key for r in selected] == ["O2", "O3"]
    print(f"B test candidates={len(eligible)} reviewed={len(selected)}")
    for label, rows, alerts in [
        ("never alert", b, []), ("A top2", a, shortlist(a, 0, limit=2)),
        ("B queue", b, selected),
    ]:
        tp, fp, fn = outcomes(rows, alerts)
        print(f"{label}: TP={tp} FP={fp} FN={fn} cost={fp+5*fn}")


if __name__ == "__main__":
    main()
