"""Exercise the unpacked chapter using exactly the files served to readers."""
from pathlib import Path
import tempfile
import zipfile
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "practice/grid-index"
ZIP = ROOT / "static/practice/grid-index.zip"
IMAGES = ROOT / "static/images/ml-grid-index"
BUILD = "--build" in sys.argv
paths = {name: LAB / name for name in (
    "README.md", "report.md", "hints.md", "requirements.txt", "hourly.py", "plots.py",
    "test_hourly.py", "test_transfer.py", "transfer.py")}
paths.update({"SOURCE.md": LAB.parent / "grid-sql/README.md",
              "readings.csv": LAB.parent / "grid-sql/readings.csv"})
data = {name: path.read_text(encoding="utf-8-sig").encode() for name, path in paths.items()}
if BUILD:
    IMAGES.mkdir(exist_ok=True)
    with zipfile.ZipFile(ZIP, "w") as archive:
        for name, body in data.items():
            archive.writestr(zipfile.ZipInfo(name), body, compress_type=zipfile.ZIP_DEFLATED)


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
    run("hourly.py", expected=["pairs=1337/1343 MAE=1529.233 MW",
                              "worst=2024-01-15 07:00:00+00:00 absolute=6273.5 MW"])
    run("-m", "unittest", "test_hourly", expected=["Ran 8 tests", "OK"])
    run("-m", "unittest", "test_transfer", expected=["NotImplementedError", "errors=3"], code=1)
    (temp / "transfer.py").write_text(
        "def unavailable(table):\n    e = table.error.iloc[1:]\n    return list(e[e.isna()].index)\n",
        encoding="utf8")
    run("-m", "unittest", "test_transfer", expected=["Ran 3 tests", "OK"])
    run("plots.py", expected=[])
    for name in ("gap", "counts", "morning", "signed", "profile"):
        path = temp / "figures" / (name + ".svg")
        assert ET.parse(path).getroot().tag.endswith("svg")
        target = IMAGES / path.name
        if BUILD:
            target.write_bytes(path.read_bytes())
        assert target.is_file() and target.stat().st_size > 10000
    for old, new, case in [('shift(1)', 'shift(-1)', 'test_future'),
                           ('stats.reindex(calendar)', 'stats.sort_index()', 'test_missing')]:
        (temp / "hourly.py").write_text(data["hourly.py"].decode().replace(old, new), encoding="utf8")
        run("-m", "unittest", "test_hourly", expected=["FAIL: " + case], code=1)
