"""OpenCode native memory adapter (~/.local/share/opencode & ~/.config/opencode)."""

from __future__ import annotations

from pathlib import Path

from ..models import MemoryItem
from .base import BaseAdapter, first_heading, strip_managed_block


class OpenCodeAdapter(BaseAdapter):
    name = "opencode"
    display_name = "OpenCode"

    def root_path(self) -> Path:
        data_dir = self.home / ".local" / "share" / "opencode"
        if data_dir.exists():
            return data_dir
        return self.home / ".config" / "opencode"

    def config_path(self) -> Path:
        return self.home / ".config" / "opencode"

    def data_path(self) -> Path:
        return self.home / ".local" / "share" / "opencode"

    def target_path(self) -> Path:
        return self.config_path() / "AGENTS.md"

    def is_detected(self) -> bool:
        return self.config_path().exists() or self.data_path().exists()

    def load_memories(self) -> list[MemoryItem]:
        if not self.is_detected():
            return []

        items: list[MemoryItem] = []

        # 1. Global ~/.config/opencode/AGENTS.md
        agents_md = self.config_path() / "AGENTS.md"
        if agents_md.is_file():
            raw = strip_managed_block(agents_md.read_text(encoding="utf-8", errors="ignore"))
            if raw:
                items.append(
                    MemoryItem(
                        id="opencode:global:AGENTS.md",
                        harness=self.name,
                        title=first_heading(raw, "OpenCode Global Instructions (AGENTS.md)"),
                        content=raw,
                        source_path=str(agents_md),
                        scope="global",
                        category="instructions",
                        updated_at=agents_md.stat().st_mtime,
                    )
                )

        # 2. Native memories under ~/.local/share/opencode/memories(_v2)
        data_dir = self.data_path()
        for folder_name in ("memories_v2", "memories"):
            mem_dir = data_dir / folder_name
            if not mem_dir.is_dir():
                continue
            for md_file in sorted(mem_dir.rglob("*.md")):
                rel = md_file.relative_to(data_dir).as_posix()
                raw = strip_managed_block(md_file.read_text(encoding="utf-8", errors="ignore"))
                if not raw:
                    continue
                category = "summary" if "summary" in md_file.name.lower() else "memory"
                items.append(
                    MemoryItem(
                        id=f"opencode:{rel}",
                        harness=self.name,
                        title=first_heading(raw, md_file.stem.replace("_", " ").title()),
                        content=raw,
                        source_path=str(md_file),
                        scope="global",
                        category=category,
                        updated_at=md_file.stat().st_mtime,
                    )
                )

        return items
