"""Exercise the unpacked chapter using exactly the files served to readers."""
from pathlib import Path
import tempfile
import zipfile
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "practice/grid-lags"
ZIP = ROOT / "static/practice/grid-lags.zip"
IMAGES = ROOT / "static/images/ml-grid-lags"
BUILD = "--build" in sys.argv
paths = {name: LAB / name for name in (
    "README.md", "report.md", "hints.md", "requirements.txt", "compare.py", "plots.py",
    "test_compare.py", "test_transfer.py", "transfer.py", "winter.csv")}
paths["hourly.py"] = LAB.parent / "grid-index/hourly.py"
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
    import hashlib
    assert hashlib.sha256(data["winter.csv"]).hexdigest() == "a2769e993bb86548ab5f80252480cbf0a2b05e53ded0936313eecbc934fa3d57"
    run("compare.py", expected=["train=1176 common=336/336","1487.546","1710.345","1864.948","1093.361"])
    run("-m", "unittest", "test_compare", expected=["Ran 7 tests", "OK"])
    run("-m", "unittest", "test_transfer", expected=["NotImplementedError", "errors=3"], code=1)
    (temp / "transfer.py").write_text("""
def daily_gain(valid):
    v = valid.dropna()
    gain = (v.lag_1-v.actual).abs() - (v.linear-v.actual).abs()
    return gain.groupby(gain.index.normalize()).mean()
""", encoding="utf8")
    run("-m", "unittest", "test_transfer", expected=["Ran 3 tests", "OK"])
    run("plots.py", expected=[])
    for name in ("sources","first","mae","hours","gain"):
        path = temp / "figures" / (name + ".svg")
        assert ET.parse(path).getroot().tag.endswith("svg")
        target = IMAGES / path.name
        if BUILD:
            target.write_bytes(path.read_bytes())
        assert target.is_file() and target.stat().st_size > 10000
    for old, new, case in [('power.shift(k)', 'power.shift(-k)', 'test_no_future'),
                           ('pairs.loc[pairs.index < CUT]', 'pairs', 'test_split'),
                           ('common = valid.dropna()', 'common = valid', 'test_common')]:
        (temp / "compare.py").write_text(data["compare.py"].decode().replace(old, new), encoding="utf8")
        run("-m", "unittest", "test_compare", expected=[case], code=1)
