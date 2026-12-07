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

def child(root, script, *args, timeout=60):
    result = subprocess.run(
        [sys.executable, "-E", "-s", "-B", str(root / PROJECT / script), *args],
        cwd=root, capture_output=True, text=True, encoding="utf-8", timeout=timeout,
    )
    if result.returncode:
        raise RuntimeError(f"{script} failed:\n{result.stdout}{result.stderr}")
    return result.stdout

def run(revision, include_demo=False, include_docker=False):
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
        if include_demo:
            demo = child(clean, "demo.py")
            lines = demo.splitlines()
            if ("invalid frame: HTTP 422, no prediction" not in lines
                    or not any(line.startswith("edge: ") and line.endswith("result=known_miss")
                               for line in lines)):
                raise RuntimeError("handoff demo lacks the known miss or explicit rejection")
            print("demo: known miss and rejection reproduced")
        if include_docker:
            docker_checks = child(clean, "verify_docker_release.py", timeout=720)
            if "verified: 4/4 local Docker stages" not in docker_checks.splitlines():
                raise RuntimeError("Docker rehearsal did not report all four stages")
            print("Docker rehearsal: 4/4 from the same snapshot")
    print("clean export removed")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--revision", default="HEAD")
    parser.add_argument("--demo", action="store_true", help="also verify the defense demo")
    parser.add_argument("--docker", action="store_true", help="also build and verify both Docker images")
    args = parser.parse_args()
    run(args.revision, args.demo, args.docker)
