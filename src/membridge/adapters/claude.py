"""Claude Code native memory adapter (~/.claude)."""

from __future__ import annotations

from pathlib import Path

from ..models import MemoryItem
from .base import BaseAdapter, first_heading, parse_frontmatter, strip_managed_block


def _pretty_project_name(slug: str) -> str:
    if slug in ("-", ""):
        return "global"
    cleaned = slug.lstrip("-")
    parts = cleaned.split("-")
    if len(parts) >= 2 and parts[0] in ("Users", "home"):
        return "/".join(parts[2:]) or "~"
    return cleaned


class ClaudeAdapter(BaseAdapter):
    name = "claude"
    display_name = "Claude Code"

    def root_path(self) -> Path:
        return self.home / ".claude"

    def target_path(self) -> Path:
        return self.root_path() / "CLAUDE.md"

    def load_memories(self) -> list[MemoryItem]:
        root = self.root_path()
        if not root.exists():
            return []

        items: list[MemoryItem] = []

        # 1. Global ~/.claude/CLAUDE.md
        claude_md = root / "CLAUDE.md"
        if claude_md.is_file():
            raw = strip_managed_block(claude_md.read_text(encoding="utf-8", errors="ignore"))
            if raw:
                items.append(
                    MemoryItem(
                        id="claude:global:CLAUDE.md",
                        harness=self.name,
                        title=first_heading(raw, "Claude Code Global Instructions (CLAUDE.md)"),
                        content=raw,
                        source_path=str(claude_md),
                        scope="global",
                        category="instructions",
                        updated_at=claude_md.stat().st_mtime,
                    )
                )

        # 2. Per-project auto memories: ~/.claude/projects/<slug>/memory/*.md
        projects_dir = root / "projects"
        if projects_dir.is_dir():
            for proj_dir in sorted(projects_dir.iterdir()):
                mem_dir = proj_dir / "memory"
                if not mem_dir.is_dir():
                    continue
                project_label = _pretty_project_name(proj_dir.name)
                for md_file in sorted(mem_dir.glob("*.md")):
                    if md_file.name.upper() == "MEMORY.MD":
                        # MEMORY.md is Claude Code's index file pointing to topic files;
                        # skip it when topic files exist to avoid duplicating index lines.
                        has_topics = any(
                            f.name.upper() != "MEMORY.MD" for f in mem_dir.glob("*.md")
                        )
                        if has_topics:
                            continue
                    raw_full = strip_managed_block(
                        md_file.read_text(encoding="utf-8", errors="ignore")
                    )
                    if not raw_full:
                        continue
                    meta, body = parse_frontmatter(raw_full)
                    content = body or raw_full
                    title = meta.get("name") or first_heading(
                        content, md_file.stem.replace("_", " ").title()
                    )
                    category = meta.get("type") or "memory"
                    description = meta.get("description") or ""
                    items.append(
                        MemoryItem(
                            id=f"claude:{proj_dir.name}:{md_file.name}",
                            harness=self.name,
                            title=title,
                            content=content,
                            source_path=str(md_file),
                            scope="project" if project_label != "~" else "global",
                            project=project_label,
                            category=category,
                            description=description,
                            updated_at=md_file.stat().st_mtime,
                            metadata=meta,
                        )
                    )

        return items
