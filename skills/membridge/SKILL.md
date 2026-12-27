---
name: membridge
description: Inspect, audit, and sync native coding-agent memories across Codex, Claude Code, Antigravity, OpenCode, Cursor, Windsurf, and Gemini CLI without replacing native memory systems or burning extra LLM tokens.
---

# MemBridge Skill

Use `membridge` when the user wants to:
- See what native memories, rules, and skills exist across **Codex**, **Claude Code**, **Antigravity**, **OpenCode**, **Cursor**, **Windsurf**, and **Gemini CLI**
- Sync native memories from one harness to another (e.g., Codex -> OpenCode or Claude Code -> Codex)
- Audit native memories for leaked secrets, duplicates, or token bloat
- Launch the local Visual Memory Dashboard (`membridge ui`)

## Common Commands

```bash
# 1. Inspect detected harnesses and estimated context tokens
membridge status

# 2. List or search memories across all harnesses
membridge list
membridge list --harness claude,codex -q "deploy"

# 3. Audit for leaked API keys, duplicates, and oversized memories
membridge doctor

# 4. Preview cross-harness sync safely (never overwrites native content)
membridge sync --from codex --to opencode,claude --dry-run

# 5. Apply sync (auto-backups to ~/.membridge/backups/ and auto-redacts secrets)
membridge sync --from codex --to opencode,claude

# 6. Open the local Visual Memory Dashboard
membridge ui

# 7. Watch and auto-sync native memory changes live
membridge watch --from all --to opencode,codex,cursor --scope global
```

## Safety Rules
- Always run `--dry-run` first when syncing into a harness the user hasn't reviewed yet.
- Keep secret redaction enabled (default) unless the user explicitly asks for `--no-redact`.
