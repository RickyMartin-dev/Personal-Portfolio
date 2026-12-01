#!/usr/bin/env python3
"""Redact common credentials from text before it is written to durable snapshots."""

from __future__ import annotations

import re
import sys
from typing import Any


MAX_SNAPSHOT_CHARS = 64_000
SECRET_PATTERNS = (
    (
        re.compile(
            r"-----BEGIN (?P<key_type>(?:RSA|OPENSSH|EC|PGP|ENCRYPTED )?PRIVATE KEY)-----"
            r".*?-----END (?P=key_type)-----",
            re.S,
        ),
        "[REDACTED-PRIVATE-KEY]",
    ),
    (re.compile(r"(?<![A-Za-z0-9])AKIA[0-9A-Z]{16}"), "[REDACTED-AWS-KEY]"),
    (re.compile(r"(?<![A-Za-z0-9])ASIA[0-9A-Z]{16}"), "[REDACTED-AWS-SESSION-KEY]"),
    (re.compile(r"(?<![A-Za-z0-9])gh[pousr]_[A-Za-z0-9_]{20,}"), "[REDACTED-GITHUB-TOKEN]"),
    (re.compile(r"(?<![A-Za-z0-9])github_pat_[A-Za-z0-9_]{20,}"), "[REDACTED-GITHUB-TOKEN]"),
    (re.compile(r"(?<![A-Za-z0-9])xox[baprs]-[A-Za-z0-9-]{20,}"), "[REDACTED-SLACK-TOKEN]"),
    (re.compile(r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{20,}"), "[REDACTED-API-KEY]"),
    (
        re.compile(
            r'''(?i)(?<![A-Z0-9_.-])(?P<prefix>["']?[A-Z0-9_.-]{1,160}["']?'''
            r'''\s*[:=]\s*["']?)(?P<value>[^\s,"'`}\]]+)'''
        ),
        "assignment",
    ),
    (re.compile(r"(?i)(\bBearer\s+)[A-Za-z0-9._~+/=-]{16,}"), r"\1[REDACTED]"),
)


def safe_text(value: Any) -> str:
    text = str(value or "")
    text = re.sub(r"\x1b\][^\x07]*(?:\x07|\x1b\\)", "", text)
    text = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", text)
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    for pattern, replacement in SECRET_PATTERNS:
        if replacement == "assignment":
            def redact_assignment(match: re.Match[str]) -> str:
                key = re.split(r"[:=]", match.group("prefix"), maxsplit=1)[0].strip().strip("\"'")
                if re.search(r"(?i)(?:PASSWORD|PASSWD|SECRET|TOKEN|API[_-]?KEY|ACCESS[_-]?KEY|PRIVATE[_-]?KEY)", key):
                    return f"{match.group('prefix')}[REDACTED]"
                return match.group(0)

            text = pattern.sub(redact_assignment, text)
        else:
            text = pattern.sub(replacement, text)
    if len(text) > MAX_SNAPSHOT_CHARS:
        text = text[:MAX_SNAPSHOT_CHARS].rstrip() + "\n\n[Snapshot truncated at 64,000 characters.]"
    return text.strip()


def main() -> int:
    sys.stdout.write(safe_text(sys.stdin.read()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
