"""Verify the frozen protocol from development data, without opening holdout."""

import argparse
import hashlib
import json
from datetime import date
from pathlib import Path
from statistics import mean

from applied_ml_forecast import START
from applied_ml_week14_lab import estimate_lift, evaluate_window, fixture


PROTOCOL = Path(__file__).resolve().parents[1] / "projects" / "sales-forecast" / "protocol.json"
POLICIES = ("weekly", "trend", "trend+promo", "combined")


def load_protocol(path=PROTOCOL):
    settings = json.loads(path.read_text(encoding="utf-8"))
    dev_start, dev_end, final_start, final_end = (
        date.fromisoformat(settings[key]) for key in
        ("development_start", "development_end", "final_start", "final_end")
    )
    if not START <= dev_start <= dev_end < final_start <= final_end:
        raise ValueError("Development and final date ranges must be ordered and disjoint")
    if (settings["target"], settings["release_local_time"], settings["score"]) != (
        "units_sold_same_day", "08:00", "mae_on_common_known_pairs"
    ):
        raise ValueError("Unsupported forecast contract")
    if settings["baseline"] != "weekly" or settings["candidate"] not in POLICIES:
        raise ValueError("Unknown policy")
    if not isinstance(settings["sku"], list) or sorted(settings["sku"]) != ["A", "B"]:
        raise ValueError("The teaching fixture requires unique SKUs A and B")
    return settings, (dev_start, dev_end), (final_start, final_end)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=PROTOCOL)
    args = parser.parse_args()
    settings, (start, end), (first, last) = load_protocol(args.protocol)

    data = fixture(days=(end - START).days + 1)
    last_sales_date = max(day for _, day in data[0])
    assert last_sales_date == end < first
    adjustment, n = estimate_lift(*data[:3])
    if adjustment != settings["promotion_adjustment"]:
        raise ValueError("Frozen lift does not match the development calculation")
    rows = evaluate_window(start, end, data, adjustment)
    paired = [row for row in rows if None not in (*row[2:6], row[-1])]
    if not paired:
        raise ValueError("No common known development pairs")
    errors = [[abs(row[2 + i] - row[-1]) for row in paired] for i in range(len(POLICIES))]
    scores = [mean(series) for series in errors]
    selected = min(range(len(POLICIES)), key=lambda i: (scores[i], i))
    if POLICIES[selected] != settings["candidate"]:
        raise ValueError("Frozen candidate does not match the development selection")

    serialized = json.dumps(settings, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    fingerprint = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    print(f"protocol sha256={fingerprint}")
    print(f"development={start}..{end} expected={len(rows)} common={len(paired)}")
    for i, name in enumerate(POLICIES):
        forecasts = sum(row[2 + i] is not None for row in rows)
        print(f"{name}: forecasts={forecasts}/{len(rows)} sum AE={sum(errors[i]):g} MAE={scores[i]:.2f}")
    print(f"frozen={settings['candidate']} baseline={settings['baseline']} lift={adjustment:g} from {n} past days")
    expected = ((last - first).days + 1) * len(settings["sku"])
    print(f"final={first}..{last} expected={expected} last generated sales date={last_sales_date}")


if __name__ == "__main__":
    main()
