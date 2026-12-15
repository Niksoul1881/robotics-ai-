"""Exercise the unpacked chapter using exactly the files served to readers."""
from pathlib import Path
import tempfile
import zipfile
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "practice/grid-project"
ZIP = ROOT / "static/practice/grid-project.zip"
BUILD = "--build" in sys.argv
paths = {name: LAB / name for name in (
    "README.md", "report.md", "hints.md", "decision.md", "run.py", "solution.py", "test_project.py", "holdout.csv")}
paths.update({n: LAB.parent / "grid-lags" / n for n in ("winter.csv", "requirements.txt")})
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
    import json
    run("-m", "unittest", "test_project", expected=["Ran 9 tests", "errors=8"], code=1)
    reference = """
import pandas as pd

def features(power):
    return pd.DataFrame(dict(actual=power, lag_1=power.shift(1), lag_24=power.shift(24),
                             lag_168=power.shift(168)))

def metrics(frame):
    d = frame.dropna()
    if d.empty:
        raise ValueError("No common hours")
    return len(d), (d.actual-d.baseline).abs().mean(), (d.actual-d.candidate).abs().mean()

def worst(frame):
    d = frame.dropna().sort_index()
    return (d.actual-d.candidate).sort_values(key=abs, ascending=False, kind="stable").head(3)
"""
    target = temp / "solution.py"
    for old, new, case in [("shift(1)", "shift(-1)", "test_lags"),
                           ("d.actual-d.candidate", "d.candidate-d.actual", "test_order")]:
        target.write_text(reference.replace(old, new), encoding="utf8")
        run("-m", "unittest", "test_project", expected=["FAIL: " + case], code=1)
    target.write_text(reference, encoding="utf8")
    run("run.py", "validate", expected=["1093.36", "1487.54"])
    run("run.py", "freeze", "--candidate", "linear", expected=["Fill in decision"], code=2)
    decision = temp / "decision.md"
    decision.write_text(decision.read_text(encoding="utf8").replace("___", "CI exercise"), encoding="utf8")
    run("run.py", "freeze", "--candidate", "linear", expected=["Ran 9 tests", "OK"])
    target.write_text(reference + "# changed", encoding="utf8")
    run("run.py", "final", expected=["Files changed"], code=2)
    target.write_text(reference, encoding="utf8")
    run("run.py", "final", expected=["candidate_mae"])
    result = json.loads((temp / "result.json").read_text(encoding="utf8"))
    print("Final report generated. Holdout results omitted from the build log.")
    assert result["compared"] == 336 and result["missing"] == result["repeated"] == 0
    run("run.py", "final", expected=["Already evaluated"], code=2)
    run("run.py", "show", expected=[result["plan_sha256"]])
    # Independent positional calculation, without the student's features or scoring.
    import csv
    import numpy as np
    y = np.array([float(r["mw"]) for key in ["winter.csv", "holdout.csv"]
                  for r in csv.DictReader(data[key].decode().splitlines())])
    assert len(y) == 2016
    x = np.array([[1, y[i-1], y[i-24], y[i-168]] for i in range(168, 2016)])
    weights = np.linalg.lstsq(x[:1176], y[168:1344], rcond=None)[0]
    errors = y[1680:] - x[-336:] @ weights
    np.testing.assert_allclose(np.abs(errors).mean(), result["candidate_mae"])
    np.testing.assert_allclose(np.abs(np.diff(y[1679:])).mean(), result["baseline_mae"])
    from datetime import datetime, timedelta, timezone
    for hit, i in zip(result["worst"], np.argsort(-np.abs(errors))[:3], strict=True):
        assert hit["hour"] == (datetime(2024, 3, 11, tzinfo=timezone.utc) + timedelta(hours=int(i))).isoformat()
        np.testing.assert_allclose(hit["error"], errors[i])
