# Portable_Harness_TEMP

A pick-and-choose [Copier](https://copier.readthedocs.io/) template that generates a mechanical engineering harness with uniform local and CI quality gates, isolated environments, hardened containers, and zero-exposure secret rules.

## Prerequisites
- [`uv`](https://docs.astral.sh/uv/) (runs `copier`, `just`, and `pre-commit` via `uvx`—no global installs)
- Docker (for security scanners, Rails/Godot containers, and runtime parity)
- Node 22+ with Corepack when using the `node` pack

## Initialize a New Project
```sh
uvx copier copy gh:<your-github-user>/Portable_Harness_TEMP my-app
cd my-app
git init -b main
uvx pre-commit install
uvx --from rust-just just verify-fast
```

## Available Packs

Select any combination at `copier copy` time. Unselected packs leave zero files, recipes, or CI jobs behind.

| Pack | Directory | What It Adds |
| --- | --- | --- |
| `core` *(always)* | `/` | `justfile` contract, `.pre-commit-config.yaml` (`gitleaks` + hygiene), GitHub Actions (`ci.yml`, `nfr.yml`, `release.yml`), `compose.yaml` (when service packs selected), `.env.example`, `AGENTS.md`, `CLAUDE.md` (`@AGENTS.md`), PR verification checklist |
| `python` | `apps/api` (or `apps/agent` with `ai-agent`) | `uv` + Python 3.12, FastAPI (`/healthz`, `/readyz`), `ruff`, `pyright`, `pytest` (unit/integration/nfr), diff-scoped `mutmut`, `bandit`, `pip-audit`, multi-stage non-root `Dockerfile` |
| `node` | `apps/web` (or `apps/node` with `rails`) | Node 22 + `pnpm` via Corepack, strict TypeScript HTTP server (`/healthz`, `/readyz`, `SIGTERM` drain), ESLint, Vitest, Stryker incremental mutation, `pnpm audit`, multi-stage non-root `Dockerfile` |
| `rails` | `apps/web` | Dockerized Rails 8 harness overlay (`just rails-new` scaffolds without host Ruby), RuboCop, RSpec, Brakeman, `bundler-audit`, `.mutant.yml`, multi-stage non-root `Dockerfile` + Postgres in `compose.yaml` |
| `godot` | `apps/game` | Godot 4 overlay (`gdlint` + `gdformat` via `uvx` `gdtoolkit`, headless unit & frame-budget checks in `Dockerfile.ci`); build/test container only |
| `ai-agent` *(add-on)* | inside `python` / `node` app | Runtime guardrails (input size/prompt-injection checks, tool allowlist + schema validation, secret/PII output redaction, step/token circuit breakers), prompt-injection tests, offline golden-dataset eval runner, and optional **Agno** preset for Python |

### Example Combo: Rails + Agno
Select `packs = [rails, python]`, `ai_agent = true`, `ai_framework = agno`:
- `apps/web` — Rails 8 web app + Postgres
- `apps/agent` — Python + Agno agent service with runtime guardrails and golden evals
- `compose.yaml` — hardened `web`, `db`, and `agent` services
- Root `justfile` & `.github/workflows/ci.yml` — unified verification across both apps

## Standard Command Contract
Run every gate via `uvx --from rust-just just <target>` (identical locally and in CI):

| Target | Purpose |
| --- | --- |
| `verify-env` | Confirms Docker and project-local environments/toolchains |
| `verify-fast` | Fast inner loop: pre-commit hygiene, lint, format check, typecheck, unit tests |
| `verify-merge` | Pre-merge gate: `verify-fast` + integration + AI evals + diff-scoped mutation |
| `verify-security` | Security gate: `gitleaks`, `semgrep`, `trivy fs`, pack SCA, `hadolint` |
| `verify-nfr` | Separate non-functional lane: latency/frame budgets (runs nightly/manual in `nfr.yml`) |

## Zero-Exposure Credentials
- Never commit `.env`, `config/master.key`, private keys, or real tokens.
- Keep `.env.example` secret values empty; load real secrets from encrypted stores (Rails encrypted credentials, SOPS/age, Doppler, Vault, 1Password CLI, OS keyring, or encrypted CI secrets / OIDC).
- `/readyz` checks required secret environment variables by **presence only**—never reading or logging values.

## Pull Future Harness Updates Into an Existing Repo
```sh
uvx copier update
```

## Developing This Template
```sh
uv sync
uvx --from rust-just just verify-fast   # ruff + structural & update tests
uvx --from rust-just just test-e2e      # render packs and run their verify-fast
uvx --from rust-just just test-docker   # Docker e2e for Rails and Godot
```
