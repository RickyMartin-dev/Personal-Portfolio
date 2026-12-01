# Low-friction automation

The default path is intentionally automatic. A user should be able to focus on the product while the active coding agent keeps orientation, local context, verification, and handoff artifacts current.

This document covers repository-local agent workflow. It does not change the portfolio's static GitHub Pages hosting, chatbot Lambda/Bedrock runtime, AWS deployment approval, or RAG resources. Product deployment and cost boundaries remain in [`docs/architecture.md`](architecture.md#delivery-and-monitoring), [`docs/project-commands.md`](project-commands.md), and [`docs/deployment-and-costs.md`](deployment-and-costs.md). Session orientation and deterministic checks add no AWS resources or model calls.

## What happens automatically

When an enabled provider hook starts a session, it automatically runs the generic orientation step through `scripts/agent-session-start.sh`. Codex, Claude Code, and local Cursor share this small helper. It refreshes local state and injects a short reminder to read the shared contract; it makes no network or model calls. Cursor cloud agents do not run `sessionStart` hooks before a writable environment is ready, so their shared rule remains the fallback.

Provider hooks are ordinary project configuration. Review and trust them in the provider when prompted; Project Starter never bypasses that trust boundary. Codex documents project hooks as trusted-project configuration in its [hook reference](https://learn.chatgpt.com/docs/hooks). Claude Code and Cursor use their respective [hook systems](https://code.claude.com/docs/en/hooks) and [hook documentation](https://cursor.com/docs/hooks).

At the start of each substantive task, the agent still runs the task-aware form:

```bash
./scripts/project start --task "the user's request"
```

This command is idempotent and local-only. It:

- detects common language, package, build, test, and source signals without installing anything;
- refreshes `.agent-state/session-context.md`, which is ignored machine-local context;
- installs the repository's project-local Git hooks only when no custom hook path or active native Git hooks exist, and reports the change with an opt-out command (`git config core.hooksPath .git/hooks`);
- runs the quick starter contract check (required files, shell syntax, and whitespace), not the slower security fixture suite;
- surfaces only evidence-backed upgrade signals; it stays quiet when the repo has none;
- searches Git commit subjects and canonical project Markdown for up to five task-related history matches and writes sanitized snippets into local context.

The session hook calls `start --json` without a task because it runs before the new user request is available. The task-aware command above adds relevant history for the current request. If a hook is unavailable or fails, the agent follows `AGENTS.md` and runs this command directly; the hook reports setup problems without blocking the session.

The history search is lexical and deliberately bounded. It does not search raw transcripts, `.agent-state/`, ignored `resources/`, external services, or non-project repositories. Results are historical evidence, not current instructions. The agent reads the generated context before acting. Run `./scripts/project recall "<query>" [--limit 1-10]` for an explicit search.

Codex and Claude Code prompt-submit hooks can add task-specific history and due-review reminders before a model request. They pass the prompt to `./scripts/project orient` through standard input, keep it in memory only, and return at most five matches from 40 Markdown records, 10 skill files, and 50 Git commits. Context is capped at 3,200 characters; no match means no injected context. Cursor does not receive prompt-submit context and continues to use `start --task`.

Codex also records provider-reported model, token fields, request status, turn duration, and basic working-tree cleanliness in ignored `.agent-state/metrics/events.jsonl`. The local log stops growing at 5 MB. It stores no prompt, response, transcript path, filename, or diff content. View it with `./scripts/project metrics`, stop capture with `./scripts/project metrics disable`, resume with `./scripts/project metrics enable`, or erase it with `./scripts/project metrics clear`. These are measurements of local coding-agent sessions; they do not report the public chatbot's AWS usage, compute costs, or token costs, and they send no data to AWS or another service. Prompt context can add a small bounded amount of input to local coding-agent requests; it does not add AWS charges.

At the end of a meaningful session, the agent runs:

```bash
./scripts/project finish --summary "short outcome"
```

This command:

- records a sanitized learning review in the ignored checkpoint and durable snapshot;
- imports validated pending friction records through the same guarded write path; malformed entries and legacy general lessons stay queued for review;
- groups repeated friction into proposals;
- records an explicitly marked `correction` immediately, or a general `lesson` only after two distinct task snapshots and successful verification; general lessons run their enforcing check before recording;
- creates the missing retrospective for the previous calendar month when that month has project records;
- runs the starter and release checks;
- creates an automatic compaction snapshot under `docs/compactions/`;
- updates `docs/state/automatic-handoff.md`;
- records only sanitized, repository-local facts;
- leaves all policy, credential, permission, and external-side-effect decisions reviewable.

Each start also creates `.agent-state/second-brain-checkpoint.md`, an ignored local note for the active task. Keep it current at meaningful milestones so a compaction hook can preserve the latest project context without reading or copying the agent transcript. Explicit standing user corrections use the `correction` marker and may become lessons immediately. General `lesson` records require two distinct existing task snapshots, cited successful verification, and an enforcing check that passes before recording, or a written reason none can be added. Automatic grouping drafts proposals but does not itself curate lessons. No-op is valid.

Automatic snapshots use the checkpoint's `Open work and next action` entry. If it is missing or still a template placeholder, the snapshot points the next agent to review active plans and upgrade suggestions.

`start` is intentionally the fast path. Run `./scripts/project check` for the complete local hardening suite and `./scripts/project release-check` before pushing; `finish` runs both. GitHub Actions also publishes weekly evidence-backed suggestions in the workflow summary.

`./scripts/project provider-smoke` reports installed Codex and Claude versions and validates local hook configuration. It starts no agent and makes no provider API request. `python3 scripts/benchmark-onboarding.py` runs a synthetic, temporary catch-up fixture; it does not onboard or modify another repository.

## Optional shared second brain

Projects may mirror snapshots to a user-selected local vault. This feature is opt-in and disabled when `PROJECT_SNAPSHOT_ARCHIVE_ROOT` is unset. When configured, `finish` copies the generated task snapshot to `raw/project-snapshots/<project>/` and adds a catalog entry to `wiki/index.md` and `wiki/log.md` when those files exist. Other vault layouts receive the snapshot files under the same archive folder and can index them with their own conventions.

Manual task snapshot command:

```bash
PROJECT_SNAPSHOT_ARCHIVE_ROOT="/path/to/your/vault" \
  ./scripts/project archive-snapshot --agent codex --summary "short verified outcome"
```

Codex and Claude Code can also use user-level compaction hooks to capture checkpoints. Configure those hooks in the agent's user settings; do not put a personal vault path in a shared project. Claude's post-compaction hook can archive its supplied compact summary. Codex's compaction item is opaque to hooks, so its pre-compaction hook archives the agent-maintained checkpoint instead.

Archive failures are retried once and reported as warnings. They never fail `finish` or block a compaction; the agent should retry at the next safe point. Snapshots contain summaries and repository facts, not raw agent transcripts.

The generated local context is deliberately ignored so routine orientation does not dirty the worktree. Automatic compaction and handoff records are durable Git artifacts because they are part of the project's second brain.

## Agent adapter behavior

`prompts/autopilot.md` is the shared operating instruction. Codex uses `AGENTS.md`; Claude Code and Cursor expose `/autopilot`. The adapters all point to the same contract so switching tools does not fork the workflow.

The agent should not ask the user to manually maintain routine project-management files. It should do the following automatically:

1. orient and detect the repository;
2. plan only when the task is larger than a trivial change;
3. implement the user's requested work;
4. run the documented project checks plus starter checks;
5. capture a compaction snapshot and handoff;
6. surface only decisions that genuinely require owner authority.

This automation begins after the Project Starter layer has been integrated into a repository. A repository with no starter files or provider adapters cannot run its hooks yet. For that first adoption, clone this starter beside the target, run the read-only `project catchup` inventory, and follow [`docs/adopting-existing-repo.md`](adopting-existing-repo.md). Merge session hooks additively with the target's existing provider configuration; do not replace its hook file. Existing-project discovery stays read-only until the user asks to onboard that named target.

## Project logic refresh

Use the shared workflow when the user asks for a freshness review, the 30-day current-practice signal is due, an important architecture or agent-harness surface changes, or a workflow failure repeats:

- Claude Code: `/update-project-logic`
- Codex: `$update-project-logic`
- Cursor: `/update-project-logic`

When using Claude Code from a linked worktree, verify that the installed version discovers the main checkout's `.claude/skills/`; skill discovery is version-sensitive.

The workflow reconciles verified learning with canonical docs and provider adapters, checks current official model/provider guidance when it is relevant and exposed, audits code/process/security improvements, and records material changes in a dated report. It also compares actual project work with its skills, role cards, and verification coverage to identify project-specific agent capability gaps. During a full interactive review, the agent asks once for an optional recent example where it missed the user's expectations. The review proceeds if the user has none or does not reply; any example is diagnosed first and retained only as a sanitized summary in the existing friction/eval/proposal system. It does not search or store raw transcripts. `suggest-upgrades` emits a due signal when the newest `*-update-project-logic.md` report is more than 30 days old. Local start surfaces it, and the weekly GitHub workflow includes it in its summary. Neither runs an agent or asks questions: they only produce a reminder. The workflow never trains a model or changes global tools, permissions, dependencies, production behavior, or protected policy without a separate authorized decision.

## Framework compatibility refresh

Use `/update-repo` in Claude Code or Cursor, or `$update-repo` in Codex, to check coding-agent framework changes against the actual repo adapters. It uses official provider release notes and relevant standards, discovers new frameworks without a fixed vendor list, records dated sources and adopt/defer/no-change decisions, and updates local adapter checks only when support is verified. It performs one broad ecosystem discovery at least every 90 days when invoked; ordinary monthly reviews focus on observed providers. It does not install/update global clients, change user settings, add services, or expand permissions.

`suggest-upgrades` emits an independent `framework-compatibility-review` signal when the newest `*-update-repo.md` report is more than 30 days old. This and the existing `current-practice-review` signal are deterministic reminders surfaced by task start and the weekly GitHub summary. They make no network requests, model calls, edits, or questions. One report cannot suppress the other review.

## What remains intentionally gated

Automation does not grant an agent hidden credentials, unrestricted network access, production authority, automatic policy promotion, or unbounded specialist spawning. Those actions are high-impact and require explicit project-owner approval. Agents can draft and verify the supporting artifacts automatically.

## Recovery

If an agent forgets the loop, run:

```bash
./scripts/project start
./scripts/project finish --summary "recovered the session workflow"
```

The latest durable resume point is always `docs/state/automatic-handoff.md`, followed by the newest file in `docs/compactions/`.
