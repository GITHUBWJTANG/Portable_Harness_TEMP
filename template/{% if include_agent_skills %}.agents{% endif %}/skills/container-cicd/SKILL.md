---
name: container-cicd
description: >-
  Use when setting up project virtual or isolated environments, writing
  Dockerfiles or Compose files, preparing an app for containerized deployment,
  or building CI/CD pipelines.
---

# Virtualization, Containerized Runtime & CI/CD

## 1. Layer 1: Project-Specific Dev Virtualization (Mandatory for ANY Project)
Never install project dependencies globally. Before running any install, build, or test command, verify or create an isolated project environment:

| Ecosystem | Required Isolation |
| --- | --- |
| Python | Project-local `.venv` via `uv` / `python -m venv` / `poetry` + lockfile (`uv.lock` / `poetry.lock`) |
| Node / JS / TS | Project-local `node_modules` + lockfile (`pnpm-lock.yaml` / `package-lock.json`) + pinned Node (`.nvmrc` / `mise.toml`) |
| Rust / Go / .NET / Java | Pinned toolchain manifest (`rust-toolchain.toml`, `go.mod`, `global.json`, `.tool-versions` / `mise.toml`) |
| Native / Game Engines / Multi-stack | Pinned engine/SDK version + isolated temp user/config dirs for tests + container/DevContainer for reproducible builds |
| IDE / Full Dev Parity (optional/team) | `.devcontainer/devcontainer.json` referencing the project's pinned base image and toolchain |

Verify isolation before running tests (e.g., confirm `which python` / `Get-Command python` resolves inside `.venv`).

## 2. Layer 2: Containerized Runtime & Platform Deployability
- **Deployable apps & services** (APIs, web apps, workers, AI agents) **must** build and run cleanly in Docker and deploy to standard container platforms (Kubernetes, Cloud Run, ECS, Fly.io, Docker Compose).
- **Non-server targets** (native desktop/mobile binaries, standalone CLI binaries, pure libraries) use containers as their **reproducible build, test, and CI environment**.

### Production OCI `Dockerfile` Checklist
1. **Multi-stage build**: Separate `builder` stage (compilers, dev deps, build caches) from minimal `runtime` stage (`slim`, `alpine`, or `distroless`).
2. **Pinned base images**: Pin major.minor tags (and digests for production/release builds)—never `:latest`.
3. **Strict `.dockerignore`**: Exclude `.git`, `.venv`, `node_modules`, `.env*`, secrets, keys, tests, docs, build artifacts, and local caches.
4. **Non-root execution**: Create and switch to a dedicated non-root `USER` with minimal filesystem permissions.
5. **Zero embedded secrets**: Never pass secrets via `ARG` or `ENV` defaults or copy secret files into image layers. Use BuildKit `--mount=type=secret` if build-time auth is required, and inject runtime secrets via the platform.
6. **Health & graceful shutdown**:
   - Expose liveness (`/healthz`) and readiness (`/readyz`) endpoints and define a container `HEALTHCHECK`.
   - Use JSON-array `ENTRYPOINT`/`CMD` (exec form, not shell form) so PID 1 receives `SIGTERM`/`SIGINT` directly and drains in-flight work cleanly.
7. **12-Factor runtime**:
   - Validate required environment config on startup and fail fast with clear error messages (without printing secret values).
   - Emit structured logs (JSON) to `stdout`/`stderr`; keep container processes stateless (externalize DB/cache/files to services or mounted volumes).

### Local Runtime Parity (`compose.yaml`)
- Provide a `compose.yaml` that runs the **built production image** alongside its local dependencies (DB, Redis, mocks) with healthchecks, non-root security options (`read_only`, `cap_drop: [ALL]`, `security_opt: [no-new-privileges:true]`), and runtime-injected secrets.
- Run integration and container smoke tests against `compose.yaml` so local testing matches containerized deployment.

## 3. Layer 3: 4-Stage CI/CD Pipeline (Zero Drift with Local Gates)
CI workflows must call the **exact same `verify-*` targets** and the **exact same `Dockerfile`** used locally.

### Stage 1: Fast Gate *(every push & PR — blocking, target 1–3 min)*
- Checkout with pinned toolchain / container image.
- Run `verify-fast` (lint, format, typecheck, unit tests).
- Run fast security checks: secret scan (`gitleaks`) + dependency audit (`osv-scanner` / `trivy fs`).

### Stage 2: Merge Gate *(PR before merge — blocking)*
- Lint `Dockerfile` (`hadolint`).
- Build production OCI image (`docker build`).
- Scan built image (`trivy image` / `grype` — fail on Critical/High CVEs with fixes).
- Boot `compose.yaml` and run **integration tests**, **container smoke tests** (healthcheck + critical paths), and **Agent/AI evals** (if applicable).
- Run **diff-scoped mutation testing** on changed core logic.

### Stage 3: Non-Functional & Deep Audit *(separate workflow: nightly / pre-release / manual)*
- Run `verify-nfr` against the containerized app (performance/latency benchmarks, load/stress, memory/leak, reliability, compatibility/a11y).
- Run full SAST, DAST against staging/Compose container, full mutation sweep, and nightly CVE drift re-scan.
- Generate SBOM (CycloneDX/SPDX via `syft` or `trivy`).

### Stage 4: Continuous Delivery *(main merge / version tag)*
- Tag images immutably (`git-<short-sha>` and semantic version `vX.Y.Z`—never deploy `:latest`).
- Push signed image + SBOM to container registry (GHCR, Artifact Registry, ECR).
- Deploy to **staging** → run automated post-deploy smoke test against live staging endpoints.
- Promote to **production** (automated or manual approval gate) using rolling/blue-green/canary health-checked rollout with automatic rollback on failed health checks.
- Store all CI/CD deploy credentials exclusively in encrypted/masked CI secret stores or keyless OIDC federation (preferred over static cloud keys).
