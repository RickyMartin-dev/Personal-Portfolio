#!/usr/bin/env bash
set -u

provider="${1:-}"
event="${2:-}"
case "$provider:$event" in
  codex:prompt|codex:model|codex:stop|codex:interrupt|claude:prompt) ;;
  *) exit 0 ;;
esac

root_dir="$(git rev-parse --show-toplevel 2>/dev/null)" || exit 0
[[ -f "$root_dir/scripts/agent-hooks.py" ]] || exit 0
command -v python3 >/dev/null 2>&1 || exit 0
exec python3 "$root_dir/scripts/agent-hooks.py" hook "$provider" "$event"
