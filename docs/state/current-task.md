# Current task: Project Starter workflow sync (2026-12-01)

## Objective

Bring the latest Project Starter workflows, provider session hooks, and checks into the portfolio on `codex/project-starter-sync`, released through `develop` behind the required checks. Backend, frontend, Terraform, deploy workflows, and AWS resources stay unchanged.

## Status

- Synced Project Starter `main` at `d08f85c569298975d8fd9a858e20d300aaa1259b`, with portfolio-specific compatibility changes recorded in [`docs/research/2026-11-30-update-repo.md`](../research/2026-11-30-update-repo.md).
- Added task-aware Codex/Claude hooks, local prompt-free Codex metrics, provider smoke checks, onboarding benchmark coverage, and archive/redaction hardening.
- PR [#71](https://github.com/RickyMartin-dev/Personal-Portfolio/pull/71) merged to `develop` at `243d4dd298641d75054c59e80f6a9b9b8d227230` after all six required checks passed.
- No chatbot, AWS, infrastructure, or deployment behavior changed; local agent metrics add no cloud cost.

## Next action

No follow-up is required for this task. Start future work from the updated `develop` branch.

## Related planning

The planning-only NYC God's Eye View V0 design remains in [`docs/plans/active/nyc-gods-eye-view.md`](../plans/active/nyc-gods-eye-view.md); no feature code or infrastructure was implemented.
