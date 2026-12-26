"""Cursor native rules & memory adapter (~/.cursor/rules)."""

from __future__ import annotations

from pathlib import Path

from ..models import MemoryItem
from .base import BaseAdapter, first_heading, parse_frontmatter, strip_managed_block


class CursorAdapter(BaseAdapter):
    name = "cursor"
    display_name = "Cursor"

    def root_path(self) -> Path:
        return self.home / ".cursor"

    def rules_dir(self) -> Path:
        return self.root_path() / "rules"

    def target_path(self) -> Path:
        return self.rules_dir() / "membridge-synced.mdc"

    def load_memories(self) -> list[MemoryItem]:
        root = self.root_path()
        if not root.exists():
            return []

        items: list[MemoryItem] = []

        # 1. Global rules under ~/.cursor/rules/*.mdc and *.md
        rules = self.rules_dir()
        if rules.is_dir():
            for rule_file in sorted(list(rules.glob("*.mdc")) + list(rules.glob("*.md"))):
                raw_full = strip_managed_block(
                    rule_file.read_text(encoding="utf-8", errors="ignore")
                )
                if not raw_full:
                    continue
                meta, body = parse_frontmatter(raw_full)
                content = body or raw_full
                if not content.strip():
                    continue
                title = meta.get("description") or first_heading(
                    content, rule_file.stem.replace("-", " ").replace("_", " ").title()
                )
                items.append(
                    MemoryItem(
                        id=f"cursor:rule:{rule_file.name}",
                        harness=self.name,
                        title=title,
                        content=content,
                        source_path=str(rule_file),
                        scope="global",
                        category="rule",
                        description=meta.get("description", ""),
                        updated_at=rule_file.stat().st_mtime,
                        metadata=meta,
                    )
                )

        # 2. Legacy ~/.cursorrules if present
        legacy = self.home / ".cursorrules"
        if legacy.is_file():
            raw = strip_managed_block(legacy.read_text(encoding="utf-8", errors="ignore"))
            if raw:
                items.append(
                    MemoryItem(
                        id="cursor:global:.cursorrules",
                        harness=self.name,
                        title=first_heading(raw, "Cursor Global Rules (.cursorrules)"),
                        content=raw,
                        source_path=str(legacy),
                        scope="global",
                        category="rule",
                        updated_at=legacy.stat().st_mtime,
                    )
                )

        return items
