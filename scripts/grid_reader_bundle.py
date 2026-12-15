"""Build the student ZIP and check starter, reference solution and two regressions."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'practice/grid-reader'
ZIP = ROOT / 'static/practice/grid-reader.zip'
FILES = {name: LAB / name for name in ('README.md','reader.py','run.py','test_reader.py',
                                        'meters.csv','report.md','hints.md')}
FILES.update({name: ROOT / 'practice/grid-linear' / name for name in ('forecast.py','requirements.txt')})
# The reference implementation is for release checks only. Keep it out of the student archive.
REFERENCE = """
def parse_mw(raw):
    value = float(raw)
    if not isfinite(value) or value < 0:
        raise ValueError("invalid power")
    return value


def parse_hour(raw):
    dt = datetime.fromisoformat(raw)
    if dt.tzinfo is None:
        raise ValueError("zone required")
    dt = dt.astimezone(timezone.utc)
    if dt.minute or dt.second or dt.microsecond:
        raise ValueError("hour required")
    return dt


def load_series(path, station, start, count):
    if count <= 0:
        raise ValueError("invalid count")
    first = parse_hour(start)
    limit = first + timedelta(hours=count)
    values = {}
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["station"] != station:
                continue
            hour = parse_hour(row["ts"])
            if first <= hour < limit:
                if hour in values:
                    raise ValueError("duplicate")
                values[hour] = parse_mw(row["mw"])
    if len(values) != count:
        raise ValueError("missing")
    return [values[first + timedelta(hours=i)] for i in range(count)]
"""


def run(folder, *args, success=True):
    result = subprocess.run([sys.executable, "-B", "-X", "utf8", *args], cwd=folder,
                            capture_output=True, encoding="utf8", timeout=90,
                            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    out = result.stdout + result.stderr
    if (result.returncode == 0) != success:
        raise RuntimeError(out)
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", action="store_true")
    args = parser.parse_args()
    if args.build:
        with zipfile.ZipFile(ZIP, "w") as archive:
            for name, file in FILES.items():
                archive.writestr(zipfile.ZipInfo(name), file.read_text(encoding="utf-8-sig"),
                                 compress_type=zipfile.ZIP_DEFLATED)
    with tempfile.TemporaryDirectory(dir=ROOT) as folder, zipfile.ZipFile(ZIP) as archive:
        assert sorted(archive.namelist()) == sorted(FILES)
        for name, file in FILES.items():
            assert archive.read(name).decode() == file.read_text(encoding="utf-8-sig")
        archive.extractall(folder)
        target = Path(folder) / "reader.py"
        reference = target.read_text(encoding="utf8").split("def parse_mw")[0] + REFERENCE
        starter = run(folder, "-m", "unittest", "-v", success=False)
        assert "NotImplementedError" in starter and "Ran 13 tests" in starter
        target.write_text(reference, encoding="utf8")
        assert "Ran 13 tests" in run(folder, "-m", "unittest", "-v")
        for station, expected in (("RIVER", ["4.333", "4.067"]), ("HILL", ["0.000", "4.000"])):
            result = run(folder, "run.py", "--station", station)
            print(result)
            assert all(v in row for v,row in zip(expected,result.splitlines()[-2:],strict=True))
        for bad, test in [(reference.replace("if hour in values:", "if False:"), "test_duplicate"),
                          (reference.replace("dt.astimezone(timezone.utc)", "dt.replace(tzinfo=timezone.utc)"),
                           "test_offset")]:
            target.write_text(bad, encoding="utf8")
            assert "FAIL: " + test in run(folder, "-m", "unittest", "-v", success=False)
        print("ZIP, 13 checks, two stations and both negative controls OK")


if __name__ == "__main__":
    main()
