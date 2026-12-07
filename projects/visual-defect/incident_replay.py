"""Reproduce the course incident without changing any detector setting."""
import argparse

from compare_windows import compare
from metrics_window import read_events
from quality_audit import audit, load_labels
from verify_container import ROOT

def run(as_of):
    baseline = list(read_events(ROOT / "window-base.jsonl"))
    current = list(read_events(ROOT / "window-current.jsonl"))
    labels = load_labels(ROOT / "example-labels.csv", as_of)

    print("OBSERVED")
    for line in compare(baseline, current):
        print(line)

    print("CONFIRMED ON MATCHED LABELS")
    c = audit(current, labels, "contrast-a")
    print(f"day={as_of} coverage={c['matched']}/{c['ok']} "
          f"rejected={c['rejected']} orphan_labels={c['unmatched_labels']}")
    if c["matched"]:
        print(" ".join(f"{key}={c[key]}" for key in ("TP", "FP", "FN", "TN")))
    else:
        print("quality unavailable")
    print("NOT ESTABLISHED")
    print("no baseline truth: quality change and root cause unknown")
    print("ACTION")
    print("review labeled errors and collect comparable baseline labels; no automatic change")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--as-of", type=int, default=3)
    args = parser.parse_args()
    if args.as_of < 0:
        parser.error("--as-of must be nonnegative")
    run(args.as_of)
