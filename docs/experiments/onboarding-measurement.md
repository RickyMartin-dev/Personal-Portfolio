# Existing-project onboarding measurement

- Prepared: 2026-11-30
- Status: synthetic inventory measured; real-adopter effort unmeasured

## Safe local fixture

From the Project Starter checkout, run:

```bash
python3 scripts/benchmark-onboarding.py --json
```

The benchmark creates an isolated, temporary project with existing shared instructions, dirty tracked work, an ignored-secret sentinel, Codex/Claude/Cursor settings, CI, and active Git hooks. It records inventory duration, observed conflict surfaces, file hashes and Git state before/after, whether sensitive file contents appeared, and confirms no integration was applied. It deletes only its temporary fixture on exit.

## Real authorized adopter record

Do not use an unrelated repository without its owner's explicit onboarding request. For an authorized test adopter, retain the target unchanged until the owner requests integration and record:

| Measure | Record |
| --- | --- |
| Target type and approximate size |  |
| Starter commit and provider versions |  |
| Pre-existing instructions, hooks, settings, CI and dirty files preserved |  |
| Conflict surfaces identified before changes |  |
| Inventory duration |  |
| Owner review effort (active minutes) |  |
| First verified integrated change (elapsed time, check, owner approval) |  |
| Files changed only after explicit integration request |  |
| Unexpected behavior or rollback required |  |

The synthetic fixture cannot estimate owner review or time to first verified change. Keep those fields blank until a real adopter supplies evidence.

## Current synthetic run

No synthetic run is recorded for this portfolio yet. Run the command above when a local benchmark result is useful; keep the output and limits explicit, and do not treat it as evidence about real adopter effort or time to first verified change.
