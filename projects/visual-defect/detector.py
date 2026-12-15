"""Versioned reference detector for 7x7 grayscale frames."""

import json
from dataclasses import dataclass


@dataclass(frozen=True)
class Detector:
    model_version: str
    threshold: float


def _unique_fields(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f"duplicate field: {key}")
        fields[key] = value
    return fields


def load_detector(document):
    raw = json.loads(document, object_pairs_hook=_unique_fields)
    if type(raw) is not dict or set(raw) != {"schema", "model", "threshold"}:
        raise ValueError("unexpected configuration fields")
    if type(raw["schema"]) is not int or raw["schema"] != 1:
        raise ValueError("unsupported schema")
    version = raw["model"]
    t = raw["threshold"]
    if type(version) is not str or not version.strip():
        raise ValueError("invalid model version")
    if type(t) not in (int, float) or not 0 <= t <= 1:
        raise ValueError("invalid threshold")
    return Detector(version, float(t))

def predict(raw, detector):
    """Return a normalized contrast score and binary label."""
    if type(raw) is not list or len(raw) != 7:
        raise ValueError("expected 7 rows")
    if any(type(row) is not list or len(row) != 7 for row in raw):
        raise ValueError("expected 7 pixels per row")
    if any(type(p) is not int or not 0 <= p <= 255 for row in raw for p in row):
        raise ValueError("expected integer pixels in 0..255")
    x = [[p / 255 for p in row] for row in raw]
    values = [
        max((x[r][c - 1] + x[r][c + 1]) / 2,
            (x[r - 1][c] + x[r + 1][c]) / 2) - x[r][c]
        for r in range(1, 6) for c in range(1, 6)
    ]
    score = max(values)
    return score, int(score > detector.threshold)
