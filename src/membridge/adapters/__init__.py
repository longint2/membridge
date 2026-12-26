"""Adapter registry for supported coding-agent harnesses."""

from __future__ import annotations

from pathlib import Path

from .antigravity import AntigravityAdapter
from .base import BaseAdapter
from .claude import ClaudeAdapter
from .codex import CodexAdapter
from .cursor import CursorAdapter
from .gemini import GeminiAdapter
from .opencode import OpenCodeAdapter
from .windsurf import WindsurfAdapter

ADAPTER_CLASSES: dict[str, type[BaseAdapter]] = {
    "codex": CodexAdapter,
    "claude": ClaudeAdapter,
    "antigravity": AntigravityAdapter,
    "opencode": OpenCodeAdapter,
    "cursor": CursorAdapter,
    "windsurf": WindsurfAdapter,
    "gemini": GeminiAdapter,
}


def get_adapters(home: Path | None = None) -> dict[str, BaseAdapter]:
    """Instantiate all registered harness adapters."""
    return {name: cls(home=home) for name, cls in ADAPTER_CLASSES.items()}


def get_adapter(name: str, home: Path | None = None) -> BaseAdapter:
    key = name.strip().lower()
    if key not in ADAPTER_CLASSES:
        supported = ", ".join(sorted(ADAPTER_CLASSES))
        raise ValueError(f"Unknown harness '{name}'. Supported: {supported}")
    return ADAPTER_CLASSES[key](home=home)
