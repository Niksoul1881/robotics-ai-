"""Build both course images and run local artifact and behavior checks."""
import argparse
import subprocess
import sys

from image_report import report
from verify_container import ROOT, run as verify_baseline
from verify_rollback import run as verify_rollback

def build(tag, config):
    subprocess.run(["docker", "build", "-t", tag, "--build-arg",
                    f"DETECTOR_CONFIG={config}", str(ROOT)],
                   check=True, timeout=300)

def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate-reference", default="detector-candidate.json",
                        choices=("detector.json", "detector-candidate.json"),
                        help="source configuration to compare with the built candidate")
    args = parser.parse_args(argv)
    old, new = "visual-defect-course:local", "visual-defect-course:candidate"
    stage = "build"
    try:
        build(old, "detector.json")
        build(new, "detector-candidate.json")
        print("PASS build: two local images", flush=True)

        stage = "artifact"
        baseline = report(old)
        candidate = report(new, config_name=args.candidate_reference)
        if baseline["image_id"] == candidate["image_id"]:
            raise ValueError("baseline and candidate image IDs match")
        print("PASS artifact: both sets of runtime files match", flush=True)

        stage = "baseline"
        verify_baseline(baseline["image_id"])
        print("PASS baseline: HTTP and shutdown", flush=True)
        stage = "rehearsal"
        verify_rollback(baseline["image_id"], candidate["image_id"])
        print("PASS rehearsal: switch and rollback", flush=True)
    except subprocess.CalledProcessError as exc:
        print(f"verification failed at {stage}: {exc}", file=sys.stderr)
        if exc.stderr:
            print(exc.stderr, file=sys.stderr, end="")
        return 1
    except (ValueError, RuntimeError, AssertionError, OSError, subprocess.TimeoutExpired) as exc:
        print(f"verification failed at {stage}: {exc}", file=sys.stderr)
        return 1
    print("verified: 4/4 local Docker stages")
    return 0

if __name__ == "__main__":
    sys.exit(main())
