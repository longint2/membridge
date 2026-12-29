# MemBridge

[![CI](https://github.com/longint2/membridge/actions/workflows/ci.yml/badge.svg)](https://github.com/longint2/membridge/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen.svg)](#快速开始)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)
[![Live Demo](https://img.shields.io/badge/demo-interactive%20UI-6366f1.svg)](https://longint2.github.io/membridge/)

[English](README.md) · **简体中文**

**面向 Codex、Claude Code、Antigravity、OpenCode、Cursor、Windsurf 与 Gemini CLI 的可视化原生记忆管理器及跨工具同步桥。**

> 继续使用每个 Coding Agent 各自的**原生**记忆系统。MemBridge 负责自动发现、可视化浏览、安全审计并跨工具同步本地原生记忆 —— **零外部数据库、零云端上传、零额外 LLM Token 消耗。**
>
> **[在线体验交互式浏览器 Demo &rarr;](https://longint2.github.io/membridge/)**（无需安装）

## 界面预览

### 浅色模式（中文界面 — Markdown 表格渲染与脱敏 Unified Diff 预览）
![MemBridge 浅色模式仪表盘](docs/screenshots/dashboard-light.png)

### 深色模式（English — 可视化仪表盘、快速上手引导与 Markdown 检查器）
![MemBridge 深色模式仪表盘](docs/screenshots/dashboard-dark.png)

## 为什么选择 MemBridge？

如今大多数开发者都会同时混用多个编程 Agent 工具（**Codex**、**Claude Code**、**Antigravity**、**OpenCode**、**Cursor**、**Windsurf**、**Gemini CLI**），而每个工具都把自己的记忆、规则和自定义 Skill 分散存放在彼此隔离的本地路径中：

| 工具（Harness） | 读取的原生数据源 | 安全托管同步目标 |
| :--- | :--- | :--- |
| **Codex** | `~/.codex/AGENTS.md`, `~/.codex/memories(_v2)/*.md`, `~/.codex/memories_1.sqlite` (`stage1_outputs`), `~/.codex/skills/*/SKILL.md`, `~/.codex/goals_1.sqlite`, `~/.codex/automations/*/automation.toml` | `~/.codex/AGENTS.md` |
| **Claude Code** | `~/.claude/CLAUDE.md`, `~/.claude/projects/*/memory/*.md`（支持解析 YAML frontmatter） | `~/.claude/CLAUDE.md` |
| **Antigravity** | `~/.gemini/config/rules/*.md`, `~/.gemini/antigravity/brain/*/*.md`, 自定义 `SKILL.md` | `~/.gemini/config/rules/membridge-synced.md` |
| **OpenCode** | `~/.config/opencode/AGENTS.md`, `~/.local/share/opencode/memories(_v2)/*.md` | `~/.config/opencode/AGENTS.md` |
| **Cursor** | `~/.cursor/rules/*.mdc`, `~/.cursor/rules/*.md`, `~/.cursorrules` | `~/.cursor/rules/membridge-synced.mdc` (`alwaysApply: true`) |
| **Windsurf** | `~/.codeium/windsurf/memories/*.md`, `~/.windsurf/rules/*.md` | `~/.codeium/windsurf/memories/global_rules.md` |
| **Gemini CLI** | `~/.gemini/GEMINI.md` | `~/.gemini/GEMINI.md` |

与其引入另一套笨重的 MCP 记忆服务去重复存储原生记忆、白白消耗上下文 Token，**MemBridge 选择直接桥接各工具的原生记忆文件**：

- **可视化记忆仪表盘（`membridge ui`）**：零依赖本地 Web UI（仅监听 `127.0.0.1`），提供：
  - **浅色 / 深色主题** + **多语言界面**（`English`、`中文`、`日本語`）
  - **实时 Markdown 渲染**的记忆检查器（支持一键切换 Raw MD 源码）
  - **按分类与工具筛选**（Memories / Rules / Skills / Artifacts / Goals）
  - **交互式 Unified Diff 预览**与一键跨工具同步
  - **内置 3 步快速引导（Quick Guide）**
- **无损托管同步（Managed Sync）**：仅在 `<!-- membridge:start --> ... <!-- membridge:end -->` 标记块内写入内容，读取时自动剥离托管块（100% 幂等，杜绝循环回写），写入前自动在 `~/.membridge/backups/` 生成带时间戳的备份。
- **内置密钥脱敏与体检（`membridge doctor`）**：同步前自动检测并脱敏泄露的 API Key / Token（OpenAI、Anthropic、GitHub、AWS、Bearer、私钥、行内密码），同时排查重复记忆与 Token 膨胀问题。
- **对 Agent 友好**：自带可安装的 Agent Skill（`skills/membridge/SKILL.md`），且所有 CLI 子命令均支持 `--json` 结构化输出。

## 作为 Agent Skill 安装

MemBridge 内置可直接安装的 Agent Skill（`skills/membridge/SKILL.md`），适用于 **Codex**、**Claude Code**、**Antigravity**、**OpenCode**、**Cursor**、**Windsurf** 与 **Gemini CLI**：

```bash
# 通过 skills CLI 一键安装
npx skills add longint2/membridge
```

也可以将 `skills/membridge/SKILL.md` 手动复制到对应工具的 skills 目录（例如 `~/.codex/skills/membridge/SKILL.md` 或 `~/.claude/skills/membridge/SKILL.md`）。

## 快速开始

```bash
# 无需克隆仓库，直接通过 uvx 运行
uvx --from git+https://github.com/longint2/membridge.git membridge ui

# 或通过 pip 全局安装
pip install git+https://github.com/longint2/membridge.git

# 或从源码安装
git clone https://github.com/longint2/membridge.git
cd membridge
pip install -e ".[rich]"

# 1. 启动本地可视化记忆仪表盘
membridge ui

# 2. 查看已识别的工具及记忆 Token 占用
membridge status

# 3. 列出并检索全部原生记忆
membridge list
membridge list --harness claude,codex -q "deploy"

# 4. 扫描泄露密钥、重复记忆与 Token 膨胀
membridge doctor

# 5. 预览将 Codex 记忆同步到 OpenCode 与 Claude Code（不落盘）
membridge sync --from codex --to opencode,claude --dry-run

# 6. 执行同步（默认自动备份并开启密钥脱敏；可选 --scope global）
membridge sync --from codex --to opencode,claude,cursor --scope global

# 7. 启动实时自动同步监听（每 2 秒轮询并自动传播原生记忆变更）
membridge watch --from all --to opencode,codex,cursor --scope global
```

## 开发与测试

```bash
pytest -q
```

## 开源协议

MIT
