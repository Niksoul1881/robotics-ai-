"""Export and reconcile row-level results of the frozen holdout."""

import argparse
import csv
import json
from pathlib import Path
from statistics import mean

from applied_ml_week15_holdout import replay_final


FIELDS = (
    "sku", "release", "plan", "stock", "weekly", "combined", "actual", "paired",
    "weekly_abs_error", "combined_abs_error", "delta_abs_error",
)


def records(rows, base, candidate):
    results = []
    for row in rows:
        sku, day = row[:2]
        a, b, actual = row[base], row[candidate], row[-1]
        paired = None not in (a,b,actual)
        err_a = abs(a - actual) if paired else None
        err_b = abs(b - actual) if paired else None
        results.append({
            "sku": sku, "release": day.isoformat(), "plan": row[6], "stock": row[7],
            "weekly": a, "combined": b, "actual": actual, "paired": paired,
            "weekly_abs_error": err_a, "combined_abs_error": err_b,
            "delta_abs_error": err_b - err_a if paired else None,
        })
    return results


def summarize(rows):
    paired = [r for r in rows if r["paired"]]
    return {
        "expected": len(rows),
        "known_facts": sum(r["actual"] is not None for r in rows),
        "paired": len(paired),
        "weekly_mae": mean(r["weekly_abs_error"] for r in paired) if paired else None,
        "combined_mae": mean(r["combined_abs_error"] for r in paired) if paired else None,
        "delta_total": sum(r["delta_abs_error"] for r in paired),
    }


def export(path, rows, summary):
    path.mkdir()
    with (path / "forecasts.csv").open("x", encoding="utf-8", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    with (path / "metrics.json").open("x", encoding="utf-8") as fp:
        json.dump(summary, fp, indent=2, ensure_ascii=False)
        fp.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="New directory for CSV and JSON")
    args = parser.parse_args()
    first, last, raw, base, candidate = replay_final()
    rows = records(raw, base, candidate)
    summary = summarize(rows)
    summary.update(start=first.isoformat(), end=last.isoformat())
    paired = [row for row in rows if row["paired"]]
    print(f"rows={summary['expected']} known={summary['known_facts']} paired={summary['paired']}")
    base_forecasts = sum(row["weekly"] is not None for row in rows)
    candidate_forecasts = sum(row["combined"] is not None for row in rows)
    print(f"forecast coverage: weekly={base_forecasts}/{len(rows)} "
          f"combined={candidate_forecasts}/{len(rows)}")
    base_sum = sum(row["weekly_abs_error"] for row in paired)
    candidate_sum = sum(row["combined_abs_error"] for row in paired)
    print(f"sum AE: weekly={base_sum:g} combined={candidate_sum:g}")
    print(f"weekly={summary['weekly_mae']:.2f} combined={summary['combined_mae']:.2f} "
          f"delta_total={summary['delta_total']:+g}")
    for sku in sorted({r["sku"] for r in rows}):
        part = summarize([r for r in rows if r["sku"] == sku])
        print(f"{sku}: paired={part['paired']} weekly={part['weekly_mae']:.2f} "
              f"combined={part['combined_mae']:.2f}")
    worst = max(paired, key=lambda row: row["combined_abs_error"])
    worse = max((row for row in paired if row["delta_abs_error"] > 0),
                key=lambda row: row["delta_abs_error"], default=None)
    print(f"largest combined error: {worst['sku']} {worst['release']} "
          f"error={worst['combined_abs_error']:g} delta={worst['delta_abs_error']:+g}")
    if worse is not None:
        print(f"largest regression: {worse['sku']} {worse['release']} delta={worse['delta_abs_error']:+g}")
    if args.out:
        try:
            export(args.out, rows, summary)
        except FileExistsError:
            parser.error(f"Report directory already exists: {args.out}")
        print("Wrote forecasts.csv and metrics.json")


if __name__ == "__main__":
    main()
