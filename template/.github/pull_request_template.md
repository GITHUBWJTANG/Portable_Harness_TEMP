## What and why
<!-- One or two lines: what changed and the reason. Link the spec/issue. -->

## Verification (paste real command output, not "should pass")
- [ ] `just verify-fast` passes
- [ ] `just verify-merge` passes (integration, smoke, evals, diff-scoped mutation)
- [ ] `just verify-security` passes (no new Critical/High; waivers documented with expiry)
- [ ] `just verify-nfr` run if performance-sensitive (results vs. budget noted)

## Design gates
- [ ] Spec/acceptance criteria updated
- [ ] Data model change? ERD (Mermaid `erDiagram`) + migration plan (expand/contract) included
- [ ] Security-sensitive change? Threat check + negative tests (401/403/400/429) added

## Safety
- [ ] No secrets, keys, or `.env` contents in code, logs, or this PR
- [ ] Destructive/irreversible steps called out for reviewer approval
