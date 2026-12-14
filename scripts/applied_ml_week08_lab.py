"""Week 8 lab: evaluate saved probabilities and a capacity-limited queue."""

from dataclasses import dataclass
from statistics import mean


@dataclass(frozen=True)
class ScoredOrder:
    key: str
    late: int
    probability: float
    issued_day: int
    closed_day: int


VALIDATION = [
    ScoredOrder(f"V{i}", late, p, issued_day=10, closed_day=12)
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


def visible_at(rows, day):
    return [row for row in rows if row.issued_day <= day]


def known_at(rows, day):
    return [row for row in visible_at(rows, day) if row.closed_day <= day]


def ranked(rows):
    return sorted(rows, key=lambda row: (-row.probability, row.key))


def shortlist(rows, threshold, limit=None):
    if limit is not None and limit < 0:
        raise ValueError("Check review limit")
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


def choose_threshold(rows, candidates, capacity, day):
    visible = visible_at(rows, day)
    if not visible or len(known_at(visible, day)) != len(visible):
        raise ValueError("Threshold selection requires a nonempty mature window")
    options = []
    for threshold in candidates:
        selected = shortlist(visible, threshold)
        if len(selected) <= capacity:
            _, fp, fn = outcomes(visible, selected)
            options.append((cost(fp, fn), -threshold, threshold))
    if not options:
        raise ValueError("No feasible threshold")
    return min(options)[2]


def cost(fp, fn):
    return fp + 5 * fn


def auc(rows):
    pos = [r.probability for r in rows if r.late]
    neg = [r.probability for r in rows if not r.late]
    if not pos or not neg:
        raise ValueError("AUC needs both classes")
    return sum((p > n) + 0.5*(p == n) for p in pos for n in neg) / (len(pos)*len(neg))


def calibration(name, rows):
    for lo, hi in [(0, .4), (.4, .8), (.8, 1)]:
        group = [r for r in rows
                 if lo <= r.probability < hi or (hi == 1 and r.probability == 1)]
        if group:
            print(f"{name} bin {lo:g}-{hi:g}: n={len(group)} "
                  f"predicted={mean(r.probability for r in group):.2f} "
                  f"observed={mean(r.late for r in group):.2f}")
        else:
            print(f"{name} bin {lo:g}-{hi:g}: n=0 rate=unavailable")


def test_rows(column):
    rows = []
    for key, late, a, b in DATA:
        probability = {"base": .5, "A": a, "B": b}[column]
        closed_day = 34 if key == "O3" else 31
        rows.append(ScoredOrder(key, late, probability, issued_day=30, closed_day=closed_day))
    return rows


def report_queue(label, rows, alerts, day):
    visible = visible_at(rows, day)
    closed = known_at(visible, day)
    known_keys = {row.key for row in closed}
    known_alerts = [row for row in alerts if row.key in known_keys]
    tp, fp, fn = outcomes(closed, known_alerts)
    tn = len(closed) - tp - fp - fn
    review_keys = ",".join(row.key for row in alerts) or "-"
    print(
        f"{label}: known={len(closed)}/{len(visible)} reviewed={len(alerts)} "
        f"keys={review_keys} TP={tp} FP={fp} FN={fn} TN={tn} cost={cost(fp, fn)}"
    )


def main():
    capacity = 2
    candidates = (.4, .6, .8, float("inf"))
    threshold = choose_threshold(VALIDATION, candidates, capacity, day=12)
    assert threshold == .6
    print(f"frozen B threshold={threshold:.2f}")

    base = test_rows("base")
    a = test_rows("A")
    b = test_rows("B")
    final_day = 35
    for name, rows in [("baseline", base), ("A", a), ("B", b)]:
        closed = known_at(rows, final_day)
        brier = mean((r.probability - r.late) ** 2 for r in closed)
        print(f"{name}: AUC={auc(closed):.3f} Brier={brier:.3f}")
    calibration("A", known_at(a, final_day))
    calibration("B", known_at(b, final_day))

    issued_a = visible_at(a, 30)
    issued_b = visible_at(b, 30)
    eligible = shortlist(issued_b, threshold)
    selected = shortlist(issued_b, threshold, limit=capacity)
    assert [r.key for r in eligible] == ["O2", "O3", "O1", "O5"]
    assert [r.key for r in selected] == ["O2", "O3"]
    overflow = [row.key for row in eligible[capacity:]]
    print(f"B candidates={len(eligible)} overflow={','.join(overflow)}")
    report_queue("B early at 31", b, selected, day=31)
    report_queue("never alert", b, [], day=final_day)
    report_queue("A top2", a, shortlist(issued_a, 0, limit=capacity), day=final_day)
    report_queue("B top2", b, shortlist(issued_b, 0, limit=capacity), day=final_day)
    report_queue("B threshold + top2", b, selected, day=final_day)


if __name__ == "__main__":
    main()
