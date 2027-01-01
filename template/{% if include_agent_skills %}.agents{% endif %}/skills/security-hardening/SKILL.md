---
name: security-hardening
description: >-
  Use when handling credentials or secrets, setting up workspace or AI runtime
  guardrails, designing features touching authentication, authorization,
  external input, or AI tools, configuring SAST/SCA/container/DAST vulnerability
  scans, or auditing security before merge or release.
---

# Security Hardening & Zero-Exposure Credentials

## 1. Ironclad Rule: Encrypted Credentials & Zero Model Exposure
All credentials—API keys, passwords, OAuth/JWT secrets, database URLs with passwords, TLS private keys, signing keys, and user secrets—must follow these non-negotiable rules:

### Encrypted Storage Only
- **Never** store real credentials in plaintext inside repositories, configs, Dockerfiles, scripts, fixtures, or build logs.
- Use encrypted secret management suited to the stack:
  - **Rails**: encrypted credentials (`config/credentials.yml.enc` with `RAILS_MASTER_KEY` kept outside Git).
  - **Python / Node / Polyglot repos**: `SOPS` + `age`/KMS (encrypted files committed safely), or external secret managers (`Doppler`, `Infisical`, `HashiCorp Vault`, `1Password CLI`, AWS/GCP/Azure Secret Manager), or OS keyring for local dev tools.
  - **Containers & K8s**: Docker Compose `secrets:`, BuildKit `--mount=type=secret`, Kubernetes Secrets backed by External Secrets Operator / CSI Secrets Store Driver, or cloud workload identity / OIDC (avoid static keys entirely where possible).
  - **CI/CD**: Encrypted & masked CI repository/environment secrets or OIDC federation.
- Commit only `.env.example` / `secrets.template.*` containing **non-secret dummy placeholders** and clear comments.

### Zero Visibility to the Model or Chat
- **NEVER read or inspect plaintext secret files**: Do not call `read_file`, `cat`, `Get-Content`, `head`, `type`, or grep-with-values on `.env`, `.env.local`, `.env.*` (except `.env.example`), `master.key`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `credentials.json`, `service-account*.json`, `.npmrc`/`.pypirc` tokens, `~/.aws/credentials`, or kubeconfigs.
- **NEVER dump environment variables**: Do not run bare `env`, `printenv`, `set`, or `Get-ChildItem Env:` (which expose secrets into tool output and chat history).
- **NEVER ask the user to paste credentials in chat**: Instruct the user to set/edit secrets directly in their encrypted vault, OS keyring, local untracked secret store, or CI UI.
- **Presence-only verification**: When checking whether a required secret is configured, check **existence only** without printing its value (e.g., `if ($env:API_KEY) { 'SET' } else { 'MISSING' }` or `[ -n "${API_KEY:-}" ] && echo SET || echo MISSING`).
- **Redaction in code & logs**: Never log `Authorization` headers, cookies, tokens, passwords, or raw secret objects in application logs, error traces, or test failure dumps.
- **If a secret is accidentally exposed**: Stop immediately, warn the user to **revoke and rotate** the credential right away, and do not repeat the secret value in replies.

## 2. Five-Layer Defense-in-Depth

### Layer 1: Shift-Left Threat Check (Spec Gate)
For any change touching auth, user/tenant data, external input, network calls, file paths, or AI tool execution, include a brief 5-point threat check in the spec:
1. **Trust boundaries**: Where does untrusted input enter?
2. **AuthN & AuthZ**: Default-deny; verify *both* identity and object-level ownership (prevent IDOR/BOLA).
3. **Input validation**: Strict schemas and allowlists (types, lengths, ranges, MIME/path canonicalization).
4. **Data protection**: Encryption in transit (TLS) and at rest; PII minimization and redaction.
5. **Abuse & limits**: Explicit timeouts, payload size caps, rate limiting, and pagination bounds.

**Safe-by-default coding invariants**:
- Parameterized SQL/ORM queries only; never string-interpolate SQL or shell commands (`shell=False` / argument arrays).
- Never use `eval`, `exec`, unsafe `pickle`/`yaml.load`, or unvalidated template rendering on untrusted input.
- Use constant-time comparison for tokens/HMACs and CSPRNG (`secrets`, `crypto.randomBytes`) for security tokens.

### Layer 2: Secrets & Static Analysis — SAST (Fast Gate)
- **Secret scanning**: `gitleaks` (or `trufflehog`) in pre-commit and CI to block accidental leaks before push.
- **SAST**: `semgrep` (cross-language rulesets) + stack analyzers (`bandit` for Python, `eslint-plugin-security` for JS/TS, `gosec` for Go, CodeQL in CI).

