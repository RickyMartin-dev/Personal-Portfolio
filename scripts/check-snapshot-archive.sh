#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TEMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/project-snapshot-archive.XXXXXX")"
trap 'rm -rf "$TEMP_DIR"' EXIT

helper="$ROOT_DIR/scripts/archive_snapshot.py"
if ! command -v python3 >/dev/null 2>&1; then
  printf 'snapshot archive checks skipped: Python 3 is needed only for the optional archive feature.\n'
  exit 0
fi
project="$TEMP_DIR/sample-project"
vault="$TEMP_DIR/brain"
mkdir -p "$project/.agent-state" "$vault/wiki"
git -C "$project" init -q
cat > "$vault/wiki/index.md" <<'EOF'
# Index

## Sources

- Example source.

## Syntheses

_(none yet)_
EOF
cat > "$vault/wiki/log.md" <<'EOF'
# Log

Append-only.
EOF
cat > "$project/.agent-state/second-brain-checkpoint.md" <<'EOF'
# Checkpoint

Implemented the requested change and verified the focused path.
EOF

first_event="$TEMP_DIR/codex-precompact.json"
cat > "$first_event" <<EOF
{"session_id":"session-a","turn_id":"turn-a","cwd":"$project","hook_event_name":"PreCompact","trigger":"auto"}
EOF
python3 "$helper" --archive-root "$vault" --agent codex --hook-input < "$first_event" >/dev/null
snapshot_count="$(find "$vault/raw/project-snapshots" -type f -name '*.md' | wc -l | tr -d ' ')"
[[ "$snapshot_count" == 1 ]] || { printf 'Codex pre-compaction snapshot missing.\n' >&2; exit 1; }

post_event="$TEMP_DIR/codex-postcompact.json"
cat > "$post_event" <<EOF
{"session_id":"session-a","turn_id":"turn-a","cwd":"$project","hook_event_name":"PostCompact","trigger":"auto"}
EOF
python3 "$helper" --archive-root "$vault" --agent codex --hook-input < "$post_event" >/dev/null
snapshot_count="$(find "$vault/raw/project-snapshots" -type f -name '*.md' | wc -l | tr -d ' ')"
[[ "$snapshot_count" == 1 ]] || { printf 'Codex retry created a duplicate snapshot.\n' >&2; exit 1; }

claude_event="$TEMP_DIR/claude-postcompact.json"
cat > "$claude_event" <<EOF
{"session_id":"session-b","cwd":"$project","hook_event_name":"PostCompact","trigger":"manual","compact_summary":"Claude retained the project outcome and next safe action."}
EOF
python3 "$helper" --archive-root "$vault" --agent claude --hook-input < "$claude_event" >/dev/null
snapshot_count="$(find "$vault/raw/project-snapshots" -type f -name '*.md' | wc -l | tr -d ' ')"
[[ "$snapshot_count" == 2 ]] || { printf 'Claude compact summary was not archived.\n' >&2; exit 1; }
grep -R -qF 'Claude retained the project outcome' "$vault/raw/project-snapshots"
grep -qF 'Project snapshots' "$vault/wiki/index.md"
grep -qF 'raw/project-snapshots/' "$vault/wiki/index.md"
grep -qF 'snapshot-id:' "$vault/wiki/log.md"

second_claude_event="$TEMP_DIR/claude-second-compact.json"
cat > "$second_claude_event" <<EOF
{"session_id":"session-b","cwd":"$project","hook_event_name":"PostCompact","trigger":"auto","compact_summary":"A later Claude compaction preserved additional decisions."}
EOF
python3 "$helper" --archive-root "$vault" --agent claude --hook-input < "$second_claude_event" >/dev/null
snapshot_count="$(find "$vault/raw/project-snapshots" -type f -name '*.md' | wc -l | tr -d ' ')"
[[ "$snapshot_count" == 3 ]] || { printf 'A later Claude compaction was not archived separately.\n' >&2; exit 1; }

