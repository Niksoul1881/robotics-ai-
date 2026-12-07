"""Re-run the committed detector from a clean Git export."""
import argparse
from io import BytesIO
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
PROJECT = Path("projects/visual-defect")

def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], timeout=30)

def child(root, script, *args):
    result = subprocess.run(
        [sys.executable, "-E", "-s", "-B", str(root / PROJECT / script), *args],
        cwd=root, capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    if result.returncode:
        raise RuntimeError(f"{script} failed:\n{result.stdout}{result.stderr}")
    return result.stdout

def run(revision):
    commit = git("rev-parse", "--verify", "--end-of-options", revision + "^{commit}").decode().strip()
    archive = git("archive", "--format=zip", commit, "--", PROJECT.as_posix())
    with TemporaryDirectory(prefix="detector-repro-") as target:
        clean = Path(target)
        with ZipFile(BytesIO(archive)) as bundle:
            bundle.extractall(clean)
        print("snapshot: committed project only")
        checks = child(clean, "verify_all.py")
        if "passed: 4/4" not in checks.splitlines():
            raise RuntimeError("local suite did not report all four stages")
        print("local suite: 4/4")
        logs = child(clean, "verify_logs.py")
        if "verified: 4 events with no raw input fields" not in logs.splitlines():
            raise RuntimeError("log verification was incomplete")
        print("logs: four expected events")
        incident = child(clean, "incident_replay.py", "--as-of", "3")
        expected = {"day=3 coverage=8/8 rejected=1 orphan_labels=1", "TP=3 FP=3 FN=1 TN=1"}
        if not expected.issubset(incident.splitlines()):
            raise RuntimeError("incident replay disagrees with the stored example")
        print("incident: coverage 8/8, FP=3 FN=1")
    print("clean export removed")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--revision", default="HEAD")
    args = parser.parse_args()
    run(args.revision)
