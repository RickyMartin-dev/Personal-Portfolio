---
name: update-repo
description: Review coding-agent framework updates and repository compatibility. Use when provider tools, coding agents, frameworks, agent skills, hooks, or repository harness support may need a current check.
---

# Update repo

Follow the shared [`prompts/update-repo.md`](../../../prompts/update-repo.md) workflow. It is canonical for Codex, Claude Code, and Cursor. Cursor discovers this skill from `.agents/skills/` and supports `/` invocation; Codex can invoke `$update-repo`. Keep this provider entrypoint short so all clients use the same current, evidence-based process.
