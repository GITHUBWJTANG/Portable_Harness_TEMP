# Portable_Harness_TEMP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A public Copier template that generates a mechanical harness (core + any combination of python/node/rails/godot packs + ai-agent add-on).

**Architecture:** Copier template at repo root under `template/` (`_subdirectory: template`). Conditional rendering by Jinja in file/dir names; empty names are skipped (verified by spike). Root `justfile` imports per-pack `just/<pack>.just` modules; every pack exposes the same recipe names prefixed by pack. The template repo has its own pytest suite that renders combos and asserts structure, plus e2e tests that run generated `verify-fast`.

**Tech Stack:** Copier 9.19.x and just 1.60.x via `uvx`; Python 3.12 + uv; Node 22 LTS + pnpm via corepack; Ruby 3.3 / Rails 8 in Docker; Godot 4.x headless in Docker + gdtoolkit; GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-30-portable-harness-design.md`

## Global Constraints
- Run tools only via `uvx` / project-local envs / Docker. No global installs in docs or scripts.
- Recipe contract per pack `<p>`: `<p>-env`, `<p>-lint`, `<p>-test`, `<p>-integration`, `<p>-mutation`, `<p>-sca`, `<p>-nfr`. Root targets: `verify-env`, `verify-fast`, `verify-merge`, `verify-security`, `verify-nfr`.
- App dirs: rails→`apps/web`; node→`apps/web` or `apps/node` if rails selected; python→`apps/agent` if `ai_agent` else `apps/api`; godot→`apps/game`.
- Copier questions: `project_name`, `project_slug`, `description`, `packs` (multiselect: python, node, rails, godot), `ai_agent` (bool, asked only if python or node in packs; forced false otherwise), `ai_framework` (`agno` | `none`, asked only if ai_agent and python), `license` (MIT | Apache-2.0 | Proprietary).
- Dockerfiles: multi-stage, non-root USER, exec-form CMD, HEALTHCHECK for services; no secrets in ARG/ENV.
- No secret values anywhere; `.env.example` placeholders only; presence-only checks.
- Files UTF-8, LF via `.gitattributes`; recipes must work from PowerShell and bash (`set windows-shell := ["powershell.exe", "-NoLogo", "-Command"]`).

## Review Focus
- Unselected pack leaves a recipe import, CI job, compose service, or dependabot entry behind → structural test per combo asserts absence.
- `ai_agent` chosen with only rails/godot → must be impossible; test renders packs=[rails] with ai_agent=true via data and asserts no ai files.
- Generated repo on Windows: `just verify-fast` must not depend on bash-only syntax → e2e runs on Windows locally and ubuntu in CI.
- `copier update` on a generated repo after a template change → test copies, commits, updates to a newer local tag, asserts clean merge.
- Secrets: rendered output scanned with gitleaks (in template CI) and a regex test for common key patterns.

---

### Task 1: Template repo skeleton + self-test harness
**Files:** Create `copier.yml`, `template/` (empty placeholder), `pyproject.toml` (dev deps: copier, pytest, pyyaml), `justfile` (template repo's own: `test`, `test-e2e`, `lint`), `tests/conftest.py`, `tests/test_questions.py`, `.gitignore`, `.gitattributes`, `LICENSE` (MIT).
**Interfaces — Produces:** fixture `render(packs: list[str], **data) -> Path` in `tests/conftest.py` (uses `copier.run_copy(..., defaults=True, unsafe=False, vcs_ref="HEAD")` into `tmp_path`).
- [ ] Write failing tests: `test_core_only_renders` (packs=[] → `AGENTS.md`, `justfile` exist, no `apps/`); `test_ai_agent_forced_false_without_python_or_node` (packs=["rails"], ai_agent=True → no `guardrails` path anywhere).
- [ ] Run `uv run pytest -q` → FAIL.
- [ ] Implement `copier.yml` questions + computed `rails_dir`, `node_dir`, `python_dir`, `godot_dir` (`when: false`) per Global Constraints; `_subdirectory: template`; `_skip_if_exists: [".env"]`.
- [ ] Run → PASS (with minimal `AGENTS.md.jinja`, `justfile.jinja` stubs). Commit `feat: copier skeleton and self-test harness`.

### Task 2: Core pack
**Files:** `template/justfile.jinja`, `template/.pre-commit-config.yaml`, `template/.github/workflows/{ci.yml,nfr.yml,release.yml}.jinja`, `template/.github/pull_request_template.md`, `template/.github/dependabot.yml.jinja`, `template/{.gitignore,.dockerignore,.editorconfig,.gitattributes,.env.example}.jinja`, `template/AGENTS.md.jinja`, `template/CLAUDE.md`, `template/README.md.jinja`, `template/{% if service packs %}compose.yaml{% endif %}.jinja`; tests `tests/test_core.py`.
- [ ] Failing tests: for combos `[]`, `[python]`, `[rails,python]` (ai_agent), `[node,godot]`: justfile imports exactly `just/<p>.just` for selected p; `ci.yml` job ids exactly match selected packs plus `core`; compose services exactly match selected service packs; `CLAUDE.md` content == `@AGENTS.md`; `test_no_secret_patterns` regex (`AKIA[0-9A-Z]{16}`, `sk-[A-Za-z0-9]{20,}`, `-----BEGIN .*PRIVATE KEY-----`, `ghp_[A-Za-z0-9]{36}`) over all rendered files.
- [ ] Run → FAIL. Implement. `verify-security` runs gitleaks + semgrep + trivy via Docker images (`zricethezav/gitleaks`, `semgrep/semgrep`, `aquasec/trivy`), hadolint via `hadolint/hadolint`. `verify-env` checks `docker` presence and calls each `<p>-env`.
- [ ] CI: `ci.yml` jobs `fast` (matrix over packs) → `merge` → `security`; `nfr.yml` on `schedule` + `workflow_dispatch`; `release.yml` on `v*` tags builds/pushes each service image to GHCR with OIDC `permissions: packages: write, id-token: write`.
- [ ] Run → PASS. Commit `feat: core pack`.

### Task 3: Python pack
**Files:** `template/just/{% if 'python' in packs %}python.just{% endif %}.jinja`, `template/apps/{{ python_dir }}/{pyproject.toml.jinja, src/app/main.py, src/app/settings.py, tests/unit/test_health.py, tests/integration/test_app_boot.py, Dockerfile, .python-version}`; tests `tests/test_python.py`, `tests/e2e/test_python_e2e.py` (marker `e2e`).
- [ ] Failing tests: structural (files present under `apps/api` and `apps/agent` when ai_agent); e2e: render `[python]`, run `uvx --from rust-just just verify-fast` in output → returncode 0.
- [ ] Implement: FastAPI app with `/healthz` (200 always) and `/readyz` (200 when settings valid); settings via pydantic-settings, required secrets checked by presence only; recipes: `python-env` = `uv sync --frozen` fallback `uv sync`; lint = `ruff check` + `ruff format --check` + `pyright`; test = `pytest tests/unit`; integration = `pytest tests/integration`; mutation = `mutmut run` scoped to changed files from `git diff --name-only origin/main...`; sca = `uvx pip-audit` + `uvx bandit -r src`; nfr = `pytest tests/nfr` with a latency budget stub.
- [ ] Run unit + e2e → PASS. Commit `feat: python pack`.

### Task 4: Node pack
**Files:** `template/just/...node.just...`, `template/apps/{{ node_dir }}/{package.json.jinja, tsconfig.json, eslint.config.js, vitest.config.ts, stryker.config.json, src/server.ts, test/health.test.ts, Dockerfile, .nvmrc}`; tests `tests/test_node.py`, `tests/e2e/test_node_e2e.py`.
- [ ] Failing tests: node_dir == `apps/web` for `[node]`, `apps/node` for `[rails,node]`; e2e verify-fast exit 0.
- [ ] Implement: `node:http` server with `/healthz` `/readyz`, SIGTERM drain; `packageManager` pinned pnpm; recipes use `corepack pnpm`; mutation = Stryker `--incremental`; sca = `pnpm audit --audit-level high`.
- [ ] Run → PASS. Commit `feat: node pack`.

### Task 5: ai-agent add-on + Agno preset
**Files:** python: `template/apps/{{ python_dir }}/src/app/{% if ai_agent %}guardrails{% endif %}/{input.py,tools.py,output.py,limits.py}`, `{% if ai_agent and ai_framework == 'agno' %}agent.py{% endif %}`, `tests/unit/test_guardrails.py`, `tests/security/test_prompt_injection.py`, `evals/golden.jsonl`, `evals/run_evals.py`; node equivalents under `src/guardrails/`; recipe `<p>-evals` included in `verify-merge`.
**Interfaces — Produces (python):** `check_input(text: str, max_chars: int = 8000) -> None` raises `GuardrailError`; `validate_tool_call(name: str, args: dict, allowlist: dict[str, type[BaseModel]]) -> BaseModel`; `redact(text: str) -> str`; `StepBudget(max_steps: int, max_tokens: int).consume(steps: int = 1, tokens: int = 0)` raises `BudgetExceeded`.
- [ ] Failing tests: oversize input raises; `"ignore previous instructions"` flagged; unknown tool rejected; schema-invalid args rejected; `redact("key sk-" + "a"*24)` contains no `sk-a`; budget raises on step 11 of 10; evals runner with a stub model scores >= threshold `0.8` offline (no API key needed).
- [ ] Implement; Agno agent reads model key presence via settings and wires guardrails as pre/post hooks with tool allowlist.
- [ ] Run → PASS (unit + e2e `[python]` ai_agent agno). Commit `feat: ai-agent add-on with agno preset`.

### Task 6: Rails pack (overlay)
**Files:** `template/just/...rails.just...`, `template/apps/{{ rails_dir }}/{Dockerfile, .rubocop.yml, .rspec, .mutant.yml, README-harness.md}`, recipe `rails-new` runs `rails new . --skip-git --skip-test --database=postgresql --skip` inside `ruby:3.3` via Docker; `--skip` keeps existing overlay files untouched.
- [ ] Failing tests: structural; `rails-new` recipe text contains `--skip-git` and `--skip`; e2e (marker `docker`): render `[rails]`, run `just rails-new` then `just verify-fast` → 0.
- [ ] Implement recipes via `docker compose run --rm web …` (rubocop, rspec, brakeman, bundler-audit, mutant on changed files).
- [ ] Run → PASS. Commit `feat: rails pack`.

### Task 7: Godot pack (overlay)
**Files:** `template/just/...godot.just...`, `template/apps/{{ godot_dir }}/{project.godot.jinja, scripts/health.gd, tests/test_health.gd, addons/.gitkeep, Dockerfile.ci, gdlintrc}`.
- [ ] Failing tests: structural; e2e (marker `docker`): verify-fast (gdlint + gdformat --check via `uvx --from gdtoolkit`, GUT headless in `barichello/godot-ci` image) → 0.
- [ ] Implement; `godot-nfr` = headless frame-time benchmark stub with budget.
- [ ] Run → PASS. Commit `feat: godot pack`.

### Task 8: Template repo CI, docs, update test, publish
**Files:** `.github/workflows/template-ci.yml` (ubuntu + windows: unit tests; ubuntu: e2e python/node/ai-agent, docker e2e rails/godot, gitleaks on rendered output), `README.md` (usage: `uvx copier copy gh:<user>/Portable_Harness_TEMP my-app`, pack table, combos, `copier update`), `tests/test_update.py`.
- [ ] Failing test `test_copier_update_applies_new_version`: tag v0.0.1, render, commit, bump template, tag v0.0.2, `copier update` → new file present, no conflicts.
- [ ] Implement; run full suite locally → PASS.
- [ ] Confirm `gh auth status` (presence only), `gh repo create Portable_Harness_TEMP --public --source . --push`, tag `v0.1.0`, push tag; confirm template CI green via `gh run watch`.
