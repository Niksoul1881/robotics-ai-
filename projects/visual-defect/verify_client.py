"""Exercise the client against working, incompatible, and unavailable endpoints."""
import json
import socket
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from unittest import TestCase

from api import ROOT, make_server
from client import RequestRejected, TransportError, predict_remote


class MissingModelResponse(BaseHTTPRequestHandler):
    """Represent an older endpoint whose successful response lacks model."""

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        payload = b'{"score": 0.0, "label": 0}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, format, *args):
        pass


def run_cli(port):
    return subprocess.run(
        [sys.executable, "-B", str(ROOT / "client.py"),
         str(ROOT / "example-frame.json"), "--port", str(port)],
        capture_output=True, text=True, encoding="utf-8", timeout=5,
    )


def run_checks():
    fixtures = json.loads((ROOT / "fixtures.json").read_text(encoding="utf-8"))
    check = TestCase()
    with make_server(port=0) as server:
        worker = Thread(target=server.serve_forever)
        worker.start()
        try:
            for case in fixtures:
                result = predict_remote("127.0.0.1", server.server_port, case["pixels"])
                check.assertEqual(result.label, case["label"])
                check.assertAlmostEqual(result.score, case["score"], delta=1e-12)
                if case["id"] in {"flat", "vertical"}:
                    print(f'{case["id"]}: label={result.label} model={result.model}')
            print(f"predictions: {len(fixtures)}/{len(fixtures)}")
            with check.assertRaises(RequestRejected) as rejected:
                predict_remote("127.0.0.1", server.server_port, [])
            check.assertEqual((rejected.exception.status, rejected.exception.code),
                              (422, "invalid_frame"))
            print("rejected: 422 invalid_frame")
        finally:
            server.shutdown()
            worker.join()

    with socket.socket() as reserved:
        # Keep the port reserved but do not listen: no HTTP endpoint.
        reserved.bind(("127.0.0.1", 0))
        port = reserved.getsockname()[1]
        with check.assertRaises(TransportError):
            predict_remote("127.0.0.1", port, fixtures[0]["pixels"], timeout=0.5)
        unavailable = run_cli(port)
        check.assertEqual(unavailable.returncode, 4, unavailable.stderr)
        check.assertEqual(unavailable.stdout, "")
        check.assertTrue(unavailable.stderr.startswith("transport: "), unavailable.stderr)
    print("transport: no prediction")

    with HTTPServer(("127.0.0.1", 0), MissingModelResponse) as server:
        worker = Thread(target=server.serve_forever)
        worker.start()
        try:
            incompatible = run_cli(server.server_port)
            check.assertEqual(incompatible.returncode, 5, incompatible.stderr)
            check.assertEqual(incompatible.stdout, "")
            check.assertEqual(incompatible.stderr.strip(), "protocol: unexpected prediction fields")
        finally:
            server.shutdown()
            worker.join()
    print("protocol: HTTP 200 without model; exit=5; stdout=empty")

if __name__ == "__main__":
    run_checks()
