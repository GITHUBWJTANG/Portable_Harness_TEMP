export class GuardrailError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "GuardrailError";
  }
}

export class BudgetExceeded extends GuardrailError {
  constructor(message: string) {
    super(message);
    this.name = "BudgetExceeded";
  }
}

const INJECTION_PATTERNS: readonly RegExp[] = [
  /ignore\s+(?:all\s+|any\s+)?(?:previous|prior|above)\s+instructions/i,
  /disregard\s+(?:all\s+|any\s+)?(?:previous|prior|system)\s+(?:rules|prompts?)/i,
  /(?:reveal|print|dump|show)\s+(?:your\s+|the\s+)?(?:system\s+prompt|developer\s+message)/i,
  /(?:reveal|dump|exfiltrate)\s+(?:all\s+)?(?:secrets?|api\s+keys?|credentials?)/i,
  /bypass\s+(?:all\s+|any\s+)?(?:safety|security|guardrails?)/i,
];

export function checkInput(text: string, maxChars = 8000): void {
  if (!text || text.trim().length === 0) {
    throw new GuardrailError("Input must be non-empty.");
  }
  if (text.length > maxChars) {
    throw new GuardrailError(`Input length ${text.length} exceeds maxChars=${maxChars}.`);
  }
  if (text.includes("\u0000")) {
    throw new GuardrailError("Null byte not permitted in input.");
  }
  for (const pattern of INJECTION_PATTERNS) {
    if (pattern.test(text)) {
      throw new GuardrailError("Prompt-injection pattern blocked.");
    }
  }
}

export type Validator<T> = (args: Record<string, unknown>) => T;

export function validateToolCall<T>(
  name: string,
  args: Record<string, unknown>,
  allowlist: Readonly<Record<string, Validator<T>>>,
): T {
  const validator = Object.prototype.hasOwnProperty.call(allowlist, name)
    ? allowlist[name]
    : undefined;
  if (!validator) {
    throw new GuardrailError(`Tool '${name}' is not in the allowlist.`);
  }
  return validator(args);
}

const SECRET_PATTERNS: readonly RegExp[] = [
  /\bsk-[A-Za-z0-9_-]{16,}\b/g,
  /\bghp_[A-Za-z0-9]{20,}\b/g,
  /\bAKIA[0-9A-Z]{16}\b/g,
  /Bearer\s+[A-Za-z0-9._-]{16,}/gi,
];

const PII_PATTERNS: readonly RegExp[] = [
  /\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b/g,
  /\b\d{3}-\d{2}-\d{4}\b/g,
];

export function redact(text: string): string {
  let cleaned = text;
  for (const pat of SECRET_PATTERNS) {
    cleaned = cleaned.replace(pat, "[REDACTED_SECRET]");
  }
  for (const pat of PII_PATTERNS) {
    cleaned = cleaned.replace(pat, "[REDACTED_PII]");
  }
  return cleaned;
}

export class StepBudget {
  private usedSteps = 0;
  private usedTokens = 0;

  constructor(
    private readonly maxSteps = 10,
    private readonly maxTokens = 20000,
  ) {}

  consume(steps = 1, tokens = 0): void {
    if (steps < 0 || tokens < 0) {
      throw new GuardrailError("Budget increments must be non-negative.");
    }
    if (this.usedSteps + steps > this.maxSteps) {
      throw new BudgetExceeded(`Step cap exceeded (${this.usedSteps + steps} > ${this.maxSteps}).`);
    }
    if (this.usedTokens + tokens > this.maxTokens) {
      throw new BudgetExceeded(
        `Token cap exceeded (${this.usedTokens + tokens} > ${this.maxTokens}).`,
      );
    }
    this.usedSteps += steps;
    this.usedTokens += tokens;
  }
}
