"""Tests for cross-harness sync, backups, idempotency, and memory doctor."""

from __future__ import annotations

from pathlib import Path

from membridge.doctor import run_doctor
from membridge.sync import sync_memories


def _seed_harnesses(tmp_path: Path) -> None:
    codex_mem = tmp_path / ".codex" / "memories_v2"
    codex_mem.mkdir(parents=True)
    (codex_mem / "memory_summary.md").write_text(
        "# Build Preference\n\nAlways run pytest -q and never force-push main.\n",
        encoding="utf-8",
    )
    (codex_mem / "leaked.md").write_text(
        "# Temporary Debug Note\n\nToken was ghp_1234567890abcdefghijklmnop during staging.\n",
        encoding="utf-8",
    )

    opencode_cfg = tmp_path / ".config" / "opencode"
    opencode_cfg.mkdir(parents=True)
    (opencode_cfg / "AGENTS.md").write_text(
        "# Native OpenCode Instructions\n\nKeep commits atomic.\n",
        encoding="utf-8",
    )


def test_sync_preview_apply_backup_and_idempotency(tmp_path: Path) -> None:
    _seed_harnesses(tmp_path)

    # 1. Dry-run preview does not write
    preview = sync_memories(["codex"], ["opencode"], home=tmp_path, redact=True, apply=False)
    assert len(preview) == 1
    assert preview[0].changed is True
    assert preview[0].applied is False
    assert preview[0].redacted_count == 1
    assert "[REDACTED:github_token]" in preview[0].diff

    # 2. Apply sync creates backup and preserves native OpenCode content
    applied = sync_memories(["codex"], ["opencode"], home=tmp_path, redact=True, apply=True)
    assert applied[0].applied is True
    assert applied[0].backup_path
    assert Path(applied[0].backup_path).is_file()

    target_text = (tmp_path / ".config" / "opencode" / "AGENTS.md").read_text(encoding="utf-8")
    assert "Keep commits atomic." in target_text
    assert "<!-- membridge:start -->" in target_text
    assert "Always run pytest -q" in target_text
    assert "ghp_1234567890" not in target_text

    # 3. Re-running sync is idempotent (changed == False)
    second = sync_memories(["codex"], ["opencode"], home=tmp_path, redact=True, apply=True)
    assert second[0].changed is False
    assert second[0].applied is False


def test_doctor_flags_secrets_and_duplicates(tmp_path: Path) -> None:
    _seed_harnesses(tmp_path)
    # Add an identical memory in Claude Code to trigger duplicate detection
    claude_mem = tmp_path / ".claude" / "projects" / "-Users-alice-app" / "memory"
    claude_mem.mkdir(parents=True)
    (claude_mem / "dup.md").write_text(
        "# Build Preference\n\nAlways run pytest -q and never force-push main.\n",
        encoding="utf-8",
    )

    issues = run_doctor(home=tmp_path)
    codes = {i.code for i in issues}
    assert "secret_detected" in codes
    assert "duplicate" in codes
