"""Core cross-harness scanning, deduplication, and safe managed-block sync engine."""

from __future__ import annotations

from datetime import datetime, timezone
import difflib
from pathlib import Path
import shutil
from typing import Iterable

from .adapters import get_adapter, get_adapters
from .adapters.base import upsert_managed_block
from .models import HarnessStatus, MemoryItem, SyncTargetResult
from .redaction import redact_text


def scan_all(
    home: Path | None = None,
    harnesses: Iterable[str] | None = None,
) -> tuple[list[HarnessStatus], list[MemoryItem]]:
    """Scan all (or selected) harnesses and return statuses + native MemoryItems."""
    adapters = get_adapters(home=home)
    selected = (
        [h.strip().lower() for h in harnesses] if harnesses is not None else list(adapters.keys())
    )
    statuses: list[HarnessStatus] = []
    memories: list[MemoryItem] = []
    for name in selected:
        adapter = adapters.get(name)
        if adapter is None:
            raise ValueError(f"Unknown harness '{name}'. Supported: {', '.join(adapters)}")
        items = adapter.load_memories() if adapter.is_detected() else []
        statuses.append(
            HarnessStatus(
                name=adapter.name,
                display_name=adapter.display_name,
                detected=adapter.is_detected(),
                root_path=str(adapter.root_path()),
                memory_count=len(items),
                total_tokens=sum(i.token_estimate for i in items),
                target_path=str(adapter.target_path()),
            )
        )
        memories.extend(items)
    memories.sort(key=lambda m: (m.updated_at, m.harness, m.title), reverse=True)
    return statuses, memories


def deduplicate_memories(items: Iterable[MemoryItem]) -> list[MemoryItem]:
    """Deduplicate memories by normalized content fingerprint, keeping the newest copy."""
    ordered = sorted(items, key=lambda m: m.updated_at, reverse=True)
    seen: set[str] = set()
    unique: list[MemoryItem] = []
    for item in ordered:
        fp = item.fingerprint
        if fp in seen:
            continue
        seen.add(fp)
        unique.append(item)
    return unique


def render_synced_markdown(
    items: list[MemoryItem],
    redact: bool = True,
) -> tuple[str, int]:
    """Render selected MemoryItems into a compact, structured Markdown block."""
    if not items:
        return "", 0

    lines: list[str] = [
        "## Shared Cross-Harness Memory (Synced by MemBridge)",
        "",
        "_Managed automatically by `membridge`. Edit native source memories or re-run `membridge sync`._",
        "",
    ]
    total_redactions = 0
    for item in items:
        title = item.title
        body = item.content.strip()
        if redact:
            title, title_count = redact_text(title)
            body, body_count = redact_text(body)
            total_redactions += title_count + body_count
        meta_bits = [f"source: `{item.harness}`", f"category: `{item.category}`"]
        if item.project:
            meta_bits.append(f"project: `{item.project}`")
        lines.append(f"### {title}")
        lines.append(f"<!-- {', '.join(meta_bits)} -->")
        lines.append("")
        lines.append(body)
        lines.append("")

    return "\n".join(lines).strip(), total_redactions


def _backup_file(target_path: Path, home: Path) -> str:
    if not target_path.exists():
        return ""
    backup_root = home / ".membridge" / "backups"
    backup_root.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
    safe_name = target_path.as_posix().lstrip("/").replace("/", "__")
    dest = backup_root / f"{stamp}__{safe_name}"
    seq = 1
    while dest.exists():
        dest = backup_root / f"{stamp}_{seq}__{safe_name}"
        seq += 1
    shutil.copy2(target_path, dest)
    return str(dest)


def sync_memories(
    source_harnesses: Iterable[str],
    target_harnesses: Iterable[str],
    *,
    home: Path | None = None,
    memory_ids: set[str] | None = None,
    redact: bool = True,
    apply: bool = False,
) -> list[SyncTargetResult]:
    """Preview (apply=False) or execute (apply=True) cross-harness memory sync."""
    resolved_home = Path(home) if home is not None else Path.home()
    sources = [h.strip().lower() for h in source_harnesses if h.strip()]
    targets = [h.strip().lower() for h in target_harnesses if h.strip()]

    _, all_items = scan_all(home=resolved_home, harnesses=sources)
    if memory_ids is not None:
        all_items = [item for item in all_items if item.id in memory_ids]

    results: list[SyncTargetResult] = []
    for target_name in targets:
        adapter = get_adapter(target_name, home=resolved_home)
        target_file = adapter.target_path()

        # Exclude items originating from the same target harness to avoid self-duplication.
        eligible = deduplicate_memories(
            [item for item in all_items if item.harness != target_name]
        )

        existing = (
            target_file.read_text(encoding="utf-8", errors="ignore")
            if target_file.is_file()
            else ""
        )

        if not eligible:
            results.append(
                SyncTargetResult(
                    target_harness=target_name,
                    target_path=str(target_file),
                    item_count=0,
                    redacted_count=0,
                    changed=False,
                    diff="",
                    applied=False,
                )
            )
            continue

        block_body, redacted_count = render_synced_markdown(eligible, redact=redact)
        base_existing = existing
        if not base_existing and target_file.suffix.lower() == ".mdc":
            base_existing = (
                "---\n"
                "description: Cross-harness shared memories synced by MemBridge\n"
                "alwaysApply: true\n"
                "---"
            )
        proposed = upsert_managed_block(base_existing, block_body)
        changed = proposed != existing

        diff = "".join(
            difflib.unified_diff(
                existing.splitlines(keepends=True),
                proposed.splitlines(keepends=True),
                fromfile=f"a/{target_file.name}",
                tofile=f"b/{target_file.name}",
            )
        )

        backup_path = ""
        applied = False
        if apply and changed:
            target_file.parent.mkdir(parents=True, exist_ok=True)
            backup_path = _backup_file(target_file, resolved_home)
            target_file.write_text(proposed, encoding="utf-8")
            applied = True

        results.append(
            SyncTargetResult(
                target_harness=target_name,
                target_path=str(target_file),
                item_count=len(eligible),
                redacted_count=redacted_count,
                changed=changed,
                diff=diff,
                backup_path=backup_path,
                applied=applied,
            )
        )

    return results
