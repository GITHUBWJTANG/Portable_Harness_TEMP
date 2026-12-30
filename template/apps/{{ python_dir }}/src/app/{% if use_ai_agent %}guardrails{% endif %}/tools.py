"""Tool allowlist and argument schema enforcement."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from pydantic import BaseModel, ValidationError

from app.guardrails.input import GuardrailError


def validate_tool_call(
    name: str,
    args: dict[str, Any],
    allowlist: Mapping[str, type[BaseModel]],
) -> BaseModel:
    schema = allowlist.get(name)
    if schema is None:
        raise GuardrailError(f"Tool '{name}' is not in the allowlist.")
    try:
        return schema.model_validate(args)
    except ValidationError as exc:
        raise GuardrailError(f"Invalid arguments for tool '{name}'.") from exc
