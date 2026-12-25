"""Secret and credential scanning & redaction for safe cross-harness memory sync."""

from __future__ import annotations

import re
from typing import Iterable

from .models import MemoryItem, SecretFinding

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("openai_api_key", re.compile(r"\bsk-(?:proj-|live-|test-)?[A-Za-z0-9_-]{20,}\b")),
    ("anthropic_api_key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b")),
    ("github_token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("github_fine_grained_pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}\b")),
    ("aws_access_key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{10,}\b")),
    ("private_key_block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    (
        "bearer_token",
        re.compile(r"(?i)\bAuthorization\s*:\s*Bearer\s+[A-Za-z0-9._~+/=-]{16,}"),
    ),
    (
        "inline_password_assignment",
        re.compile(
            r"(?i)\b(?:password|passwd|api_key|apikey|secret_key|access_token)\s*[:=]\s*['\"]?([^\s'\"`]{10,})['\"]?"
        ),
    ),
]


def _mask_match(match_text: str) -> str:
    if len(match_text) <= 8:
        return "[REDACTED]"
    return f"{match_text[:4]}...{match_text[-4:]}"


def scan_text(text: str) -> list[tuple[str, str]]:
    """Return list of (rule_name, masked_snippet) findings in raw text."""
    findings: list[tuple[str, str]] = []
    for rule_name, pattern in SECRET_PATTERNS:
        for match in pattern.finditer(text):
            matched = match.group(0)
            if "REDACTED" in matched or "example" in matched.lower():
                continue
            findings.append((rule_name, _mask_match(matched)))
    return findings


def scan_memories(items: Iterable[MemoryItem]) -> list[SecretFinding]:
    """Scan a collection of MemoryItems for potential leaked credentials."""
    results: list[SecretFinding] = []
    for item in items:
        for rule_name, snippet in scan_text(item.content):
            results.append(
                SecretFinding(
                    rule=rule_name,
                    snippet=snippet,
                    memory_id=item.id,
                    harness=item.harness,
                    source_path=item.source_path,
                )
            )
    return results


def redact_text(text: str) -> tuple[str, int]:
    """Replace detected secrets with `[REDACTED:<rule>]`. Returns (redacted_text, count)."""
    count = 0
    current = text
    for rule_name, pattern in SECRET_PATTERNS:
        def _repl(match: re.Match[str]) -> str:
            nonlocal count
            matched = match.group(0)
            if "REDACTED" in matched or "example" in matched.lower():
                return matched
            count += 1
            return f"[REDACTED:{rule_name}]"

        current = pattern.sub(_repl, current)
    return current, count
