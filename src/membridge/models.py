"""Core data models for MemBridge."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import hashlib
from typing import Any


def estimate_tokens(text: str) -> int:
    """Rough token estimate that handles both ASCII and CJK text reasonably well."""
    if not text:
        return 0
    cjk_chars = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    other_chars = len(text) - cjk_chars
    return max(1, int(cjk_chars * 0.7 + other_chars / 4.0))


def content_fingerprint(text: str) -> str:
    """Compute a normalized SHA-256 prefix for deduplication across harnesses."""
    normalized = " ".join(text.strip().lower().split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]


@dataclass
class MemoryItem:
    """A single native memory unit discovered from a coding agent harness."""

    id: str
    harness: str  # "codex" | "claude" | "opencode" | "gemini"
    title: str
    content: str
    source_path: str
    scope: str = "global"  # "global" | "project"
    project: str = ""
    category: str = "general"  # e.g. "feedback", "project", "user", "summary", "rule"
    description: str = ""
    updated_at: float = 0.0
    read_only: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def token_estimate(self) -> int:
        return estimate_tokens(self.content)

    @property
    def fingerprint(self) -> str:
        return content_fingerprint(self.content)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["token_estimate"] = self.token_estimate
        data["fingerprint"] = self.fingerprint
        return data


@dataclass
class HarnessStatus:
    """Discovery summary for one harness."""

    name: str
    display_name: str
    detected: bool
    root_path: str
    memory_count: int
    total_tokens: int
    target_path: str
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SecretFinding:
    """A potential credential or secret detected in a memory item."""

    rule: str
    snippet: str
    memory_id: str
    harness: str
    source_path: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class DoctorIssue:
    """A health/hygiene finding reported by `membridge doctor`."""

    severity: str  # "error" | "warning" | "info"
    code: str  # "secret_detected" | "duplicate" | "token_bloat" | "empty_memory"
    message: str
    memory_ids: list[str] = field(default_factory=list)
    harnesses: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SyncTargetResult:
    """Result or dry-run preview for writing synced memories to one target harness."""

    target_harness: str
    target_path: str
    item_count: int
    redacted_count: int
    changed: bool
    diff: str
    backup_path: str = ""
    applied: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
