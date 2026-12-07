"""Check this project's OpenAPI response schemas against live HTTP samples."""
import json
from unittest import TestCase

from api import ROOT
from verify_http import run_checks

check = TestCase()
contract = json.loads((ROOT / "openapi.json").read_text(encoding="utf-8"))
seen = set()

def validate(value, schema):
    # This project deliberately uses only this small response-schema subset.
    supported = {"type", "required", "additionalProperties", "properties",
                 "const", "enum", "minimum", "maximum", "minLength"}
    check.assertFalse(set(schema) - supported)
    kind = schema.get("type")
    types = {None: (object,), "object": (dict,), "number": (int, float),
             "integer": (int,), "string": (str,)}
    if kind is not None:
        check.assertIn(type(value), types[kind])
    if kind == "object":
        check.assertEqual(set(value), set(schema["required"]))
        check.assertIs(schema["additionalProperties"], False)
        for key, prop in schema["properties"].items():
            validate(value[key], prop)
    if "const" in schema:
        check.assertEqual(value, schema["const"])
    if "enum" in schema:
        check.assertIn(value, schema["enum"])
    if "minLength" in schema:
        check.assertGreaterEqual(len(value), schema["minLength"])
    if "minimum" in schema:
        check.assertGreaterEqual(value, schema["minimum"])
    if "maximum" in schema:
        check.assertLessEqual(value, schema["maximum"])

def observe(method, path, status, body):
    if path == "/missing":  # Unknown-route behavior is not a documented operation.
        check.assertEqual(status, 404)
        return
    responses = contract["paths"][path][method.lower()]["responses"]
    schema = responses[str(status)]["content"]["application/json"]["schema"]
    validate(body, schema)
    seen.add((path, method.lower(), str(status)))

if __name__ == "__main__":
    run_checks(observe)
    expected = {(path, method, status)
                for path, operations in contract["paths"].items()
                for method, operation in operations.items()
                for status in operation["responses"]}
    check.assertEqual(seen, expected)
    print(f"contract: {len(seen)} operation/status pairs covered")
