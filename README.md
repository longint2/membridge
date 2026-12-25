# MemBridge

**Visual native memory manager and cross-harness sync bridge for Codex CLI, Claude Code, OpenCode, and Gemini CLI.**

> Keep using each coding agent's **native** memory system. MemBridge discovers, visualizes, audits, and safely syncs memories across harnesses — **zero external DB, zero cloud, zero extra LLM token cost.**

## Why MemBridge?

Most developers now mix multiple coding harnesses (**Codex CLI**, **Claude Code**, **OpenCode**, **Gemini CLI**). Each harness already has its own native memory format, stored in isolated folders:

| Harness | Native Memory Sources Read | Safe Managed Sync Target |
| :--- | :--- | :--- |
| **Codex CLI** | `~/.codex/AGENTS.md`, `~/.codex/memories(_v2)/*.md`, `~/.codex/memories_1.sqlite` (`stage1_outputs`) | `~/.codex/AGENTS.md` |
| **Claude Code** | `~/.claude/CLAUDE.md`, `~/.claude/projects/*/memory/*.md` (YAML frontmatter aware) | `~/.claude/CLAUDE.md` |
| **OpenCode** | `~/.config/opencode/AGENTS.md`, `~/.local/share/opencode/memories(_v2)/*.md` | `~/.config/opencode/AGENTS.md` |
| **Gemini CLI / Rules** | `~/.gemini/GEMINI.md`, `~/.gemini/config/rules/*.md` | `~/.gemini/GEMINI.md` |

Instead of forcing you onto yet another heavy MCP memory server that duplicates native memory and burns context tokens, **MemBridge bridges your native memories directly**:

- **Visual Memory Dashboard (`membridge ui`)**: Inspect every memory across all harnesses in a local dark-mode web UI (zero Node/build step, pure Python stdlib), filter by harness/keyword, select exact items, preview unified diffs, and sync with one click.
- **Non-destructive Managed Sync**: Writes only inside `<!-- membridge:start --> ... <!-- membridge:end -->` blocks, strips managed blocks on read (100% idempotent, zero feedback loops), and creates automatic timestamped backups in `~/.membridge/backups/`.
- **Built-in Secret Redaction & Doctor (`membridge doctor`)**: Automatically scans and redacts leaked API keys/tokens (OpenAI, Anthropic, GitHub, AWS, Bearer, private keys, inline passwords) before syncing, and flags duplicates and token bloat.
- **Agent-Friendly**: Ships with `SKILL.md` and `--json` output on every CLI command.

## Quickstart

```bash
# Install in editable mode (or via pipx / uvx once published)
pip install -e .

# 1. Check detected harnesses and token footprint
membridge status

# 2. List & search all native memories
membridge list
membridge list --harness claude,codex -q "ssh"

# 3. Audit for leaked secrets, duplicates, and token bloat
membridge doctor

# 4. Preview syncing Codex memories into OpenCode and Claude Code
membridge sync --from codex --to opencode,claude --dry-run

# 5. Apply sync (auto-backup + secret redaction enabled by default)
membridge sync --from codex --to opencode,claude

# 6. Launch the Visual Memory Dashboard at http://127.0.0.1:8765
membridge ui
```

## Development & Tests

```bash
pytest -q
```

## License

MIT
