"""Tests for v0.2.0 features: Cursor/Windsurf adapters, scope filter, and live watch."""

from __future__ import annotations

from pathlib import Path

from membridge.adapters import get_adapter
from membridge.sync import sync_memories
from membridge.watch import watch_and_sync


def test_cursor_and_windsurf_adapters_and_mdc_frontmatter(tmp_path: Path) -> None:
    cursor_rules = tmp_path / ".cursor" / "rules"
    cursor_rules.mkdir(parents=True)
    (cursor_rules / "style.mdc").write_text(
        "---\ndescription: Keep TypeScript strict\nalwaysApply: true\n---\n\nNever use `any`.\n",
        encoding="utf-8",
    )

    ws_mem = tmp_path / ".codeium" / "windsurf" / "memories"
    ws_mem.mkdir(parents=True)
    (ws_mem / "global_rules.md").write_text(
        "# Windsurf Global Rules\n\nPrefer pure functions.\n",
        encoding="utf-8",
    )

    c_items = get_adapter("cursor", home=tmp_path).load_memories()
    assert len(c_items) == 1
    assert c_items[0].title == "Keep TypeScript strict"

    w_items = get_adapter("windsurf", home=tmp_path).load_memories()
    assert len(w_items) == 1
    assert "Prefer pure functions." in w_items[0].content

    # Sync Windsurf -> Cursor creates .mdc with alwaysApply: true frontmatter
    res = sync_memories(["windsurf"], ["cursor"], home=tmp_path, apply=True)
    assert res[0].applied is True
    synced_mdc = (cursor_rules / "membridge-synced.mdc").read_text(encoding="utf-8")
    assert "alwaysApply: true" in synced_mdc
    assert "Prefer pure functions." in synced_mdc


def test_watch_once_with_global_scope_filter(tmp_path: Path) -> None:
    claude_global = tmp_path / ".claude"
    claude_proj = tmp_path / ".claude" / "projects" / "-Users-dev-secretproj" / "memory"
    claude_proj.mkdir(parents=True)
    (claude_global / "CLAUDE.md").write_text("# Global Pref\n\nUse concise diffs.\n", encoding="utf-8")
    (claude_proj / "proj_only.md").write_text(
        "---\nname: Secret Project Note\ntype: project\n---\n\nOnly for secretproj.\n",
        encoding="utf-8",
    )
    (tmp_path / ".config" / "opencode").mkdir(parents=True)

    results = watch_and_sync(
        ["claude"],
        ["opencode"],
        home=tmp_path,
        scope_filter="global",
        once=True,
    )
    assert len(results) == 1
    assert results[0].applied is True
    assert results[0].item_count == 1
    out = (tmp_path / ".config" / "opencode" / "AGENTS.md").read_text(encoding="utf-8")
    assert "Use concise diffs." in out
    assert "Only for secretproj." not in out
