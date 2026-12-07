"""Compare two disjoint detector monitoring windows without claiming accuracy."""
import argparse
from pathlib import Path

from metrics_window import read_events, summarize

MIN_OK = 8
MIN_DELTA = 0.25

def compare(before, after):
    if {row["request_id"] for row in before} & {row["request_id"] for row in after}:
        raise ValueError("the two windows share request IDs")
    left = {row["model"]: row for row in summarize(before)}
    right = {row["model"]: row for row in summarize(after)}

    for model in sorted(left.keys() | right.keys()):
        old, new = left.get(model), right.get(model)
        if old is None or new is None:
            yield f"{model}: unmatched_version"
            continue
        counts = f"{old['alerts']}/{old['ok']} -> {new['alerts']}/{new['ok']}"
        if min(old["ok"], new["ok"]) < MIN_OK:
            yield f"{model}: {counts} insufficient_data"
            continue
        delta = new["alert_rate"] - old["alert_rate"]
        state = "review" if abs(delta) >= MIN_DELTA else "within_rule"
        yield (f"{model}: {counts} delta={delta*100:+.1f} pp {state}; "
               f"rejects={old['rejected']}/{old['requests']} -> "
               f"{new['rejected']}/{new['requests']}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline", type=Path)
    parser.add_argument("current", type=Path)
    args = parser.parse_args()
    try:
        lines = list(compare(list(read_events(args.baseline)), list(read_events(args.current))))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"invalid windows: {exc}\n")
    for line in lines:
        print(line)

if __name__ == "__main__":
    main()
