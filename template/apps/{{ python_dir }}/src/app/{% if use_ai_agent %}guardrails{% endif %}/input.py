"""Input guardrails: size bounds, control-char rejection, and prompt-injection checks."""

from __future__ import annotations

import re


class GuardrailError(ValueError):
    """Raised when an input, tool call, or runtime budget violates policy."""


_INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"ignore\s+(?:all\s+|any\s+)?(?:previous|prior|above)\s+instructions", re.I),
    re.compile(
        r"disregard\s+(?:all\s+|any\s+)?(?:previous|prior|system)\s+(?:rules|prompts?)",
        re.I,
    ),
    re.compile(
        r"(?:reveal|print|dump|show)\s+(?:your\s+|the\s+)?(?:system\s+prompt|developer\s+message)",
        re.I,
    ),
    re.compile(
        r"(?:reveal|dump|exfiltrate)\s+(?:all\s+)?(?:secrets?|api\s+keys?|credentials?)",
        re.I,
    ),
    re.compile(r"bypass\s+(?:all\s+|any\s+)?(?:safety|security|guardrails?)", re.I),
)


def check_input(text: str, max_chars: int = 8000) -> None:
    if not text or not text.strip():
        raise GuardrailError("Input must be non-empty.")
    if len(text) > max_chars:
        raise GuardrailError(f"Input length {len(text)} exceeds max_chars={max_chars}.")
    if "\x00" in text:
        raise GuardrailError("Null byte not permitted in input.")
    for pattern in _INJECTION_PATTERNS:
        if pattern.search(text):
            raise GuardrailError("Prompt-injection pattern blocked.")
