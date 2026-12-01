# Project Starter prompt hooks and local telemetry

**Checked:** 2026-11-30
**Project Starter source:** `RickyMartin-dev/project-starter` `main` at `d08f85c569298975d8fd9a858e20d300aaa1259b`
**Ecosystem discovery:** last performed 2026-11-29; next due 2027-02-27.

## Scope and decisions

This follow-up applies the latest upstream task-aware prompt context, local agent measurements, provider smoke command, and synthetic onboarding benchmark. It does not modify portfolio UI, chatbot runtime, AWS infrastructure, or deployment credentials.

- **Adopt:** Codex and Claude Code prompt-submit hooks pass prompt text in memory to bounded repository-history lookup. The raw prompt, transcript path, and turn identifier are not written to local state.
- **Adopt:** Codex model/turn events record only provider/model status, bounded token-count fields, duration, and coarse local cleanliness metadata in ignored `.agent-state/metrics/`. Collection is capped at 5 MB, opt-out is available, and data is not uploaded or sent to AWS.
- **Adopt:** deterministic hook fixtures and a synthetic read-only onboarding benchmark; neither starts an agent or integrates another repository.
- **No change:** Cursor keeps the existing `start --task` fallback. Its hook configuration is unchanged.
- **No change:** portfolio chatbot/AWS observability remains separate from local coding-agent metrics.

## Official compatibility sources

- [OpenAI hook documentation](https://learn.chatgpt.com/docs/hooks), checked 2026-11-30: `UserPromptSubmit` can add bounded context; `PostModelRequest` reports each model attempt and may include status, error, and token usage; `Interrupt` is a supported event. The portfolio records only non-content metadata and does not store the documented error field.
- [Claude Code hooks reference](https://code.claude.com/docs/en/hooks), checked 2026-11-30: `UserPromptSubmit` receives prompt input and supports `hookSpecificOutput.additionalContext`; `Stop` runs after a normal assistant response and not after user interruption. The portfolio uses Claude only for task context, so its smoke check requires `SessionStart` and `UserPromptSubmit`, not a Claude `Stop` hook.
- [Cursor hooks documentation](https://cursor.com/docs/hooks), checked 2026-11-29 in the preceding report: the repository keeps the supported local `sessionStart` adapter and task-start fallback; this sync adds no Cursor prompt-hook claim.

## Verification and limits

The CI path now runs `scripts/check-agent-hooks.py`, exercises prompt context in an isolated fixture without persisting private input, and checks that the onboarding benchmark detects expected conflicts while preserving the synthetic working tree. Provider smoke checks local JSON configuration and version commands only. These checks cannot prove hooks are enabled or trusted by an installed desktop client, and no live provider session was started.

Sources establish hook event contracts, not universal compatibility across every client version. Recheck when a provider changes its hook schema or the 30-day compatibility signal becomes due; repeat broad ecosystem discovery by 2027-02-27.
