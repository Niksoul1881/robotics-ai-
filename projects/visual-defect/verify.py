"""Run the reference checks and print a stable learner-facing report."""
import json
from pathlib import Path
from unittest import TestCase

from detector import load_detector, predict

ROOT = Path(__file__).resolve().parent


def run_checks():
    config = (ROOT / "detector.json").read_text(encoding="utf-8")
    detector = load_detector(config)
    cases = json.loads((ROOT / "fixtures.json").read_text(encoding="utf-8"))
    check = TestCase()
    print(f"model: {detector.model_version} threshold={detector.threshold:.2f}")
    known_errors = {}
    initial = []
    for case in cases:
        name = case["id"]
        score, label = predict(case["pixels"], detector)
        initial.append((score, label))
        check.assertAlmostEqual(score, case["score"], delta=1e-12, msg=name)
        check.assertEqual(label, case["label"], msg=name)
        if label != case["truth"]:
            known_errors[name] = "FP" if label else "FN"
        print(f'{name}: score={score:.6f} label={label} truth={case["truth"]}')
    check.assertEqual(known_errors, {"edge": "FN", "noise": "FP"})
    print("known behavior:", ", ".join(f"{name}={kind}" for name, kind in known_errors.items()))

    # Two exactly calculated responses on either side of the base threshold.
    for right, expected, label in ((191, 127 / 510, 0), (192, 128 / 510, 1)):
        near = [[192, 192, 192, 128, right, right, right] for _ in range(7)]
        score, actual = predict(near, detector)
        check.assertAlmostEqual(score, expected, delta=1e-12)
        check.assertEqual(actual, label)
        print(f"boundary right={right}: score={score:.6f} label={actual}")

    frame = next(case["pixels"] for case in cases if case["id"] == "vertical")
    settings = json.loads(config)
    bad_configurations = (
        (json.dumps({**settings, "schema": 2}), "unsupported schema"),
        (json.dumps({**settings, "threshold": True}), "invalid threshold"),
        (json.dumps({**settings, "threshold": float("nan")}), "invalid threshold"),
        ('{"schema":1,"model":"contrast-a","threshold":0.25,"threshold":0.55}',
         "duplicate field: threshold"),
    )
    scaled = [[p / 255 for p in row] for row in frame]
    bool_pixel = [[True, *frame[0][1:]], *frame[1:]]
    out_of_range = [[256, *frame[0][1:]], *frame[1:]]
    bad_frames = (
        (frame[:-1], "expected 7 rows"),
        ([frame[0][:-1], *frame[1:]], "expected 7 pixels per row"),
        (scaled, "expected integer pixels"),
        (bool_pixel, "expected integer pixels"),
        (out_of_range, "expected integer pixels"),
    )
    for document, reason in bad_configurations:
        check.assertRaisesRegex(ValueError, reason, load_detector, document)
    for invalid, reason in bad_frames:
        check.assertRaisesRegex(ValueError, reason, predict, invalid, detector)

    candidate = load_detector((ROOT / "detector-candidate.json").read_text(encoding="utf-8"))
    check.assertNotEqual(candidate.model_version, detector.model_version)
    original = predict(frame, detector)
    changed = predict(frame, candidate)
    check.assertAlmostEqual(changed[0], original[0], delta=1e-12)
    check.assertEqual((original[1], changed[1]), (1, 0))
    restored = load_detector(config)
    check.assertEqual(restored, detector)
    check.assertEqual([predict(case["pixels"], restored) for case in cases], initial)
    print(f"replay: {detector.model_version} -> {candidate.model_version} -> "
          f"{restored.model_version}; vertical={original[1]}->{changed[1]}->{original[1]}")

    rejects = len(bad_configurations) + len(bad_frames)
    print(f"verified: {len(cases)} fixtures, 2 boundary cases, {rejects} rejections, 1 rollback")

if __name__ == "__main__":
    run_checks()
