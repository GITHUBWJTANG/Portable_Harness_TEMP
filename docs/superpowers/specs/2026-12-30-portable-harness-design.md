# Portable_Harness_TEMP — Design

Date: 2026-12-30
Status: Draft (awaiting approval)

## Intent
A public, versioned GitHub template that turns any new or existing repo into a mechanical harness matching the workspace rules in `D:\Workspace\Antigravity\AGENTS.md`. You pick only the packs a project needs; unused packs are never generated.

## Goals
- Pick-and-choose packs at init via a Copier checklist; combos supported (e.g., Rails + Agno).
- Same `verify-*` commands locally and in CI (zero drift).
- No global installs: Copier and `just` run through `uvx`; stack tools live in project-local envs or containers.
- `copier update` brings template improvements into existing repos.
- The template tests itself: CI renders pack combos and runs their `verify-fast`.

## Non-goals
- Not a full application framework or business-logic starter.
- No cloud-provider-specific deploy manifests (Kubernetes/Cloud Run files stay per project).
- No real credentials anywhere; placeholders only.

## Anti-goals (failure even if it "works")
- Generated repo fails its own `verify-fast` right after init.
- Unselected packs leave files, CI jobs, or recipes behind.
- Any secret value baked into templates, images, or logs.

## Approaches (decided)
| Option | Trade-off | Decision |
| --- | --- | --- |
| A. Copier via `uvx` | Checklist UI, conditional rendering, update path; needs `uv` | **Chosen** |
| B. Plain folders + setup scripts | No tool needed; no update path; two scripts (pwsh + bash) to maintain | Rejected |
| C. Agent copies packs by hand | Least deterministic; drift between repos | Rejected |

## Packs
| Pack | Contents |
| --- | --- |
| `core` (always) | `justfile` contract, `.pre-commit-config.yaml` (gitleaks + hygiene), GitHub Actions (`ci.yml`, `nfr.yml`, `release.yml`), `.gitignore`, `.dockerignore`, `.editorconfig`, `.env.example`, project `AGENTS.md` stub, `CLAUDE.md` -> `@AGENTS.md`, PR template with verification checklist, `compose.yaml` (when a service pack is selected) |
| `python` | `uv` + `pyproject.toml`, ruff, pyright, pytest, mutmut, pip-audit, bandit, multi-stage non-root Dockerfile, minimal FastAPI service with `/healthz` + `/readyz` and tests |
| `node` | pinned Node + pnpm (corepack), TypeScript, ESLint, Vitest, Stryker, npm audit, multi-stage non-root Dockerfile, minimal HTTP service with health endpoints and tests |
| `rails` | Harness overlay (RuboCop, RSpec, Brakeman, bundler-audit, mutant config, multi-stage non-root Dockerfile) + `rails-new` recipe that scaffolds the app inside Docker (Ruby not required on host) |
| `godot` | Harness overlay (gdtoolkit lint/format via `uv`, GUT test runner, headless Godot in a CI container image, export check); container used for build/test only (native target) |
| `ai-agent` (add-on, needs `python` or `node`) | Guardrail module (input size/injection checks, tool allowlist + schema validation, output secret/PII redaction, step/token caps) with tests, prompt-injection regression tests, golden-dataset eval runner with pass threshold; **Agno preset** for Python |

## Layout
- Every stack pack lives under `apps/<name>/`, even when only one is selected (ruling during planning: identical paths in `justfile`/CI for all combos, and adding a pack later via `copier update` never moves an existing app).
- Names: `rails` → `apps/web`; `node` → `apps/web`, or `apps/node` when `rails` is also selected; `python` → `apps/agent` when `ai-agent` is on, else `apps/api`; `godot` → `apps/game`.
- Root `justfile` aggregates per-pack recipes; `compose.yaml` wires service packs (python, node, rails).
- Zero packs selected is valid (core-only repo).

Example — Rails + Agno (`rails` + `python` + `ai-agent`):
```
my-app/
├── justfile            # verify-* aggregate rails-* and python-* recipes
├── just/rails.just
├── just/python.just
├── compose.yaml        # web + agent + db
├── apps/web/           # Rails
├── apps/agent/         # Python + Agno + guardrails + evals
└── .github/workflows/  # matrix jobs per selected pack
```

## Command contract (root `justfile`)
Run via `uvx --from rust-just just <target>`.

| Target | Includes (per selected pack) |
| --- | --- |
| `verify-env` | confirms project-local env / pinned toolchain / Docker availability |
| `verify-fast` | lint + format check + typecheck + unit tests |
| `verify-merge` | `verify-fast` + integration + container smoke + AI evals + diff-scoped mutation |
| `verify-security` | gitleaks + semgrep + SCA + hadolint + trivy image scan |
| `verify-nfr` | benchmarks / memory / load stubs with explicit budgets (separate CI workflow) |

## Copier questions
`project_name`, `project_slug`, `description`, `packs` (multi-select: python, node, rails, godot), `ai_agent` (bool, shown only if python or node selected), `ai_framework` (agno | none), `license`. Directory names are computed, not asked.

## Template self-test (the template's own harness)
- `tests/` with pytest + Copier API: render each single pack and key combos (incl. rails+python+ai-agent); assert selected files exist and unselected files/recipes/CI jobs are absent; assert no secret patterns in output.
- CI job renders python, node, and python+ai-agent and runs their generated `verify-fast`; rails and godot combos run inside Docker.

## Constraints
- Windows (PowerShell 5.1) and Linux/macOS both supported; no bash-only setup steps for users.
- Secrets: presence checks only; `.env.example` placeholders; CI uses encrypted secrets / OIDC.
- All files ASCII/UTF-8, LF line endings via `.gitattributes`.

## Left to the builder
Exact pinned tool versions, sample code details, CI action versions, and recipe internals, as long as the contract and anti-goals hold.

## Build order
1. Core + Copier config + template self-tests.
2. `python`, `node` packs.
3. `ai-agent` add-on with Agno preset.
4. `rails`, `godot` packs.
5. Create public GitHub repo `Portable_Harness_TEMP`, push, confirm template CI green.
