#!/usr/bin/env python3
"""Exercise hook privacy, token accounting, fail-open behavior, and local metrics."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace


sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location("projectstarter_agent_hooks", ROOT / "scripts" / "agent-hooks.py")
assert SPEC and SPEC.loader
HOOKS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(HOOKS)


class Input:
    def __init__(self, payload: bytes) -> None:
        self.buffer = io.BytesIO(payload)


def call_hook(provider: str, action: str, event: dict[str, object]) -> str:
    HOOKS.sys.stdin = Input(json.dumps(event).encode("utf-8"))  # type: ignore[assignment]
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        assert HOOKS._hook(provider, action) == 0
    return output.getvalue()


def check_provider_configs() -> None:
    required_events = {
        ".codex/hooks.json": ("UserPromptSubmit", "PostModelRequest", "Interrupt", "Stop"),
        ".claude/settings.json": ("UserPromptSubmit",),
    }
    for relative, events in required_events.items():
        config = json.loads((ROOT / relative).read_text(encoding="utf-8"))
        hooks = config.get("hooks") if isinstance(config, dict) else None
        assert isinstance(hooks, dict), f"{relative} must define its hook map"
        for event in events:
            groups = hooks.get(event)
            assert isinstance(groups, list) and groups, f"{relative} must configure {event}"
            commands = [
                hook
                for group in groups
                if isinstance(group, dict)
                for hook in group.get("hooks", [])
                if isinstance(hook, dict) and hook.get("type") == "command" and hook.get("command")
            ]
            assert commands, f"{relative} {event} must contain a command hook"


def run() -> None:
    check_provider_configs()
    due = HOOKS._due_review_context(
        {"signals": [{"kind": "current-practice-review"}, {"kind": "framework-compatibility-review"}]}
    )
    assert len(due) == 2 and all("before the first code change" in item for item in due)
    with tempfile.TemporaryDirectory(prefix="projectstarter-agent-hooks-") as temporary:
        root = Path(temporary).resolve()
        state = root / ".agent-state"
        metrics = state / "metrics"
        HOOKS.ROOT = root
        HOOKS.STATE = state
        HOOKS.METRICS = metrics
        HOOKS.EVENTS = metrics / "events.jsonl"
        HOOKS._orientation_context = lambda _prompt: "Related history: prior test evidence."  # type: ignore[assignment]

        raw_prompt = "PRIVATE_PROMPT_SENTINEL_do_not_persist"
        raw_turn = "PRIVATE_TURN_SENTINEL_do_not_persist"
        transcript = "/private/path/to/transcript.jsonl"
        prompt_event = {"prompt": raw_prompt, "turn_id": raw_turn, "transcript_path": transcript}
        output = call_hook("codex", "prompt", prompt_event)
        decoded = json.loads(output)
        context = decoded["hookSpecificOutput"]["additionalContext"]
        assert "prior test evidence" in context
        assert raw_prompt not in output

        call_hook(
            "codex",
            "model",
            {
                "turn_id": raw_turn,
                "model": "codex-test-model",
                "status": "completed",
                "token_usage": {
                    "input_tokens": 11,
                    "cached_input_tokens": 3,
                    "output_tokens": 7,
                    "untrusted_payload": raw_prompt,
                },
                "transcript_path": transcript,
            },
        )
        stop_output = call_hook("codex", "stop", {"turn_id": raw_turn, "prompt": raw_prompt})
        assert json.loads(stop_output) == {"continue": True}
        serialized = HOOKS.EVENTS.read_text(encoding="utf-8")
        assert raw_prompt not in serialized and raw_turn not in serialized and transcript not in serialized
        rows = [json.loads(line) for line in serialized.splitlines()]
        model_row = next(row for row in rows if row["event"] == "model_request")
        assert model_row["tokens"] == {"input_tokens": 11, "cached_input_tokens": 3, "output_tokens": 7}
        assert model_row["model"] == "codex-test-model"
        summary = HOOKS._summarize()
        assert summary["turnCount"] == 1
        assert summary["tokenTotals"] == {"input_tokens": 11, "cached_input_tokens": 3, "output_tokens": 7}
        assert "durationMs" in summary["turns"][0]
        annotation_output = io.StringIO()
        with contextlib.redirect_stdout(annotation_output):
            assert HOOKS._annotate(
                SimpleNamespace(turn="latest", outcome="pass", process="followed", cleanliness="clean", rating=5)
            ) == 0
        assert "assessment recorded" in annotation_output.getvalue()
        assessed = HOOKS._summarize()["turns"][0]["assessment"]
        assert assessed == {"outcome": "pass", "process": "followed", "cleanliness": "clean", "rating": 5}
        report_output = io.StringIO()
        with contextlib.redirect_stdout(report_output):
            assert HOOKS._metrics(["--json"]) == 0
        assert json.loads(report_output.getvalue())["turns"][0]["assessment"] == assessed

        # Metrics opt-out leaves task orientation available and records no more events.
        (state / "metrics-disabled").write_text("disabled\n", encoding="utf-8")
        count_before = len(HOOKS._read_metrics())
        output = call_hook("claude", "prompt", {"prompt": "another substantive request", "turn_id": "second-turn"})
        assert "prior test evidence" in output and len(HOOKS._read_metrics()) == count_before
        call_hook("codex", "model", {"turn_id": "second-turn", "model": "codex-test-model", "token_usage": {"input_tokens": 5}})
        assert json.loads(call_hook("codex", "stop", {"turn_id": "second-turn"})) == {"continue": True}
        call_hook("codex", "interrupt", {"turn_id": "second-turn"})
        assert len(HOOKS._read_metrics()) == count_before

        # A symlinked event file cannot redirect hook writes outside local state.
        outside = root / "outside.jsonl"
        outside.write_text("sentinel\n", encoding="utf-8")
        (state / "metrics-disabled").unlink()
        HOOKS.EVENTS.unlink()
        HOOKS.EVENTS.symlink_to(outside)
        output = call_hook("codex", "prompt", {"prompt": "fixture", "turn_id": "third-turn"})
        assert "prior test evidence" in output
        assert outside.read_text(encoding="utf-8") == "sentinel\n"

        # Oversized or malformed provider input is ignored without leaking data.
        HOOKS.sys.stdin = Input(b"{" + b" " * HOOKS.MAX_EVENT_BYTES)  # type: ignore[assignment]
        assert HOOKS._load_event() is None

    print("agent hook check passed: bounded context, prompt-free metrics, local opt-out, symlink safety, and fail-open input.")


if __name__ == "__main__":
    run()
