# Changelog

All notable changes to the portfolio monorepo and its Project Starter integration are recorded here.

## 2026-11-30

- Synced Project Starter `d08f85c`: added bounded task-aware prompt context, local-only Codex usage measurements, a synthetic onboarding benchmark, and provider configuration smoke checks.
- Kept metrics in ignored local state with a 5 MB cap and opt-out/clear commands. They store no prompts or replies, do not measure the public chatbot, and do not send data to AWS or another service.
- Added the prompt privacy and metrics fixture plus the synthetic onboarding benchmark to the quality gate. Corrected provider smoke requirements to match the actual Claude hook events configured here.
- Added regression coverage for archive snapshot-file symlinks so unsafe input produces the normal warning path rather than a traceback.

## 2026-11-29

- Synced Project Starter `1f61cb9`: added provider session orientation, read-only catch-up, bounded history recall, framework compatibility review, additional hardening, and updated adapter documentation.
- Preserved the portfolio's Pages/AWS delivery gates and product-specific docs; advanced the pinned checkout action and weekly summary output without adding AWS resources or model calls.
- Added an exact ignored-fixture filename exception to the secret scanner while retaining content scanning, with regression fixtures for ignored, tracked, and credential-bearing cases.

## 2026-11-09

- Synced Project Starter `712bd2e`: moved contribution and changelog guides under `docs/`, added README links, enforced the root layout, and adapted contribution guidance to this portfolio.

## 2026-11-08

- Expanded the mocked backend suite to cover API validation, CORS, malformed guardrail responses, and isolated frontend artifact boundaries; added escaping and bundle-exclusion checks for the static site builder.
- Added a root directory map and ignored/removed generated Python cache directories to reduce workspace clutter.
- Synced Project Starter `5bed5a1`: append-only friction log, `learn` proposals, lessons gate, evidence-ranked upgrade suggestions, and monthly Markdown/Lavish retrospectives. Added allowlist-backed secret scanning and made checkout/merge hooks advisory.
- Synced the latest committed Project Starter design workflow: Impeccable skills and review agents for Codex, Claude Code, and Cursor; provider hook manifests; shared Lavish report theme; product/design context; and a design integration check. Engine binaries remain local and gitignored.
- Kept application guidance specific to the portfolio and its Bedrock chatbot, and aligned design detection with `frontend/assets/` and `frontend/pages/`.
- Synced Project Starter commit `d824d3a53c00b1b65cafbdcca0bf7c3c8e1945e7`, including working Lavish section links and checks that protect navigation in static and generated review pages.
- Grouped the Pages source, builder, browser tests, and Node tooling under `frontend/`; grouped Terraform bootstrap/application stacks and the inference smoke helper under `backend/`. Limited the Lambda Docker context to runtime dependencies and source.

## 2026-10-24

- Added the cross-agent `update-project-logic` skill for Codex and Claude Code, with fresh-source research, project learning refresh, concise improvement/security reporting, and provider-copy drift checks.
- Updated the starter manifest and agent workflow to make the skill discoverable at architecture, harness, and repeated-failure milestones.
- Hardened the freshness workflow to compare installed agent CLI versions and release channels, verify Claude project-skill discovery in linked worktrees, and keep skill metadata concise.

## 2026-09-24

- Added compaction snapshots, a second-brain index, fresh research comparison, deterministic upgrade suggestions, and a scheduled upgrade-review workflow.
- Added portable specialist role cards and a guarded specialist factory for UI, UX, Python, trading, and future domain-specific roles.
- Added three independent Luna xhigh research reports and a Lavish operating-system presentation.
- Expanded local checks for memory, research, upgrades, specialist boundaries, presentation integrity, and cross-agent adapter surfaces.

## 2026-09-23

- Initial agentic project starter created with shared instructions, tool adapters, workflow docs, reusable prompts, checks, and CI.
- Added local hardening, supply-chain checks, project-local learning proposals, reviewer-agent promotion guidance, and release evidence gates.
