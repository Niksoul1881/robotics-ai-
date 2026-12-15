"""Check the exact student ZIP against a solution and plausible mistakes."""
from pathlib import Path
import tempfile
import zipfile
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "practice/station-pairs"
ZIP = ROOT / "static/practice/station-pairs.zip"
data = {name: (LAB / name).read_text(encoding="utf-8-sig").encode()
        for name in ("README.md", "report.md", "hints.md", "solution.py",
                     "run.py", "test_pairs.py", "observations.py")}
if "--build" in sys.argv:
    with zipfile.ZipFile(ZIP, "w") as archive:
        for name, body in data.items():
            archive.writestr(zipfile.ZipInfo(name), body, compress_type=zipfile.ZIP_DEFLATED)

reference = """
def select_station(rows, name):
    return [(h, x) for s, h, x in rows if s == name]


def hourly_changes(points):
    out = []
    for (a, x), (b, y) in zip(points, points[1:]):
        if b <= a:
            raise ValueError
        if b - a == 1:
            out.append((b, y - x))
    return out
"""


def check(*args, expected, code=0):
    p = subprocess.run([sys.executable, "-B", "-X", "utf8", *args], cwd=folder,
                       capture_output=True, encoding="utf8", timeout=15)
    result = p.stdout + p.stderr
    assert p.returncode == code and all(x in result for x in expected), result


with tempfile.TemporaryDirectory(dir=ROOT) as folder, zipfile.ZipFile(ZIP) as archive:
    assert sorted(archive.namelist()) == sorted(data)
    assert all(archive.read(k) == v for k, v in data.items())
    archive.extractall(folder)
    solution = Path(folder) / "solution.py"
    tests = ["-m", "unittest", "-v"]
    check(*tests, expected=["NotImplementedError", "Ran 8 tests"], code=1)
    solution.write_text(reference, encoding="utf8")
    check(*tests, expected=["Ran 8 tests", "OK"])
    check("run.py", expected=["changes: [(7, 3), (8, -2), (11, -3)]", "changes: [(9, 0)]"])
    check("-c", "from solution import hourly_changes; assert hourly_changes([(23,0),(24,3)]) == [(24,3)]", expected=[])
    for before, after, name in [
        ("s == name", "s == name and x", "select"),
        ("b - a == 1", "b > a", "gap_and_recovery"),
        ("y - x", "x - y", "direction"),
        ("b <= a", "b < a", "bad_order")]:
        solution.write_text(reference.replace(before, after), encoding="utf8")
        check(*tests, expected=["FAIL: test_" + name], code=1)
    print("Station pairs: starter, 8 tests, CLI, day boundary and 4 faulty solutions OK")
