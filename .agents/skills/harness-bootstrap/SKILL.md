---
name: harness-bootstrap
description: >-
  Use when initializing a new project repository, building a mechanical harness
  for a stack or asset pipeline not covered by fixed template packs (such as
  Three.js, WebGL/3D assets, Rust, Go, Flutter, or C++), or retrofitting an
  existing cloned repository with standard verification gates.
---

# Rule-Driven Harness Bootstrap

## 1. Choose the Bootstrap Mode

1. **Known Packs Only** (`python`, `node`, `rails`, `godot`, optional `ai-agent` / `agno`):
   - Stamp directly from the template:
     `uvx copier copy gh:GITHUBWJTANG/Portable_Harness_TEMP <target-dir>`
2. **Unlisted or Hybrid Stack** (e.g., Three.js + 3D assets, Rust, Go, Flutter, Rails + Three.js, C++, ML/data):
   - Stamp the invariant spine from `gh:GITHUBWJTANG/Portable_Harness_TEMP` selecting any matching packs (`packs=[]` when all stacks are unlisted).
   - Synthesize `just/<stack>.just`, `apps/<dir>/`, container files, and CI jobs for each unlisted stack using the **Universal Gate Mapping** below.
3. **Existing / Cloned Repository**:
   - Inspect existing build/test scripts, lockfiles, and CI workflows first—never overwrite working project configs blindly.
   - Add missing `core` contract files (`justfile`, `.pre-commit-config.yaml`, `.github/workflows/ci.yml` + `nfr.yml`, `.env.example`, project `AGENTS.md`, `CLAUDE.md`) that wrap the repo's existing commands into the 5 `verify-*` targets, then fill missing gates incrementally.

## 2. Invariant Contract (Must Hold for Every Stack)

- **Root `justfile` targets** (run via `uvx --from rust-just just <target>`):
  - `verify-env` → toolchain, lockfile, and Docker CLI readiness
  - `verify-fast` → `core-lint` + every `<stack>-fast` (runs each `<stack>-env` once)
  - `verify-merge` → `verify-fast` + every `<stack>-merge`
  - `verify-security` → `core-security` (`gitleaks`, `semgrep`, `trivy fs`) + every `<stack>-sca`
  - `verify-nfr` → every `<stack>-nfr` (wired to separate scheduled/manual `nfr.yml`, never mixed into inner unit loop)
- **Per-stack module** (`just/<stack>.just`, imported by root `justfile`):
  - Exposes `<stack>-env`, `<stack>-lint`, `<stack>-test`, `<stack>-integration`, `<stack>-mutation`, `<stack>-sca`, `<stack>-nfr`, plus `<stack>-fast` and `<stack>-merge` (and `<stack>-evals` / `<stack>-assets` when applicable, folded into `<stack>-fast` or `<stack>-merge`).
- **Cross-platform recipes**:
  - Never use `&&` or `||` in `just` recipe lines (breaks Windows PowerShell 5.1). Use `[working-directory: 'apps/<dir>']`, `[unix]` / `[windows]` attributes, or small helper scripts.
  - On Windows workspaces stored on a non-system drive, redirect tool caches and temp directories (`TEMP`, `TMP`, `UV_CACHE_DIR`, `UV_TOOL_DIR`, `NPM_CONFIG_CACHE`, `PNPM_HOME`, `COREPACK_HOME`, `PRE_COMMIT_HOME`) to a workspace-local `.cache/` directory off `C:`.
- **Zero-exposure credentials**:
  - Empty secret placeholders in `.env.example`; check secret availability by variable-name presence only.

## 3. Universal Gate Mapping for Unlisted Stacks

Derive each gate from the project's runtime and failure modes rather than skipping gates:

