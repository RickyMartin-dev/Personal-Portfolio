#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

codex_skill=".agents/skills/update-repo/SKILL.md"
claude_skill=".claude/skills/update-repo/SKILL.md"
codex_evals=".agents/skills/update-repo/evals/prompts.csv"
claude_evals=".claude/skills/update-repo/evals/prompts.csv"
shared_prompt="prompts/update-repo.md"
failures=0

for file in "$codex_skill" "$claude_skill" "$codex_evals" "$claude_evals" "$shared_prompt"; do
  if [[ ! -f "$file" ]]; then
    printf 'update-repo check missing: %s\n' "$file" >&2
    failures=$((failures + 1))
  fi
done

if (( failures == 0 )); then
  if ! cmp -s "$codex_skill" "$claude_skill"; then
    printf 'Codex and Claude update-repo skill adapters have drifted.\n' >&2
    failures=$((failures + 1))
  fi
  if ! cmp -s "$codex_evals" "$claude_evals"; then
    printf 'Codex and Claude update-repo eval prompts have drifted.\n' >&2
    failures=$((failures + 1))
  fi
  if ! grep -q '^name: update-repo$' "$codex_skill" || ! grep -qF 'prompts/update-repo.md' "$codex_skill"; then
    printf 'update-repo skill name or canonical prompt route is missing.\n' >&2
    failures=$((failures + 1))
  fi
  for trigger in '/update-repo' '$update-repo'; do
    if ! grep -qF "$trigger" "$shared_prompt"; then
      printf 'shared update-repo workflow is missing provider trigger: %s\n' "$trigger" >&2
      failures=$((failures + 1))
    fi
  done
  for concept in 'Do not use a fixed vendor list' '90 days' 'eight primary sources' 'official changelog' 'Adopt' 'Defer' 'No change' '30 days old' 'do not browse'; do
    if ! grep -qiF "$concept" "$shared_prompt"; then
      printf 'shared update-repo workflow is missing compatibility/cost contract: %s\n' "$concept" >&2
      failures=$((failures + 1))
    fi
  done
  if grep -nE '<(fill|replace|insert)[^>]*>' "$codex_skill" "$shared_prompt" >/dev/null 2>&1; then
    printf 'update-repo workflow contains an unfinished scaffold placeholder.\n' >&2
    failures=$((failures + 1))
  fi
  eval_rows="$(wc -l < "$codex_evals" | tr -d ' ')"
  if (( eval_rows < 8 )) || ! grep -q '^case_id,should_trigger,prompt,expected_behavior$' "$codex_evals"; then
    printf 'update-repo eval set must contain a header and positive/negative cases.\n' >&2
    failures=$((failures + 1))
  fi
  for case_id in framework_refresh new_framework_discovery adapter_breakage; do
    if ! grep -q "^${case_id},true," "$codex_evals"; then
      printf 'update-repo eval set is missing positive case: %s\n' "$case_id" >&2
      failures=$((failures + 1))
    fi
  done
  for case_id in ordinary_code_task model_comparison global_install marketing_update; do
    if ! grep -q "^${case_id},false," "$codex_evals"; then
      printf 'update-repo eval set is missing bounded negative case: %s\n' "$case_id" >&2
      failures=$((failures + 1))
    fi
  done
fi

if (( failures > 0 )); then
  printf 'update-repo check failed with %s issue(s).\n' "$failures" >&2
  exit 1
fi

printf 'update-repo check passed: Codex, Claude Code, and Cursor route to the shared workflow.\n'
