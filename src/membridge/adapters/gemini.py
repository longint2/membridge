"""Gemini CLI native global memory adapter (~/.gemini/GEMINI.md)."""

from __future__ import annotations

from pathlib import Path

from ..models import MemoryItem
from .base import BaseAdapter, first_heading, strip_managed_block


class GeminiAdapter(BaseAdapter):
    name = "gemini"
    display_name = "Gemini CLI"

    def root_path(self) -> Path:
        return self.home / ".gemini"

    def target_path(self) -> Path:
        return self.root_path() / "GEMINI.md"

    def load_memories(self) -> list[MemoryItem]:
        root = self.root_path()
        if not root.exists():
            return []

        items: list[MemoryItem] = []
        gemini_md = root / "GEMINI.md"
        if gemini_md.is_file():
            raw = strip_managed_block(gemini_md.read_text(encoding="utf-8", errors="ignore"))
            if raw:
                items.append(
                    MemoryItem(
                        id="gemini:global:GEMINI.md",
                        harness=self.name,
                        title=first_heading(raw, "Gemini Global Memory (GEMINI.md)"),
                        content=raw,
                        source_path=str(gemini_md),
                        scope="global",
                        category="instructions",
                        updated_at=gemini_md.stat().st_mtime,
                    )
                )
        return items
