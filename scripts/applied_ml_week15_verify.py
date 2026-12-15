"""Verify the frozen forecast contract and CSV/JSON round trip."""

import argparse
import csv
import json
from datetime import timedelta
from math import isclose
from pathlib import Path
from tempfile import TemporaryDirectory

from applied_ml_week15_holdout import replay_final
from applied_ml_week15_protocol import load_protocol
from applied_ml_week15_report import export, records, summarize


def verify_export(target, rows, stats):
    with (target / "forecasts.csv").open(encoding="utf-8", newline="") as fp:
        written = list(csv.DictReader(fp))
    recovered = json.loads((target / "metrics.json").read_text(encoding="utf-8"))
    expected_cells = [
        {key: "" if value is None else str(value) for key, value in row.items()}
        for row in rows
    ]
    assert written == expected_cells, "CSV cells differ from the forecast records"
    assert recovered == stats, "JSON differs from the forecast summary"
    common = [row for row in written if row["paired"] == "True"]
    assert len(common) == recovered["paired"] == 27
    for row in common:
        a, b, y = (float(row[key]) for key in ("weekly", "combined", "actual"))
        assert abs(a - y) == float(row["weekly_abs_error"])
        assert abs(b - y) == float(row["combined_abs_error"])
        assert abs(b - y) - abs(a - y) == float(row["delta_abs_error"])
    for forecast in ("weekly", "combined"):
        total = sum(float(row[f"{forecast}_abs_error"]) for row in common)
        assert isclose(total / len(common), recovered[f"{forecast}_mae"])
    assert sum(float(row["delta_abs_error"]) for row in common) == recovered["delta_total"] == -91
    print("CSV/JSON round trip: paired errors and MAE reconcile OK")


def verify_new_directory(target, rows, stats):
    export(target, rows, stats)
    verify_export(target, rows, stats)
    files = [target / name for name in ("forecasts.csv", "metrics.json")]
    before = [file.read_bytes() for file in files]
    try:
        export(target, rows, stats)
    except FileExistsError:
        assert [file.read_bytes() for file in files] == before
    else:
        raise AssertionError("Existing report was not protected")
    print("Existing report is not overwritten OK")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="New directory for keeping verification files")
    args = parser.parse_args()
    first, last, replayed, base, candidate = replay_final()
    rows = records(replayed, base, candidate)
    stats = summarize(rows)
    stats.update(start=first.isoformat(), end=last.isoformat())
    settings, _, (start, end) = load_protocol()
    assert (first, last) == (start, end)
    expected = {(sku, (start + timedelta(days=i)).isoformat()) for sku in settings["sku"]
                for i in range((end - start).days + 1)}
    keys = [(row["sku"], row["release"]) for row in rows]
    assert len(keys) == len(expected) == stats["expected"] == 28 and set(keys) == expected
    print("Release calendar: 28 unique keys OK")
    assert stats["known_facts"] == stats["paired"] == 27
    assert all(row["weekly"] is not None and row["combined"] is not None for row in rows)
    missing, = [row for row in rows if row["actual"] is None]
    assert not missing["paired"]
    assert all(missing[key] is None for key in
               ("weekly_abs_error", "combined_abs_error", "delta_abs_error"))
    print("Coverage: 27 paired facts; missing fact remains unknown OK")

    if args.out:
        verify_new_directory(args.out, rows, stats)
    else:
        with TemporaryDirectory() as work:
            verify_new_directory(Path(work) / "report", rows, stats)
    assert replay_final() == (first, last, replayed, base, candidate)
    print("Repeated replay with frozen protocol produces identical rows OK")


if __name__ == "__main__":
    main()
