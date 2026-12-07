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
    for case in cases:
        score, label = predict(case["pixels"], detector)
        check.assertAlmostEqual(score, case["score"], delta=1e-12)
        check.assertEqual(label, case["label"])
        print(f'{case["id"]}: score={score:.6f} label={label}')

    frame = cases[1]["pixels"]
    check.assertEqual(predict(frame, load_detector(config)), predict(frame, detector))
    bad_version = json.dumps({**json.loads(config), "schema": 2})
    check.assertRaisesRegex(ValueError, "unsupported schema", load_detector, bad_version)
    check.assertRaisesRegex(ValueError, "expected 7 rows", predict, frame[:-1], detector)
    scaled = [[p / 255 for p in row] for row in frame]
    check.assertRaisesRegex(ValueError, "expected integer pixels", predict, scaled, detector)
    print("verified: 5 fixtures, 3 rejections, 1 reload")

if __name__ == "__main__":
    run_checks()
