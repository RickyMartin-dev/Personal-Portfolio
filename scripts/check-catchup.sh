#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
fixture_root="$(mktemp -d "${TMPDIR:-/tmp}/project-catchup.XXXXXX")"
target="$fixture_root/target repo"
trap 'rm -rf "$fixture_root"' EXIT

mkdir -p "$target/src" "$target/tests" "$target/packages/api" "$target/.claude/commands" "$target/.github/workflows" "$target/.githooks"
for ((module = 1; module <= 65; module++)); do
  mkdir -p "$target/packages/module-$module"
  : > "$target/packages/module-$module/package.json"
done
git -C "$target" init -q >/dev/null 2>&1
git -C "$target" config core.hooksPath .githooks
printf '%s\n' '#!/bin/sh' 'exit 27' > "$target/.githooks/pre-commit"
chmod +x "$target/.githooks/pre-commit"
printf '%s\n' '# Existing project instructions' > "$target/AGENTS.md"
printf '%s\n' '# Package instructions' > "$target/packages/api/AGENTS.md"
printf '%s\n' '{"scripts":{"test":"example"}}' > "$target/package.json"
printf '%s\n' 'workflow config' > "$target/.github/workflows/quality.yml"
printf '%s\n' 'SHOULD_NOT_LEAK_PROJECT_CATCHUP_813' > "$target/.env"
before_status="$(git -C "$target" status --porcelain)"

output="$("$ROOT_DIR/scripts/project" catchup --target "$target" --json)"
after_status="$(git -C "$target" status --porcelain)"

for expected in \
  '"readOnly":true' \
  '"mayBeTruncated":{"instructionFiles":false,"projectManifestsAndTaskFiles":true,"projectDocumentation":false}' \
  '"workingTree":"dirty"' \
  '"customHooksPathConfigured":true' \
  '"activeHooksPresent":true' \
  '"instructionFiles":["AGENTS.md","packages/api/AGENTS.md"]' \
  '"agentHarnessSurfaces":[".claude",".githooks"]' \
  '"projectManifestsAndTaskFiles":["package.json"' \
  '"ciAndQualitySurfaces":[".github/workflows"]' \
  '"projectDirectories":["src","packages","tests"]'; do
  if ! grep -qF "$expected" <<<"$output"; then
    printf 'catchup inventory missed expected output: %s\nObserved: %s\n' "$expected" "$output" >&2
    exit 1
  fi
done

manifest_count="$(grep -o 'package.json' <<<"$output" | wc -l | tr -d ' ')"
if [[ "$manifest_count" != 60 ]]; then
  printf 'catchup inventory returned %s project manifests; expected its 60-path cap.\n' "$manifest_count" >&2
  exit 1
fi

if [[ "$output" == *SHOULD_NOT_LEAK_PROJECT_CATCHUP_813* ]]; then
  printf 'catchup inventory exposed file contents.\n' >&2
  exit 1
fi
if [[ "$before_status" != "$after_status" ]]; then
  printf 'catchup inventory changed the target working tree.\n' >&2
  exit 1
fi

control_base="$(cd "$fixture_root" && pwd -P)"
control_target="$control_base/target"$'\001'"control"
mkdir -p "$control_target"
control_output="$("$ROOT_DIR/scripts/project" catchup --target "$control_target" --json)"
clean_control_target="$(printf '%s' "$control_target" | tr '\001' ' ')"
if [[ "$control_output" == *$'\001'* || "$control_output" != *"\"target\":\"$clean_control_target\""* ]]; then
  printf 'catchup JSON did not safely normalize a control character in the target path.\n' >&2
  exit 1
fi

subdirectory_output="$("$ROOT_DIR/scripts/project" catchup --target "$target/packages/api" --json)"
if [[ "$subdirectory_output" != *'"instructionFiles":["AGENTS.md"]'* || "$subdirectory_output" != *'"projectManifestsAndTaskFiles":[]'* ]]; then
  printf 'catchup inventory did not stay scoped to a target subdirectory.\nObserved: %s\n' "$subdirectory_output" >&2
  exit 1
fi

mkdir -p "$fixture_root/external-hooks"
printf '%s\n' '#!/bin/sh' 'exit 28' > "$fixture_root/external-hooks/pre-commit"
chmod +x "$fixture_root/external-hooks/pre-commit"
git -C "$target" config --unset core.hooksPath
mkdir -p "$target/.git/hooks"
printf '%s\n' '#!/bin/sh' 'echo SHOULD_NOT_LEAK_NATIVE_HOOK_BODY' > "$target/.git/hooks/pre-commit"
chmod +x "$target/.git/hooks/pre-commit"
native_hook_output="$("$ROOT_DIR/scripts/project" catchup --target "$target" --json)"
if [[ "$native_hook_output" != *'"activeHooksPresent":true'* || "$native_hook_output" == *SHOULD_NOT_LEAK_NATIVE_HOOK_BODY* ]]; then
  printf 'catchup inventory should detect native Git hooks without reading their contents.\n' >&2
  exit 1
fi

git -C "$target" config core.hooksPath ../external-hooks
external_hook_output="$("$ROOT_DIR/scripts/project" catchup --target "$target" --json)"
if ! grep -qF '"activeHooksPresent":null' <<<"$external_hook_output"; then
  printf 'catchup inventory should leave an out-of-repository hooks path unknown.\n' >&2
  exit 1
fi

if command -v python3 >/dev/null 2>&1; then
  benchmark_output="$(python3 "$ROOT_DIR/scripts/benchmark-onboarding.py" --json)"
  python3 -c 'import json,sys; result=json.load(sys.stdin); assert result["syntheticFixture"] and result["readOnly"] and result["conflictCoverageComplete"] and result["preservedTrackedAndUntrackedState"] and not result["sensitiveContentsLeaked"] and not result["integrationApplied"]' <<<"$benchmark_output" || {
    printf 'synthetic onboarding benchmark did not preserve its target or detect the expected conflicts.\n' >&2
    exit 1
  }
  benchmark_text="$(python3 "$ROOT_DIR/scripts/benchmark-onboarding.py")"
  if [[ "$benchmark_text" != *'Conflict surfaces: 6 ('* || "$benchmark_text" != *'Existing working-tree state preserved: True'* ]]; then
    printf 'synthetic onboarding benchmark human-readable output is incomplete.\n' >&2
    exit 1
  fi
else
  printf 'synthetic onboarding benchmark skipped: Python 3 is optional.\n'
fi

printf 'catchup check passed: inventory is bounded and read-only; synthetic onboarding preserves the target and detects conflicts.\n'
