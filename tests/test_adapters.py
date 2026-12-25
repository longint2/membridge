"""Tests for Codex, Claude Code, OpenCode, and Gemini native memory adapters."""

from __future__ import annotations

from pathlib import Path
import sqlite3

from membridge.adapters import get_adapter
from membridge.adapters.base import MANAGED_END, MANAGED_START


def test_codex_adapter_reads_markdown_and_sqlite(tmp_path: Path) -> None:
    codex_dir = tmp_path / ".codex"
    (codex_dir / "memories_v2").mkdir(parents=True)
    (codex_dir / "AGENTS.md").write_text(
        f"# Global Codex Rules\n\nAlways run pytest.\n\n{MANAGED_START}\nsynced noise\n{MANAGED_END}\n",
        encoding="utf-8",
    )
    (codex_dir / "memories_v2" / "memory_summary.md").write_text(
        "# Project Notes\n\nUse uv for Python environments.\n",
        encoding="utf-8",
    )

    db_path = codex_dir / "memories_1.sqlite"
    con = sqlite3.connect(db_path)
    con.execute(
        """
        CREATE TABLE stage1_outputs (
            thread_id TEXT PRIMARY KEY,
            source_updated_at INTEGER NOT NULL,
            raw_memory TEXT NOT NULL,
            rollout_summary TEXT NOT NULL,
            rollout_slug TEXT,
            generated_at INTEGER NOT NULL
        )
        """
    )
    con.execute(
        """
        INSERT INTO stage1_outputs
        VALUES ('thr-001', 1766600000, 'raw', '# Rollout Summary\n\nFixed flaky CI test.', 'fix-ci', 1766600000)
        """
    )
    con.commit()
    con.close()

    adapter = get_adapter("codex", home=tmp_path)
    assert adapter.is_detected()
    items = adapter.load_memories()
    assert len(items) == 3
    ids = {i.id for i in items}
    assert "codex:global:AGENTS.md" in ids
    assert "codex:memories_v2/memory_summary.md" in ids
    assert "codex:sqlite:thr-001" in ids

    agents_item = next(i for i in items if i.id == "codex:global:AGENTS.md")
    assert "synced noise" not in agents_item.content
    assert "Always run pytest." in agents_item.content


def test_claude_adapter_parses_frontmatter_and_skips_index(tmp_path: Path) -> None:
    mem_dir = tmp_path / ".claude" / "projects" / "-Users-alice-myrepo" / "memory"
    mem_dir.mkdir(parents=True)
    (mem_dir / "MEMORY.md").write_text("# Memory Index\n- feedback_style.md\n", encoding="utf-8")
    (mem_dir / "feedback_style.md").write_text(
        "---\nname: Prefer concise diffs\ndescription: Keep PRs focused\ntype: feedback\n---\n\nAvoid unrelated refactors.\n",
        encoding="utf-8",
    )

    adapter = get_adapter("claude", home=tmp_path)
    items = adapter.load_memories()
    assert len(items) == 1
    item = items[0]
    assert item.title == "Prefer concise diffs"
    assert item.category == "feedback"
    assert item.project == "myrepo"
    assert "Avoid unrelated refactors." in item.content


def test_opencode_and_gemini_adapters(tmp_path: Path) -> None:
    oc_cfg = tmp_path / ".config" / "opencode"
    oc_mem = tmp_path / ".local" / "share" / "opencode" / "memories_v2"
    oc_cfg.mkdir(parents=True)
    oc_mem.mkdir(parents=True)
    (oc_cfg / "AGENTS.md").write_text("# OpenCode Prefs\n\nPrefer ripgrep.\n", encoding="utf-8")
    (oc_mem / "memory_summary.md").write_text("# Summary\n\nAPI runs on port 9000.\n", encoding="utf-8")

    gem_rules = tmp_path / ".gemini" / "config" / "rules"
    gem_rules.mkdir(parents=True)
    (gem_rules / "ssh.md").write_text("# SSH Rule\n\nUse ssh alias devbox.\n", encoding="utf-8")
    ag_brain = tmp_path / ".gemini" / "antigravity" / "brain" / "12345678-abcd"
    ag_brain.mkdir(parents=True)
    (ag_brain / "design.md").write_text("# Design Doc\n\nUse SQLite locally.\n", encoding="utf-8")
    (tmp_path / ".gemini" / "GEMINI.md").write_text("# Gemini Note\n\nKeep answers concise.\n", encoding="utf-8")

    oc_items = get_adapter("opencode", home=tmp_path).load_memories()
    assert len(oc_items) == 2

    ag_items = get_adapter("antigravity", home=tmp_path).load_memories()
    assert len(ag_items) == 2
    assert {i.category for i in ag_items} == {"rule", "artifact"}

    gem_items = get_adapter("gemini", home=tmp_path).load_memories()
    assert len(gem_items) == 1
    assert gem_items[0].category == "instructions"
