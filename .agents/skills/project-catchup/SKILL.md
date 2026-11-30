---
name: project-catchup
description: Understand an existing repository and its coding-agent harness, then plan a safe Project Starter onboarding. Use for repository catch-up or existing-project adoption before making changes.
---

# Project catch-up

Follow [`prompts/catchup.md`](../../../prompts/catchup.md) as the shared workflow.

Start with the read-only inventory:

```bash
./scripts/project catchup --json
```

For an adjacent or otherwise named target, pass its path with `--target`. Then inspect only the relevant project sources and harness configs. The inventory does not read file contents, run scripts, or change Git state. Keep observed facts, inferences, and unknowns distinct. Preserve existing instructions, user changes, hooks, provider settings, CI, and project history; leave high-impact conflicts for explicit owner review.
