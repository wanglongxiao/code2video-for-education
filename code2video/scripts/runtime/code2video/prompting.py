"""Compact model context and deterministic normalization of varied LLM replies."""
from __future__ import annotations

import json
import re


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


def code_fence(text):
    """Return the first fenced block, even when a model adds prose around it."""
    match = re.search(r"```[A-Za-z0-9_-]*[ \t]*(?:\r?\n)?(.*?)```", text, re.S)
    return match.group(1).strip() if match else text.strip()


def _strip_trailing_commas(text):
    result, quoted, escaped = [], False, False
    for index, char in enumerate(text):
        if quoted:
            result.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quoted = False
            continue
        if char == '"':
            quoted = True
            result.append(char)
        elif char == ",":
            follower = text[index + 1:].lstrip()
            if not follower.startswith(("}", "]")):
                result.append(char)
        else:
            result.append(char)
    return "".join(result)


def extract_json_object(text):
    """Extract one JSON object without executing or evaluating model text."""
    raw = str(text or "").lstrip("\ufeff \t\r\n")
    source = "direct"
    if "```" in raw:
        raw = code_fence(raw)
        source = "fence"
    cleaned = _strip_trailing_commas(raw)
    try:
        value = json.loads(cleaned)
    except json.JSONDecodeError:
        value = None
    if isinstance(value, dict):
        return value, source
    decoder = json.JSONDecoder()
    for index, char in enumerate(cleaned):
        if char != "{":
            continue
        try:
            value, _ = decoder.raw_decode(cleaned[index:])
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            return value, "embedded_object"
    raise ValueError("Response does not contain one JSON object.")


def _allows_null(node):
    if not isinstance(node, dict):
        return False
    if node.get("type") == "null":
        return True
    if isinstance(node.get("type"), list) and "null" in node["type"]:
        return True
    return any(isinstance(item, dict) and item.get("type") == "null"
               for item in [*node.get("anyOf", []), *node.get("oneOf", [])])


def normalize_model_payload(value, schema):
    """Drop harmless extras and coerce explicit schema primitives before validation.

    Unknown fields are removed before ordinary Pydantic validation. Required
    content still cannot be guessed; removals and coercions are reported.
    """
    changes = {"dropped_fields": [], "coercions": 0}
    definitions = schema.get("$defs", {})

    def resolve(node):
        seen = set()
        while isinstance(node, dict) and "$ref" in node:
            ref = node["$ref"]
            if ref in seen or not ref.startswith("#/$defs/"):
                break
            seen.add(ref)
            target = definitions.get(ref.removeprefix("#/$defs/"))
            if target is None:
                break
            node = target
        return node

    def shape_matches(item, node):
        node = resolve(node)
        if not isinstance(node, dict):
            return True
        if item is None:
            return _allows_null(node)
        branches = node.get("anyOf") or node.get("oneOf")
        if branches:
            return any(shape_matches(item, branch) for branch in branches)
        if "const" in node:
            return item == node["const"]
        if isinstance(node.get("enum"), list):
            return item in node["enum"]
        kind = node.get("type")
        if kind == "object" or "properties" in node:
            return isinstance(item, dict)
        if kind == "array":
            return isinstance(item, list)
        if kind == "string":
            return isinstance(item, str)
        if kind == "integer":
            return isinstance(item, int) and not isinstance(item, bool)
        if kind == "number":
            return isinstance(item, (int, float)) and not isinstance(item, bool)
        if kind == "boolean":
            return isinstance(item, bool)
        return True

    def walk(item, node, path):
        node = resolve(node)
        if not isinstance(node, dict):
            return item
        branches = [*(node.get("anyOf") or []), *(node.get("oneOf") or [])]
        if branches:
            if item is None and _allows_null(node):
                return None
            for branch in branches:
                resolved_branch = resolve(branch)
                if resolved_branch.get("type") == "null":
                    continue
                if shape_matches(item, resolved_branch):
                    return walk(item, resolved_branch, path)
            return item
        kind = node.get("type")
        if kind == "object" or "properties" in node:
            if not isinstance(item, dict):
                return item
            properties = node.get("properties", {})
            required = set(node.get("required", []))
            output = {}
            for key, child in item.items():
                child_path = f"{path}.{key}" if path else key
                if key not in properties:
                    if len(changes["dropped_fields"]) < 40:
                        changes["dropped_fields"].append(child_path)
                    continue
                normalized = walk(child, properties[key], child_path)
                if normalized is None and key not in required and not _allows_null(properties[key]):
                    changes["dropped_fields"].append(child_path + " (null default)")
                    continue
                output[key] = normalized
            return output
        if kind == "array":
            if not isinstance(item, list):
                return item
            return [walk(child, node.get("items", {}), f"{path}[{index}]")
                    for index, child in enumerate(item)]
        if isinstance(item, str) and kind in {"integer", "number"}:
            stripped = item.strip()
            try:
                number = float(stripped)
            except ValueError:
                return stripped
            number = int(number) if kind == "integer" and number.is_integer() else number
            changes["coercions"] += 1
            return number
        if isinstance(item, str):
            stripped = item.strip()
            options = node.get("enum")
            if isinstance(options, list) and all(isinstance(option, str) for option in options):
                matched = {option.casefold(): option for option in options}.get(stripped.casefold())
                if matched is not None:
                    if matched != stripped:
                        changes["coercions"] += 1
                    return matched
            pattern = node.get("pattern")
            if isinstance(pattern, str) and not re.fullmatch(pattern, stripped):
                lowered = stripped.casefold()
                if lowered != stripped and re.fullmatch(pattern, lowered):
                    changes["coercions"] += 1
                    return lowered
            return stripped
        return item

    normalized = walk(value, schema, "")
    return normalized, changes


def normalize_model_response(text, model_class):
    """Return normalized JSON payload plus a compact, content-free audit record."""
    payload, extraction = extract_json_object(text)
    normalized, changes = normalize_model_payload(payload, model_class.model_json_schema())
    return normalized, {"extraction": extraction, **changes}
