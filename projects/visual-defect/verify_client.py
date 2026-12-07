"""Exercise the client against the local API and a closed endpoint."""
import json
import socket
from threading import Thread
from unittest import TestCase

from api import ROOT, make_server
from client import RequestRejected, TransportError, predict_remote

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
    print("transport: no prediction")

if __name__ == "__main__":
    run_checks()
