---
name: quality-gates
description: >-
  Use when setting up test suites, running quality checks, implementing features
  with spec/TDD/mutation testing, adding agent or AI evaluations, or separating
  non-functional tests across any project.
---

# Quality Gates: Spec, TDD, Mutation & Tiered Testing

## 1. Spec-Driven + TDD Loop
1. **Lock the Spec First**: Define inputs, outputs, invariants, edge cases, negative/error cases, security boundaries, and non-functional budgets before writing code. Use `/grill-me` and `brainstorming` if anything is ambiguous.
2. **Write Failing Tests From the Spec (`RED`)**: Translate each spec requirement and edge case into failing tests before writing implementation code. Run the test suite and verify the tests fail for the expected reason.
3. **Implement Minimally (`GREEN`)**: Write the minimum code needed to satisfy the spec and turn tests green.
4. **Refactor & Strengthen (`REFACTOR`)**: Clean up duplication without changing behavior; re-run fast checks.
5. **Anti-Gaming Rules**:
   - Never weaken, delete, or skip assertions to make a failing test pass.
   - Never mock away the core unit under test; mock only external I/O boundaries.
   - Use a fresh verifier subagent (`invoke_subagent`) to audit test strength and surviving mutants independently of the implementation turn.

## 2. Mutation Testing (Closing AI Test Loopholes)
Coverage proves code was *executed*, not that behavior was *verified*. Mutation testing introduces small faults (operator swaps, boundary shifts, removed calls, inverted conditions) and verifies tests fail.

- **Scope Smartly**:
  - **PR / Merge Gate**: Run **incremental / diff-scoped** mutation testing against changed files and core domain modules (exclude generated code, migrations, thin wiring, pure UI layout).
  - **Release / Nightly**: Run a broader mutation sweep across critical domain packages.
- **Target Threshold**: Aim for **>= 80% mutation score** on changed core domain logic; inspect every surviving mutant:
  - *Real gap* → add a spec-grounded test that kills the mutant.
  - *Equivalent mutant* (semantically identical) → document or exclude with a narrow ignore comment.
- **Stack Tooling**:
  - Python: `mutmut` or `cosmic-ray`
  - JS / TS / C# / Scala: `Stryker` (`@stryker-mutator/core`, `dotnet-stryker`)
  - Rust: `cargo-mutants`
  - Java / Kotlin: `PITest`
  - Go: `gremlins` or `go-mutesting`
  - Stacks without mature mutators (e.g., GDScript, shell): substitute **property-based testing**, **deterministic replay/golden tests**, and **targeted manual/scripted boundary-fault probes** on changed logic.

## 3. Test Taxonomy & Tiered Gates

Keep **Functional/Correctness**, **Mutation**, **Security**, and **Non-Functional** tests cleanly separated.

### Group A: Functional & Correctness
1. **Lint & Static Types**: Formatter, linter, strict type checker (`ruff`/`mypy`/`pyright`, `eslint`/`tsc`, `clippy`, `golangci-lint`).
2. **Unit Tests**: Fast, deterministic, isolated, zero network/external DB. Run on every edit.
3. **Integration Tests**: Verify real module, database, queue, and service boundaries (via `compose.yaml` or testcontainers).
4. **Smoke Tests**: Verify application startup, health/readiness endpoints, critical end-to-end happy paths, and built artifact/container boot.
5. **Agent & AI Tests** *(for LLM/agent projects)*:
   - *Deterministic layer*: tool JSON schemas, routing logic, retry/timeout handling, guardrail triggers, prompt-injection regressions.
   - *Probabilistic eval layer*: versioned golden dataset + automated rubric/judge or exact-metric evaluators with explicit pass-rate thresholds (e.g., pass@k / accuracy >= baseline) tracked over time rather than brittle string matching.

### Group B: Mutation Gate
- Diff-scoped mutation run on changed core logic before merge; full critical-module sweep on release/nightly.

### Group C: Security & Vulnerability Gate
- Secret scanning, SAST, SCA/dependency audit, container image scan, negative security tests (401/403/400/413/429), and DAST. See the `security-hardening` skill for exact checks and severity policy.

### Group D: Non-Functional Tests (Separate Group & Lane)
Never mix non-functional tests into the fast unit loop—they require stable environments, baselines, and explicit budgets:
- **Performance & Latency**: p50/p95/p99 latency and throughput micro/macro benchmarks with regression ceilings.
- **Memory & Resource Leaks**: peak RAM, heap growth over sustained runs, file-descriptor/connection leak checks.
- **Load, Stress & Soak**: sustained concurrency, backpressure, queue saturation, and graceful degradation.
- **Reliability & Recovery**: restart/crash recovery, graceful `SIGTERM` drain, idempotency, retry backoff.
- **Compatibility, Portability & Accessibility**: target OS/ABI/ISA checks, browser/device matrix, and WCAG/a11y audits for UI apps.

## 4. Standard Project Task-Runner Contract
Every project should expose the same command targets (via `justfile`, `Taskfile.yml`, `Makefile`, or `scripts/verify.*`) so local runs and CI execute identically:

| Target | Gate | Includes |
| --- | --- | --- |
| `verify-env` | Setup | Confirms active project-local venv / pinned toolchain (fails if using global env) |
| `verify-fast` | Inner loop (seconds) | Lint + format check + typecheck + unit tests |
| `verify-merge` | PR / pre-merge (1–5 min) | `verify-fast` + integration + container smoke + AI evals + diff-scoped mutation + quick security |
| `verify-security` | Security gate | Secret scan + SAST + SCA + Dockerfile lint + OCI image CVE scan |
| `verify-nfr` | Separate NFR lane | Performance benchmarks + memory/leak + load/stress + reliability + compat/a11y |

## 5. Verification Checklist Before Claiming Done
- [ ] All checks ran inside the project's isolated environment (not global).
- [ ] `verify-fast` passes with fresh output (0 errors, 0 skipped assertions).
- [ ] For feature/PR completion: `verify-merge` and `verify-security` pass; surviving mutants reviewed and resolved.
- [ ] For releases/milestones or perf-sensitive changes: `verify-nfr` executed against baselines and recorded separately.
