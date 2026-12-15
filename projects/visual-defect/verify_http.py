"""Exercise the API on a real loopback socket with an ephemeral port."""
import argparse
import json
from http.client import HTTPConnection
from threading import Thread
from unittest import TestCase

from api import ROOT, make_server
from detector import load_detector, predict

def run_checks(observe=None, *, details=False):
    detector = load_detector((ROOT / "detector.json").read_text(encoding="utf-8"))
    fixtures = json.loads((ROOT / "fixtures.json").read_text(encoding="utf-8"))
    check = TestCase()
    with make_server(port=0) as server:
        worker = Thread(target=server.serve_forever)
        worker.start()

        def request(method, path, body=None, media="application/json"):
            with_connection = HTTPConnection("127.0.0.1", server.server_port, timeout=3)
            try:
                with_connection.request(method, path, body=body, headers={"Content-Type": media})
                response = with_connection.getresponse()
                check.assertEqual(response.getheader("Content-Type"), "application/json")
                payload = json.loads(response.read())
                if observe is not None:
                    observe(method, path, response.status, payload)
                return response.status, payload
            finally:
                with_connection.close()

        try:
            status, health = request("GET", "/health")
            check.assertEqual((status, health), (200, {"status": "ok", "model": detector.model_version}))
            print(f"health: {status} {health['model']}")
            for case in fixtures:
                name = case["id"]
                body = json.dumps({"pixels": case["pixels"]})
                status, result = request("POST", "/predict", body)
                score, label = predict(case["pixels"], detector)
                check.assertEqual(status, 200, msg=name)
                check.assertEqual(set(result), {"model", "score", "label"}, msg=name)
                check.assertEqual(result["model"], detector.model_version, msg=name)
                check.assertIs(type(result["label"]), int, msg=name)
                check.assertAlmostEqual(result["score"], score, delta=1e-12, msg=name)
                check.assertAlmostEqual(result["score"], case["score"], delta=1e-12, msg=name)
                check.assertEqual(result["label"], label, msg=name)
                check.assertEqual(result["label"], case["label"], msg=name)
                if details:
                    print(f'{name}: HTTP {status} model={result["model"]} '
                          f'score={result["score"]:.6f} label={result["label"]} truth={case["truth"]}')
            print(f"parity: {len(fixtures)}/{len(fixtures)}")
            for method, path, body, media, code, error in (
                ("POST", "/predict", "{", "application/json", 400, "invalid_json"),
                ("POST", "/predict", "{}", "application/json", 400, "expected_pixels"),
                ("POST", "/predict", '{"pixels":[]}', "application/json", 422, "invalid_frame"),
                ("POST", "/predict", "{}", "text/plain", 415, "expected_json"),
                ("POST", "/predict", " " * 4097, "application/json", 413, "body_too_large"),
                ("GET", "/missing", None, "application/json", 404, "not_found"),
            ):
                status, detail = request(method, path, body, media)
                check.assertEqual((status, detail["error"]), (code, error))
                check.assertNotIn("label", detail)
                print(f"rejected: {status} {error}")
        finally:
            server.shutdown()
            worker.join()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--details", action="store_true", help="show each verified prediction")
    run_checks(details=parser.parse_args().details)
