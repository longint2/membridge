"""Codex CLI / Desktop native memory, skills, goals, and automations adapter (~/.codex)."""

from __future__ import annotations

from pathlib import Path
import re
import sqlite3

from ..models import MemoryItem
from .base import BaseAdapter, first_heading, parse_frontmatter, strip_managed_block


class CodexAdapter(BaseAdapter):
    name = "codex"
    display_name = "Codex"

    def root_path(self) -> Path:
        return self.home / ".codex"

    def target_path(self) -> Path:
        return self.root_path() / "AGENTS.md"

    def load_memories(self) -> list[MemoryItem]:
        root = self.root_path()
        if not root.exists():
            return []

        items: list[MemoryItem] = []

        # 1. Global AGENTS.md
        agents_md = root / "AGENTS.md"
        if agents_md.is_file():
            raw = strip_managed_block(agents_md.read_text(encoding="utf-8", errors="ignore"))
            if raw:
                items.append(
                    MemoryItem(
                        id="codex:global:AGENTS.md",
                        harness=self.name,
                        title=first_heading(raw, "Codex Global Instructions (AGENTS.md)"),
                        content=raw,
                        source_path=str(agents_md),
                        scope="global",
                        category="instructions",
                        updated_at=agents_md.stat().st_mtime,
                    )
                )

        # 2. Markdown memories in ~/.codex/memories and ~/.codex/memories_v2
        for folder_name in ("memories_v2", "memories"):
            mem_dir = root / folder_name
            if not mem_dir.is_dir():
                continue
            for md_file in sorted(mem_dir.rglob("*.md")):
                rel = md_file.relative_to(root).as_posix()
                raw = strip_managed_block(md_file.read_text(encoding="utf-8", errors="ignore"))
                if not raw:
                    continue
                category = "summary" if "summary" in md_file.name.lower() else "memory"
                items.append(
                    MemoryItem(
                        id=f"codex:{rel}",
                        harness=self.name,
                        title=first_heading(raw, md_file.stem.replace("_", " ").title()),
                        content=raw,
                        source_path=str(md_file),
                        scope="global",
                        category=category,
                        updated_at=md_file.stat().st_mtime,
                    )
                )

        # 3. SQLite stage1_outputs in ~/.codex/memories_1.sqlite (read-only)
        sqlite_path = root / "memories_1.sqlite"
        if sqlite_path.is_file():
            items.extend(self._load_sqlite_memories(sqlite_path))

        # 4. User custom skills in ~/.codex/skills/*/SKILL.md (skip .system)
        skills_dir = root / "skills"
        if skills_dir.is_dir():
            for skill_dir in sorted(skills_dir.iterdir()):
                if not skill_dir.is_dir() or skill_dir.name.startswith("."):
                    continue
                skill_md = skill_dir / "SKILL.md"
                if not skill_md.is_file():
                    continue
                raw = strip_managed_block(skill_md.read_text(encoding="utf-8", errors="ignore"))
                if not raw:
                    continue
                meta, body = parse_frontmatter(raw)
                title = meta.get("name") or first_heading(body or raw, skill_dir.name)
                items.append(
                    MemoryItem(
                        id=f"codex:skill:{skill_dir.name}",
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

        # 5. Active thread goals in ~/.codex/goals_1.sqlite
        goals_db = root / "goals_1.sqlite"
        if goals_db.is_file():
            items.extend(self._load_goals(goals_db))

        # 6. Automations in ~/.codex/automations/*/automation.toml
        auto_dir = root / "automations"
        if auto_dir.is_dir():
            for sub in sorted(auto_dir.iterdir()):
                toml_file = sub / "automation.toml"
                if not toml_file.is_file():
                    continue
                raw = toml_file.read_text(encoding="utf-8", errors="ignore").strip()
                if not raw:
                    continue
                name_match = re.search(r'(?m)^name\s*=\s*"([^"]+)"', raw)
                title = name_match.group(1) if name_match else f"Automation {sub.name[:8]}"
                items.append(
                    MemoryItem(
                        id=f"codex:automation:{sub.name}",
                        harness=self.name,
                        title=f"Automation: {title}",
                        content=raw,
                        source_path=str(toml_file),
                        scope="global",
                        category="automation",
                        updated_at=toml_file.stat().st_mtime,
                        read_only=True,
                    )
                )

        return items

    def _load_sqlite_memories(self, sqlite_path: Path) -> list[MemoryItem]:
        results: list[MemoryItem] = []
        try:
            con = sqlite3.connect(f"file:{sqlite_path}?mode=ro", uri=True)
            con.row_factory = sqlite3.Row
            tables = {
                row[0]
                for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")
            }
            if "stage1_outputs" not in tables:
                con.close()
                return []

            rows = con.execute(
                """
                SELECT thread_id, source_updated_at, raw_memory, rollout_summary, rollout_slug, generated_at
                FROM stage1_outputs
                ORDER BY source_updated_at DESC
                """
            ).fetchall()
            con.close()
        except sqlite3.Error:
            return []

        for row in rows:
            body = (row["rollout_summary"] or row["raw_memory"] or "").strip()
            if not body:
                continue
            slug = row["rollout_slug"] or row["thread_id"][:12]
            results.append(
                MemoryItem(
                    id=f"codex:sqlite:{row['thread_id']}",
                    harness=self.name,
                    title=first_heading(body, f"Codex Rollout: {slug}"),
                    content=body,
                    source_path=f"{sqlite_path}#stage1_outputs/{row['thread_id']}",
                    scope="global",
                    category="memory",
                    updated_at=float(row["source_updated_at"] or row["generated_at"] or 0),
                    read_only=True,
                    metadata={"thread_id": row["thread_id"], "slug": slug},
                )
            )
        return results

    def _load_goals(self, goals_db: Path) -> list[MemoryItem]:
        results: list[MemoryItem] = []
        try:
            con = sqlite3.connect(f"file:{goals_db}?mode=ro", uri=True)
            con.row_factory = sqlite3.Row
            tables = {
                row[0]
                for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")
            }
            if "thread_goals" not in tables:
                con.close()
                return []
            rows = con.execute(
                """
                SELECT thread_id, goal_id, objective, status, updated_at_ms
                FROM thread_goals
                ORDER BY updated_at_ms DESC
                """
            ).fetchall()
            con.close()
        except sqlite3.Error:
            return []

        for row in rows:
            objective = (row["objective"] or "").strip()
            if not objective:
                continue
            ts = float(row["updated_at_ms"] or 0) / 1000.0
            results.append(
                MemoryItem(
                    id=f"codex:goal:{row['goal_id']}",
                    harness=self.name,
                    title=first_heading(objective, f"Codex Goal ({row['status']})"),
                    content=objective,
                    source_path=f"{goals_db}#thread_goals/{row['goal_id']}",
                    scope="global",
                    category="goal",
                    updated_at=ts,
                    read_only=True,
                )
            )
        return results
