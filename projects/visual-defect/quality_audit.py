"""Join available audit labels with one version's historical predictions."""
import argparse
from collections import Counter
import csv
from pathlib import Path

from metrics_window import read_events

def load_labels(path, as_of):
    labels = {}
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        if rows.fieldnames != ["request_id", "truth", "available_day"]:
            raise ValueError("unexpected label columns")
        for row in rows:
            rid = row["request_id"]
            if not rid or rid in seen:
                raise ValueError("missing or duplicate label key")
            seen.add(rid)
            if row["truth"] not in ("0", "1"):
                raise ValueError("truth must be 0 or 1")
            day = int(row["available_day"])
            if day < 0:
                raise ValueError("negative availability day")
            if day <= as_of:
                labels[rid] = int(row["truth"])
    return labels

def audit(events, labels, model):
    counts = Counter()
    unmatched = set(labels)
    for event in events:
        if event.get("route") != "/predict" or event.get("model") != model:
            continue
        if event["status"] != 200:
            counts["rejected"] += 1
            continue
        counts["ok"] += 1
        rid, pred = event["request_id"], event["label"]
        if type(pred) is not int or pred not in (0, 1):
            raise ValueError("invalid prediction label")
        if rid not in labels:
            continue
        unmatched.remove(rid)
        counts["matched"] += 1
        truth = labels[rid]
        counts[{(1, 1): "TP", (1, 0): "FP", (0, 1): "FN", (0, 0): "TN"}[pred, truth]] += 1
    counts["unmatched_labels"] = len(unmatched)
    return counts

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("events", type=Path)
    parser.add_argument("labels", type=Path)
    parser.add_argument("--model", default="contrast-a")
    parser.add_argument("--as-of", type=int, required=True)
    args = parser.parse_args()
    if args.as_of < 0:
        parser.error("--as-of must be nonnegative")
    try:
        labels = load_labels(args.labels, args.as_of)
        c = audit(read_events(args.events), labels, args.model)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.exit(2, f"invalid audit data: {exc}\n")
    print(f"{args.model}: day={args.as_of} matched={c['matched']}/{c['ok']} "
          f"rejected={c['rejected']} unmatched_labels={c['unmatched_labels']}")
    if c["matched"]:
        print(" ".join(f"{key}={c[key]}" for key in ("TP", "FP", "FN", "TN")))
    else:
        print("quality unavailable: no matched labels")

if __name__ == "__main__":
    main()
