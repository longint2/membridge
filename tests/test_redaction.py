"""Tests for secret scanning and automatic redaction."""

from __future__ import annotations

from membridge.redaction import redact_text, scan_text


def test_detects_and_redacts_common_credentials() -> None:
    raw = (
        "My keys:\n"
        "OPENAI=sk-proj-1234567890abcdefghijklmnop\n"
        "GH=ghp_1234567890abcdefghijklmnop\n"
        "Header: Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.abc\n"
        "password=super_secret_password_123\n"
    )
    findings = scan_text(raw)
    rules = {rule for rule, _ in findings}
    assert "openai_api_key" in rules
    assert "github_token" in rules
    assert "bearer_token" in rules
    assert "inline_password_assignment" in rules

    redacted, count = redact_text(raw)
    assert count >= 4
    assert "sk-proj-1234567890" not in redacted
    assert "ghp_1234567890" not in redacted
    assert "super_secret_password_123" not in redacted
    assert "[REDACTED:openai_api_key]" in redacted


def test_clean_text_is_not_modified() -> None:
    clean = "Always run pytest -q before pushing to origin."
    assert scan_text(clean) == []
    redacted, count = redact_text(clean)
    assert count == 0
    assert redacted == clean