# Checkpoint reads must reject symlinks that escape the adopting project.
saved_checkpoint="$project/.agent-state/checkpoint-saved.md"
external_checkpoint="$TEMP_DIR/external-checkpoint.md"
printf 'external checkpoint sentinel\n' > "$external_checkpoint"
mv "$project/.agent-state/second-brain-checkpoint.md" "$saved_checkpoint"
ln -s "$external_checkpoint" "$project/.agent-state/second-brain-checkpoint.md"
symlink_event="$TEMP_DIR/codex-symlink-checkpoint.json"
cat > "$symlink_event" <<EOF
{"session_id":"session-symlink","turn_id":"turn-symlink","cwd":"$project","hook_event_name":"PreCompact","trigger":"auto"}
EOF
python3 "$helper" --archive-root "$vault" --agent codex --hook-input < "$symlink_event" >/dev/null
if grep -R -qF 'external checkpoint sentinel' "$vault/raw/project-snapshots" || \
   [[ "$(cat "$external_checkpoint")" != 'external checkpoint sentinel' ]]; then
  printf 'snapshot archiver read through an external checkpoint symlink.\n' >&2
  exit 1
fi
rm "$project/.agent-state/second-brain-checkpoint.md"
mv "$saved_checkpoint" "$project/.agent-state/second-brain-checkpoint.md"

# A caller-supplied snapshot file is also an input boundary. Reject symlinks
# through the normal warning path instead of leaking a Python traceback.
snapshot_file_target="$TEMP_DIR/snapshot-file-target.md"
snapshot_file_link="$TEMP_DIR/snapshot-file-link.md"
printf 'snapshot file symlink sentinel\n' > "$snapshot_file_target"
ln -s "$snapshot_file_target" "$snapshot_file_link"
snapshot_file_output="$(python3 "$helper" --archive-root "$vault" --project-dir "$project" --agent codex --kind task --snapshot-file "$snapshot_file_link" 2>&1 || true)"
grep -qF 'snapshot archive warning: Could not read local snapshot:' <<<"$snapshot_file_output" || {
  printf 'snapshot archiver did not route a symlinked input through its warning path.\n' >&2
  exit 1
}
if grep -qF 'Traceback' <<<"$snapshot_file_output" || \
   grep -R -qF 'snapshot file symlink sentinel' "$vault/raw/project-snapshots"; then
  printf 'snapshot archiver exposed an exception or read through a symlinked input.\n' >&2
  exit 1
fi
[[ -f "$project/.agent-state/second-brain-archive-warning.md" ]] || {
  printf 'snapshot input symlink warning marker missing.\n' >&2
  exit 1
}

# Archiving repository facts must not invoke a configured fsmonitor command.
fsmonitor_marker="$TEMP_DIR/fsmonitor-was-run"
fsmonitor_hook="$TEMP_DIR/fsmonitor-hook.sh"
cat > "$fsmonitor_hook" <<EOF
#!/usr/bin/env bash
printf 'executed\n' >> "$fsmonitor_marker"
printf 'token\\0'
EOF
chmod +x "$fsmonitor_hook"
git -C "$project" config --local core.fsmonitor "$fsmonitor_hook"
python3 "$helper" --archive-root "$vault" --project-dir "$project" --agent codex --summary 'fsmonitor archive fixture' >/dev/null
if [[ -e "$fsmonitor_marker" ]]; then
  printf 'snapshot archiver executed a repository-configured fsmonitor command.\n' >&2
  exit 1
fi
git -C "$project" config --local --unset core.fsmonitor

# The configured archive root is also an output boundary; a symlinked root
# must not redirect snapshots, indexes, or logs outside the selected vault.
external_vault="$TEMP_DIR/external-vault"
symlinked_vault="$TEMP_DIR/symlinked-vault"
mkdir -p "$external_vault/wiki"
ln -s "$external_vault" "$symlinked_vault"
if python3 "$helper" --archive-root "$symlinked_vault" --project-dir "$project" --agent codex --summary 'symlinked archive root fixture' >/dev/null 2>&1; then
  printf 'snapshot archiver accepted a symlinked archive root.\n' >&2
  exit 1
fi
if [[ -e "$external_vault/raw" || -e "$external_vault/wiki/log.md" ]]; then
  printf 'snapshot archiver wrote through a symlinked archive root.\n' >&2
  exit 1
