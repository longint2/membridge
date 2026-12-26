"""Command-line interface for MemBridge."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from . import __version__
from .adapters import ADAPTER_CLASSES
from .doctor import run_doctor
from .sync import render_synced_markdown, scan_all, sync_memories
from .watch import watch_and_sync
from .web.server import serve_ui

try:
    from rich.console import Console
    from rich.markup import escape as rich_escape
    from rich.panel import Panel
    from rich.table import Table

    HAS_RICH = True
except ImportError:  # pragma: no cover
    HAS_RICH = False


def _parse_csv(value: str) -> list[str]:
    if value.strip().lower() == "all":
        return list(ADAPTER_CLASSES.keys())
    return [part.strip().lower() for part in value.split(",") if part.strip()]


def _cmd_status(args: argparse.Namespace) -> int:
    home = Path(args.home) if args.home else None
    statuses, memories = scan_all(home=home)
    if args.json:
        print(
            json.dumps(
                {
                    "harnesses": [s.to_dict() for s in statuses],
                    "total_memories": len(memories),
                    "total_tokens": sum(m.token_estimate for m in memories),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if HAS_RICH:
        console = Console()
        table = Table(title="MemBridge — Detected Harnesses & Native Memories")
        table.add_column("Harness", style="bold cyan")
        table.add_column("Detected")
        table.add_column("Memories", justify="right")
        table.add_column("Est. Tokens", justify="right")
        table.add_column("Sync Target")
        for s in statuses:
            table.add_row(
                f"{s.display_name} ({s.name})",
                "[green]yes[/green]" if s.detected else "[dim]no[/dim]",
                str(s.memory_count),
                str(s.total_tokens),
                s.target_path,
            )
        console.print(table)
    else:
        for s in statuses:
            print(
                f"{s.name:10} detected={str(s.detected):5} memories={s.memory_count:3} "
                f"tokens={s.total_tokens:5} target={s.target_path}"
            )
    return 0


def _cmd_list(args: argparse.Namespace) -> int:
    home = Path(args.home) if args.home else None
    harnesses = _parse_csv(args.harness) if args.harness else None
    _, memories = scan_all(home=home, harnesses=harnesses)
    if args.query:
        q = args.query.lower()
        memories = [
            m
            for m in memories
            if q in m.title.lower() or q in m.content.lower() or q in m.project.lower()
        ]

    if args.json:
        print(json.dumps([m.to_dict() for m in memories], ensure_ascii=False, indent=2))
        return 0

    if HAS_RICH:
        console = Console()
        table = Table(title=f"Native Memories ({len(memories)})")
        table.add_column("Harness", style="cyan")
        table.add_column("Category", style="magenta")
        table.add_column("Scope / Project")
        table.add_column("Title", style="bold")
        table.add_column("Tokens", justify="right")
        for m in memories:
            scope = f"{m.scope}:{m.project}" if m.project else m.scope
            table.add_row(m.harness, m.category, scope, m.title, str(m.token_estimate))
        console.print(table)
    else:
        for m in memories:
            print(f"[{m.harness}] ({m.category}) {m.title} (~{m.token_estimate} tok)")
    return 0


def _cmd_doctor(args: argparse.Namespace) -> int:
    home = Path(args.home) if args.home else None
    issues = run_doctor(home=home)
    if args.json:
        print(json.dumps([i.to_dict() for i in issues], ensure_ascii=False, indent=2))
        return 0

    if not issues:
        print("All clear! No memory issues detected.")
        return 0

    if HAS_RICH:
        console = Console()
        table = Table(title=f"MemBridge Doctor ({len(issues)} findings)")
        table.add_column("Severity", style="bold")
        table.add_column("Code")
        table.add_column("Details")
        colors = {"error": "red", "warning": "yellow", "info": "blue"}
        for issue in issues:
            color = colors.get(issue.severity, "white")
            table.add_row(
                f"[{color}]{issue.severity.upper()}[/{color}]",
                issue.code,
                rich_escape(issue.message),
            )
        console.print(table)
    else:
        for issue in issues:
            print(f"[{issue.severity.upper()}] {issue.code}: {issue.message}")
    return 0


def _cmd_sync(args: argparse.Namespace) -> int:
    home = Path(args.home) if args.home else None
    sources = _parse_csv(args.source)
    targets = _parse_csv(args.to)
    apply = not args.dry_run
    redact = not args.no_redact

    memory_ids: set[str] | None = None
    if args.scope in ("global", "project"):
        _, items = scan_all(home=home, harnesses=sources)
        memory_ids = {m.id for m in items if m.scope == args.scope}

    results = sync_memories(
        source_harnesses=sources,
        target_harnesses=targets,
        home=home,
        memory_ids=memory_ids,
        redact=redact,
        apply=apply,
    )

    if args.json:
        print(json.dumps([r.to_dict() for r in results], ensure_ascii=False, indent=2))
        return 0

    mode = "DRY-RUN" if args.dry_run else "APPLIED"
    for res in results:
        status = "changed" if res.changed else "up-to-date"
        header = (
            f"[{mode}] -> {res.target_harness} ({res.target_path}) | "
            f"items={res.item_count} | redacted={res.redacted_count} | {status}"
        )
        if res.backup_path:
            header += f" | backup={res.backup_path}"
        if HAS_RICH:
            console = Console()
            console.print(Panel(res.diff or "(no changes)", title=header, expand=False))
        else:
            print(header)
            if res.diff:
                print(res.diff)
    return 0


def _cmd_export(args: argparse.Namespace) -> int:
    home = Path(args.home) if args.home else None
    sources = _parse_csv(args.source)
    _, memories = scan_all(home=home, harnesses=sources)
    md, redacted = render_synced_markdown(memories, redact=not args.no_redact)
    if args.output:
        Path(args.output).write_text(md + "\n", encoding="utf-8")
        print(f"Exported {len(memories)} memories ({redacted} secrets redacted) to {args.output}")
    else:
        print(md)
    return 0


def _cmd_watch(args: argparse.Namespace) -> int:
    home = Path(args.home) if args.home else None
    sources = _parse_csv(args.source)
    targets = _parse_csv(args.to)
    watch_and_sync(
        source_harnesses=sources,
        target_harnesses=targets,
        home=home,
        interval=args.interval,
        redact=not args.no_redact,
        scope_filter=args.scope,
        once=args.once,
    )
    return 0


def _cmd_ui(args: argparse.Namespace) -> int:
    home = Path(args.home) if args.home else None
    serve_ui(host=args.host, port=args.port, home=home, open_browser=not args.no_open)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="membridge",
        description="Visual native memory manager and cross-harness sync bridge.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "--home",
        help="Override home directory (useful for testing or portable profiles).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_status = sub.add_parser("status", help="Show detected harnesses and native memory counts.")
    p_status.add_argument("--json", action="store_true", help="Output JSON.")
    p_status.set_defaults(func=_cmd_status)

    p_list = sub.add_parser("list", help="List native memories across harnesses.")
    p_list.add_argument("--harness", help="Filter by comma-separated harnesses (or 'all').")
    p_list.add_argument("-q", "--query", help="Search memories by keyword.")
    p_list.add_argument("--json", action="store_true", help="Output JSON.")
    p_list.set_defaults(func=_cmd_list)

    p_doctor = sub.add_parser("doctor", help="Audit memories for secrets, duplicates, and bloat.")
    p_doctor.add_argument("--json", action="store_true", help="Output JSON.")
    p_doctor.set_defaults(func=_cmd_doctor)

    p_sync = sub.add_parser("sync", help="Sync native memories across harnesses safely.")
    p_sync.add_argument(
        "--from",
        dest="source",
        default="all",
        help="Source harness(es), comma-separated or 'all' (default: all).",
    )
    p_sync.add_argument(
        "--to",
        required=True,
        help="Target harness(es), comma-separated or 'all' (e.g. opencode,claude).",
    )
    p_sync.add_argument(
        "--scope",
        choices=["all", "global", "project"],
        default="all",
        help="Sync only global, project, or all memories (default: all).",
    )
    p_sync.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview unified diffs without modifying any files.",
    )
    p_sync.add_argument(
        "--no-redact",
        action="store_true",
        help="Disable automatic secret redaction (not recommended).",
    )
    p_sync.add_argument("--json", action="store_true", help="Output JSON.")
    p_sync.set_defaults(func=_cmd_sync)

    p_watch = sub.add_parser("watch", help="Watch native memory files and auto-sync changes.")
    p_watch.add_argument("--from", dest="source", default="all", help="Source harness(es) or 'all'.")
    p_watch.add_argument("--to", required=True, help="Target harness(es) or 'all'.")
    p_watch.add_argument("--interval", type=float, default=2.0, help="Poll interval in seconds.")
    p_watch.add_argument(
        "--scope",
        choices=["all", "global", "project"],
        default="all",
        help="Sync only global, project, or all memories.",
    )
    p_watch.add_argument("--no-redact", action="store_true", help="Disable secret redaction.")
    p_watch.add_argument("--once", action="store_true", help="Run a single sync pass and exit.")
    p_watch.set_defaults(func=_cmd_watch)

    p_export = sub.add_parser("export", help="Export merged memories to Markdown / AGENTS.md.")
    p_export.add_argument("--from", dest="source", default="all", help="Source harness(es).")
    p_export.add_argument("-o", "--output", help="Output file path (prints to stdout if omitted).")
    p_export.add_argument("--no-redact", action="store_true", help="Disable secret redaction.")
    p_export.set_defaults(func=_cmd_export)

    p_ui = sub.add_parser("ui", help="Launch the local Visual Memory Dashboard in your browser.")
    p_ui.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1).")
    p_ui.add_argument("--port", type=int, default=8765, help="Bind port (default: 8765).")
    p_ui.add_argument("--no-open", action="store_true", help="Do not auto-open the browser.")
    p_ui.set_defaults(func=_cmd_ui)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
