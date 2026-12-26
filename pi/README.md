# pi config

Personal [pi](https://pi.dev) coding agent configuration: extensions, skills, settings, and themes.

## Setup

This directory is laid out as `~/.pi`. Move an existing `~/.pi` aside first, then copy its
`agent/auth.json` and `agent/sessions/` back in if needed.

```bash
ln -sfn ~/.dotfiles/pi ~/.pi
cd ~/.pi/agent/npm && npm install
ln -sfn npm/node_modules ~/.pi/agent/node_modules  # extensions resolve deps via this symlink
export ANTHROPIC_API_KEY=sk-ant-...  # or run /login inside pi
pi
```

The old `prdai-archive/pi-config` repo is archived and no longer updated.

## What's inside

### Extensions (`agent/extensions/`)

| Extension | What it does |
|---|---|
| **caveman** | `/caveman` compressed output mode (`lite`, `full`, `ultra`) |
| **clear-command** | `/clear` to start a fresh session |
| **context** | `/context` overlay showing what fills the context window |
| **custom-header** | Customizable copy of the startup header |
| **filechanges** | Tracks files pi edits, with diff, accept, and decline commands |
| **google-image-search** | Google image search tool |
| **md-link** | Links a markdown file to the session for collaborative editing |
| **memory** | Project memory in `MEMORY.md`, toggled with `/memory` |
| **omarchy-system-theme** | Syncs pi's light/dark theme with Omarchy |
| **pi-automode** | Config for the `@czottmann/pi-automode` package |
| **rtk** | Rewrites bash commands through `rtk` (needs `rtk` 0.23.0+ on `PATH`) |
| **subagents** | `subagent` tool: scout (codebase recon), researcher (web), worker (code edits) |
| **video-extract** | Extracts video transcripts and content |
| **web-fetch** | Fetches and parses web pages |
| **youtube-search** | YouTube video search |
| **zz-read-only-mode** | `/read-only` limits pi to read, grep, find, and ls (loaded last) |

### Skills (`agent/skills`)

Symlink to `../../agents/skills`, shared with the other agents. See the root [README](../README.md#skills) for the list.

### Themes (`agent/themes/`)

- `ghostty-sync-4cf8eda3`: active theme, generated from the Ghostty palette.
- `omarchy-system`: alternative theme, not selected by default.

### Packages

Declared in `agent/settings.json`:

```json
"npm:pi-opencode-bridge"
"npm:@ogulcancelik/pi-goal"
"npm:@ogulcancelik/pi-minimal-footer"
"npm:@ogulcancelik/pi-model-agents"
"npm:@ogulcancelik/pi-model-thinking"
"npm:@ogulcancelik/pi-spar"
"npm:@ogulcancelik/pi-web-browse"
"npm:@ogulcancelik/pi-ghostty-theme-sync"
"npm:@tmustier/pi-agent-guidance"
"npm:@tmustier/pi-usage-extension"
"https://github.com/ayghri/i-have-adhd"
"npm:pi-mcp-adapter"
"npm:pi-lens"
"npm:@juicesharp/rpiv-todo"
"npm:pi-agent-browser-native"
"npm:pi-hermes-memory"
"npm:pi-claude-code-ui"
"git:github.com/prdai-archive/pi-ask-user-question@2991dfeb0a2c138b8ecd1e4b65c82875243e20f6"
"npm:pi-exa"
"npm:@czottmann/pi-automode"
```

### Defaults

- **Provider**: `anthropic` (run `/login` in pi once)
- **Model**: `claude-opus-5-5`
- **Thinking**: `minimal`
- **Subagents**: scout on `oc-sdk-go/deepseek-v4.1-flash`, researcher on `oc-sdk-go/kimi-k3.1-pro`, worker on `anthropic/claude-opus-5-5`. `oc-sdk-go` comes from `pi-opencode-bridge`; pi's built-in `opencode-go` catalog lags behind

## What stays local

Gitignored — never pushed:

| Path | Reason |
|---|---|
| `agent/auth.json` | API keys |
| `agent/sessions/` | Chat history |
| `agent/spar/` | Spar conversation history |
| `**/node_modules/` | Dependencies |

## Sync

The config ships with this repo, so `git -C ~/.dotfiles pull` updates it.