### Layer 3: Supply Chain & Dependencies — SCA (Fast Gate + Nightly)
- **Verify before installing**: Confirm exact package name, registry origin, and maintenance health before adding dependencies (prevents AI hallucinated/typosquatted "slopsquatting" packages).
- **Lockfiles mandatory**: Pin exact resolved versions (`uv.lock`, `pnpm-lock.yaml`, `Cargo.lock`, `go.sum`).
- **Automated CVE scans**: Run `osv-scanner` / `trivy fs` / `pip-audit` / `npm audit` / `cargo-audit` on every PR **and on a nightly schedule** to catch newly disclosed CVEs.
- **SBOM**: Generate CycloneDX or SPDX SBOM (`syft` / `trivy`) on release artifacts.

### Layer 4: Container & Runtime Hardening (Merge Gate)
- Lint `Dockerfile` with `hadolint`.
- Scan the built OCI image with `trivy image` or `grype` before pushing.
- Enforce least-privilege runtime: non-root `USER`, `cap_drop: [ALL]`, `no-new-privileges`, minimal `slim`/`distroless` base, read-only root filesystem where feasible, explicit resource limits (CPU/memory).

### Layer 5: Dynamic & AI/Agent Security Testing (Merge + Release Lane)
- **Negative Security Tests (written during TDD)**:
  - Unauthenticated access → `401`
  - Wrong role / cross-tenant resource access (IDOR) → `403`
  - Malformed, oversized, or injection payloads → `400` / `413` / `422`
  - Rate-limit exceeded → `429`
  - Security headers & strict CORS allowlist verified (`CSP`, `X-Content-Type-Options`, `HSTS`).
- **DAST (Staging / Release lane)**: Run `OWASP ZAP` baseline or `nuclei` against the running containerized app in Compose or staging.
- **Agent / LLM Security (OWASP LLM Top 10, for AI apps)**:
  - Regression tests for direct and indirect prompt injection.
  - Strict tool allowlists and JSON schema validation on all tool inputs; never let untrusted model output execute raw SQL/shell or access unapproved hosts (SSRF protection).
  - PII/secret output redaction filter on model responses and tool logs.
  - Hard caps on agent loop iterations, token budgets, and external tool calls to prevent runaway-cost DoS.

## 3. Guardrails (Execution & AI Runtime)

### Workspace & Delivery Guardrails
- **Human approval required** before irreversible or high-blast-radius actions: `git push --force`, `git reset --hard`, recursive deletion, destructive DB migrations, cloud resource deletion, or production deploys.
- **Git pre-commit hooks** (`pre-commit` / `lefthook`): run `gitleaks` and fast lint/format checks before commits enter history.
- **Branch protection**: require `verify-fast`, `verify-merge`, and `verify-security` to pass before merging to `main`.
- **Optional real-time tool hooks**: when stricter local enforcement is needed, add `.agents/hooks.json` `PreToolUse` hooks (`"deny"` for secret files/env dumps/global installs, `"force_ask"` for destructive commands); unit-test hook scripts since workspace hooks fail open on script errors.

### AI & Agent Runtime Guardrails (For AI Apps)
Enforce four boundaries in code—never trust raw model output:
1. **Input**: prompt-injection/jailbreak checks, PII scrubbing before external model APIs, payload size and rate limits.
2. **Tools & Actions**: explicit tool allowlist, strict JSON schema validation on arguments, least-privilege scopes, SSRF/path-traversal checks, and human confirmation for destructive or external-impact actions.
3. **Output**: structured schema validation, secret/PII redaction filter, content/policy checks, and grounding checks where required.
4. **Execution & Cost**: hard caps on agent steps/iterations and token/cost budgets, per-tool timeouts, safe fallback responses when a guardrail trips, and secret-redacted audit logs.

## 4. Severity & Waiver Policy
- **Fail the build immediately**:
  - Any leaked secret or unencrypted credential committed/exposed.
  - Any Critical or High SAST finding.
  - Any Critical or High CVE (dependency or container image) with an available fix.
  - Production container running as `root`.
  - Any failing negative authN/authZ/security test.
- **Time-boxed waivers only**:
  - For Medium findings or upstream Critical/High CVEs with no upstream patch yet, record an explicit waiver (e.g., `.trivyignore` / security log) with **justification, mitigating control, owner, and expiry date** (max 30 days). Never silently disable rules or ignore scanners globally.
