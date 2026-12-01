# Current task: Project Starter workflow sync (2026-11-30)

## Objective

Bring the latest Project Starter workflows, provider session hooks, and checks into the portfolio on `codex/project-starter-sync`, released through `develop` behind the required checks. Backend, frontend, Terraform, deploy workflows, and AWS resources stay unchanged.

## Status

- Upstream workflows, adapters, and checks were merged with portfolio-specific conflict resolutions; see [`docs/research/2026-11-29-update-repo.md`](../research/2026-11-29-update-repo.md).
- `project start` may set this checkout's `core.hooksPath` to `.githooks` when no custom path or active native hooks exist. It reports the change and the opt-out command `git config core.hooksPath .git/hooks`.
- Provider SessionStart hooks run `scripts/agent-session-start.sh` with a 60-second timeout.
- The upstream Hermes-specific scanner exception was not adopted. Portfolio hardening fixtures for secret scanning, redaction, and compaction isolation are retained.

## Next action

Merge to `develop` once required checks pass.

## Related planning

The planning-only NYC God's Eye View V0 design remains in [`docs/plans/active/nyc-gods-eye-view.md`](../plans/active/nyc-gods-eye-view.md); no feature code or infrastructure was implemented.
