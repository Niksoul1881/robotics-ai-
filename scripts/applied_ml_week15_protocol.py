"""Verify the frozen protocol from development data, without opening holdout."""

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
    if (settings["target"],settings["release_local_time"],settings["score"]) != (
        "units_sold_same_day","08:00","mae_on_common_known_pairs"
    ):
        raise ValueError("Unsupported forecast contract")
    if settings["baseline"] != "weekly" or settings["candidate"] not in POLICIES:
        raise ValueError("Unknown policy")
    return settings,(dev_start,dev_end),(final_start,final_end)


def main():
    settings,(start,end),(first,last) = load_protocol()
    # Generate only through the final development day, not the holdout.
    data = fixture(days=(end-START).days+1)
    if sorted({sku for sku,_ in data[0]}) != sorted(settings["sku"]):
        raise ValueError("Unexpected assortment")
    adjustment,n = estimate_lift(*data[:3])
    assert adjustment == settings["promotion_adjustment"]
    rows = evaluate_window(start,end,data,adjustment)
    paired = [r for r in rows if None not in (*r[2:6],r[-1])]
    scores = [mean(abs(r[2+i]-r[-1]) for r in paired) for i in range(len(POLICIES))]
    selected = min(range(len(POLICIES)),key=lambda i: (scores[i],i))
    assert POLICIES[selected] == settings["candidate"]
    print(f"development={start}..{end} expected={len(rows)} common={len(paired)}")
    for name,value in zip(POLICIES,scores):
        print(f"{name}: MAE={value:.2f}")
    print(f"frozen={settings['candidate']} baseline={settings['baseline']} lift={adjustment:g} from {n} past days")
    expected = ((last-first).days+1)*len(settings["sku"])
    print(f"final={first}..{last} expected={expected} unopened")


if __name__ == "__main__":
    main()
