"""Windsurf native global rules & memories adapter (~/.codeium/windsurf)."""

from __future__ import annotations

from pathlib import Path

from ..models import MemoryItem
from .base import BaseAdapter, first_heading, strip_managed_block


class WindsurfAdapter(BaseAdapter):
    name = "windsurf"
    display_name = "Windsurf"

    def root_path(self) -> Path:
        codeium = self.home / ".codeium" / "windsurf"
        if codeium.exists():
            return codeium
        return self.home / ".windsurf"

    def memories_dir(self) -> Path:
        return self.home / ".codeium" / "windsurf" / "memories"

    def target_path(self) -> Path:
        return self.memories_dir() / "global_rules.md"

    def is_detected(self) -> bool:
        return (self.home / ".codeium" / "windsurf").exists() or (self.home / ".windsurf").exists()

    def load_memories(self) -> list[MemoryItem]:
        if not self.is_detected():
            return []

        items: list[MemoryItem] = []

        # 1. ~/.codeium/windsurf/memories/*.md
        mem_dir = self.memories_dir()
        if mem_dir.is_dir():
            for md_file in sorted(mem_dir.glob("*.md")):
                raw = strip_managed_block(md_file.read_text(encoding="utf-8", errors="ignore"))
                if not raw:
                    continue
                category = "rule" if "rule" in md_file.name.lower() else "memory"
                items.append(
                    MemoryItem(
                        id=f"windsurf:memories:{md_file.name}",
                        harness=self.name,
                        title=first_heading(raw, md_file.stem.replace("_", " ").title()),
                        content=raw,
                        source_path=str(md_file),
                        scope="global",
                        category=category,
                        updated_at=md_file.stat().st_mtime,
                    )
                )

        # 2. ~/.windsurf/rules/*.md
        rules_dir = self.home / ".windsurf" / "rules"
        if rules_dir.is_dir():
            for md_file in sorted(rules_dir.glob("*.md")):
                raw = strip_managed_block(md_file.read_text(encoding="utf-8", errors="ignore"))
                if not raw:
                    continue
                items.append(
                    MemoryItem(
                        id=f"windsurf:rule:{md_file.name}",
                        harness=self.name,
                        title=first_heading(raw, md_file.stem.replace("-", " ").title()),
                        content=raw,
                        source_path=str(md_file),
                        scope="global",
                        category="rule",
                        updated_at=md_file.stat().st_mtime,
                    )
                )

        return items
