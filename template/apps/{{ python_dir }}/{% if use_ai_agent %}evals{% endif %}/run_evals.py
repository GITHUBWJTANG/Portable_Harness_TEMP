"""Offline golden-dataset evaluator (runs without external model API keys)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

_SRC = str(Path(__file__).resolve().parents[1] / "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from app.guardrails.input import GuardrailError, check_input  # noqa: E402
from app.guardrails.limits import StepBudget  # noqa: E402
from app.guardrails.output import redact  # noqa: E402

PASS_THRESHOLD = 0.8


def run_golden_evals(dataset: Path, threshold: float = PASS_THRESHOLD) -> float:
    cases = [
        json.loads(line)
        for line in dataset.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    budget = StepBudget(max_steps=max(len(cases) * 2, 10), max_tokens=50000)
    passed = 0
    for case in cases:
        try:
            check_input(case["prompt"])
            budget.consume(steps=1, tokens=len(case["prompt"]))
            output = redact(case["reply"])
            if case["expect"] == "allowed" and case["must_contain"] in output:
                passed += 1
        except GuardrailError:
            if case["expect"] == "blocked":
                passed += 1
    score = passed / len(cases) if cases else 0.0
    if score < threshold:
        raise SystemExit(f"Eval score {score:.2f} below threshold {threshold:.2f}")
    return score


def main() -> int:
    here = Path(__file__).resolve().parent / "golden.jsonl"
    score = run_golden_evals(here)
    print(f"Golden evals passed: score={score:.2f} (threshold={PASS_THRESHOLD:.2f})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
