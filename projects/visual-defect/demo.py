"""Run a short live defense demo against the local detector API."""
import json
from threading import Thread
from unittest import TestCase

from api import ROOT, make_server
from client import RequestRejected, predict_remote

def demo():
    cases = {case["id"]: case for case in json.loads(
        (ROOT / "fixtures.json").read_text(encoding="utf-8"))}
    check = TestCase()
    with make_server(port=0) as server:
        worker = Thread(target=server.serve_forever)
        worker.start()
        try:
            for name, truth in (("flat", 0), ("vertical", 1), ("edge", 1)):
                case = cases[name]
                decision = predict_remote("127.0.0.1", server.server_port, case["pixels"])
                check.assertEqual(decision.model, "contrast-a")
                check.assertEqual(decision.label, case["label"])
                check.assertAlmostEqual(decision.score, case["score"], delta=1e-12)
                outcome = "match" if decision.label == truth else "known_miss"
                print(f"{name}: model={decision.model} score={decision.score:.6f} "
                      f"prediction={decision.label} truth={truth} result={outcome}")
            with check.assertRaises(RequestRejected) as rejected:
                predict_remote("127.0.0.1", server.server_port, [])
            check.assertEqual((rejected.exception.status, rejected.exception.code),
                              (422, "invalid_frame"))
            print("invalid frame: HTTP 422, no prediction")
        finally:
            server.shutdown()
            worker.join()
    print("demo complete: 3 known frames, 1 rejection; not a quality estimate")

if __name__ == "__main__":
    demo()
