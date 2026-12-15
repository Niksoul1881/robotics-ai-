"""Reproduce each teaching split separately. Only --final writes the holdout."""
from datetime import datetime, timedelta
from pathlib import Path
import csv
import hashlib
import sys

URL = "https://api.neso.energy/dataset/8f2fe0af-871c-488d-8bad-960426f24601/resource/f6d02c0f-957b-48cb-82ee-09003f2ba759/download/demanddata_2024.csv"
SHA = "fa7895b6e9ab5eb1b450949d969cb18ffeb6005359fc71c79c87e1c47e59cac6"
ROOT = Path(__file__).resolve().parents[1]
START = datetime(2024, 1, 1)


def extract(path, weeks=8):
    if weeks not in (8, 10, 12):
        raise ValueError("Only course splits are supported")
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA:
        raise ValueError("Check NESO source revision")
    with path.open(encoding="utf-8-sig", newline="") as src:
        rows = csv.DictReader(src)
        for h in range(weeks * 7 * 24):
            stamp = START + timedelta(hours=h)
            month = ("JAN", "FEB", "MAR")[stamp.month - 1]
            pair = []
            for p in (1, 2):
                row = next(rows)
                assert row["SETTLEMENT_DATE"] == f"{stamp.day:02}-{month}-2024"
                assert int(row["SETTLEMENT_PERIOD"]) == 2 * stamp.hour + p
                pair.append(int(row["ND"]))
            yield stamp.strftime("%Y-%m-%dT%H:00Z"), sum(pair) / 2


if __name__ == "__main__":
    if sys.argv[2:] == ["--final"]:
        rows = list(extract(Path(sys.argv[1]), 12))[1680:]
        assert len(rows) == 336 and rows[0][0] == "2024-03-11T00:00Z"
        assert rows[-1][0] == "2024-03-24T23:00Z"
        with (ROOT / "practice/grid-project/holdout.csv").open("w", encoding="utf8", newline="") as f:
            out = csv.writer(f, lineterminator="\n")
            out.writerow(["ts", "mw"])
            out.writerows(rows)
        sys.exit(0)
    if sys.argv[2:] == ["--development"]:
        rows = list(extract(Path(sys.argv[1]), 10))
        assert len(rows) == 1680 and rows[-1][0] == "2024-03-10T23:00Z"
        with (ROOT / "practice/grid-lags/winter.csv").open("w", encoding="utf8", newline="") as f:
            out = csv.writer(f, lineterminator="\n")
            out.writerow(["ts", "mw"])
            out.writerows(rows)
        sys.exit(0)
    if sys.argv[2:]:
        raise ValueError("Use --development, --final or no flag")
    clean = list(extract(Path(sys.argv[1])))
    assert len(clean) == 1344 and clean[0][1] == 22152
    with (ROOT / "practice/grid-sql/readings.csv").open("w", encoding="utf8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["ts", "mw"])
        for i, (ts, mw) in enumerate(clean):
            if i == 98:
                continue
            out.writerow([ts, "" if i == 194 else mw])
            if i == 61:
                out.writerow([ts, mw])
