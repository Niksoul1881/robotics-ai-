"""Build both course images and run local artifact and behavior checks."""
import subprocess
import sys

from image_report import report
from verify_container import ROOT, run as verify_baseline
from verify_rollback import run as verify_rollback

def build(tag, config):
    subprocess.run(["docker", "build", "-t", tag, "--build-arg",
                    f"DETECTOR_CONFIG={config}", str(ROOT)],
                   check=True, timeout=300)

def main():
    old, new = "visual-defect-course:local", "visual-defect-course:candidate"
    try:
        build(old, "detector.json")
        build(new, "detector-candidate.json")
        print("PASS build: two local images", flush=True)

        baseline = report(old)
        candidate = report(new, config_name="detector-candidate.json")
        if baseline["image_id"] == candidate["image_id"]:
            raise ValueError("baseline and candidate image IDs match")
        print("PASS artifact: both sets of runtime files match", flush=True)

        verify_baseline(baseline["image_id"])
        print("PASS baseline: HTTP and shutdown", flush=True)
        verify_rollback(baseline["image_id"], candidate["image_id"])
        print("PASS rehearsal: switch and rollback", flush=True)
    except subprocess.CalledProcessError as exc:
        print(f"verification failed: {exc}", file=sys.stderr)
        if exc.stderr:
            print(exc.stderr, file=sys.stderr, end="")
        return 1
    except (ValueError, RuntimeError, AssertionError, OSError, subprocess.TimeoutExpired) as exc:
        print(f"verification failed: {exc}", file=sys.stderr)
        return 1
    print("verified: 4/4 local Docker stages")
    return 0

if __name__ == "__main__":
    sys.exit(main())
