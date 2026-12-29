# MemBridge

[![CI](https://github.com/longint2/membridge/actions/workflows/ci.yml/badge.svg)](https://github.com/longint2/membridge/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen.svg)](#quickstart)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)
[![Live Demo](https://img.shields.io/badge/demo-interactive%20UI-6366f1.svg)](https://longint2.github.io/membridge/)

[English](README.md) · [简体中文](README.zh-CN.md)

**Visual native memory manager and cross-harness sync bridge for Codex, Claude Code, Antigravity, OpenCode, Cursor, Windsurf, and Gemini CLI.**

> Keep using each coding agent's **native** memory system. MemBridge discovers, visualizes, audits, and safely syncs native memories across harnesses — **zero external DB, zero cloud, zero extra LLM token cost.**
>
> **[Try the Interactive Browser Demo &rarr;](https://longint2.github.io/membridge/)** (no install required)

## Preview

### Dark Mode (English — Visual Dashboard, Quick Guide & Markdown Inspector)
![MemBridge Dark Mode Dashboard](docs/screenshots/dashboard-dark.png)

### Light Mode (中文 — Markdown Table Rendering & Redacted Unified Diff Preview)
![MemBridge Light Mode Dashboard](docs/screenshots/dashboard-light.png)

## Why MemBridge?

Most developers now mix multiple coding harnesses (**Codex**, **Claude Code**, **Antigravity**, **OpenCode**, **Gemini CLI**). Each harness stores its own memories, rules, and custom skills in isolated local paths:

| Harness | Native Sources Read | Safe Managed Sync Target |
| :--- | :--- | :--- |
| **Codex** | `~/.codex/AGENTS.md`, `~/.codex/memories(_v2)/*.md`, `~/.codex/memories_1.sqlite` (`stage1_outputs`), `~/.codex/skills/*/SKILL.md`, `~/.codex/goals_1.sqlite`, `~/.codex/automations/*/automation.toml` | `~/.codex/AGENTS.md` |
| **Claude Code** | `~/.claude/CLAUDE.md`, `~/.claude/projects/*/memory/*.md` (YAML frontmatter aware) | `~/.claude/CLAUDE.md` |
| **Antigravity** | `~/.gemini/config/rules/*.md`, `~/.gemini/antigravity/brain/*/*.md`, custom `SKILL.md` | `~/.gemini/config/rules/membridge-synced.md` |
| **OpenCode** | `~/.config/opencode/AGENTS.md`, `~/.local/share/opencode/memories(_v2)/*.md` | `~/.config/opencode/AGENTS.md` |
| **Cursor** | `~/.cursor/rules/*.mdc`, `~/.cursor/rules/*.md`, `~/.cursorrules` | `~/.cursor/rules/membridge-synced.mdc` (`alwaysApply: true`) |
| **Windsurf** | `~/.codeium/windsurf/memories/*.md`, `~/.windsurf/rules/*.md` | `~/.codeium/windsurf/memories/global_rules.md` |
| **Gemini CLI** | `~/.gemini/GEMINI.md` | `~/.gemini/GEMINI.md` |

Instead of forcing you onto another heavy MCP memory server that duplicates native memory and burns context tokens, **MemBridge bridges your native memories directly**:

- **Visual Memory Dashboard (`membridge ui`)**: Zero-dependency local web UI (`127.0.0.1`) featuring:
  - **Light & Dark themes** + **Multi-language UI** (`English`, `中文`, `日本語`)
  - **Live Markdown rendering** in the Memory Inspector (with one-click Raw MD toggle)
  - **Category & Harness filters** (Memories / Rules / Skills / Artifacts / Goals)
  - **Interactive Unified Diff preview** & one-click cross-harness sync
  - **Built-in 3-step Quick Guide**
- **Non-destructive Managed Sync**: Writes only inside `<!-- membridge:start --> ... <!-- membridge:end -->` blocks, strips managed blocks on read (100% idempotent, zero feedback loops), and creates automatic timestamped backups in `~/.membridge/backups/`.
- **Built-in Secret Redaction & Doctor (`membridge doctor`)**: Automatically detects and redacts leaked API keys/tokens (OpenAI, Anthropic, GitHub, AWS, Bearer, private keys, inline passwords) before syncing, and flags duplicates and token bloat.
- **Agent-Friendly**: Ships with an installable Agent Skill (`skills/membridge/SKILL.md`) and `--json` output on every CLI command.

## Install as an Agent Skill

MemBridge ships an installable Agent Skill (`skills/membridge/SKILL.md`) for **Codex**, **Claude Code**, **Antigravity**, **OpenCode**, **Cursor**, **Windsurf**, and **Gemini CLI**:

```bash
# Install via the skills CLI
npx skills add longint2/membridge
```

Or copy `skills/membridge/SKILL.md` directly into your harness's skills directory (for example `~/.codex/skills/membridge/SKILL.md` or `~/.claude/skills/membridge/SKILL.md`).

## Quickstart

```bash
# Run immediately without cloning (via uvx)
uvx --from git+https://github.com/longint2/membridge.git membridge ui

# Or install globally with pip
pip install git+https://github.com/longint2/membridge.git

# Or install from source
git clone https://github.com/longint2/membridge.git
cd membridge
pip install -e ".[rich]"

# 1. Launch the Visual Memory Dashboard
membridge ui

# 2. Check detected harnesses and token footprint
membridge status

# 3. List & search all native memories
membridge list
membridge list --harness claude,codex -q "deploy"

# 4. Audit for leaked secrets, duplicates, and token bloat
membridge doctor

# 5. Preview syncing Codex memories into OpenCode and Claude Code
membridge sync --from codex --to opencode,claude --dry-run

# 6. Apply sync (auto-backup + secret redaction enabled by default; optional --scope global)
membridge sync --from codex --to opencode,claude,cursor --scope global

# 7. Live auto-sync watcher (polls every 2s and propagates native memory updates automatically)
membridge watch --from all --to opencode,codex,cursor --scope global
```

## Development & Tests

```bash
pytest -q
```

## License

MIT
