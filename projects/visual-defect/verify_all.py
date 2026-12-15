"""Run the detector checks in a stable order and report the failing layer."""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
STAGES = {
    "core": "verify.py",
    "http-contract": "verify_contract.py",
    "client": "verify_client.py",
    "processes": "verify_smoke.py",
}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=STAGES, help="run only one stage")
    parser.add_argument("--contract", help="use this OpenAPI file for http-contract, or - for stdin")
    args = parser.parse_args()
    stages = (args.stage,) if args.stage else tuple(STAGES)
    if args.contract is not None and "http-contract" not in stages:
        parser.error("--contract requires the http-contract stage")
    passed = 0

    for name in stages:
        command = [sys.executable, "-B", str(ROOT / STAGES[name])]
        if name == "http-contract" and args.contract is not None:
            contract = "-" if args.contract == "-" else str(Path(args.contract).resolve())
            command.extend(("--contract", contract))
        try:
            result = subprocess.run(command, cwd=ROOT, timeout=30,
                                    capture_output=True, text=True, encoding="utf-8")
        except subprocess.TimeoutExpired:
            print(f"FAIL {name}: timeout", file=sys.stderr)
            return 1
        if result.returncode:
            print(f"FAIL {name}: exit={result.returncode}", file=sys.stderr)
            sys.stderr.write(result.stdout)
            sys.stderr.write(result.stderr)
            return 1
        print(f"PASS {name}", flush=True)
        passed += 1
        if args.stage:
            sys.stdout.write(result.stdout)
    print(f"passed: {passed}/{len(stages)}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
