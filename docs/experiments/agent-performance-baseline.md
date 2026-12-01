# Agent performance and token baseline

- Prepared: 2026-11-30
- Status: instrumentation ready; matched task run not yet completed
- Scope: measure whether Project Starter changes task outcomes, process, cleanliness, time, or provider-reported token use

## Method

Use 6–10 small, repeatable tasks from one real project. Prepare identical clean snapshots for both conditions: normal project guidance and the same project without the Project Starter guidance being evaluated. Keep provider, model, repository snapshot, task wording, tools, and verification commands fixed. Alternate condition order to reduce order effects. Do not compare different model versions as if the harness caused the difference.

For each task, record:

- accepted outcome: pass, partial, or fail against the project's existing acceptance check;
- process adherence: followed, partial, or missed the shared workflow;
- final worktree cleanliness: clean, dirty, or unknown after the expected changes;
- user rating from 1–5 only when the user volunteers one;
- provider-reported token fields and model request count, including retries;
- wall-clock turn duration.

Use `./scripts/project metrics` to inspect the local Codex observations and `./scripts/project metrics annotate latest --outcome pass|partial|fail --process followed|partial|missed --cleanliness clean|dirty|unknown [--rating 1-5]` for each benchmark task. Keep token categories separate: cached input can overlap total input, so do not add unlike token fields into one purported total. Claude and Cursor do not currently emit token telemetry through this adapter; capture their displayed usage manually only if the provider exposes it without storing a transcript.

## Privacy and limits

Metrics stay in ignored `.agent-state/metrics/`, are capped at 5 MB, and contain no prompts, transcripts, file names, diff contents, or assistant responses. Clear them with `./scripts/project metrics clear`. Disable capture with `./scripts/project metrics disable`. The agent's own process/outcome annotation is not independent evaluation; user ratings and project acceptance checks provide stronger evidence.

No benchmark has been run yet. Instrumentation availability alone does not demonstrate lower token use, faster work, or better results. Do not publish a claimed improvement unless the paired task-level results and limitations are recorded here.

## Run log

| Date | Project/tasks | Provider/model | Outcome difference | Token/time difference | Notes |
| --- | --- | --- | --- | --- | --- |
| — | No matched task set run | — | — | — | Baseline remains open. |
