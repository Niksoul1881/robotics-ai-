"""Exercise the unpacked chapter using exactly the files served to readers."""
from pathlib import Path
import tempfile
import zipfile
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "practice/grid-audit"
ZIP = ROOT / "static/practice/grid-audit.zip"
BUILD = "--build" in sys.argv
paths = {name: LAB / name for name in (
    "README.md", "report.md", "hints.md", "checker.py", "models.py", "test_checker.py")}
paths.update({n: LAB.parent / "grid-lags" / n for n in ("winter.csv", "requirements.txt", "compare.py")})
paths["SOURCE.md"] = LAB.parent / "grid-lags/README.md"
paths["hourly.py"] = LAB.parent / "grid-index/hourly.py"
data = {name: path.read_text(encoding="utf-8-sig").encode() for name, path in paths.items()}
if BUILD:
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
    run("-m", "unittest", "test_checker", expected=["Ran 8 tests", "errors=7"], code=1)
    reference = data["checker.py"].decode().replace('    raise NotImplementedError("Сравни две версии прошлого")', """
    changed = power.copy()
    changed.loc[at:] += 5000
    a, b = predict(power.copy()), predict(changed)
    for result in (a, b):
        if not result.index.equals(CLOCK[CLOCK >= CUT]):
            raise ValueError("Invalid calendar")
    before = a.loc[:at]
    same = np.isclose(before, b.loc[:at], rtol=0, atol=1e-8, equal_nan=True)
    dates = before.index[~same]
    return dates[0] if len(dates) else None""")
    target = temp / "checker.py"
    target.write_text(reference, encoding="utf8")
    run("-m", "unittest", "test_checker", expected=["Ran 8 tests", "OK"])
    run("checker.py", expected=["1424.617", "1093.361", "1487.791"])
    (temp / "fixed.py").write_text("""
from compare import CUT, read, CLOCK
from checker import first_change

def fixed_north(power):
    return power.shift(1).rolling(3).mean().loc[CUT:]

def fixed_west(power):
    previous = power.shift(1)
    bias = (power-previous).loc[power.index < CUT].mean()
    return (previous+bias).loc[CUT:]

power = read()
for fn in [fixed_north, fixed_west]:
    for at in CLOCK[CLOCK >= CUT][[0, 27, 168, 335]]:
        assert first_change(fn, power, at) is None
    print(round((fn(power)-power.loc[CUT:]).abs().mean(), 3))
""", encoding="utf8")
    run("fixed.py", expected=["2729.955", "1487.753"])
    for old, new, case in [("changed.loc[at:] += 5000", "changed.loc[changed.index > at] += 5000", "test_present"),
                           ("rtol=0,", "rtol=1e-5,", "test_small_change")]:
        target.write_text(reference.replace(old, new), encoding="utf8")
        run("-m", "unittest", "test_checker", expected=["FAIL: " + case], code=1)
