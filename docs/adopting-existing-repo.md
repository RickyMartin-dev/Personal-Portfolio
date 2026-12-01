# Add Project Starter to an existing repository

Use the catch-up workflow before copying files. It discovers the target project's instructions, architecture docs, commands, quality gates, provider harnesses, and Git-hook state without reading secret values, executing project code, or changing the target.

## Update an older Project Starter checkout

This portfolio and Project Starter have unrelated Git histories, so upstream changes arrive as a reviewed file-level sync rather than a pull or merge of upstream history:

```bash
git status --short
git fetch origin develop
git switch -c codex/project-starter-sync origin/develop
git clone https://github.com/RickyMartin-dev/project-starter.git ../project-starter
./scripts/project catchup --target ../project-starter --json
```

Compare the upstream checkout with this repository, port the reviewed script, manifest, scanner, adapter, and fixture changes together, and keep portfolio-specific decisions (AWS, chatbot, RAG, deployment routing, and approval controls) authoritative. Record the upstream revision and Adopt/Defer decisions in a dated `docs/research/YYYY-MM-DD-update-repo.md` note. Then run `./scripts/project check` and `./scripts/project release-check`, and open a pull request to `develop`; never force-push or bypass its required checks.

## Catch up first

Clone Project Starter beside the target and inspect it:

```bash
git clone https://github.com/RickyMartin-dev/project-starter.git project-starter
./project-starter/scripts/project catchup --target ./existing-project --json
```

Then invoke the agent workflow from the Project Starter checkout with access to both repositories:

- Codex: `$project-catchup ./existing-project`
- Claude Code: `/catchup ./existing-project`
- Cursor: `/catchup ./existing-project`
- Other agents: follow `project-starter/prompts/catchup.md`

The workflow reads the target's relevant product, architecture, quality, and agent-harness files, then returns a small evidence-backed project map and a conflict-aware integration plan. The inventory command only prints paths and basic Git/hook state. The agent must inspect the target files before stating what the project does or claiming a command is verified.

## Merge the smallest useful layer

1. Preserve the target's working tree. Review its current Git status before making changes.
2. Keep one shared instruction source. If `AGENTS.md` exists, retain it as the authority and add a small link to the Project Starter workflow; never replace it with the starter's `AGENTS.md`. Keep `CLAUDE.md`, Cursor rules, and other provider files as thin adapters to that shared contract.
3. Add the generic pieces that the target will use: `scripts/project`, selected shared prompts, docs templates/indexes, and the `.agentic/` contract. Merge path collisions instead of copying over them.
4. Install native agent skills and commands only for the providers actually in use. Keep custom provider settings, MCP configuration, executable hooks, CI workflows, and permissions unchanged unless the owner explicitly asked for those changes and the diff is reviewed.
5. Tailor `docs/project-brief.md`, `docs/project-commands.md`, and `docs/architecture.md` to observed target facts. Include exact clean-checkout commands and identify checks that are missing; do not carry over the starter's product claims or commands.
6. Keep the starter's generic templates and indexes. Do not copy its `docs/compactions/`, task plans, friction, lessons, retrospectives, research history, or verification logs into the adopting project's memory.
7. Run `./scripts/project start --task "<first real task>"` after integration. Read `.agent-state/session-context.md`, verify how Git hooks were handled, run `./scripts/project check`, and add or document the application's own checks in its existing CI.

When onboarding explicitly includes provider automation, add the provider's session-start entry alongside its current hooks and point it to `scripts/agent-session-start.sh`. Codex, Claude Code, and local Cursor sessions use the checked-in adapter; retain every existing hook and provider setting. The first session may require the user to review and trust the provider hook. Cursor cloud agents do not run `sessionStart` before the workspace becomes writable, so their shared repository instructions remain the fallback. Without the user's explicit onboarding request, catch-up remains an inventory and plan only.

`./scripts/project start` preserves a configured custom hooks path and active native hooks. If no custom path or active native hook exists, it may set `core.hooksPath` to `.githooks`; inspect that status before adopting. The starter checks validate the starter contract, not the adopting application's behavior.

## What the workflow does not do

Catch-up is not a blind installer. It does not copy files, execute project scripts or hooks, install dependencies, rewrite instructions, edit provider settings, or change CI. An unintegrated repository cannot run Project Starter hooks until an agent completes that one-time integration. The agent can implement a requested integration after it understands the target; conflicts involving authority, permissions, secrets, hooks, MCP, or CI behavior stay reviewable and require the appropriate owner decision.

The inventory is deliberately bounded: nested instruction files are capped at 40, project manifest/task files at 60, and documentation files at 60. In a large monorepo, use the inventory to choose package roots, then run a focused catch-up for each application boundary.

## Optional capabilities

- Codex: `.agents/skills/project-catchup/` → `$project-catchup`.
- Claude Code and Cursor: `/catchup`, routed through their provider command adapters.
- Lavish review pages and annotation service are separate, optional tools; neither is required for catch-up or onboarding.
