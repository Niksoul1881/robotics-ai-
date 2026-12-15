"""Verify the built detector image through a real published loopback port."""
import argparse
from http.client import HTTPConnection, HTTPException
import json
from pathlib import Path
import re
import subprocess
import sys
from time import monotonic, sleep
from unittest import TestCase

from client import RequestRejected, predict_remote

ROOT = Path(__file__).resolve().parent

def docker(*args):
    return subprocess.run(["docker", *args], check=True, capture_output=True,
                          text=True, encoding="utf-8", timeout=20).stdout.strip()

def get_health(port):
    connection = HTTPConnection("127.0.0.1", port, timeout=1)
    try:
        connection.request("GET", "/health")
        response = connection.getresponse()
        return response.status, json.loads(response.read())
    finally:
        connection.close()

def wait_ready(cid, model):
    check = TestCase()
    binding = docker("port", cid, "8000/tcp")
    match = re.fullmatch(r"127\.0\.0\.1:(\d+)", binding)
    check.assertIsNotNone(match, f"unexpected port mapping: {binding}")
    port = int(match[1])
    deadline = monotonic() + 10
    while True:
        try:
            status, health = get_health(port)
            if status == 200:
                if health != {"status": "ok", "model": model}:
                    raise RuntimeError(f"unexpected /health reply: {health!r}, expected model {model!r}")
                return port
        except (OSError, HTTPException, ValueError):
            pass
        if monotonic() >= deadline:
            raise RuntimeError(f"health timeout; logs: {docker('logs', cid)}")
        sleep(0.15)

def run(image, *, expected_model="contrast-a"):
    check = TestCase()
    cases = json.loads((ROOT / "fixtures.json").read_text(encoding="utf-8"))
    cid = docker("run", "-d", "-p", "127.0.0.1::8000", image)
    stopped = False
    try:
        port = wait_ready(cid, expected_model)
        print(f"container health: 200 {expected_model}")

        for case in cases:
            result = predict_remote("127.0.0.1", port, case["pixels"])
            check.assertEqual(result.model, expected_model, msg=case["id"])
            check.assertEqual(result.label, case["label"])
            check.assertAlmostEqual(result.score, case["score"], delta=1e-12)
        print(f"container predictions: {len(cases)}/{len(cases)}")
        with check.assertRaises(RequestRejected) as rejected:
            predict_remote("127.0.0.1", port, [])
        check.assertEqual((rejected.exception.status, rejected.exception.code),
                          (422, "invalid_frame"))
        print("container reject: 422 invalid_frame")

        docker("stop", "-t", "5", cid)
        check.assertEqual(docker("inspect", "-f", "{{.State.Status}} {{.State.ExitCode}}", cid),
                          "exited 0")
        stopped = True
        print("container stopped: exit=0")
    finally:
        docker("rm", *([] if stopped else ["-f"]), cid)
        print("test container removed", flush=True)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", default="visual-defect-course:local")
    parser.add_argument("--expect-model", default="contrast-a",
                        help="require this model in health and prediction responses")
    args = parser.parse_args()
    try:
        run(args.image, expected_model=args.expect_model)
    except RuntimeError as exc:
        print(f"container check failed: {exc}", file=sys.stderr)
        sys.exit(1)
