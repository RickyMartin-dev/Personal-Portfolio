#!/usr/bin/env python3
"""Stamp installed provider versions and validate local hook config, without launching agents."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Any


ROOT = Path(__file__).resolve().parent.parent
VERSION_COMMANDS = {
    "codex": ("codex", "--version"),
    "claude": ("claude", "--version"),
}
HOOK_REQUIREMENTS = {
    ".codex/hooks.json": {"SessionStart", "UserPromptSubmit", "PostModelRequest", "Stop"},
    ".claude/settings.json": {"SessionStart", "UserPromptSubmit"},
    ".cursor/hooks.json": {"sessionStart"},
}


def _safe_version(value: str) -> str:
    value = re.sub(r"[\x00-\x1f\x7f]", " ", value).strip()
    return re.sub(r"[^A-Za-z0-9 .:/_+-]", "?", value)[:160]


def _probe_version(name: str, command: tuple[str, ...]) -> dict[str, Any]:
    executable = shutil.which(command[0])
    if not executable:
        return {"status": "unavailable"}
    try:
        result = subprocess.run(
            [executable, *command[1:]],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
            env={**os.environ, "NO_COLOR": "1"},
        )
    except subprocess.TimeoutExpired:
        return {"status": "timeout"}
    except OSError:
        return {"status": "unavailable"}
    if result.returncode != 0:
        return {"status": "version-command-failed"}
    output = result.stdout.strip().splitlines()
    return {"status": "version-read", "version": _safe_version(output[0]) if output else "version output empty"}


def _hook_config(relative: str, required: set[str]) -> dict[str, Any]:
    path = ROOT / relative
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {"status": "invalid-or-missing"}
    hooks = value.get("hooks", {}) if isinstance(value, dict) else {}
    found = set(hooks) if isinstance(hooks, dict) else set()
    missing = sorted(required - found)
    return {"status": "valid" if not missing else "missing-events", "missingEvents": missing}


def run() -> dict[str, Any]:
    versions = {name: _probe_version(name, command) for name, command in VERSION_COMMANDS.items()}
    hooks = {path: _hook_config(path, events) for path, events in HOOK_REQUIREMENTS.items()}
    try:
        commit = subprocess.run(
            ["git", "-C", str(ROOT), "-c", "core.fsmonitor=false", "--no-optional-locks", "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            timeout=2,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        commit = "unknown"
    return {
        "checkedAt": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        "repositoryCommit": commit,
        "versions": versions,
        "localHookConfig": hooks,
        "cursorCli": "not probed; Cursor documents automatic updates by default, so this command avoids invoking it",
        "liveHookDeliveryObserved": False,
        "skillDiscoveryObserved": False,
        "linkedWorktreeObserved": False,
        "scope": "Version-only commands for Codex and Claude; validates local JSON manifests; starts no agent session and makes no API request.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit machine-readable evidence")
    args = parser.parse_args()
    result = run()
    if args.json:
        print(json.dumps(result, separators=(",", ":")))
    else:
        print(f"Provider runtime smoke at {result['checkedAt']} (commit {result['repositoryCommit']})")
        for provider, probe in result["versions"].items():
            detail = probe.get("version", probe["status"])
            print(f"  {provider}: {detail}")
        for path, status in result["localHookConfig"].items():
            detail = status["status"]
            if status.get("missingEvents"):
                detail += ": missing " + ", ".join(status["missingEvents"])
            print(f"  {path}: {detail}")
        print(f"  Cursor CLI: {result['cursorCli']}")
        print("  Live hook delivery, skill discovery, and linked-worktree client behavior: not exercised.")
        print(result["scope"])
    return 1 if any(item["status"] != "valid" for item in result["localHookConfig"].values()) else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        print("provider smoke could not complete; no event or repository contents were printed", file=sys.stderr)
        raise SystemExit(1)
