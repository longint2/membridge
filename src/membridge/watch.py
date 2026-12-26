"""Zero-dependency live polling watcher for automatic cross-harness memory sync."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import time
from typing import Callable, Iterable

from .models import SyncTargetResult
from .sync import scan_all, sync_memories


def _snapshot_state(home: Path | None, sources: list[str]) -> dict[str, tuple[str, float]]:
    """Build a lightweight fingerprint + mtime snapshot of all source memories."""
    _, items = scan_all(home=home, harnesses=sources)
    return {item.id: (item.fingerprint, item.updated_at) for item in items}


def watch_and_sync(
    source_harnesses: Iterable[str],
    target_harnesses: Iterable[str],
    *,
    home: Path | None = None,
    interval: float = 2.0,
    redact: bool = True,
    scope_filter: str | None = None,
    once: bool = False,
    on_sync: Callable[[list[SyncTargetResult]], None] | None = None,
) -> list[SyncTargetResult]:
    """Watch source harnesses and automatically sync changes to target harnesses."""
    sources = [h.strip().lower() for h in source_harnesses if h.strip()]
    targets = [h.strip().lower() for h in target_harnesses if h.strip()]

    def _run_cycle() -> list[SyncTargetResult]:
        memory_ids: set[str] | None = None
        if scope_filter in ("global", "project"):
            _, items = scan_all(home=home, harnesses=sources)
            memory_ids = {m.id for m in items if m.scope == scope_filter}
        results = sync_memories(
            source_harnesses=sources,
            target_harnesses=targets,
            home=home,
            memory_ids=memory_ids,
            redact=redact,
            apply=True,
        )
        if on_sync is not None:
            on_sync(results)
        return results

    last_snapshot = _snapshot_state(home, sources)
    initial_results = _run_cycle()
    if once:
        return initial_results

    print(
        f"[{datetime.now().strftime('%H:%M:%S')}] MemBridge watch active "
        f"(sources={','.join(sources)} -> targets={','.join(targets)}, interval={interval}s). "
        "Press Ctrl+C to stop."
    )
    try:
        while True:
            time.sleep(max(0.2, interval))
            current = _snapshot_state(home, sources)
            if current != last_snapshot:
                last_snapshot = current
                results = _run_cycle()
                changed = [r for r in results if r.applied]
                if changed:
                    stamp = datetime.now().strftime("%H:%M:%S")
                    summary = ", ".join(f"{r.target_harness}({r.item_count})" for r in changed)
                    print(f"[{stamp}] Synced updates -> {summary}")
    except KeyboardInterrupt:
        print("\nStopped MemBridge watch.")
    return initial_results