fi
redirect_parent="$TEMP_DIR/redirect-target"
redirect_target="$redirect_parent/child"
redirected_vault="$TEMP_DIR/redirect/../redirect-target/vault"
mkdir -p "$redirect_target"
ln -s "$redirect_target" "$TEMP_DIR/redirect"
if python3 "$helper" --archive-root "$redirected_vault" --project-dir "$project" --agent codex --summary 'symlink normalization fixture' >/dev/null 2>&1; then
  printf 'snapshot archiver normalized away a symlinked path component before checking it.\n' >&2
  exit 1
fi
if [[ -e "$redirect_parent/vault/raw" ]]; then
  printf 'snapshot archiver wrote through a symlink hidden before a parent component.\n' >&2
  exit 1
fi

# Hook input is bounded before JSON parsing to keep malformed events from
# consuming unbounded memory in the compaction callback.
oversized_event="$TEMP_DIR/oversized-hook-input.json"
python3 -c 'import sys; sys.stdout.write(" " * 1_000_001)' > "$oversized_event"
oversized_output="$(python3 "$helper" --archive-root "$vault" --project-dir "$project" --agent codex --hook-input < "$oversized_event" 2>&1)"
grep -qF 'hook input exceeds the 1 MB limit' <<<"$oversized_output" || {
  printf 'snapshot archiver did not reject oversized hook input.\n' >&2
  exit 1
}

aws_key="AKIA"'1234567890ABCDEF'
aws_session_key="ASIA"'1234567890ABCDEF'
github_pat='github_pat_'"01234567890123456789"
slack_token='xoxb-'"12345678901234567890"
api_key='sk-'"proj-abcdefghijklmnopqrstuvwxyz1234"
aws_secret='example-aws-secret-value'
aws_session='example-aws-session-value'
json_secret='example-json-secret-value'
colon_secret='example-colon-secret-value'
private_key_kind='PRIVATE KEY'
encrypted_key_kind='ENCRYPTED PRIVATE KEY'
private_key_body='PRIVATE_KEY_BODY_SHOULD_NOT_SURVIVE'
encrypted_key_body='ENCRYPTED_KEY_BODY_SHOULD_NOT_SURVIVE'
secret_bundle="AWS $aws_key $aws_session_key GitHub $github_pat Slack $slack_token API $api_key
AWS_SECRET_ACCESS_KEY=$aws_secret AWS_SESSION_TOKEN=$aws_session
\"client_secret\": \"$json_secret\" api_token: '$colon_secret'
-----BEGIN $private_key_kind-----
$private_key_body
-----END $private_key_kind-----
-----BEGIN $encrypted_key_kind-----
$encrypted_key_body
-----END $encrypted_key_kind-----"
python3 "$helper" --archive-root "$vault" --project-dir "$project" --agent codex --kind task --summary "$secret_bundle" >/dev/null
for secret in "$aws_key" "$aws_session_key" "$github_pat" "$slack_token" "$api_key" "$private_key_body" "$encrypted_key_body" "$aws_secret" "$aws_session" "$json_secret" "$colon_secret"; do
  if grep -R -qF "$secret" "$vault/raw/project-snapshots"; then
    printf 'snapshot secret redaction failed for a supported credential pattern.\n' >&2
    exit 1
  fi
done
control_text="$(printf '\033[31mplain\033[0m\n' | python3 "$ROOT_DIR/scripts/secret_redaction.py")"
if [[ "$control_text" == *$'\033'* || "$control_text" != 'plain' ]]; then
  printf 'snapshot text sanitizer preserved a terminal control character.\n' >&2
  exit 1
fi
slug_text='Fixed the risk-register-and-handoff-refresh flow; see task-session-start-hooks-for-codex; weig''hs_hook_timeout_against_helper'
if [[ "$(printf '%s' "$slug_text" | python3 "$ROOT_DIR/scripts/secret_redaction.py")" != "$slug_text" ]]; then
  printf 'snapshot text sanitizer redacted ordinary kebab-case text.\n' >&2
  exit 1
