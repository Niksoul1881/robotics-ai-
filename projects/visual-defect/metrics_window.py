"""Summarize one preselected window of detector JSONL events."""
import argparse
from collections import defaultdict
import json
from math import ceil, isfinite
from pathlib import Path

def read_events(path):
    ids = set()
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        try:
            event = json.loads(line)
            if type(event) is not dict:
                raise ValueError("expected an event object")
            rid = event.get("request_id")
            if type(rid) is not str or not rid.strip() or rid in ids:
                raise ValueError("missing or duplicate request_id")
            ids.add(rid)
            yield event
        except ValueError as exc:
            raise ValueError(f"line {number}: {exc}") from exc

def summarize(events):
    groups = defaultdict(list)
    for event in events:
        if event.get("route") != "/predict":
            continue
        model, status = event.get("model"), event.get("status")
        if type(model) is not str or not model.strip() or type(status) is not int:
            raise ValueError("invalid model or status")
        if not (status == 200 or 400 <= status < 600):
            raise ValueError("unexpected predict status")
        groups[model].append(event)

    for model, rows in sorted(groups.items()):
        ok = [event for event in rows if event["status"] == 200]
        alerts = 0
        times = []
        for event in ok:
            label, duration = event.get("label"), event.get("duration_ms")
            if type(label) is not int or label not in (0, 1):
                raise ValueError("invalid success label")
            if type(duration) not in (int, float) or not isfinite(duration) or duration < 0:
                raise ValueError("invalid success duration")
            alerts += label
            times.append(duration)
        times.sort()
        p95 = times[ceil(0.95 * len(times)) - 1] if times else None
        rejected = len(rows) - len(ok)
        yield {"model": model, "requests": len(rows), "ok": len(ok),
               "rejected": rejected, "reject_rate": rejected / len(rows),
               "alerts": alerts, "alert_rate": alerts / len(ok) if ok else None,
               "p95_ok_ms": p95}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("events", type=Path)
    args = parser.parse_args()
    try:
        results = list(summarize(read_events(args.events)))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"invalid log: {exc}\n")
    for result in results:
        print(json.dumps(result, allow_nan=False))

if __name__ == "__main__":
    main()
