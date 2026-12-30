"""Execution step and token circuit breakers."""

from __future__ import annotations

from dataclasses import dataclass

from app.guardrails.input import GuardrailError


class BudgetExceeded(GuardrailError):
    """Raised when step or token caps are exceeded."""


@dataclass
class StepBudget:
    max_steps: int = 10
    max_tokens: int = 20000
    used_steps: int = 0
    used_tokens: int = 0

    def consume(self, steps: int = 1, tokens: int = 0) -> None:
        if steps < 0 or tokens < 0:
            raise GuardrailError("Budget increments must be non-negative.")
        next_steps = self.used_steps + steps
        next_tokens = self.used_tokens + tokens
        if next_steps > self.max_steps:
            raise BudgetExceeded(f"Step cap exceeded ({next_steps} > {self.max_steps}).")
        if next_tokens > self.max_tokens:
            raise BudgetExceeded(f"Token cap exceeded ({next_tokens} > {self.max_tokens}).")
        self.used_steps = next_steps
        self.used_tokens = next_tokens
