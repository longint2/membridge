"""Antigravity native rules, brain artifacts, and custom skills adapter (~/.gemini)."""

from __future__ import annotations

import json
from pathlib import Path

from ..models import MemoryItem
from .base import BaseAdapter, first_heading, parse_frontmatter, strip_managed_block


class AntigravityAdapter(BaseAdapter):
    name = "antigravity"
    display_name = "Antigravity"

    def root_path(self) -> Path:
        return self.home / ".gemini" / "antigravity"

    def rules_dir(self) -> Path:
        return self.home / ".gemini" / "config" / "rules"

    def target_path(self) -> Path:
        return self.rules_dir() / "membridge-synced.md"

    def is_detected(self) -> bool:
        return self.root_path().exists() or self.rules_dir().exists()

    def load_memories(self) -> list[MemoryItem]:
        if not self.is_detected():
            return []

        items: list[MemoryItem] = []

        # 1. User rules under ~/.gemini/config/rules/*.md
        rules = self.rules_dir()
        if rules.is_dir():
            for md_file in sorted(rules.glob("*.md")):
                raw = strip_managed_block(md_file.read_text(encoding="utf-8", errors="ignore"))
                if not raw:
                    continue
                items.append(
                    MemoryItem(
                        id=f"antigravity:rule:{md_file.name}",
                        harness=self.name,
                        title=first_heading(raw, md_file.stem.replace("-", " ").title()),
                        content=raw,
                        source_path=str(md_file),
                        scope="global",
                        category="rule",
                        updated_at=md_file.stat().st_mtime,
                    )
                )

        # 2. Brain Markdown artifacts under ~/.gemini/antigravity/brain/<conv_id>/*.md
        brain_dir = self.root_path() / "brain"
        if brain_dir.is_dir():
            for conv_dir in sorted(brain_dir.iterdir()):
                if not conv_dir.is_dir():
                    continue
                for md_file in sorted(conv_dir.glob("*.md")):
                    if not md_file.is_file():
                        continue
                    raw = strip_managed_block(md_file.read_text(encoding="utf-8", errors="ignore"))
                    if not raw:
                        continue
                    summary = ""
                    meta_file = conv_dir / f"{md_file.name}.metadata.json"
                    if meta_file.is_file():
                        try:
                            meta_data = json.loads(meta_file.read_text(encoding="utf-8", errors="ignore"))
                            summary = str(meta_data.get("Summary") or meta_data.get("summary") or "")
                        except json.JSONDecodeError:
                            summary = ""
                    items.append(
                        MemoryItem(
                            id=f"antigravity:brain:{conv_dir.name[:8]}:{md_file.name}",
                            harness=self.name,
                            title=first_heading(raw, md_file.stem.replace("_", " ").replace("-", " ")),
                            content=raw,
                            source_path=str(md_file),
                            scope="project",
                            project=f"brain/{conv_dir.name[:8]}",
                            category="artifact",
                            description=summary,
                            updated_at=md_file.stat().st_mtime,
                            read_only=True,
                        )
                    )

        # 3. Custom skills under ~/.gemini/config/skills/*/SKILL.md and ~/.gemini/antigravity/skills/*/SKILL.md
        seen_skills: set[str] = set()
        for skills_root in (
            self.home / ".gemini" / "config" / "skills",
            self.root_path() / "skills",
        ):
            if not skills_root.is_dir():
                continue
            for skill_dir in sorted(skills_root.iterdir()):
                if not skill_dir.is_dir() or skill_dir.name.startswith("."):
                    continue
                if skill_dir.name in seen_skills:
                    continue
                skill_md = skill_dir / "SKILL.md"
                if not skill_md.is_file():
                    continue
                raw = strip_managed_block(skill_md.read_text(encoding="utf-8", errors="ignore"))
                if not raw:
                    continue
                seen_skills.add(skill_dir.name)
                meta, body = parse_frontmatter(raw)
                title = meta.get("name") or first_heading(body or raw, skill_dir.name)
                items.append(
                    MemoryItem(
                        id=f"antigravity:skill:{skill_dir.name}",
                        harness=self.name,
                        title=f"Skill: {title}",
                        content=body or raw,
                        source_path=str(skill_md),
                        scope="global",
                        category="skill",
                        description=meta.get("description", ""),
                        updated_at=skill_md.stat().st_mtime,
                    )
                )

        return items
