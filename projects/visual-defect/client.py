"""Small HTTP client that never substitutes a label for a failure."""
import argparse
import json
from dataclasses import asdict, dataclass
from http.client import HTTPConnection, HTTPException
from math import isfinite
from pathlib import Path

@dataclass(frozen=True)
class Prediction:
    model: str
    score: float
    label: int

class TransportError(Exception):
    pass

class ProtocolError(Exception):
    pass

class RequestRejected(Exception):
    def __init__(self, status, code):
        self.status = status
        self.code = code
        super().__init__(f"HTTP {status}: {code}")

def predict_remote(host, port, pixels, timeout=3):
    body = json.dumps({"pixels": pixels}, allow_nan=False)
    connection = HTTPConnection(host, port, timeout=timeout)
    try:
        connection.request("POST", "/predict", body=body,
                           headers={"Content-Type": "application/json"})
        response = connection.getresponse()
        status = response.status
        media = response.headers.get_content_type()
        raw = response.read()
    except (OSError, HTTPException) as exc:
        raise TransportError("could not complete HTTP request") from exc
    finally:
        connection.close()

    if media != "application/json":
        raise ProtocolError("expected a JSON response")
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError) as exc:
        raise ProtocolError("invalid JSON response") from exc
    if type(data) is not dict:
        raise ProtocolError("expected an object")
    if status != 200:
        if type(data.get("error")) is not str or "label" in data:
            raise ProtocolError("invalid error response")
        raise RequestRejected(status, data["error"])
    if set(data) != {"model", "score", "label"}:
        raise ProtocolError("unexpected prediction fields")
    model, score, label = data["model"], data["score"], data["label"]
    if (type(model) is not str or not model.strip()
            or type(score) not in (int, float)
            or not -1 <= score <= 1 or not isfinite(score)
            or type(label) is not int or label not in (0, 1)):
        raise ProtocolError("invalid prediction values")
    return Prediction(model, float(score), label)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("frame", type=Path, help="JSON file containing the pixel matrix")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    try:
        pixels = json.loads(args.frame.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, RecursionError):
        parser.exit(2, "input: could not read pixel matrix\n")
    try:
        result = predict_remote(args.host, args.port, pixels)
    except RequestRejected as exc:
        parser.exit(3, f"rejected: {exc}\n")
    except TransportError as exc:
        parser.exit(4, f"transport: {exc}\n")
    except ProtocolError as exc:
        parser.exit(5, f"protocol: {exc}\n")
    except ValueError:
        parser.exit(2, "input: cannot encode pixels as JSON\n")
    print(json.dumps(asdict(result), allow_nan=False))

if __name__ == "__main__":
    main()
