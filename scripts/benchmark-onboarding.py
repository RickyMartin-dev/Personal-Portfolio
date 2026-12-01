#!/usr/bin/env python3
"""Measure read-only catch-up against a synthetic, non-empty adopter repo."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
from typing import Any


ROOT = Path(__file__).resolve().parent.parent
SENSITIVE_SENTINEL = "ONBOARDING_FIXTURE_SECRET_MUST_NOT_LEAK_9284"


def write_fixture(target: Path) -> list[Path]:
    files: dict[str, str] = {
        "AGENTS.md": "# Existing agent contract\nKeep the current product workflow.\n",
        "README.md": "# Existing project\nFixture application.\n",
        "package.json": '{"scripts":{"test":"node test.js"}}\n',
        "src/main.js": "export const value = 1;\n",
        "test.js": "if (1 + 1 !== 2) process.exit(1);\n",
        "docs/architecture.md": "# Existing architecture\nFixture source map.\n",
        ".claude/settings.json": '{"hooks":{"SessionStart":[{"hooks":[{"type":"command","command":"./existing-claude-hook.sh"}]}]}}\n',
        ".cursor/hooks.json": '{"version":1,"hooks":{"sessionStart":[{"command":"./existing-cursor-hook.sh"}]}}\n',
        ".codex/hooks.json": '{"hooks":{"Stop":[{"hooks":[{"type":"command","command":"./existing-codex-hook.sh"}]}]}}\n',
        ".github/workflows/quality.yml": "name: quality\non: [push]\njobs: {}\n",
        ".githooks/pre-commit": "#!/bin/sh\nexit 0\n",
        ".env": f"TOKEN={SENSITIVE_SENTINEL}\n",
    }
    created: list[Path] = []
    for relative, content in files.items():
        path = target / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        created.append(path)
    (target / ".githooks/pre-commit").chmod(0o755)
    subprocess.run(["git", "-C", str(target), "init", "-q"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(target), "config", "user.email", "fixture@example.invalid"], check=True)
    subprocess.run(["git", "-C", str(target), "config", "user.name", "onboarding fixture"], check=True)
    subprocess.run(["git", "-C", str(target), "config", "core.hooksPath", ".githooks"], check=True)
    subprocess.run(["git", "-C", str(target), "add", "AGENTS.md", "README.md", "package.json", "src", "test.js", "docs", ".claude", ".cursor", ".codex", ".github", ".githooks"], check=True)
    subprocess.run(["git", "-C", str(target), "commit", "-qm", "fixture baseline"], check=True)
    (target / "src/main.js").write_text("export const value = 2; // existing uncommitted work\n", encoding="utf-8")
    return created


def file_digests(files: list[Path]) -> dict[str, str]:
    result: dict[str, str] = {}
    for path in files:
        data = path.read_bytes()
        result[path.as_posix()] = hashlib.sha256(data).hexdigest()
    return result


def git_status(target: Path) -> str:
    result = subprocess.run(
        ["git", "-C", str(target), "-c", "core.fsmonitor=false", "--no-optional-locks", "status", "--porcelain"],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def run() -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="projectstarter-onboarding-") as temporary:
        target = Path(temporary) / "existing project"
        target.mkdir()
        files = write_fixture(target)
        before_status = git_status(target)
        before_digests = file_digests(files)
        started = time.perf_counter()
        result = subprocess.run(
            [str(ROOT / "scripts" / "project"), "catchup", "--target", str(target), "--json"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=15,
            check=True,
        )
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        inventory = json.loads(result.stdout)
        after_status = git_status(target)
        after_digests = file_digests(files)
        expected_conflicts = [
            "AGENTS.md",
            ".claude/settings.json",
            ".cursor/hooks.json",
            ".codex/hooks.json",
            ".github/workflows/quality.yml",
            ".githooks",
        ]
        harness = set(inventory.get("agentHarnessSurfaces", []))
        observed_conflicts = []
        if "AGENTS.md" in inventory.get("instructionFiles", []):
            observed_conflicts.append("AGENTS.md")
        observed_conflicts.extend(
            item for item in (".claude/settings.json", ".cursor/hooks.json", ".codex/hooks.json")
            if item in harness
        )
        if ".github/workflows" in inventory.get("ciAndQualitySurfaces", []):
            observed_conflicts.append(".github/workflows/quality.yml")
        git_inventory = inventory.get("git", {})
        if ".githooks" in harness and git_inventory.get("activeHooksPresent") is True:
            observed_conflicts.append(".githooks")
        conflict_coverage = all(item in observed_conflicts for item in expected_conflicts)
        return {
            "syntheticFixture": True,
            "readOnly": inventory.get("readOnly") is True,
            "inventoryMs": elapsed_ms,
            "expectedConflictSurfaces": expected_conflicts,
            "observedConflictSurfaces": observed_conflicts,
            "conflictCoverageComplete": conflict_coverage,
            "preservedTrackedAndUntrackedState": before_status == after_status and before_digests == after_digests,
            "workingTreeBefore": "dirty" if before_status else "clean",
            "workingTreeAfter": "dirty" if after_status else "clean",
            "instructionFiles": len(inventory.get("instructionFiles", [])),
            "agentHarnessSurfaces": inventory.get("agentHarnessSurfaces", []),
            "qualitySurfaces": inventory.get("ciAndQualitySurfaces", []),
            "sensitiveContentsLeaked": SENSITIVE_SENTINEL in result.stdout,
            "integrationApplied": False,
            "firstVerifiedChangeMs": None,
            "ownerReviewEffort": "not measured by a synthetic, no-human fixture",
        }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit the result as JSON")
    args = parser.parse_args()
    result = run()
    if args.json:
        print(json.dumps(result, separators=(",", ":")))
    else:
        print(f"Synthetic catch-up inventory: {result['inventoryMs']} ms")
        conflicts = result["observedConflictSurfaces"]
        print(f"Conflict surfaces: {len(conflicts)} ({', '.join(conflicts)})")
        print(f"Existing working-tree state preserved: {result['preservedTrackedAndUntrackedState']}")
        print(f"Sensitive contents leaked: {result['sensitiveContentsLeaked']}")
        print("Integration and owner review were not simulated; the target remains read-only.")
    if not result["readOnly"] or not result["conflictCoverageComplete"] or not result["preservedTrackedAndUntrackedState"] or result["sensitiveContentsLeaked"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
