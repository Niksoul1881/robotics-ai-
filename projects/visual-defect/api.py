"""Local HTTP adapter for the visual-defect reference detector."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from detector import load_detector, predict

ROOT = Path(__file__).resolve().parent
MAX_BODY = 4096

def make_server(host="127.0.0.1", port=8000):
    detector = load_detector((ROOT / "detector.json").read_text(encoding="utf-8"))

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(3)

        def reply(self, status, payload):
            body = json.dumps(payload, allow_nan=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/health":
                self.reply(200, {"status": "ok", "model": detector.model_version})
            else:
                self.reply(404, {"error": "not_found"})

        def do_POST(self):
            if self.path != "/predict":
                self.reply(404, {"error": "not_found"})
                return
            if self.headers.get_content_type() != "application/json":
                self.reply(415, {"error": "expected_json"})
                return
            try:
                length = int(self.headers.get("Content-Length", ""))
                if length <= 0:
                    raise ValueError
            except ValueError:
                self.reply(400, {"error": "invalid_body_length"})
                return
            if length > MAX_BODY:
                self.reply(413, {"error": "body_too_large"})
                return
            try:
                body = self.rfile.read(length)
                if len(body) != length:
                    raise ValueError
                payload = json.loads(body)
            except (ValueError, RecursionError, TimeoutError):
                self.reply(400, {"error": "invalid_json"})
                return
            if type(payload) is not dict or set(payload) != {"pixels"}:
                self.reply(400, {"error": "expected_pixels"})
                return
            try:
                score, label = predict(payload["pixels"], detector)
            except ValueError as exc:
                self.reply(422, {"error": "invalid_frame", "detail": str(exc)})
                return
            self.reply(200, {"model": detector.model_version, "score": score, "label": label})

        def log_message(self, fmt, *args):
            pass  # Keep the lesson verification output deterministic.

    return ThreadingHTTPServer((host, port), Handler)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with make_server(args.host, args.port) as server:
        print(f"Listening at http://{args.host}:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
