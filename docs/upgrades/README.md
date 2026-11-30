# Upgrade system

The upgrade system keeps improvement continuous without making every agent session improvise a roadmap.

## Commands

```bash
./scripts/project suggest-upgrades
./scripts/project suggest-upgrades --json
./scripts/project upgrade improve-memory "Improve project memory recall"
```

Suggestions are deterministic signals from recorded friction, recent failures, unchecked lessons, waiting proposals, stale research, a project-logic review more than 30 days old, or a framework compatibility review more than 30 days old. Those review signals point to their respective shared `update-project-logic` and `update-repo` workflows. The command does not start an agent, call a model, or invent setup work when evidence is absent. Suggestions are not autonomous changes. A proposal must document the problem, scope, expected benefit, evidence commands, rollback, and trust review before promotion.

Use `/update-project-logic` (Claude Code or Cursor) or `$update-project-logic` (Codex) for project learning, agent capability gaps, user feedback, and relevant model practice. Use `/update-repo` or `$update-repo` for coding-agent framework releases, compatibility, and new ecosystem candidates. Both can refresh verified repository-local guidance; global tools, permissions, protected policy, or production behavior stay behind their existing approval boundaries.

## Backlog states

`candidate → researched → proposed → approved → implemented → verified → archived`

Only the project owner or designated reviewer may move a proposal into `approved`. Never treat a generated suggestion as authority to add credentials, network access, broad permissions, or destructive automation.
