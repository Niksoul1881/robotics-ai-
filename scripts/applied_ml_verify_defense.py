"""Reproduce the two project demonstrations without changing their references."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

def run(script, expected):
    result = subprocess.run([sys.executable, "-B", str(ROOT / script)],
                            cwd=ROOT, capture_output=True, text=True,
                            encoding="utf-8", timeout=60)
    if result.returncode or not expected.issubset(result.stdout.splitlines()):
        raise RuntimeError(f"{script} did not reproduce:\n{result.stdout}{result.stderr}")

def main():
    run("scripts/applied_ml_week15_reference.py", {
        "Reference CSV: 28 rows reproduced",
        "Reference JSON: 27 paired releases weekly=4.19 combined=0.81",
        "Sales forecast project reference: OK",
    })
    print("sales forecast: 28 releases, 27 paired; MAE 4.19 -> 0.81")
    run("projects/visual-defect/demo.py", {
        "vertical: model=contrast-a score=0.501961 prediction=1 truth=1 result=match",
        "edge: model=contrast-a score=0.000000 prediction=0 truth=1 result=known_miss",
        "invalid frame: HTTP 422, no prediction",
        "demo complete: 3 known frames, 1 rejection; not a quality estimate",
    })
    print("defect service: live prediction, known edge miss, HTTP 422")
    print("defense evidence reproduced for 2 synthetic projects")

if __name__ == "__main__":
    main()
