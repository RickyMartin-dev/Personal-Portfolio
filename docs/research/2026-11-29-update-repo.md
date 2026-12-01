# Project Starter and provider workflow refresh

**Checked:** 2026-11-29
**Upstream:** `RickyMartin-dev/project-starter` main at `1f61cb9e24f6d6594dc7a9f83396f5f8c688a048`

## Scope

This refresh reconciles the portfolio's checked-in Project Starter layer with the upstream update. It covers agent session orientation, existing-repository catch-up, bounded history recall, framework-compatibility review, snapshot safety, quality checks, and workflow pins. It does not change the website, chatbot, AWS infrastructure, RAG bucket, or deployment authority.

## Follow-up sync: `d08f85c569298975d8fd9a858e20d300aaa1259b` (2026-11-30)

The newest Project Starter commit added task-aware prompt context, local agent measurements, and synthetic onboarding benchmarks. This portfolio adopts the reusable parts with these boundaries:

- Codex and Claude Code prompt hooks pass prompt text through standard input to a bounded local history lookup; the prompt is not written to disk. Cursor keeps the documented `start --task` fallback.
- Codex model and turn hooks record provider-reported model, token fields, status, duration, and coarse cleanliness hints only. Data stays in ignored `.agent-state/metrics/`, stops at 5 MB, and can be disabled or cleared. It is local developer telemetry, not chatbot/AWS observability or dollar-cost accounting.
- The synthetic onboarding benchmark and provider-version/config smoke command are local only. Neither integrates another repository, launches an agent, calls AWS, or makes a provider model request.
- Upstream generated readiness pages, task snapshots, and project-specific research/plan state were not copied. The benchmark method was retained, with portfolio evidence marked unmeasured.
- The existing portfolio hook notices, post-validation hook installation, Impeccable hooks, release gates, AWS deployment approval, and product-specific docs remain authoritative.

## Upstream changes adopted

- Added the shared `project catchup` inventory and Codex, Claude Code, and Cursor adapters. It inventories a target repository without executing its code or changing files.
- Added a low-cost SessionStart helper and provider hook adapters. The helper runs locally, refreshes ignored context, and fails open; the task-aware start command remains required.
- Added bounded project history recall over Git subjects and canonical Markdown, excluding raw transcripts, ignored `resources/`, local state, and external services.
- Added the `/update-repo` and `$update-repo` workflow, periodic framework-discovery guidance, and parity checks for shared adapters.
- Updated snapshot/archive hardening, learning evidence rules, and local checks.
- Advanced the workflows' pinned `actions/checkout` revision to the upstream-verified v7.0.1 commit. Preserved this portfolio's PR-only `develop` gate, AWS tests, Terraform checks, deployment routing, and owner approval.
- Updated the existing weekly suggestions workflow to write deterministic results into its GitHub Actions summary. It does not start an agent, call AWS, or add another schedule.

## Portfolio-specific merge decisions

- Kept the existing AWS, chatbot, RAG, and GitHub Pages architecture as authoritative. Generic starter docs were adapted to point to portfolio commands and delivery documentation.
- Kept local summary sanitization through `scripts/secret_redaction.py` while taking the upstream script's input-size and path-safety hardening.
- **Defer:** generated readiness pages, new `.lavish/` visuals, and the upstream Hermes-specific `resources/hermes-agent` scanner exception and its fixtures. The portfolio `resources/` area remains ignored and is pruned only through the guarded `skip-tree:resources` rule.
- Kept the portfolio's own hardening fixtures (impeccable provider-copy parity, option-like and `.env.local` filenames, AWS environment-assignment redaction, and compaction working-directory isolation) alongside the upstream fixtures.
- `project start` may set `core.hooksPath` to `.githooks` when no custom path or active native hooks exist, as the owner requested. It reports the change with an opt-out command, and the provider SessionStart timeout is 60 seconds; the helper measured about 11 seconds warm and 34 seconds cold locally.
- Added guarded `skip-tree:` rules for local-only ignored resources and generated dependency trees. The scanner prunes them only while Git confirms the directories are ignored and contain no tracked files; committed and ordinary untracked source remains scanned.
- Kept unrelated local edits and the portfolio's deployment workflows. The two repositories have unrelated Git histories, so integration was done as a reviewed, file-level merge rather than joining their histories.

## Official provider references

- [Codex hooks documentation](https://learn.chatgpt.com/docs/hooks) describes `SessionStart` output and project-hook trust behavior.
- [Claude Code hooks documentation](https://code.claude.com/docs/en/hooks) documents session-start command hooks.
- [Cursor hooks documentation](https://cursor.com/docs/hooks) documents local session-start support and notes cloud-agent availability limits.
- [Codex CLI 0.172.0 release](https://github.com/openai/codex/releases/tag/rust-v0.172.0) and [Claude Code 2.1.332 release](https://github.com/anthropics/claude-code/releases/tag/v2.1.332) match the locally installed versions observed during the refresh. Cursor CLI was `3.32.10`; its official hook docs were checked, but a matching release-channel claim was not established.
- [actions/checkout v7.0.1](https://github.com/actions/checkout/releases/tag/v7.0.1) is the pinned revision adopted from the latest Project Starter checkout.

## Limits and recheck trigger

Upstream performance or productivity claims were not benchmarked for this portfolio and remain unverified. Only the local SessionStart helper timing above was measured.

This is a point-in-time documentation and adapter review, not a guarantee that every provider release is supported. The workflow uses **Adopt**, **Defer**, or **No change** decisions and performs broad ecosystem discovery every 90 days when invoked. Re-run `/update-repo` or `$update-repo` when a provider changes its hook/skill contract, when local client versions change materially, or when the 30-day compatibility signal is due. Re-run project checks after changing shared scripts or adapters.
