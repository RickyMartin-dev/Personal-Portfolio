# Agent capability inventory

This inventory describes the repository files that configure coding-agent workflows. Provider behavior can change by client version; `AGENTS.md` and the shared prompts remain the project source of truth.

## Available capabilities

| Capability | Codex | Claude Code | Cursor | Purpose |
| --- | --- | --- | --- | --- |
| Session orientation | `.codex/hooks.json` → `SessionStart` | `.claude/settings.json` → `SessionStart` | `.cursor/hooks.json` → local `sessionStart` | Runs `scripts/agent-session-start.sh` and refreshes ignored local context. It makes no network or model calls. |
| Task-aware prompt context | `.codex/hooks.json` → `UserPromptSubmit` | `.claude/settings.json` → `UserPromptSubmit` | `start --task` fallback | Adds a small, bounded set of relevant history and due-review reminders. Prompt text is passed in memory only and is not saved. |
| Local coding-agent measurements | `.codex/hooks.json` → model/turn hooks | No token telemetry | No telemetry | Stores provider-reported token fields, model, status, duration, and cleanliness locally in ignored state; opt-out and clear commands are available. |
| Existing-project catch-up | `.agents/skills/project-catchup/` → `$project-catchup` | `.claude/commands/catchup.md` → `/catchup` | `.cursor/commands/catchup.md` → `/catchup` | Produces a bounded, read-only repository inventory and integration plan. |
| Framework compatibility review | `.agents/skills/update-repo/` → `$update-repo` | `.claude/skills/update-repo/` → `/update-repo` | `.agents/skills/update-repo/` → `/update-repo` | Compares official framework changes with the installed repository adapters and records a dated report. |
| Project workflow review | `.agents/skills/update-project-logic/` → `$update-project-logic` | `.claude/skills/update-project-logic/` → `/update-project-logic` | `.agents/skills/update-project-logic/` → `/update-project-logic` | Reviews project-specific agent guidance, verification coverage, and current official practices. |
| Design guidance | `.agents/skills/impeccable/` → `$impeccable` | `.claude/skills/impeccable/` → `/impeccable` | `.cursor/skills/impeccable/` → `/impeccable` | Provides UI/design guidance. Its detector binary is downloaded only on first use and is ignored by Git. |

Claude Code and Cursor commands route to shared prompts under `prompts/`. The hooks are additive to provider settings and must be trusted/enabled in the client. Codex does not run untrusted project hooks. Cursor cloud agents may not run `sessionStart` in a read-only workspace; `AGENTS.md` provides the task-start fallback.

## Shared commands

The repository provides `start`, `orient`, `metrics`, `provider-smoke`, `catchup`, `recall`, `check`, `release-check`, `finish`, `research`, `upgrade`, `suggest-upgrades`, `learn`, `retro`, and specialist-role workflows through `./scripts/project`. Claude Code and Cursor also expose provider commands such as `/catchup`, `/update-repo`, and `/update-project-logic`; Codex uses the matching repository skills.

`start` and session orientation are local shell operations. They create or refresh ignored `.agent-state/` context and may set this checkout's local `core.hooksPath` to `.githooks` only when no configured or active hooks would be replaced. Catch-up is read-only. History recall searches bounded Git subjects and canonical Markdown in this repository; it excludes ignored `resources/`, local state, and external services.

Local agent measurements are separate from the portfolio's public chatbot monitoring. The hooks retain no prompts, replies, transcript paths, filenames, or diffs; they do not upload metrics or call AWS. The event file has a 5 MB cap. See [`automation.md`](automation.md#what-happens-automatically) for opt-out, clear, and scope details.

The compatibility and project-logic reviews use official sources when invoked and place sanitized reports in `docs/research/`. The weekly GitHub Actions workflow only runs deterministic local suggestions and publishes them to its job summary; it does not start an AI agent or call AWS. The report `2026-11-30-update-repo.md` records the prompt/model hook contracts and verification limits for this integration.

## Cost and boundaries

- These tools do not add an application runtime, paid service, AWS resource, or external database.
- Local metrics report provider-reported token counts, not dollar cost; they do not measure the portfolio chatbot or its AWS services.
- The GitHub scheduled summary uses the existing repository workflow and GitHub Actions allowance.
- Framework research is performed only when an agent workflow is explicitly invoked. It can involve the agent's ordinary browsing/model use, but does not install clients or change global settings.
- `scripts/check-secrets.sh` excludes only generated dependency trees and the explicitly local-only ignored `resources/` tree, after confirming each is ignored and contains no tracked files. All tracked and ordinary untracked source remains scanned; a skip tree becomes a hard failure if files are added to Git.
- Agent skills and role cards do not grant credentials, production authority, or permission to spawn additional agents.
