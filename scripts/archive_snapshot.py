#!/usr/bin/env python3
"""Archive concise project snapshots into a local second-brain vault.

This helper uses only the Python standard library. It never reads an agent
transcript. Codex pre-compaction hooks archive the agent-maintained checkpoint;
Claude post-compaction hooks pass the compact summary directly.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time
from typing import Any

from secret_redaction import safe_text


MAX_SNAPSHOT_CHARS = 64_000
MAX_HOOK_INPUT_BYTES = 1_000_000
CHECKPOINT_RELATIVE_PATH = pathlib.Path(".agent-state/second-brain-checkpoint.md")


class ArchiveError(RuntimeError):
    pass


def utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def one_line(value: Any, limit: int = 160) -> str:
    return re.sub(r"\s+", " ", safe_text(value)).strip()[:limit]


def safe_slug(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug[:64] or "project"


def run_git(project_dir: pathlib.Path, *args: str, default: str = "") -> str:
    try:
        result = subprocess.run(
            ["git", "-C", str(project_dir), *args],
            check=False,
            capture_output=True,
            text=True,
            timeout=3,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        pass
    return default


def project_identity(project_dir: pathlib.Path) -> tuple[pathlib.Path, str, str]:
    resolved = project_dir.expanduser().resolve()
    git_root = run_git(resolved, "rev-parse", "--show-toplevel")
    root = pathlib.Path(git_root).resolve() if git_root else resolved
    label = root.name or "project"
    digest = hashlib.sha256(str(root).encode("utf-8")).hexdigest()[:8]
    return root, label, f"{safe_slug(label)}-{digest}"


def repository_facts(project_dir: pathlib.Path) -> tuple[str, str, str]:
    branch = run_git(project_dir, "branch", "--show-current", default="not-a-git-checkout")
    commit = run_git(project_dir, "rev-parse", "--short", "HEAD", default="no-commit")
    status = run_git(
        project_dir,
        "-c", "core.fsmonitor=false", "--no-optional-locks",
        "status", "--short", "--branch", default="not available",
    )
    return branch, commit, status[:12_000]


def reject_symlink_components(path: pathlib.Path) -> None:
    """Reject symlinks in an output path before reading or writing through it."""
    absolute = path.expanduser()
    if not absolute.is_absolute():
        absolute = pathlib.Path.cwd() / absolute
    # macOS exposes temporary storage through conventional /tmp and /var
    # symlinks. Normalize only those system aliases so checks still reject
    # symlinks selected inside a project or archive path.
    for alias in (pathlib.Path("/tmp"), pathlib.Path("/var")):
        if alias.is_symlink() and (absolute == alias or alias in absolute.parents):
            absolute = pathlib.Path(os.path.realpath(alias)) / absolute.relative_to(alias)
    current = pathlib.Path(absolute.anchor)
    for part in absolute.parts[1:]:
        if part in ("", "."):
            continue
        if part == "..":
            current = current.parent
            continue
        current = current / part
        if current.is_symlink():
            raise ArchiveError(f"Refusing symlinked archive path: {current}")


def read_checkpoint(project_dir: pathlib.Path) -> str:
    project_root = project_dir.expanduser().resolve()
    for relative_path in (CHECKPOINT_RELATIVE_PATH, pathlib.Path("docs/state/current-task.md")):
        try:
            candidate = project_root / relative_path
            reject_symlink_components(candidate)
            resolved = candidate.resolve(strict=True)
            resolved.relative_to(project_root)
            if not resolved.is_file():
                continue
            content = resolved.read_text(encoding="utf-8").strip()
            if content:
                return content
        except (OSError, ValueError, ArchiveError):
            continue
    return ""


def event_snapshot(agent: str, event: dict[str, Any], project_arg: str | None) -> tuple[pathlib.Path, str, str, str, str]:
    cwd = project_arg or event.get("cwd") or os.getcwd()
    project_dir = pathlib.Path(str(cwd)).expanduser().resolve()
    trigger = safe_text(event.get("trigger") or "unspecified")[:80]
    hook_event = safe_text(event.get("hook_event_name") or "compaction")[:80]
    if agent == "claude" and hook_event == "PostCompact":
        summary = safe_text(event.get("compact_summary"))
    else:
        summary = safe_text(read_checkpoint(project_dir))
    if not summary:
        summary = safe_text(read_checkpoint(project_dir))
    if not summary:
        summary = (
            "No agent-maintained checkpoint was available at this compaction boundary. "
            "This entry records the project state; the agent should retry with a concise task snapshot when it resumes."
        )
    summary_hash = hashlib.sha256(summary.encode("utf-8")).hexdigest()[:12]
    event_material = "|".join(
        [str(event.get(key) or "") for key in ("session_id", "turn_id", "trigger")] + [summary_hash]
    )
    event_id = hashlib.sha256(f"{agent}|{event_material}".encode("utf-8")).hexdigest()[:12]
    return project_dir, summary, hook_event, trigger, event_id


def make_snapshot(
    *,
    project_dir: pathlib.Path,
    agent: str,
    kind: str,
    trigger: str,
    event_id: str,
    summary: str,
) -> tuple[pathlib.Path, str, str, str, str]:
    root, label, project_slug = project_identity(project_dir)
    branch, commit, status = repository_facts(root)
    captured = utc_now()
    stamp = captured.strftime("%Y-%m-%dT%H%M%SZ")
    event_suffix = f"-{event_id}" if event_id else ""
    base_name = f"{stamp}-{safe_slug(agent)}-{safe_slug(kind)}{event_suffix}"
    summary_heading = "Agent checkpoint" if kind == "compaction" and agent == "codex" else "Snapshot"
    root_display = str(root).replace("`", "\\`").replace("\n", " ").replace("\r", " ")
    content = (
        f"# Project snapshot: {one_line(label)} ({one_line(kind, 40)})\n\n"
        f"- Captured: {captured.isoformat(timespec='seconds')}\n"
        f"- Project path: `{root_display}`\n"
        f"- Agent: {one_line(agent, 40)}\n"
        f"- Capture: {one_line(kind, 40)}\n"
        f"- Trigger: {one_line(trigger, 80) or 'unspecified'}\n"
        f"- Branch: `{safe_text(branch)}`\n"
        f"- Commit: `{safe_text(commit)}`\n"
        f"- Snapshot ID: `{event_id or hashlib.sha256((str(root) + stamp + agent + kind).encode()).hexdigest()[:12]}`\n\n"
        f"## {summary_heading}\n\n{safe_text(summary) or '_No summary supplied._'}\n\n"
        f"## Repository state\n\n```text\n{safe_text(status) or 'not available'}\n```\n"
    )
    return root, label, project_slug, base_name + ".md", content


def write_new_snapshot(folder: pathlib.Path, filename: str, content: str, event_id: str) -> pathlib.Path:
    reject_symlink_components(folder)
    folder.mkdir(parents=True, exist_ok=True)
    reject_symlink_components(folder)
    if event_id:
        for existing in folder.glob(f"*-{event_id}.md"):
            reject_symlink_components(existing)
            if not existing.is_file():
                raise ArchiveError(f"Refusing non-file project snapshot: {existing}")
            return existing
    candidate = folder / filename
    suffix = 1
    while True:
        try:
            reject_symlink_components(candidate)
            with candidate.open("x", encoding="utf-8") as stream:
                stream.write(content)
            return candidate
        except FileExistsError:
            candidate = folder / f"{pathlib.Path(filename).stem}-{suffix}.md"
            suffix += 1


def insert_index_entry(index_path: pathlib.Path, relative_path: str, label: str, kind: str, date: str) -> None:
    reject_symlink_components(index_path)
    if not index_path.exists():
        return
    current = index_path.read_text(encoding="utf-8")
    if relative_path in current:
        return
    escaped_label = one_line(label).replace("\\", "\\\\").replace("]", "\\]")
    entry = f"- [{escaped_label} — {one_line(kind, 40)} — {date}]({relative_path}) — project snapshot ({date})"
    lines = current.splitlines()
    heading = "## Project snapshots"
    heading_idx = next((i for i, line in enumerate(lines) if line.strip().lower() == heading.lower()), None)
    if heading_idx is None:
        suffix = "\n" if current.endswith("\n") else "\n\n"
        updated = current + suffix + heading + "\n\n" + entry + "\n"
    else:
        next_heading = next((i for i in range(heading_idx + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
        lines.insert(next_heading, entry)
        updated = "\n".join(lines).rstrip() + "\n"
    atomic_write(index_path, updated)


def atomic_write(path: pathlib.Path, content: str) -> None:
    reject_symlink_components(path.parent)
    path.parent.mkdir(parents=True, exist_ok=True)
    reject_symlink_components(path)
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    temporary = pathlib.Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        try:
            temporary.unlink()
        except FileNotFoundError:
            pass


def acquire_lock(lock_path: pathlib.Path) -> int:
    reject_symlink_components(lock_path.parent)
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    reject_symlink_components(lock_path)
    for attempt in range(31):
        try:
            descriptor = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.write(descriptor, str(os.getpid()).encode("ascii"))
            return descriptor
        except FileExistsError:
            try:
                age = time.time() - lock_path.stat().st_mtime
                if age > 60:
                    lock_path.unlink()
                    continue
            except OSError:
                continue
            if attempt == 30:
                break
            time.sleep(0.1)
    raise ArchiveError("Timed out waiting for the second-brain index lock.")


def append_log_entry(log_path: pathlib.Path, snapshot_id: str, label: str, agent: str, kind: str, relative_path: str, date: str) -> None:
    reject_symlink_components(log_path.parent)
    reject_symlink_components(log_path)
    if log_path.exists() and not log_path.is_file():
        raise ArchiveError(f"Refusing non-file archive log: {log_path}")
    if not log_path.exists():
        if not log_path.parent.exists():
            return
        log_path.write_text("# Log\n\nAppend-only record of archive events.\n", encoding="utf-8")
    current = log_path.read_text(encoding="utf-8")
    if snapshot_id and f"snapshot-id: {snapshot_id}" in current:
        return
    entry = (
        f"\n## [{date}] snapshot | {label} ({agent})\n"
        f"- created: `{relative_path}`\n"
        f"- kind: {kind}\n"
        f"- snapshot-id: {snapshot_id}\n"
    )
    with log_path.open("a", encoding="utf-8") as stream:
        stream.write(entry)


def archive_once(
    *,
    archive_root: pathlib.Path,
    project_dir: pathlib.Path,
    agent: str,
    kind: str,
    trigger: str,
    summary: str,
    event_id: str = "",
) -> pathlib.Path:
    archive_root = archive_root.expanduser()
    reject_symlink_components(archive_root)
    archive_root = archive_root.resolve()
    if archive_root.exists() and not archive_root.is_dir():
        raise ArchiveError(f"Refusing non-directory archive root: {archive_root}")
    project_root, label, project_slug = project_identity(project_dir)
    folder = archive_root / "raw" / "project-snapshots" / project_slug
    snapshot = make_snapshot(
        project_dir=project_root,
        agent=agent,
        kind=kind,
        trigger=trigger,
        event_id=event_id,
        summary=summary,
    )
    _, _, _, filename, content = snapshot
    lock_path = archive_root / ".snapshot-archive.lock"
    reject_symlink_components(lock_path)
    lock_descriptor = acquire_lock(lock_path)
    try:
        target = write_new_snapshot(folder, filename, content, event_id)
        relative_path = target.relative_to(archive_root).as_posix()
        index_link = "../" + relative_path
        date = utc_now().date().isoformat()
        insert_index_entry(archive_root / "wiki" / "index.md", index_link, label, kind, date)
        append_log_entry(
            archive_root / "wiki" / "log.md", event_id or target.stem, label, agent, kind, relative_path, date
        )
    finally:
        os.close(lock_descriptor)
        try:
            lock_path.unlink()
        except OSError:
            pass
    return target


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-root", default=os.environ.get("PROJECT_SNAPSHOT_ARCHIVE_ROOT"))
    parser.add_argument("--project-dir")
    parser.add_argument("--agent", default="agent")
    parser.add_argument("--kind", default="task")
    parser.add_argument("--trigger", default="task-finish")
    parser.add_argument("--summary")
    parser.add_argument("--snapshot-file")
    parser.add_argument("--hook-input", action="store_true", help="read a compaction hook payload from stdin")
    return parser.parse_args()


def write_failure_marker(project_dir: pathlib.Path, message: str) -> None:
    try:
        marker = project_dir / ".agent-state" / "second-brain-archive-warning.md"
        reject_symlink_components(marker.parent)
        marker.parent.mkdir(parents=True, exist_ok=True)
        reject_symlink_components(marker)
        atomic_write(marker, f"# Second-brain archive warning\n\n{message}\n")
    except (OSError, ArchiveError):
        pass


def main() -> int:
    args = parse_args()
    hook_event: dict[str, Any] = {}
    event_id = ""
    if args.hook_input:
        try:
            payload = sys.stdin.buffer.read(MAX_HOOK_INPUT_BYTES + 1)
            if len(payload) > MAX_HOOK_INPUT_BYTES:
                raise ValueError("hook input exceeds the 1 MB limit")
            decoded = json.loads(payload)
            if isinstance(decoded, dict):
                hook_event = decoded
        except (json.JSONDecodeError, UnicodeDecodeError, OSError, RecursionError, ValueError) as exc:
            print(f"snapshot archive warning: invalid hook input ({exc})", file=sys.stderr)
    if not args.archive_root:
        message = "PROJECT_SNAPSHOT_ARCHIVE_ROOT is unset and no --archive-root was supplied."
        print(f"snapshot archive warning: {message}", file=sys.stderr)
        return 1

    if args.hook_input:
        project_dir, summary, hook_event_name, trigger, event_id = event_snapshot(args.agent, hook_event, args.project_dir)
        kind = "compaction"
        if args.agent == "claude" and hook_event_name != "PostCompact":
            summary = safe_text(read_checkpoint(project_dir)) or summary
    else:
        project_dir = pathlib.Path(args.project_dir or os.getcwd()).expanduser().resolve()
        trigger = args.trigger
        kind = args.kind
        if args.snapshot_file:
            try:
                snapshot_file = pathlib.Path(args.snapshot_file).expanduser()
                reject_symlink_components(snapshot_file)
                if not snapshot_file.is_file():
                    raise OSError("snapshot path is not a regular file")
                summary = safe_text(snapshot_file.read_text(encoding="utf-8"))
            except OSError as exc:
                message = f"Could not read local snapshot: {exc}"
                write_failure_marker(project_dir, message)
                print(f"snapshot archive warning: {message}", file=sys.stderr)
                return 1
        else:
            summary = safe_text(args.summary)
        if not summary:
            summary = "No task summary supplied. Review the project diff and verification evidence."

    failure: Exception | None = None
    for attempt in range(2):
        try:
            target = archive_once(
                archive_root=pathlib.Path(args.archive_root),
                project_dir=project_dir,
                agent=args.agent,
                kind=kind,
                trigger=trigger,
                summary=summary,
                event_id=event_id,
            )
            marker = project_dir / ".agent-state" / "second-brain-archive-warning.md"
            try:
                reject_symlink_components(marker)
                marker.unlink()
            except (OSError, ArchiveError):
                pass
            print(f"snapshot archived: {target}")
            return 0
        except (OSError, ArchiveError, ValueError) as exc:
            failure = exc
            if attempt == 0:
                time.sleep(0.2)

    message = f"Archive failed after one retry: {failure}"
    write_failure_marker(project_dir, message)
    print(f"snapshot archive warning: {message}", file=sys.stderr)
    if args.hook_input:
        print(json.dumps({"systemMessage": "Project snapshot could not be saved to the second brain. Continue working; retry the snapshot at the next safe point."}))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
