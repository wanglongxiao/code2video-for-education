"""Compact model context while retaining every schema validation constraint."""
from __future__ import annotations

import json


def compact_schema(schema):
    """Remove generated display titles; preserve property names and constraints."""
    if not isinstance(schema, dict):
        return schema
    result = {}
    for key, value in schema.items():
        if key in {"properties", "$defs", "patternProperties", "dependentSchemas"}:
            result[key] = {name: compact_schema(child) for name, child in value.items()}
        elif key in {"allOf", "anyOf", "oneOf", "prefixItems"}:
            result[key] = [compact_schema(child) for child in value]
        elif key in {"items", "additionalProperties", "unevaluatedProperties", "contains",
                     "not", "if", "then", "else", "propertyNames"}:
            result[key] = compact_schema(value)
        elif key != "title":
            result[key] = value
    return result


def compact_json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
