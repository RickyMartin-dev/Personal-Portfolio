# Latest sync: Project Starter workflow refresh (2026-11-30)

- Branch `codex/project-starter-sync` pulls the latest Project Starter workflows, provider session hooks, and checks. It targets `develop` through the required quality gate.
- Backend, frontend, Terraform, and deploy workflows are unchanged; no AWS resources or costs are affected.
- Next action: merge to `develop` once required checks pass.

# Latest sync: Portfolio and Vault deployments (2026-11-25)

- Portfolio PR #69 persisted the system-map Inter exception and merged as `456c32d` after all six required checks passed. Post-merge workflow `45730039395` succeeded; build/verification passed and code deployment jobs skipped for this config-only change.
- Local Portfolio `develop` matches `origin/develop`. Live Pages returned HTTP 200 and the API `/health` route returned HTTP 200 without a model call.
- Vault has no open PRs. Deploy run `45726246785` passed verification, runtime deployment, and Pages deployment. The public Pages URL redirects unauthenticated visitors to Cloudflare Access.
- Vault local `develop` remains five commits behind and has local Terraform/state/generated files; no local application code was pending push, and the working tree was preserved.
- Portfolio PR #55 was closed as superseded because its two font exceptions are already present on `develop`. Dependabot PRs #67 and #68 remain open.
- Local `scripts/project finish` did not complete because the starter scan flags the existing OpenSky credential test fixture. The fixture was left unchanged; the required sanitized task archive was saved.

# Active follow-up: weekly AWS usage email and Vault metrics design (2026-11-23)

- Confirmed the Monday 8 AM New York schedule is enabled and the SNS email destination is confirmed. Three report Lambda retries failed because `GetCostAndUsage` was incorrectly accessed through a nonexistent boto3 paginator; SNS publish was never reached.
- Fixed Cost Explorer pagination with `NextPageToken` and added a regression test covering two pages and service aggregation.
- Documented the not-yet-built Vault metrics path: Pages Function → separately authenticated AWS read-only metrics endpoint; estimate model spend from logged token usage and keep Cost Explorer out of interactive refreshes because each API request costs $0.01.
- Verification: project release check passed, 135 backend/build tests passed, 11 Playwright tests passed after running outside the sandbox. PR #62 merged after all six required checks passed; deployment run `45276945384` succeeded, including the API health check. Terraform is unavailable locally.
- The corrected Lambda was invoked once; SNS returned success and Gmail confirmed delivery of the Nov 16–22 snapshot at 5:16 PM ET. The Monday 8 AM New York schedule remains enabled.
- Vault metrics integration remains future work. The architecture note and local Lavish map show a read-only Pages Function → independently authenticated AWS metrics endpoint; token-based model cost estimates avoid Cost Explorer's $0.01-per-request charge on dashboard refreshes.

# Current task: Chatbot hiring recommendation prompt

## Active follow-up (2026-11-23)

- The new contact direction keeps using the existing contact form at the bottom of the portfolio page. No automatic email sending or additional service is being added.
- The prompt change in `backend/src/config.py` merged through PR #61 after all six CI checks passed; production deployment run `45225070079` succeeded and its API health check passed. The site publish job was skipped as expected for a backend-only change.
- A new local Lavish artifact, `.lavish/portfolio-vault-system-map.html`, explains the portfolio/AWS and Vault/Cloudflare systems, where data lives, and how their updates differ. It is intentionally separate from the deployed site.
- Read the artifact's Vault note before inviting users: the Access allowlist needs owner verification and there is no Vault agent runtime yet.
- The local checkout is back on `develop` and fast-forwarded to `origin/develop`; unrelated local state files and the pre-existing Lavish artifact were not staged.

## Design-hook follow-up (2026-11-23)

- Fixed the real side-stripe, rounded accent-border, type-hierarchy, and small status-label findings in `.lavish/portfolio-vault-system-map.html`.
- Persisted only a file-scoped `overused-font=inter` exception because `DESIGN.md` names Inter as the portfolio body font.
- The focused Impeccable detector now reports no findings; desktop layout was visually rechecked. The local artifact and hook config remain uncommitted.

## Objective

When visitors ask whether they should hire Ricky or request a hiring recommendation, the portfolio assistant should use the playful line “Hire Ricky for a million dollars.” Keep real questions about contact, pricing, and availability grounded and direct them to the portfolio contact form.

## Implementation and status

- Updated `backend/src/config.py`, the source of the runtime system prompt.
- The prompt requires the exact playful line for hiring recommendations and treats it as a joke, not a literal quote or fee.
- Actual pricing, availability, and contact questions still go to the contact form without invented terms.
- Merged to `develop` through PR #60 after all six required checks passed.
- Deployment run `45202969692` completed successfully. The backend deployed and its live health check passed; the static-site job was skipped because the change was backend-only.
- No local application test suite or live model request was run for this prompt-only edit. The pull request's backend CI job passed.

## Related production context

The public chatbot was restored through PR #59 and deployment run `44795309744`. It uses Amazon Nova Micro as its only generation model; Titan Text Embeddings V2 is for RAG embeddings only.

## NYC God’s Eye View planning update (2026-11-24)

- Completed a planning-only V0 design in `docs/plans/active/nyc-gods-eye-view.md`; no feature code or infrastructure was implemented.
- The plan uses the public Portfolio UI plus a shared scheduled Cloudflare Worker/KV snapshot and keeps the Vault/AWS agent separate. Recheck source licenses, free-tier limits, and map-provider commercial eligibility before implementation.
