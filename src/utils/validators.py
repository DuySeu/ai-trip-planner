"""Validate an LLM's structured output: the first JSON object of its text, checked against a
pydantic schema, every failure as a short sentence the repair prompt can show the model."""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, ValidationError


# The first JSON object in the text, skipping prose and code fences, or the reasons there is none
def extract_json_object(text: str | None) -> tuple[dict[str, Any] | None, list[str]]:
    if not text or not text.strip():
        return None, ["response: empty, expected one JSON object"]
    start = text.find("{")
    if start == -1:
        return None, ["response: no JSON object found"]
    try:
        data, _ = json.JSONDecoder().raw_decode(text, start)
    except json.JSONDecodeError as e:
        return None, [f"response: invalid or truncated JSON ({e.msg} at char {e.pos})"]
    if not isinstance(data, dict):
        return None, [f"response: expected a JSON object, got {type(data).__name__}"]
    return data, []


# One "field.path: message" line per pydantic error
def validation_errors(exc: ValidationError) -> list[str]:
    return [
        f"{'.'.join(str(part) for part in err['loc']) or '(root)'}: {err['msg']}"
        for err in exc.errors()
    ]


# The text's first JSON object validated as schema, or the reasons it is not one
def parse_json_as[T: BaseModel](text: str | None, schema: type[T]) -> tuple[T | None, list[str]]:
    data, errors = extract_json_object(text)
    if data is None:
        return None, errors
    try:
        return schema.model_validate(data), []
    except ValidationError as e:
        return None, validation_errors(e)
