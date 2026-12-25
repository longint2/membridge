"""Memory health audit (`membridge doctor`) across all harnesses."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from .models import DoctorIssue, MemoryItem
from .redaction import scan_memories
from .sync import scan_all

TOKEN_BLOAT_THRESHOLD = 1200


def diagnose_memories(items: list[MemoryItem]) -> list[DoctorIssue]:
    """Inspect memories for leaked secrets, cross-harness duplicates, and token bloat."""
    issues: list[DoctorIssue] = []

    # 1. Secret / credential leaks
    for finding in scan_memories(items):
        issues.append(
            DoctorIssue(
                severity="error",
                code="secret_detected",
                message=(
                    f"Potential secret ({finding.rule}: {finding.snippet}) detected in "
                    f"[{finding.harness}] {finding.source_path}. "
                    "MemBridge will redact it automatically during sync."
                ),
                memory_ids=[finding.memory_id],
                harnesses=[finding.harness],
            )
        )

    # 2. Exact/normalized duplicates across memories
    by_fp: dict[str, list[MemoryItem]] = defaultdict(list)
    for item in items:
        by_fp[item.fingerprint].append(item)

    for group in by_fp.values():
        if len(group) > 1:
            harnesses = sorted({m.harness for m in group})
            titles = ", ".join(f"[{m.harness}] {m.title}" for m in group)
            issues.append(
                DoctorIssue(
                    severity="warning",
                    code="duplicate",
                    message=f"Duplicate memory content found across {len(group)} entries: {titles}",
                    memory_ids=[m.id for m in group],
                    harnesses=harnesses,
                )
            )

    # 3. Token bloat
    for item in items:
        tokens = item.token_estimate
        if tokens >= TOKEN_BLOAT_THRESHOLD:
            issues.append(
                DoctorIssue(
                    severity="warning",
                    code="token_bloat",
                    message=(
                        f"[{item.harness}] '{item.title}' is ~{tokens} tokens "
                        f"(threshold: {TOKEN_BLOAT_THRESHOLD}). Consider trimming to save context."
                    ),
                    memory_ids=[item.id],
                    harnesses=[item.harness],
                )
            )
        elif len(item.content.strip()) < 15:
            issues.append(
                DoctorIssue(
                    severity="info",
                    code="empty_memory",
                    message=f"[{item.harness}] '{item.title}' is very short (<15 chars) and may be a stub.",
                    memory_ids=[item.id],
                    harnesses=[item.harness],
                )
            )

    severity_order = {"error": 0, "warning": 1, "info": 2}
    issues.sort(key=lambda i: (severity_order.get(i.severity, 9), i.code))
    return issues


def run_doctor(home: Path | None = None) -> list[DoctorIssue]:
    """Scan all harnesses and run health diagnostics."""
    _, items = scan_all(home=home)
    return diagnose_memories(items)
