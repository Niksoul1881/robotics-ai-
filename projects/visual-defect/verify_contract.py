"""Check this project's OpenAPI response schemas against live HTTP samples."""
import argparse
import json
import sys
from pathlib import Path
from unittest import TestCase

from api import ROOT
from verify_http import run_checks

check = TestCase()

def validate(value, schema, location="$"):
    # This project deliberately uses only this small response-schema subset.
    supported = {"type", "required", "additionalProperties", "properties",
                 "const", "enum", "minimum", "maximum", "minLength"}
    check.assertFalse(set(schema) - supported, msg=location)
    kind = schema.get("type")
    types = {None: (object,), "object": (dict,), "number": (int, float),
             "integer": (int,), "string": (str,)}
    if kind is not None:
        check.assertIn(type(value), types[kind], msg=location)
    if kind == "object":
        check.assertEqual(set(schema["properties"]), set(schema["required"]), msg=location)
        check.assertEqual(set(value), set(schema["required"]), msg=location)
        check.assertIs(schema["additionalProperties"], False, msg=location)
        for key, prop in schema["properties"].items():
            validate(value[key], prop, f"{location}.{key}")
    if "const" in schema:
        check.assertEqual(value, schema["const"], msg=location)
    if "enum" in schema:
        check.assertIn(value, schema["enum"], msg=location)
    if "minLength" in schema:
        check.assertGreaterEqual(len(value), schema["minLength"], msg=location)
    if "minimum" in schema:
        check.assertGreaterEqual(value, schema["minimum"], msg=location)
    if "maximum" in schema:
        check.assertLessEqual(value, schema["maximum"], msg=location)

def verify(contract):
    seen = set()

    def observe(method, path, status, body):
        if path == "/missing":  # Unknown-route behavior is not a documented operation.
            check.assertEqual(status, 404)
            return
        location = f"{method} {path} {status}"
        check.assertIn(path, contract["paths"], msg=location)
        check.assertIn(method.lower(), contract["paths"][path], msg=location)
        responses = contract["paths"][path][method.lower()]["responses"]
        check.assertIn(str(status), responses, msg=location)
        schema = responses[str(status)]["content"]["application/json"]["schema"]
        validate(body, schema, location)
        seen.add((path, method.lower(), str(status)))

    run_checks(observe)
    expected = {(path, method, status)
                for path, operations in contract["paths"].items()
                for method, operation in operations.items()
                for status in operation["responses"]}
    check.assertEqual(seen, expected)
    print(f"contract: {len(seen)} operation/status pairs covered")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--contract", default=str(ROOT / "openapi.json"),
                        help="read the OpenAPI description from a file, or - for stdin")
    args = parser.parse_args()
    if args.contract == "-":
        verify(json.load(sys.stdin))
    else:
        verify(json.loads(Path(args.contract).read_text(encoding="utf-8")))
