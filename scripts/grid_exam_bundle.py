"""Check the exact student ZIP against a solution and plausible mistakes."""
from pathlib import Path
import tempfile
import zipfile
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "practice/grid-exam"
ZIP = ROOT / "static/practice/grid-exam.zip"
data = {name: (LAB / name).read_text(encoding="utf-8-sig").encode()
        for name in ("README.md", "report.md", "hints.md", "solution.py",
                     "run.py", "test_exam.py", "sensor.csv")}
if "--build" in sys.argv:
    with zipfile.ZipFile(ZIP, "w") as archive:
        for name, body in data.items():
            archive.writestr(zipfile.ZipInfo(name), body, compress_type=zipfile.ZIP_DEFLATED)

reference = """
def predict(rows, at):
    if any(p <= h for h, p, x in rows):
        raise ValueError
    return max(((h, x) for h, p, x in rows if p <= at), default=(-1, None))[1]

def evaluate(rows, hours):
    facts = {h:x for h,p,x in rows}
    pairs = [(t, predict(rows, t)) for t in hours]
    issued = [(t,y) for t,y in pairs if y is not None]
    errors = [abs(y - facts[t]) for t,y in issued if t in facts]
    return len(issued), len(errors), sum(errors)/len(errors) if errors else None
"""


def run(*args, expected, code=0):
    p = subprocess.run([sys.executable, "-B", "-X", "utf8", *args], cwd=folder,
                       capture_output=True, encoding="utf8", timeout=15)
    result = p.stdout + p.stderr
    assert p.returncode == code and expected in result, result
    return result


with tempfile.TemporaryDirectory(dir=ROOT) as folder, zipfile.ZipFile(ZIP) as archive:
    assert sorted(archive.namelist()) == sorted(data)
    assert all(archive.read(k) == v for k, v in data.items())
    archive.extractall(folder)
    solution = Path(folder) / "solution.py"
    tests = ["-m", "unittest", "test_exam"]
    run(*tests, expected="NotImplementedError", code=1)
    solution.write_text(reference, encoding="utf8")
    run(*tests, expected="Ran 8 tests")
    out = run("run.py", expected=str((8, 7, 32/7)))
    assert out.splitlines()[:-1] == [f"{i} {v}" for i, v in enumerate(
        [None, 80, 80, 92, 92, 90, 90, 94, 94])]
    run("-c", "from run import *; rows=[(h,p+1,x) for h,p,x in read()]; "
        "assert [predict(rows,t) for t in (3,5)] == [80,92]", expected="")
    for before, after, name in [
        ("p <= at", "p < at", "boundary"),
        ("p <= at", "h < at", "future"),
        ("((h, x)", "((p, x)", "two_clocks"),
        ("y is not None", "y", "score"),
        ("abs(y - facts[t])", "y - facts[t]", "score")]:
        solution.write_text(reference.replace(before, after), encoding="utf8")
        run(*tests, expected="FAIL: test_" + name, code=1)
    print("Grid exam: archive, starter, 8 tests, 9 predictions, shifted clock and 5 faulty solutions OK")
