"""Separate technical acceptance from evidence for a real inspection pilot."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent

def require_output(script, expected, *args):
    result = subprocess.run(
        [sys.executable, "-B", str(ROOT / script), *args],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    if result.returncode or not expected.issubset(result.stdout.splitlines()):
        raise RuntimeError(f"{script} did not meet expectations:\n{result.stdout}{result.stderr}")

def run():
    require_output("verify_all.py", {"passed: 4/4"})
    print("PASS local acceptance: core, HTTP contract, client, processes")
    require_output("demo.py", {
        "edge: model=contrast-a score=0.000000 prediction=0 truth=1 result=known_miss",
        "invalid frame: HTTP 422, no prediction",
    })
    print("PASS demonstration: known miss and rejection are distinct")
    require_output("incident_replay.py", {
        "day=3 coverage=8/8 rejected=1 orphan_labels=1",
        "TP=3 FP=3 FN=1 TN=1",
    }, "--as-of", "3")
    print("PASS audit replay: 8/8 matched, FP=3 FN=1")
    required_docs = ("README.md", "PROJECT-CARD.md", "HANDOFF.md", "openapi.json")
    missing = [name for name in required_docs if not (ROOT / name).is_file()]
    if missing:
        raise RuntimeError(f"missing handoff files: {', '.join(missing)}")
    print("PASS handoff files present: 4/4")
    print("NOT RUN here: Docker snapshot rehearsal")
    print("NOT ESTABLISHED: quality on real surfaces; no automatic rejection")

if __name__ == "__main__":
    run()
