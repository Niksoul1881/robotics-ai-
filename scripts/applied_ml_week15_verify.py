"""Verify the frozen forecast contract and CSV/JSON round trip."""

import csv
import json
from math import isclose
from pathlib import Path
from tempfile import TemporaryDirectory

from applied_ml_week15_holdout import replay_final
from applied_ml_week15_report import export, records, summarize


def main():
    first,last,replayed,base,candidate = replay_final()
    rows = records(replayed,base,candidate)
    stats = summarize(rows)
    stats.update(start=first.isoformat(),end=last.isoformat())
    keys = [(r["sku"],r["release"]) for r in rows]
    assert len(keys) == len(set(keys)) == stats["expected"] == 28
    print("Release calendar: 28 unique keys OK")
    assert stats["known_facts"] == stats["paired"] == 27
    missing, = [r for r in rows if r["actual"] is None]
    assert not missing["paired"] and missing["delta_abs_error"] is None
    print("Coverage: 27 paired facts; missing fact remains unknown OK")

    with TemporaryDirectory() as work:
        target = Path(work)/"report"
        export(target,rows,stats)
        with (target/"forecasts.csv").open(encoding="utf-8",newline="") as fp:
            written = list(csv.DictReader(fp))
        recovered = json.loads((target/"metrics.json").read_text(encoding="utf-8"))
        assert [(r["sku"],r["release"]) for r in written] == keys
        common = [r for r in written if r["paired"] == "True"]
        assert len(common) == recovered["paired"] == 27
        assert all(not r["actual"] and not r["weekly_abs_error"]
                   for r in written if r["paired"] == "False")
        for r in common:
            a,b,y = (float(r[k]) for k in ("weekly","combined","actual"))
            assert abs(a-y) == float(r["weekly_abs_error"])
            assert abs(b-y) == float(r["combined_abs_error"])
            assert abs(b-y)-abs(a-y) == float(r["delta_abs_error"])
        for forecast in ("weekly","combined"):
            total = sum(float(r[f"{forecast}_abs_error"]) for r in common)
            assert isclose(total/len(common),recovered[f"{forecast}_mae"])
        assert sum(float(r["delta_abs_error"]) for r in common) == recovered["delta_total"] == -91
        print("CSV/JSON round trip: paired errors and MAE reconcile OK")
        before = (target/"forecasts.csv").read_bytes()
        try:
            export(target,rows,stats)
        except FileExistsError:
            assert (target/"forecasts.csv").read_bytes() == before
        else:
            raise AssertionError("Existing report was not protected")
        print("Existing report is not overwritten OK")
    assert replay_final() == (first,last,replayed,base,candidate)
    print("Repeated replay with frozen protocol produces identical rows OK")


if __name__ == "__main__":
    main()
