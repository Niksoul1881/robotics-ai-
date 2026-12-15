"""Reproduce the sales project reference artifacts without replacing them."""

import argparse
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from applied_ml_week15_holdout import replay_final
from applied_ml_week15_report import export, records, summarize


REFERENCE = Path(__file__).resolve().parents[1] / "projects" / "sales-forecast" / "reference"


def read_forecasts(directory):
    with (directory/"forecasts.csv").open(encoding="utf-8",newline="") as fp:
        reader = csv.DictReader(fp)
        return reader.fieldnames,list(reader)


def read_metrics(directory):
    return json.loads((directory/"metrics.json").read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, help="Existing forecast directory to compare")
    args = parser.parse_args()
    if args.report:
        stats = compare_reference(args.report)
    else:
        first, last, replayed, base, candidate = replay_final()
        rows = records(replayed, base, candidate)
        stats = summarize(rows)
        stats.update(start=first.isoformat(), end=last.isoformat())
        with TemporaryDirectory() as work:
            generated = Path(work) / "forecast"
            export(generated, rows, stats)
            compare_reference(generated)
    print(f"Reference CSV: {stats['expected']} rows reproduced")
    print(f"Reference JSON: {stats['paired']} paired releases "
          f"weekly={stats['weekly_mae']:.2f} combined={stats['combined_mae']:.2f}")
    print("Sales forecast project reference: OK")


def compare_reference(directory):
    if read_forecasts(directory) != read_forecasts(REFERENCE):
        raise ValueError("CSV differs from the frozen teaching reference")
    stats = read_metrics(directory)
    if stats != read_metrics(REFERENCE):
        raise ValueError("Metrics differ from the frozen teaching reference")
    return stats


if __name__ == "__main__":
    main()
