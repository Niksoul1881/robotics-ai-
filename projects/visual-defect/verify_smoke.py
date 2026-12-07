"""Start the shipped server and CLI as separate processes."""
import json
from queue import Empty, Queue
import re
import subprocess
import sys
from threading import Thread
from unittest import TestCase

from api import ROOT

def run_smoke():
    check = TestCase()
    heading = Queue(maxsize=1)
    command = [sys.executable, "-B", str(ROOT / "api.py"), "--port", "0"]
    with subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True, encoding="utf-8") as server:
        reader = Thread(target=lambda: heading.put(server.stdout.readline()), daemon=True)
        reader.start()
        try:
            try:
                line = heading.get(timeout=5)
            except Empty as exc:
                raise RuntimeError("server did not announce readiness within 5 seconds") from exc
            match = re.fullmatch(r"Listening at http://127\.0\.0\.1:(\d+)\s*", line)
            if not match:
                raise RuntimeError("server exited or did not announce a listening port")
            port = match[1]
            print("startup: loopback port announced")

            def cli(filename):
                return subprocess.run(
                    [sys.executable, "-B", str(ROOT / "client.py"),
                     str(ROOT / filename), "--port", port],
                    cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=5)

            ok = cli("example-frame.json")
            check.assertEqual(ok.returncode, 0, ok.stderr)
            check.assertEqual(ok.stderr, "")
            data = json.loads(ok.stdout)
            check.assertEqual(data["model"], "contrast-a")
            check.assertEqual(data["label"], 1)
            check.assertAlmostEqual(data["score"], 128 / 255, delta=1e-12)
            print(f"cli success: model={data['model']} label={data['label']}")

            bad = cli("detector.json")  # Valid JSON, but not a pixel matrix.
            check.assertEqual(bad.returncode, 3, bad.stderr)
            check.assertEqual(bad.stdout, "")
            check.assertIn("HTTP 422: invalid_frame", bad.stderr)
            print("cli reject: exit=3 stdout=empty")
        finally:
            if server.poll() is None:
                server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=5)
            reader.join(timeout=1)
    print("shutdown: child server exited")

if __name__ == "__main__":
    run_smoke()
