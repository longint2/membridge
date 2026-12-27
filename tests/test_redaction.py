"""Tests for secret scanning and automatic redaction."""

from __future__ import annotations

from membridge.redaction import redact_text, scan_text


def test_detects_and_redacts_common_credentials() -> None:
    fake_openai = "".join(["sk", "-proj-", "1234567890", "abcdefghijklmnop"])
    fake_github = "".join(["ghp", "_", "1234567890", "abcdefghijklmnop"])
    fake_jwt = ".".join(["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9", "abc"])
    fake_pwd = "_".join(["super", "secret", "password", "123"])
    raw = (
        "My keys:\n"
        f"OPENAI={fake_openai}\n"
        f"GH={fake_github}\n"
        f"Header: Authorization: Bearer {fake_jwt}\n"
        f"password={fake_pwd}\n"
    )
    findings = scan_text(raw)
    rules = {rule for rule, _ in findings}
    assert "openai_api_key" in rules
    assert "github_token" in rules
    assert "bearer_token" in rules
    assert "inline_password_assignment" in rules

    redacted, count = redact_text(raw)
    assert count >= 4
    assert fake_openai not in redacted
    assert fake_github not in redacted
    assert fake_pwd not in redacted
    assert "[REDACTED:openai_api_key]" in redacted


def test_clean_text_is_not_modified() -> None:
    clean = "Always run pytest -q before pushing to origin."
    assert scan_text(clean) == []
    redacted, count = redact_text(clean)
    assert count == 0
    assert redacted == clean
