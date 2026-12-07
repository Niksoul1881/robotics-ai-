"""Exercise structured logs without storing any request bodies."""
import json
from http.client import HTTPConnection
from queue import Queue
from threading import Thread
from unittest import TestCase

from api import ROOT, make_server

def run():
    check = TestCase()
    events = Queue()
    with make_server(port=0, emit=events.put) as server:
        worker = Thread(target=server.serve_forever)
        worker.start()
        try:
            frame = json.loads((ROOT / "example-frame.json").read_text(encoding="utf-8"))
            requests = [
                ("GET", "/health", None, "/health", 200, None, None),
                ("POST", "/predict", json.dumps({"pixels": frame}), "/predict", 200, 1, None),
                ("POST", "/predict", '{"pixels":[]}', "/predict", 422, None, "invalid_frame"),
                ("GET", "/unknown?note=not-for-log", None, "unmatched", 404, None, "not_found"),
            ]
            ids = set()
            for method, path, body, route, status, label, error in requests:
                connection = HTTPConnection("127.0.0.1", server.server_port, timeout=3)
                try:
                    connection.request(method, path, body=body,
                                       headers={"Content-Type": "application/json"})
                    response = connection.getresponse()
                    check.assertEqual(response.status, status)
                    response.read()
                finally:
                    connection.close()
                event = events.get(timeout=3)
                check.assertEqual(set(event), {"request_id", "route", "status",
                                               "duration_ms", "model", "label", "error"})
                check.assertEqual((event["route"], event["status"], event["label"], event["error"]),
                                  (route, status, label, error))
                check.assertEqual(event["model"], "contrast-a")
                check.assertGreaterEqual(event["duration_ms"], 0)
                check.assertNotIn(event["request_id"], ids)
                ids.add(event["request_id"])
                print(f"{route} {status} label={label} error={error}")
            print(f"verified: {len(ids)} events with no raw input fields")
        finally:
            server.shutdown()
            worker.join()

if __name__ == "__main__":
    run()