| Gate | General Backend / Systems (Rust, Go, .NET, Java, Elixir) | 3D / Visualization / WebGL (Three.js, Babylon, Canvas + Assets) | Native / Mobile / Game Engine (C++, Flutter, Unity, Custom Engine) | Data / ML / Pipelines |
| --- | --- | --- | --- | --- |
| `<stack>-env` | Local pinned toolchain (`rust-toolchain.toml`, `go.mod`, `global.json`, `mise.toml`) + locked deps | Pinned Node + `pnpm` (Corepack) + bundler (Vite); verify Git LFS / asset manifest for large binaries | Pinned SDK/engine version + `Dockerfile.ci` build/test image + isolated temp user/profile dir | Project `.venv` (`uv`) + locked deps + pinned data/schema tools |
| `<stack>-lint` | Formatter check + static linter + strict compiler/typecheck (`clippy`, `golangci-lint`, `dotnet format`) | ESLint + `tsc --noEmit` + GLSL/WGSL shader syntax check + **asset lint** (`gltf-validator` on `.glb`/`.gltf`, texture dimension/size caps, broken asset refs) | Static analyzer (`clang-tidy`, `dart analyze`) + format check + asset/resource reference check | Ruff/SQLFluff + strict typecheck + schema/contract lint |
| `<stack>-test` | Fast isolated unit tests (zero network/DB) | Fast Vitest unit tests on **pure logic** (math, camera, ECS/state, data transforms—decoupled from `WebGLRenderer`) | Headless unit/self-check runner on pure domain/gameplay rules | Deterministic unit tests on small synthetic fixtures |
| `<stack>-integration` | Real service/DB boundary tests via `compose.yaml` / Testcontainers | **Headless browser WebGL smoke**: Playwright Chromium (`--use-angle=swiftshader`) boots built bundle, asserts 0 console/shader/page errors and non-blank frame render (optional golden screenshot diff) | Headless scene boot / export / ABI compliance check inside `Dockerfile.ci` | End-to-end pipeline run on sample dataset + output contract assertions |
| `<stack>-mutation` | Diff-scoped AST mutator (`cargo-mutants`, `gremlins`, `dotnet-stryker`, `PITest`) | Diff-scoped `Stryker` on pure state/math/simulation modules (exclude raw Three.js draw wrappers and shaders) | Mutator if available; otherwise **property-based tests + deterministic replay + adversarial boundary probes** | Diff-scoped `mutmut` on transform/scoring logic + adversarial edge fixtures |
| `<stack>-sca` | Dependency audit (`cargo-audit`, `govulncheck`, `trivy fs`) + `hadolint` + `trivy image` on built runtime image | `pnpm audit --audit-level high` + third-party asset license manifest check + `hadolint` + `trivy image` on static-serving image | Dependency/submodule CVE check + `hadolint` on `Dockerfile.ci` + binary ABI/hardening check | `pip-audit` + `bandit` + model/pickle safety scan (ban unsafe `pickle` loads) + `trivy image` |
| `<stack>-nfr` *(separate lane)* | Latency/throughput benchmarks, peak memory, load/concurrency budget | JS + initial-asset payload budget, headless frame-time budget, and **GPU/heap disposal leak test** (verify `geometry`/`material`/`texture.dispose()` frees `renderer.info.memory` on scene teardown) | Frame-time / memory-ceiling benchmark + startup/load-time budget + binary size cap | Throughput/row-processing budget + peak RAM ceiling |

## 4. Container Contract for Unlisted Stacks

- **Web / Static / 3D / Frontend apps (e.g., Three.js)**:
  - Multi-stage `Dockerfile`: `node:22-slim` builder compiles static bundle and validates assets → minimal non-root `nginxinc/nginx-unprivileged:alpine-slim` (listens on unprivileged port `8080`, `read_only: true` + `tmpfs` for `/tmp` and `/var/cache/nginx`, serves `/healthz` → `200`, sets strict CSP/CORS/caching headers and `.glb`/`.ktx2`/`.wasm` MIME types).
- **Backend / Worker / API services**:
  - Multi-stage `Dockerfile`: builder stage → minimal `slim`/`distroless` runtime, non-root `USER`, unprivileged port (`>= 1024`), `read_only` root FS + `tmpfs`, `/healthz` + `/readyz` (presence-only secret check), `HEALTHCHECK`, exec-form `CMD` with graceful `SIGTERM` drain.
- **Native / Desktop / Mobile / Engine projects**:
  - Do **not** wrap in a fake web container; create `Dockerfile.ci` (non-root `USER`, `ENV HOME=/tmp`, `[unix]` `--user "$(id -u):$(id -g)"` on bind mounts) for reproducible headless build, lint, and test execution.

## 5. Bootstrap Execution Sequence

1. **Inspect & Lock Scope**: Confirm selected stack(s), runtime versions, asset types (e.g., `.glb`, shaders, audio, datasets), and deploy target (service container vs. static container vs. native artifact).
2. **Stamp Spine**: Run `Portable_Harness_TEMP` via Copier (or overlay missing `core` files on an existing repo).
3. **Wire Stack Module**:
   - Create `apps/<dir>/` toolchain lock, config files, minimal starter health/logic + unit/integration/NFR tests (and asset validator script if assets are used).
   - Write `just/<stack>.just` and import it in `justfile`; wire `verify-env`, `verify-fast`, `verify-merge`, `verify-security`, and `verify-nfr`.
   - Add matching job(s) to `.github/workflows/ci.yml` and `nfr.yml` (plus `compose.yaml`, `release.yml`, and `dependabot.yml` for containerized services/static web apps).
4. **Prove Mechanically Before Completion**:
   - Run `uvx --from rust-just just verify-fast` (and asset/eval checks if present) in the target repo.
   - Fix any errors until fresh output exits `0`—never leave untested placeholder recipes that fail out of the box.
