# Research method and evidence standard

Use this reference for a project-logic refresh. The shared procedure is `prompts/update-project-logic.md`.

## Scope the scan

- Start from the actual project stack, coding-agent providers, installed skills, hook/config surfaces, current research, and last review date.
- Record exact `codex --version`, `claude --version`, and `cursor --version` output when those commands exist. Compare each with the matching official stable release and channel. Treat desktop, CLI, SDK, stable, and preview versions as separate products. Do not infer channel from a version string alone.
- Capture the active model/provider only if the current session or project explicitly exposes it. Compare relevant model or API changes only for models the project uses. If identity or deployment cannot be checked, say it is not exposed; never infer it from a tool name or a provider default.
- Compare the bundled Impeccable skill release and engine version separately. Do not update the bundle as a side effect of a research pass.
- Search for material changes since the last `*-update-project-logic.md` report, then review current official guidance for features already used. The recurring review signal is due 30 days after the newest such report.
- Focus on AI-assisted software engineering: coding-agent releases, model changes that affect this project, instructions/skill formats, evaluations, context and memory, worktrees, hooks, sandboxing, security, and maintenance practice.

## Source order

1. Official product documentation, changelogs, migration guides, model catalogs, and security guidance from the tool or framework owner.
2. Applicable standards, specifications, and primary research papers.
3. Maintainer-authored engineering reports with concrete implementations and evidence.
4. Other reporting only to discover claims; verify each material claim in a primary source.

Open sources before relying on them. Record source title, direct URL, date checked, publication/update date when available, claim, applicable product/version, limitation, and adoption decision. Cross-check breaking or security-sensitive claims against another primary source or the implementation.

## Adoption test

For every proposal, answer:

- Does it solve a verified project problem or advance an accepted goal?
- Is the feature available in the project's provider/version and execution surface?
- What are its context, token, setup, maintenance, security, privacy, migration, and authority costs?
- Can it be tried and verified reversibly with the project's existing checks?

Label the result **Adopt**, **Defer**, or **Reject**, with one concise reason. A newer release, more capable model, popular technique, or vendor claim alone is not evidence of fit. Never silently add a dependency, permission, network capability, production action, model pin, or global configuration. Report version gaps; do not install/update global tools or bundled third-party skills during a freshness pass.

## Durable record and output

- Create or update a dated report under `docs/research/` when evidence materially changes, the recurring refresh is due, or a new adoption decision is made. Use `docs/templates/research.md` and link it from `docs/research/README.md`.
- Use the filename `YYYY-MM-DD-update-project-logic.md` for this workflow's report so the deterministic due signal can find it.
- Record accepted facts in canonical docs and link the report. Keep version-specific claims dated; do not turn “latest” values into evergreen instructions.
- If no material external change applies, report that briefly. Do not manufacture a tool upgrade.

## Evals and real failures

- When a run misses a trigger, skips a check, makes an unsupported update, or receives a user correction, preserve the smallest sanitized reproduction in the existing provider eval files.
- Add a realistic positive case and a nearby negative case for a changed trigger or policy. Keep criteria observable: invocation, expected artifacts, evidence links, approval boundaries, and concise output.
- Do not build a model-eval service or incur model-token cost before repeated evidence shows that local checks and small cases are insufficient.
