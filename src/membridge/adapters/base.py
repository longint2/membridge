"""Base adapter interface and shared Markdown helpers for MemBridge."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
import re

from ..models import HarnessStatus, MemoryItem

MANAGED_START = "<!-- membridge:start -->"
MANAGED_END = "<!-- membridge:end -->"

_MANAGED_BLOCK_RE = re.compile(
    rf"\n?{re.escape(MANAGED_START)}.*?{re.escape(MANAGED_END)}\n?",
    re.DOTALL,
)

_FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n?(.*)\Z", re.DOTALL)


def strip_managed_block(text: str) -> str:
    """Remove any MemBridge managed sync section so synced text is not re-imported."""
    return _MANAGED_BLOCK_RE.sub("\n", text).strip()


def upsert_managed_block(existing_text: str, block_body: str) -> str:
    """Insert or replace the MemBridge managed section without touching native content."""
    block = f"{MANAGED_START}\n{block_body.strip()}\n{MANAGED_END}"
    if MANAGED_START in existing_text and MANAGED_END in existing_text:
        pattern = re.compile(
            rf"{re.escape(MANAGED_START)}.*?{re.escape(MANAGED_END)}",
            re.DOTALL,
        )
        updated = pattern.sub(lambda _: block, existing_text, count=1)
        return updated.rstrip() + "\n"
    base = existing_text.rstrip()
    if not base:
        return block + "\n"
    return f"{base}\n\n{block}\n"


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Parse simple key: value YAML frontmatter without requiring PyYAML."""
    match = _FRONTMATTER_RE.match(text)
    if not match:
        return {}, text
    raw_meta, body = match.group(1), match.group(2)
    meta: dict[str, str] = {}
    for line in raw_meta.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        meta[key.strip().lower()] = value.strip().strip('"').strip("'")
    return meta, body.strip()


def first_heading(text: str, fallback: str) -> str:
    """Extract the first Markdown heading from text, or return fallback."""
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            title = stripped.lstrip("#").strip()
            if title:
                return title
    return fallback


class BaseAdapter(ABC):
    """Abstract adapter for reading/writing one coding-agent harness's native memory."""

    name: str
    display_name: str

    def __init__(self, home: Path | None = None) -> None:
        self.home = Path(home) if home is not None else Path.home()

    @abstractmethod
    def root_path(self) -> Path:
        """Primary local directory for this harness."""

    @abstractmethod
    def target_path(self) -> Path:
        """Default native file where synced memories are written."""

    def is_detected(self) -> bool:
        return self.root_path().exists()

    @abstractmethod
    def load_memories(self) -> list[MemoryItem]:
        """Discover and return all native MemoryItems from this harness."""

    def status(self) -> HarnessStatus:
        items = self.load_memories() if self.is_detected() else []
        return HarnessStatus(
            name=self.name,
            display_name=self.display_name,
            detected=self.is_detected(),
            root_path=str(self.root_path()),
            memory_count=len(items),
            total_tokens=sum(item.token_estimate for item in items),
            target_path=str(self.target_path()),
        )
