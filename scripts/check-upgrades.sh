#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

failures=0
for path in docs/upgrades/README.md docs/upgrades/backlog.md docs/templates/upgrade.md; do
  if [[ ! -f "$path" ]]; then
    printf 'upgrade check missing: %s\n' "$path" >&2
    failures=$((failures + 1))
  fi
done

for phrase in 'suggest-upgrades' 'Evidence' 'Rollback' 'trust review'; do
  if ! grep -qiF "$phrase" docs/upgrades/README.md docs/upgrades/backlog.md docs/templates/upgrade.md scripts/project; then
    printf 'upgrade check missing concept: %s\n' "$phrase" >&2
    failures=$((failures + 1))
  fi
done

if grep -RInE 'git[[:space:]]+push[[:space:]]+--force|rm[[:space:]]+-rf[[:space:]]+/' docs/upgrades prompts agents >/dev/null 2>&1; then
  printf 'upgrade check found a high-risk instruction.\n' >&2
  failures=$((failures + 1))
fi

fixture_root="$(mktemp -d "${TMPDIR:-/tmp}/project-upgrade-freshness.XXXXXX")"
trap 'rm -rf "$fixture_root"' EXIT
mkdir -p "$fixture_root/scripts" "$fixture_root/docs/research" "$fixture_root/docs/state/proposals"
cp scripts/project scripts/learning-evidence.sh "$fixture_root/scripts/"
printf '# Friction log\n\n## Log\n' > "$fixture_root/docs/state/friction.md"
today="$(date +%F)"
days_ago() {
  local count="$1"
  date -v-"${count}"d +%F 2>/dev/null || date -d "${count} days ago" +%F
}

no_report_output="$(bash "$fixture_root/scripts/project" suggest-upgrades --json)"
if [[ "$no_report_output" != *'"status":"no-evidence","count":0,"suggestions":[]'* ]]; then
  printf 'upgrade review invented setup work when no prior current-practice review existed.\nObserved: %s\n' "$no_report_output" >&2
  failures=$((failures + 1))
fi

touch "$fixture_root/docs/research/$today-update-project-logic.md"
fresh_output="$(bash "$fixture_root/scripts/project" suggest-upgrades --json)"
if [[ "$fresh_output" == *'"kind":"current-practice-review"'* || "$fresh_output" == *'"kind":"framework-compatibility-review"'* ]]; then
  printf 'upgrade review marked a fresh project-logic report as due.\n' >&2
  failures=$((failures + 1))
fi

touch "$fixture_root/docs/research/$today-update-repo.md"
fresh_framework_output="$(bash "$fixture_root/scripts/project" suggest-upgrades --json)"
if [[ "$fresh_framework_output" == *'"kind":"framework-compatibility-review"'* ]]; then
  printf 'upgrade review marked a fresh framework-compatibility report as due.\n' >&2
  failures=$((failures + 1))
fi

exactly_30_days="$(days_ago 30)"
mv "$fixture_root/docs/research/$today-update-project-logic.md" "$fixture_root/docs/research/$exactly_30_days-update-project-logic.md"
day_30_output="$(bash "$fixture_root/scripts/project" suggest-upgrades --json)"
if [[ "$day_30_output" == *'"kind":"current-practice-review"'* ]]; then
  printf 'upgrade review marked a report exactly 30 days old as overdue.\n' >&2
  failures=$((failures + 1))
fi

overdue_date="$(days_ago 31)"
mv "$fixture_root/docs/research/$exactly_30_days-update-project-logic.md" "$fixture_root/docs/research/$overdue_date-update-project-logic.md"
future_date="$(date -v+1d +%F 2>/dev/null || date -d 'tomorrow' +%F)"
touch "$fixture_root/docs/research/$future_date-update-project-logic.md"
due_output="$(bash "$fixture_root/scripts/project" suggest-upgrades --json)"
if [[ "$due_output" != *'"kind":"current-practice-review"'* || "$due_output" != *'30-day cadence'* || "$due_output" == *'"kind":"framework-compatibility-review"'* ]]; then
  printf 'upgrade review failed to surface an overdue report when a future-dated report is present.\nObserved: %s\n' "$due_output" >&2
  failures=$((failures + 1))
fi

exactly_30_framework_days="$(days_ago 30)"
mv "$fixture_root/docs/research/$today-update-repo.md" "$fixture_root/docs/research/$exactly_30_framework_days-update-repo.md"
day_30_framework_output="$(bash "$fixture_root/scripts/project" suggest-upgrades --json)"
if [[ "$day_30_framework_output" == *'"kind":"framework-compatibility-review"'* || "$day_30_framework_output" != *'"kind":"current-practice-review"'* ]]; then
  printf 'framework-compatibility review did not stay independent at the exact 30-day boundary.\nObserved: %s\n' "$day_30_framework_output" >&2
  failures=$((failures + 1))
fi

overdue_framework_date="$(days_ago 31)"
mv "$fixture_root/docs/research/$exactly_30_framework_days-update-repo.md" "$fixture_root/docs/research/$overdue_framework_date-update-repo.md"
future_framework_date="$(date -v+1d +%F 2>/dev/null || date -d 'tomorrow' +%F)"
touch "$fixture_root/docs/research/$future_framework_date-update-repo.md"
both_due_output="$(bash "$fixture_root/scripts/project" suggest-upgrades --json)"
if [[ "$both_due_output" != *'"kind":"current-practice-review"'* || "$both_due_output" != *'"kind":"framework-compatibility-review"'* ]]; then
  printf 'framework-compatibility review was masked by another review or a future-dated report.\nObserved: %s\n' "$both_due_output" >&2
  failures=$((failures + 1))
fi

if (( failures > 0 )); then
  printf 'upgrade check failed with %s issue(s).\n' "$failures" >&2
  exit 1
fi

printf 'upgrade check passed.\n'
