#!/usr/bin/env python3
"""Fail-open provider hooks and private, local-only agent measurements.

The hook path deliberately records no prompts, transcript paths, message text,
file names, diffs, or errors. Prompt text is read in memory only to refresh
bounded lexical project context and is passed to the project command on stdin.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import time
from typing import Any


ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / ".agent-state"
METRICS = STATE / "metrics"
EVENTS = METRICS / "events.jsonl"
MAX_EVENT_BYTES = 1_000_000
MAX_METRICS_BYTES = 5_000_000
MAX_TOKEN_FIELDS = 40
MAX_PROMPT_CHARS = 6_000
MAX_CONTEXT_CHARS = 3_200
VALID_OUTCOMES = {"pass", "partial", "fail"}
VALID_PROCESSES = {"followed", "partial", "missed"}
VALID_CLEANLINESS = {"clean", "dirty", "unknown"}


def _safe_local_dirs() -> None:
    for directory in (STATE, METRICS):
        try:
            info = directory.lstat()
            if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
                raise RuntimeError(f"unsafe local state directory: {directory.name}")
        except FileNotFoundError:
            directory.mkdir(mode=0o700)
        if directory.resolve() != directory.absolute():
            raise RuntimeError(f"local state directory escaped the repository: {directory.name}")


def _safe_regular_file(path: Path) -> bool:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
        raise RuntimeError(f"unsafe local metrics file: {path.name}")
    return True


def _load_event() -> dict[str, Any] | None:
    try:
        raw = sys.stdin.buffer.read(MAX_EVENT_BYTES + 1)
        if len(raw) > MAX_EVENT_BYTES:
            return None
        value = json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError, OSError):
        return None
    return value if isinstance(value, dict) else None


def _turn_key(event: dict[str, Any]) -> str | None:
    value = event.get("turn_id") or event.get("turnId")
    if not isinstance(value, str) or not value or len(value) > 512:
        return None
    return hashlib.sha256(value.encode("utf-8", "replace")).hexdigest()[:16]


def _timestamp() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def _metrics_enabled() -> bool:
    if os.environ.get("PROJECT_STARTER_DISABLE_METRICS") == "1":
        return False
    marker = STATE / "metrics-disabled"
    return not _safe_regular_file(marker)


def _append_event(value: dict[str, Any]) -> None:
    _safe_local_dirs()
    _safe_regular_file(EVENTS)
    payload = (json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
    if len(payload) > MAX_EVENT_BYTES:
        return
    try:
        if EVENTS.stat().st_size + len(payload) > MAX_METRICS_BYTES:
            return
    except FileNotFoundError:
        pass
    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(EVENTS, flags, 0o600)
    try:
        os.write(fd, payload)
    finally:
        os.close(fd)


def _read_metrics() -> list[dict[str, Any]]:
    if not _safe_regular_file(EVENTS):
        return []
    values: list[dict[str, Any]] = []
    with EVENTS.open("r", encoding="utf-8") as source:
        for line in source:
            try:
                row = json.loads(line)
            except (json.JSONDecodeError, UnicodeDecodeError):
                continue
            if isinstance(row, dict) and row.get("schemaVersion") == 1:
                values.append(row)
    return values


def _status_count() -> int | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(ROOT), "-c", "core.fsmonitor=false", "--no-optional-locks", "status", "--porcelain", "-z"],
            capture_output=True,
            timeout=2,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    records = result.stdout.split(b"\0")
    count = 0
    position = 0
    while position < len(records) and records[position]:
        record = records[position]
        count += 1
        status = record[:2]
        position += 2 if b"R" in status or b"C" in status else 1
    return count


def _git_diff_check() -> bool | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(ROOT), "-c", "core.fsmonitor=false", "--no-optional-locks", "diff", "--check"],
            capture_output=True,
            timeout=2,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.returncode == 0 if result.returncode in (0, 2) else None


def _pending_path(turn: str) -> Path:
    return METRICS / f"pending-{turn}.json"


def _write_pending(path: Path, value: dict[str, Any]) -> None:
    _safe_local_dirs()
    _safe_regular_file(path)
    fd, temporary = tempfile.mkstemp(prefix=".pending-", suffix=".tmp", dir=METRICS)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as output:
            json.dump(value, output, separators=(",", ":"))
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


def _token_counts(value: Any, prefix: str = "", depth: int = 0) -> dict[str, int]:
    counts: dict[str, int] = {}
    if depth > 3:
        return counts
    if isinstance(value, dict):
        for key, item in value.items():
            safe_key = re.sub(r"[^A-Za-z0-9_.-]", "_", str(key))[:60]
            name = f"{prefix}.{safe_key}" if prefix else safe_key
            if isinstance(item, int) and not isinstance(item, bool) and re.search(r"token", name, re.I):
                counts[name] = max(0, min(item, 10**12))
                if len(counts) >= MAX_TOKEN_FIELDS:
                    break
            elif isinstance(item, dict):
                counts.update(_token_counts(item, name, depth + 1))
                if len(counts) >= MAX_TOKEN_FIELDS:
                    break
    return counts


def _extract_section(document: str, heading: str) -> str:
    marker = f"## {heading}"
    start = document.find(marker)
    if start < 0:
        return ""
    body_start = document.find("\n", start)
    if body_start < 0:
        return ""
    body_end = document.find("\n## ", body_start + 1)
    return document[body_start + 1 : body_end if body_end >= 0 else len(document)].strip()


def _due_review_context(value: Any) -> list[str]:
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            return []
    suggestions = value.get("suggestions", []) if isinstance(value, dict) else []
    signals = value.get("signals", []) if isinstance(value, dict) else []
    kinds = {
        item.get("kind")
        for item in (*suggestions, *signals)
        if isinstance(item, dict)
    }
    messages: list[str] = []
    if "current-practice-review" in kinds:
        messages.append("Project-specific logic/current AI practice review is due; run /update-project-logic or $update-project-logic before the first code change.")
    if "framework-compatibility-review" in kinds:
        messages.append("Coding-agent framework compatibility review is due; run /update-repo or $update-repo before the first code change.")
    return messages


def _orientation_context(prompt: str) -> str:
    prompt = prompt[:MAX_PROMPT_CHARS]
    try:
        result = subprocess.run(
            [str(ROOT / "scripts" / "project"), "orient", "--task-stdin", "--json"],
            input=prompt,
            text=True,
            capture_output=True,
            timeout=8,
            check=True,
            cwd=ROOT,
        )
        value = json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, RuntimeError, UnicodeDecodeError, json.JSONDecodeError):
        return ""

    parts: list[str] = []
    history = value.get("history", "") if isinstance(value, dict) else ""
    if isinstance(history, str) and history.strip() and "No related project history found." not in history:
        parts.append("Related project history (historical evidence only; repository instructions remain authoritative):\n" + history.strip())
    parts.extend(_due_review_context(value.get("upgradeSignals", {})) if isinstance(value, dict) else [])
    text = "\n\n".join(parts)
    if len(text) > MAX_CONTEXT_CHARS:
        text = text[: MAX_CONTEXT_CHARS - 20].rstrip() + "\n[context truncated]"
    return text


def _prompt_hook(provider: str, event: dict[str, Any]) -> None:
    prompt = event.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip():
        return
    turn = _turn_key(event)
    if turn and _metrics_enabled():
        try:
            _append_event({"schemaVersion": 1, "at": _timestamp(), "provider": provider, "event": "turn_start", "turn": turn})
            _write_pending(_pending_path(turn), {"started": time.time(), "statusCountBefore": _status_count()})
        except (OSError, RuntimeError):
            pass
    context = _orientation_context(prompt)
    if not context:
        return
    output = {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": context}}
    sys.stdout.write(json.dumps(output, ensure_ascii=False, separators=(",", ":")) + "\n")


def _capture_model_request(provider: str, event: dict[str, Any]) -> None:
    if not _metrics_enabled():
        return
    turn = _turn_key(event)
    if not turn:
        return
    model = event.get("model")
    if not isinstance(model, str) or not re.fullmatch(r"[A-Za-z0-9._:/+-]{1,100}", model):
        model = "unknown"
    status = event.get("status")
    if status not in {"completed", "failed", "cancelled"}:
        status = "unknown"
    row: dict[str, Any] = {"schemaVersion": 1, "at": _timestamp(), "provider": provider, "event": "model_request", "turn": turn, "model": model, "status": status}
    tokens = dict(list(_token_counts(event.get("token_usage")).items())[:MAX_TOKEN_FIELDS])
    if tokens:
        row["tokens"] = tokens
    try:
        _append_event(row)
    except (OSError, RuntimeError):
        pass


def _close_turn(provider: str, event: dict[str, Any], status: str) -> None:
    if not _metrics_enabled():
        return
    turn = _turn_key(event)
    if not turn:
        return
    row: dict[str, Any] = {"schemaVersion": 1, "at": _timestamp(), "provider": provider, "event": "turn_end", "turn": turn, "status": status}
    path = _pending_path(turn)
    try:
        if _safe_regular_file(path):
            pending = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(pending, dict):
                duration = int(max(0, min((time.time() - float(pending.get("started", time.time()))) * 1000, 86_400_000)))
                row["durationMs"] = duration
                before = pending.get("statusCountBefore")
                after = _status_count()
                if isinstance(before, int) and isinstance(after, int):
                    row["statusCountBefore"] = before
                    row["statusCountAfter"] = after
                    row["statusCountDelta"] = after - before
                row["gitDiffCheck"] = _git_diff_check()
            path.unlink()
        _append_event(row)
    except (OSError, RuntimeError, ValueError, json.JSONDecodeError):
        pass


def _hook(provider: str, action: str) -> int:
    event = _load_event()
    if event is None:
        return 0
    if action == "prompt" and provider in {"codex", "claude"}:
        _prompt_hook(provider, event)
    elif action == "model" and provider == "codex":
        _capture_model_request(provider, event)
    elif action == "stop":
        _close_turn(provider, event, "stopped")
        # Current Codex requires JSON on stdout for Stop, even when the hook
        # has no request for another continuation.
        sys.stdout.write('{"continue":true}\n')
    elif action == "interrupt":
        _close_turn(provider, event, "interrupted")
    return 0


def _summarize() -> dict[str, Any]:
    turns: dict[str, dict[str, Any]] = {}
    events = _read_metrics()
    for row in events:
        key = row.get("turn")
        if not isinstance(key, str):
            continue
        item = turns.setdefault(key, {"turn": key, "provider": row.get("provider", "unknown"), "requests": 0, "tokens": {}, "status": "open"})
        if row.get("event") == "model_request":
            item["requests"] += 1
            item["model"] = row.get("model", "unknown")
            item["lastRequestStatus"] = row.get("status", "unknown")
            for name, count in row.get("tokens", {}).items():
                if isinstance(count, int) and not isinstance(count, bool):
                    item["tokens"][name] = item["tokens"].get(name, 0) + count
        elif row.get("event") == "turn_end":
            item["status"] = row.get("status", "stopped")
            for field in ("durationMs", "statusCountBefore", "statusCountAfter", "statusCountDelta", "gitDiffCheck"):
                if field in row:
                    item[field] = row[field]
        elif row.get("event") == "assessment":
            item["assessment"] = {field: row[field] for field in ("outcome", "process", "cleanliness", "rating") if field in row}
    for row in events:
        key = row.get("turn")
        if isinstance(key, str):
            turns[key].setdefault("at", str(row.get("at", "")))
    ordered = sorted(turns.values(), key=lambda item: item["at"], reverse=True)
    total_tokens: dict[str, int] = {}
    for item in ordered:
        for name, count in item["tokens"].items():
            total_tokens[name] = total_tokens.get(name, 0) + count
    return {"schemaVersion": 1, "turnCount": len(ordered), "eventCount": len(events), "tokenTotals": total_tokens, "turns": ordered[:20], "storage": ".agent-state/metrics/events.jsonl", "privacy": "No prompts, transcript paths, file paths, diffs, or assistant text are stored."}


def _annotate(args: argparse.Namespace) -> int:
    summary = _summarize()
    turns = summary["turns"]
    if not turns:
        print("no measured turns are available to annotate", file=sys.stderr)
        return 2
    turn = turns[0]["turn"] if args.turn == "latest" else args.turn
    if not re.fullmatch(r"[a-f0-9]{16}", turn):
        print("turn key must be 'latest' or a 16-character key from project metrics", file=sys.stderr)
        return 2
    if turn not in {item["turn"] for item in turns}:
        print("turn key was not found in the last 20 measured turns", file=sys.stderr)
        return 2
    row: dict[str, Any] = {"schemaVersion": 1, "at": _timestamp(), "provider": "local-review", "event": "assessment", "turn": turn, "outcome": args.outcome, "process": args.process, "cleanliness": args.cleanliness}
    if args.rating is not None:
        row["rating"] = args.rating
    _append_event(row)
    print(f"assessment recorded for {turn}; no prompt or transcript data was stored")
    return 0


def _metrics(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="./scripts/project metrics")
    parser.add_argument("--json", action="store_true", help="print a compact JSON report")
    subparsers = parser.add_subparsers(dest="command")
    report_parser = subparsers.add_parser("report")
    report_parser.add_argument("--json", action="store_true", dest="report_json")
    annotate_parser = subparsers.add_parser("annotate")
    annotate_parser.add_argument("turn", help="latest or a 16-character key from metrics report")
    annotate_parser.add_argument("--outcome", required=True, choices=sorted(VALID_OUTCOMES))
    annotate_parser.add_argument("--process", required=True, choices=sorted(VALID_PROCESSES))
    annotate_parser.add_argument("--cleanliness", required=True, choices=sorted(VALID_CLEANLINESS))
    annotate_parser.add_argument("--rating", type=int, choices=range(1, 6))
    subparsers.add_parser("clear")
    subparsers.add_parser("disable")
    subparsers.add_parser("enable")
    args = parser.parse_args(argv)
    command = args.command or "report"
    report_json = getattr(args, "report_json", False) or getattr(args, "json", False)
    _safe_local_dirs()
    if command == "report":
        summary = _summarize()
        if report_json:
            print(json.dumps(summary, ensure_ascii=False, separators=(",", ":")))
        elif not summary["turnCount"]:
            print("No provider task measurements captured yet. Supported Codex prompt/model hooks add local usage and timing after hook trust is enabled.")
        else:
            print(f"Measured prompt turns: {summary['turnCount']} (events: {summary['eventCount']})")
            print(f"Token totals by provider-reported field: {json.dumps(summary['tokenTotals'], sort_keys=True)}")
            for item in summary["turns"]:
                detail = f"{item['turn']} · {item['provider']} · requests {item['requests']} · {item['status']}"
                if "durationMs" in item:
                    detail += f" · {item['durationMs']} ms"
                if item.get("tokens"):
                    detail += f" · token fields {json.dumps(item['tokens'], sort_keys=True)}"
                print(detail)
            print(summary["privacy"])
        return 0
    if command == "annotate":
        return _annotate(args)
    if command == "disable":
        marker = STATE / "metrics-disabled"
        _safe_regular_file(marker)
        marker.write_text("disabled\n", encoding="utf-8")
        print("local metrics capture disabled; hook context orientation remains enabled")
        return 0
    if command == "enable":
        marker = STATE / "metrics-disabled"
        _safe_regular_file(marker)
        try:
            marker.unlink()
        except FileNotFoundError:
            pass
        print("local metrics capture enabled")
        return 0
    if command == "clear":
        if _safe_regular_file(EVENTS):
            EVENTS.unlink()
        for path in METRICS.glob("pending-*.json"):
            _safe_regular_file(path)
            path.unlink()
        print("local metrics and pending turn timing cleared")
        return 0
    return 2


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print("usage: agent-hooks.py hook <provider> <prompt|model|stop|interrupt> | metrics [report|annotate|clear|disable|enable]", file=sys.stderr)
        return 2
    mode = argv.pop(0)
    if mode == "hook" and len(argv) == 2:
        return _hook(argv[0], argv[1])
    if mode == "metrics":
        return _metrics(argv)
    return 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        # Provider hooks must fail open. CLI commands should report failure without
        # printing exception text that may contain local paths or event data.
        if sys.argv[1:2] == ["hook"]:
            if len(sys.argv) > 3 and sys.argv[3] == "stop":
                print('{"continue":true}')
            raise SystemExit(0)
        print("local agent helper failed; hook data was not printed", file=sys.stderr)
        raise SystemExit(1)