fi
separated_tokens="key=$api_key url_$github_pat \"$slack_token\" id_$aws_key path/$aws_session_key"
separated_output="$(printf '%s' "$separated_tokens" | python3 "$ROOT_DIR/scripts/secret_redaction.py")"
if [[ "$separated_output" == *"$api_key"* || "$separated_output" == *"$github_pat"* || "$separated_output" == *"$slack_token"* || "$separated_output" == *"$aws_key"* || "$separated_output" == *"$aws_session_key"* ]]; then
  printf 'snapshot text sanitizer missed a credential after a separator.\n' >&2
  exit 1
fi
oversized_vault="$TEMP_DIR/oversized-brain"
python3 - "$helper" "$oversized_vault" "$project" <<'PY'
import subprocess
import sys

helper, archive_root, project = sys.argv[1:]
subprocess.run(
    [sys.executable, helper, "--archive-root", archive_root, "--project-dir", project,
     "--agent", "codex", "--kind", "task", "--summary", "z" * 70_000],
    stdout=subprocess.DEVNULL,
    check=True,
    timeout=5,
)
PY
oversized_note="$(find "$oversized_vault/raw/project-snapshots" -type f -name '*.md' | head -n 1)"
if [[ -z "$oversized_note" ]] || (( $(wc -c < "$oversized_note") > 70000 )) || \
   ! grep -qF 'Snapshot truncated at 64,000 characters.' "$oversized_note"; then
  printf 'snapshot archive did not bound an oversized summary.\n' >&2
  exit 1
fi
grep -R -qF '[REDACTED-AWS-KEY]' "$vault/raw/project-snapshots"
grep -R -qF '[REDACTED-AWS-SESSION-KEY]' "$vault/raw/project-snapshots"
grep -R -qF '[REDACTED-SLACK-TOKEN]' "$vault/raw/project-snapshots"
grep -R -qF '[REDACTED-PRIVATE-KEY]' "$vault/raw/project-snapshots"

broken_archive="$TEMP_DIR/not-a-vault"
printf 'file blocks vault directory creation\n' > "$broken_archive"
failure_output="$(python3 "$helper" --archive-root "$broken_archive" --agent codex --hook-input < "$first_event" 2>&1)"
grep -qF 'snapshot archive warning:' <<<"$failure_output"
grep -qF 'Continue working' <<<"$failure_output"
[[ -f "$project/.agent-state/second-brain-archive-warning.md" ]] || { printf 'Archive failure warning marker missing.\n' >&2; exit 1; }
external_warning="$TEMP_DIR/external-warning.md"
warning_saved="$TEMP_DIR/archive-warning-saved.md"
printf 'external warning sentinel\n' > "$external_warning"
mv "$project/.agent-state/second-brain-archive-warning.md" "$warning_saved"
ln -s "$external_warning" "$project/.agent-state/second-brain-archive-warning.md"
failure_event="$TEMP_DIR/codex-failure-symlink.json"
cat > "$failure_event" <<EOF
{"session_id":"session-failed-symlink","turn_id":"turn-failed-symlink","cwd":"$project","hook_event_name":"PreCompact","trigger":"auto"}
EOF
python3 "$helper" --archive-root "$broken_archive" --agent codex --hook-input < "$failure_event" >/dev/null 2>&1
if [[ "$(cat "$external_warning")" != 'external warning sentinel' || ! -L "$project/.agent-state/second-brain-archive-warning.md" ]]; then
  printf 'snapshot archiver wrote through a symlinked warning marker.\n' >&2
  exit 1
fi
python3 "$helper" --archive-root "$vault" --project-dir "$project" --agent codex --summary 'successful archive warning marker symlink fixture' >/dev/null
if [[ "$(cat "$external_warning")" != 'external warning sentinel' || ! -L "$project/.agent-state/second-brain-archive-warning.md" ]]; then
  printf 'snapshot archiver removed or changed a warning marker through a symlinked state directory.\n' >&2
  exit 1
fi
rm "$project/.agent-state/second-brain-archive-warning.md"
mv "$warning_saved" "$project/.agent-state/second-brain-archive-warning.md"

unset PROJECT_SNAPSHOT_ARCHIVE_ROOT || true
disabled_output="$("$ROOT_DIR/scripts/project" archive-snapshot --summary 'not archived by default')"
grep -qF 'disabled' <<<"$disabled_output"

printf 'snapshot archive checks passed.\n'
