"""Dry-run predeclared pilot gates on fictional outcomes, not camera data."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Case:
    surface_id: str
    slice: str
    truth: int
    prediction: int | None

def sample(slice_name, truth, predictions):
    return [Case(f"{slice_name}-{i}", slice_name, truth, pred)
            for i, pred in enumerate(predictions, 1)]

def ratio(num, den):
    return f"{num}/{den}" if den else "unavailable"

cases = (
    sample("inner", 1, [1] * 8)
    + sample("edge", 1, [1, 0, 0, 0])
    + sample("normal", 0, [1, 1] + [0] * 9 + [None])
)
assert len({row.surface_id for row in cases}) == len(cases)
scored = [row for row in cases if row.prediction is not None]
positives = [row for row in scored if row.truth == 1]
edges = [row for row in positives if row.slice == "edge"]
negatives = [row for row in scored if row.truth == 0]
tp = sum(row.prediction == 1 for row in positives)
edge_tp = sum(row.prediction == 1 for row in edges)
fp = sum(row.prediction == 1 for row in negatives)
rejects = len(cases) - len(scored)
print(f"all positives detected: {ratio(tp, len(positives))}")
print(f"edge positives detected: {ratio(edge_tp, len(edges))}")
print(f"false alarms: {ratio(fp, len(negatives))}")
print(f"rejects: {ratio(rejects, len(cases))}")

gates = {
    "overall_recall": bool(positives) and 4 * tp >= 3 * len(positives),
    "edge_recall": bool(edges) and 2 * edge_tp >= len(edges),
    "false_alarm_rate": bool(negatives) and 5 * fp <= len(negatives),
    "reject_rate": bool(cases) and 10 * rejects <= len(cases),
}
for name, passed in gates.items():
    print(f"{name}: {'PASS' if passed else 'FAIL'}")
failed = [name for name, passed in gates.items() if not passed]
print("decision:", f"hold: {', '.join(failed)}" if failed else "pass exercise gates")
