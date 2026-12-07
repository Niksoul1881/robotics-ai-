"""Rehearse comparison, switch and rollback without touching a live deployment."""
import argparse
from contextlib import contextmanager, ExitStack
import json
from unittest import TestCase

from client import predict_remote
from verify_container import ROOT, docker, wait_ready

@contextmanager
def endpoint(image_id, model):
    cid = docker("run", "-d", "-p", "127.0.0.1::8000", image_id)
    try:
        yield wait_ready(cid, model)
    finally:
        docker("rm", "-f", cid)

def run(baseline, candidate):
    check = TestCase()
    old_id = docker("image", "inspect", "-f", "{{.Id}}", baseline)
    new_id = docker("image", "inspect", "-f", "{{.Id}}", candidate)
    check.assertNotEqual(old_id, new_id)
    frame = json.loads((ROOT / "example-frame.json").read_text(encoding="utf-8"))

    with ExitStack() as stack:
        old_port = stack.enter_context(endpoint(old_id, "contrast-a"))
        new_port = stack.enter_context(endpoint(new_id, "contrast-b"))
        check.assertNotEqual(old_port, new_port)

        def probe(name, port, model, label):
            result = predict_remote("127.0.0.1", port, frame)
            check.assertEqual((result.model, result.label), (model, label))
            check.assertAlmostEqual(result.score, 128 / 255, delta=1e-12)
            print(f"{name}: {result.model} score={result.score:.6f} label={result.label}")
            return result

        selected_port = old_port
        first = probe("baseline", selected_port, "contrast-a", 1)
        probe("candidate check", new_port, "contrast-b", 0)
        selected_port = new_port
        probe("switch", selected_port, "contrast-b", 0)
        selected_port = old_port
        restored = probe("rollback", selected_port, "contrast-a", 1)
        check.assertEqual(restored, first)
    print("both test containers removed")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", default="visual-defect-course:local")
    parser.add_argument("--candidate", default="visual-defect-course:candidate")
    args = parser.parse_args()
    run(args.baseline, args.candidate)
