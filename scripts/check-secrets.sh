#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

failures=0

credential_patterns=(
  'BEGIN (RSA|OPENSSH|EC|PGP) PRIVATE KEY|BEGIN (ENCRYPTED )?PRIVATE KEY'
  'AKIA[0-9A-Z]{16}'
  'ASIA[0-9A-Z]{16}'
  'gh[pousr]_[A-Za-z0-9_]{20,}'
  'github_pat_[A-Za-z0-9_]{20,}'
  'xox[baprs]-[A-Za-z0-9-]{20,}'
  'sk-[A-Za-z0-9]{20,}'
  'sk-proj-[A-Za-z0-9_-]{20,}'
)

# Reviewed allowlist of gitignored paths (downloaded binaries or the Hermes
# reference checkout) that are skipped. A listed path is skipped only when Git
# confirms it is ignored and untracked. `safe-name:` entries suppress only a
# sensitive-filename warning; the file contents remain part of the scan.
allowlist_file=".agentic/secret-scan-ignore"
resource_checkout="resources/hermes-agent"
allowlist_globs=()
safe_name_paths=()
skip_tree_paths=()
if [[ -f "$allowlist_file" ]]; then
  while IFS= read -r line || [[ -n "$line" ]]; do
    line="${line%%#*}"
    line="${line#"${line%%[![:space:]]*}"}"
    line="${line%"${line##*[![:space:]]}"}"
    if [[ "$line" == safe-name:* ]]; then
      safe_path="${line#safe-name:}"
      safe_path="${safe_path#./}"
      [[ -n "$safe_path" ]] && safe_name_paths+=("$safe_path")
    elif [[ "$line" == skip-tree:* ]]; then
      safe_path="${line#skip-tree:}"
      safe_path="${safe_path#./}"
      [[ -n "$safe_path" ]] && skip_tree_paths+=("$safe_path")
    elif [[ -n "$line" ]]; then
      allowlist_globs+=("$line")
    fi
  done < "$allowlist_file"
fi

verified_skip_trees=()
if (( ${#skip_tree_paths[@]} > 0 )); then
  for skip_tree in "${skip_tree_paths[@]}"; do
    [[ -d "$skip_tree" && ! -L "$skip_tree" ]] || continue
    if git rev-parse --show-toplevel >/dev/null 2>&1 && \
       git check-ignore -q -- "$skip_tree" && \
       [[ -z "$(git ls-files --cached -- "$skip_tree")" ]]; then
      verified_skip_trees+=("$skip_tree")
    else
      printf 'secret scan skip-tree violation: %s must be an ignored, untracked directory.\n' "$skip_tree" >&2
      failures=$((failures + 1))
    fi
  done
fi

is_in_verified_skip_tree() {
  local candidate="${1#./}" skip_tree
  (( ${#verified_skip_trees[@]} > 0 )) || return 1
  for skip_tree in "${verified_skip_trees[@]}"; do
    if [[ "$candidate" == "$skip_tree" || "$candidate" == "$skip_tree"/* ]]; then
      return 0
    fi
  done
  return 1
}

is_allowlisted() {
  local candidate="$1" glob
  if (( ${#allowlist_globs[@]} == 0 )) || [[ "$candidate" == "$resource_checkout" ]]; then
    return 1
  fi
  for glob in "${allowlist_globs[@]}"; do
    # shellcheck disable=SC2053
    if [[ "$candidate" == $glob ]]; then
      return 0
    fi
  done
  return 1
}

# The ignored Hermes checkout is a nested Git repository, so the filename scan
# below must prune it explicitly. Skip it only when it is a real directory, the
# allowlist matches, and the parent repository confirms it is ignored and untracked.
skip_resource_checkout=false
if [[ -d "$resource_checkout" && ! -L "$resource_checkout" ]] && \
   is_allowlisted "$resource_checkout/"; then
  if ! git rev-parse --show-toplevel >/dev/null 2>&1 || \
     ! git check-ignore --no-index -q -- "$resource_checkout" || \
     git ls-files --error-unmatch -- "$resource_checkout" >/dev/null 2>&1; then
    printf 'secret scan allowlist violation: %s matches %s but is tracked or not gitignored; allowlisted paths must be gitignored.\n' "$resource_checkout" "$allowlist_file" >&2
    failures=$((failures + 1))
  else
    skip_resource_checkout=true
  fi
fi

find_sensitive_names() {
  local prune_args=( -path './.git' -prune -o -path './.agent-state' -prune -o ) skip_tree
  [[ "$skip_resource_checkout" != true ]] || prune_args+=( -path "./$resource_checkout" -prune -o )
  if (( ${#verified_skip_trees[@]} > 0 )); then
    for skip_tree in "${verified_skip_trees[@]}"; do
      prune_args+=( -path "./$skip_tree" -prune -o )
    done
  fi
  if (( ${#prune_args[@]} > 0 )); then
    find . "${prune_args[@]}" \( -type f -o -type l \) ! -path './.git/*' ! -path './scripts/check-secrets.sh' ! -path './scripts/secret_redaction.py' ! -path './.agentic/secret-scan-ignore' \( \
      -name '.env' -o \( -name '.env.*' ! -name '.env.example' \) -o -name '*.pem' -o -name '*.key' -o \
      -iname '*credentials*' -o -iname '*secret*' \
    \) "$@"
  else
    find . \( -type f -o -type l \) ! -path './.git/*' ! -path './scripts/check-secrets.sh' ! -path './scripts/secret_redaction.py' ! -path './.agentic/secret-scan-ignore' \( \
      -name '.env' -o \( -name '.env.*' ! -name '.env.example' \) -o -name '*.pem' -o -name '*.key' -o \
      -iname '*credentials*' -o -iname '*secret*' \
    \) "$@"
  fi
}

is_verified_safe_name() {
  local candidate="${1#./}" safe_path
  (( ${#safe_name_paths[@]} > 0 )) || return 1
  for safe_path in "${safe_name_paths[@]}"; do
    if [[ "$candidate" == "$safe_path" ]]; then
      if git rev-parse --show-toplevel >/dev/null 2>&1 && \
         git check-ignore -q -- "$candidate" && \
         ! git ls-files --cached --error-unmatch -- "$candidate" >/dev/null 2>&1; then
        return 0
      fi
      printf 'secret scan safe-name violation: %s must be ignored and untracked before its filename can be exempted.\n' "$candidate" >&2
      failures=$((failures + 1))
      return 1
    fi
  done
  return 1
}

is_verified_allowlisted_file() {
  local candidate="${1#./}"
  if ! is_allowlisted "$candidate"; then
    return 1
  fi
  if git rev-parse --show-toplevel >/dev/null 2>&1 && \
     git check-ignore -q -- "$candidate" && \
     ! git ls-files --cached --error-unmatch -- "$candidate" >/dev/null 2>&1; then
    return 0
  fi
  printf 'secret scan allowlist violation: %s matches %s but is tracked or not gitignored; allowlisted paths must be gitignored.\n' "$candidate" "$allowlist_file" >&2
  failures=$((failures + 1))
  return 1
}

find_scan_files() {
  local prune_args=( -path './.git' -prune -o -path './.agent-state' -prune -o ) skip_tree
  [[ "$skip_resource_checkout" != true ]] || prune_args+=( -path "./$resource_checkout" -prune -o )
  if (( ${#verified_skip_trees[@]} > 0 )); then
    for skip_tree in "${verified_skip_trees[@]}"; do
      prune_args+=( -path "./$skip_tree" -prune -o )
    done
  fi
  if (( ${#prune_args[@]} > 0 )); then
    find . "${prune_args[@]}" \( -type f -o -type l \) ! -path './.git/*' -print0
  else
    find . \( -type f -o -type l \) ! -path './.git/*' -print0
  fi
}

	sensitive_names=()
while IFS= read -r -d '' sensitive_file; do
  if is_in_verified_skip_tree "$sensitive_file"; then
    continue
  fi
  if is_verified_safe_name "$sensitive_file"; then
    continue
  fi
  if is_verified_allowlisted_file "$sensitive_file"; then
    continue
  fi
  sensitive_names+=("$sensitive_file")
done < <(find_sensitive_names -print0)

if (( ${#sensitive_names[@]} > 0 )); then
  printf 'sensitive-looking file found; remove it or add a reviewed safe example: ' >&2
  printf '%s\n' "${sensitive_names[@]}" >&2
  failures=$((failures + 1))
fi

scan_files=()
while IFS= read -r -d '' file; do
  relative_file="${file#./}"
  case "$relative_file" in
    scripts/check-secrets.sh|.git/*|.agent-state/*|node_modules/*|dist/*|build/*|coverage/*)
      continue
      ;;
    .codex/*)
      # Scan committed Codex configuration because it is repository policy.
      # Keep untracked and ignored local state private.
      if ! git rev-parse --show-toplevel >/dev/null 2>&1 || \
         ! git ls-files --cached --error-unmatch -- "$relative_file" >/dev/null 2>&1; then
        continue
      fi
      scan_files+=("$relative_file")
      ;;
    *)
      if is_in_verified_skip_tree "$relative_file"; then
        continue
      fi
      if is_allowlisted "$relative_file"; then
        if git check-ignore -q -- "$relative_file" && \
           ! git ls-files --cached --error-unmatch -- "$relative_file" >/dev/null 2>&1; then
          continue
        fi
        printf 'secret scan allowlist violation: %s matches %s but is tracked or not gitignored; allowlisted paths must be gitignored.\n' "$relative_file" "$allowlist_file" >&2
        failures=$((failures + 1))
      fi
      scan_files+=("$relative_file")
      ;;
  esac
done < <(find_scan_files)

combined_pattern=''
if (( ${#credential_patterns[@]} > 0 )); then
  for pattern in "${credential_patterns[@]}"; do
    [[ -z "$combined_pattern" ]] || combined_pattern+='|'
    combined_pattern+="($pattern)"
  done
fi

if (( ${#scan_files[@]} > 0 )); then
  for file in "${scan_files[@]}"; do
    if { [[ -L "$file" ]] && readlink "$file" | grep -aE "$combined_pattern" >/dev/null 2>&1; } || \
       { [[ ! -L "$file" ]] && grep -aE "$combined_pattern" "$file" >/dev/null 2>&1; }; then
      printf 'possible credential material matched in %s.\n' "$file" >&2
      failures=$((failures + 1))
    fi
  done
fi

if (( failures > 0 )); then
  printf 'secret check failed with %s issue(s).\n' "$failures" >&2
  exit 1
fi

printf 'secret check passed.\n'
