"""Build the student lab and validate the charts from an unpacked submission."""
from pathlib import Path
import tempfile
import zipfile
import subprocess
import sys
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "practice/grid-charts"
ZIP = ROOT / "static/practice/grid-charts.zip"
OUT = ROOT / "static/images/ml-grid-charts"
BUILD = "--build" in sys.argv
paths = {n: LAB / n for n in ("README.md", "report.md", "hints.md", "charts.py", "run.py", "test_charts.py")}
paths.update({n: LAB.parent / "grid-index" / n for n in ("hourly.py", "requirements.txt")})
paths.update({"SOURCE.md": LAB.parent / "grid-sql/README.md",
              "readings.csv": LAB.parent / "grid-sql/readings.csv"})
data = {name: path.read_text(encoding="utf-8-sig").encode() for name, path in paths.items()}
if BUILD:
    OUT.mkdir(exist_ok=True)
    with zipfile.ZipFile(ZIP, "w") as archive:
        for name, body in data.items():
            archive.writestr(zipfile.ZipInfo(name), body, compress_type=zipfile.ZIP_DEFLATED)

REFERENCE = """
def draw_load(ax, day):
    x = day.index.hour
    ax.plot(x, day.mw, "o-", color="#00696A", label="Факт")
    ax.plot(x, day.forecast, "s--", color="#A64114", label="Прогноз")


def draw_errors(ax, day):
    valid = day.error.dropna()
    ax.bar(valid.index.hour, valid, color="#00696A", label="Ошибка")
    ax.axhline(0, color="black", linewidth=1)
"""


def run(*args, expected, code=0):
    p = subprocess.run([sys.executable, "-B", "-X", "utf8", *args], cwd=folder,
                       capture_output=True, encoding="utf8", timeout=90)
    result = p.stdout + p.stderr
    assert p.returncode == code and all(x in result for x in expected), result
    print(args[-1], expected, "OK")


with tempfile.TemporaryDirectory(dir=ROOT) as folder, zipfile.ZipFile(ZIP) as archive:
    assert sorted(archive.namelist()) == sorted(data)
    assert all(archive.read(k) == v for k, v in data.items())
    archive.extractall(folder)
    temp = Path(folder)
    target = temp / "charts.py"
    tests = ["-m", "unittest", "test_charts"]
    run(*tests, expected=["Ran 6 tests", "NotImplementedError", "errors=5"], code=1)
    target.write_text(REFERENCE, encoding="utf8")
    run(*tests, expected=["Ran 6 tests", "OK"])
    for day, n, worst in [("05", 22, "4683.5"), ("15", 24, "6273.5"), ("09", 22, "5820.0")]:
        date = "2024-01-" + day
        run("run.py", date, expected=[f"pairs={n}/24", "error=+" + worst])
        for kind in ("load", "errors"):
            png = temp / f"{date}-{kind}.png"
            with Image.open(png) as img:
                assert img.size == (1200, 750)
                img.verify()
            if day == "05":
                if BUILD:
                    (OUT / png.name).write_bytes(png.read_bytes())
                assert (OUT / png.name).is_file()
    for old, new, case in [("x, day.mw,", "x, day.mw.fillna(0),", "test_load"),
                           ("valid.index.hour, valid,", "valid.index.hour, valid.abs(),", "test_gap"),
                           ("valid.index.hour, valid,", "range(len(valid)), valid,", "test_gap")]:
        target.write_text(REFERENCE.replace(old, new), encoding="utf8")
        run(*tests, expected=["FAIL: " + case], code=1)
