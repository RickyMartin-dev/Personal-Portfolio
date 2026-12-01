---
name: update-project-logic
description: Review project-specific agent capability gaps, user feedback, tools, and current AI practice when a freshness review is requested or due.
---

# Update project logic

Follow the shared [`prompts/update-project-logic.md`](../../../prompts/update-project-logic.md) workflow. It is canonical for Codex, Claude Code, and Cursor. Cursor discovers this repo skill from `.agents/skills/` and exposes it for `/` invocation; no separate Cursor command copy is needed. Load the linked research method when needed. Keep this skill as a short provider entrypoint so the shared workflow can evolve without provider copies drifting.
