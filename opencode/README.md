# opencode

config for the [opencode](https://opencode.ai) agentic CLI/TUI, symlinked into `~/.config/opencode`.

## what's here

| file | purpose |
|---|---|
| `opencode.json` | server/runtime config: default models, permissions, compaction, tool output, global plugins |
| `tui.json` | terminal UI: theme, cursor, scroll, attention notifications |
| `AGENTS.md` | global agentic engineering rules (applied to all opencode sessions) |
| `themes/codex.json` | custom dark theme matching the Codex desktop app (`#181818` surfaces, light-blue accent, one-dark syntax) |
| `skills/` | relative symlinks to the vendored skills in `../agents/skills/`, loaded globally by opencode |
| `plugins/rtk.ts` | rtk command rewriting for bash/shell tool calls (needs `rtk` on PATH) |
| `vendor/i-have-adhd/` | local plugin checkout, gitignored (cloned by the setup step below) |

## setup

```bash
ln -sf ~/.dotfiles/opencode ~/.config/opencode

# local plugin: i-have-adhd (gitignored; the global config points at this path)
git clone --depth 1 https://github.com/ayghri/i-have-adhd ~/.config/opencode/vendor/i-have-adhd
```

then restart opencode. config is loaded once at startup — no hot reload.

## rtk (opencode command rewrite)

[rtk](https://github.com/rtk-ai/rtk) adds command-output compaction and supports opencode via `rtk init -g --opencode`.

install (linux/macos):

```bash
# homebrew (recommended)
brew install rtk

# quick install (linux/macos)
curl -fsSL https://raw.githubusercontent.com/rtk-ai/rtk/refs/heads/master/install.sh | sh
```

for windows and other install methods, see the upstream installation docs:
https://github.com/rtk-ai/rtk?tab=readme-ov-file#installation

quick install path note (linux/macos):

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc  # or ~/.zshrc
```

initialize opencode integration:

```bash
rtk init -g --opencode
```

this writes `plugins/rtk.ts` (committed here); the plugin is a thin delegating wrapper around
`rtk rewrite` and disables itself when `rtk` is not on PATH.

## skills

agent skills follow the [opencode skills spec](https://opencode.ai/docs/skills/): one folder
per skill with a `SKILL.md` carrying `name` + `description` frontmatter. repo skills are
vendored at `../agents/skills/<name>/`, which is the source of truth. `~/.agents/skills` is a
local view: repo skills link into this repo, while `omarchy` and `diagnose-crash` link to
`/usr/share/omarchy` and stay uncommitted. every harness points at that view:

- `~/.agents/skills/<name>` → `~/.dotfiles/agents/skills/<name>`, or `/usr/share/omarchy/default/agents/skills/<name>` for system skills
- `opencode/skills` → `../../.agents/skills` (committed relative symlink; resolves through the `~/.config/opencode` symlink)
- `~/.claude/skills` → `~/.agents/skills`
- `~/.codex/skills/<name>` → `~/.agents/skills/<name>` (per-skill so codex keeps its managed `.system` dir)

repo skills are not duplicated outside `agents/skills/`.

| skill | source (license) | purpose |
|---|---|---|
| `coding-style` | this repo | prdai's personal code style, required for all code / commit / PR work |
| `goal` | this repo | goal-mode entry point for frontends that list skills but not plugin slash commands (T3 Code v0.0.42 lists only `/compact`) |
| `council` | this repo (adapted from aiwithremy, gcpdev, t3dotgg/tstack) | four-model critical review, with voices picked at runtime from distinct model families, blind peer review, a verified chair verdict, and a round loop |
| `leaving-pr-comments` | t3dotgg/tstack | attribution format for authorized agent comments |
| `better-ui` | jakubkrehel/skills (MIT) | values-first UI polish: concentric radii, optical alignment, surfaces, icons, hit areas |
| `emil-design-eng` | emilkowalski/skills (MIT) | Emil Kowalski's design-engineering philosophy and taste |
| `apple-design` | emilkowalski/skills (MIT) | Apple's fluid-interface motion and interaction principles for the web |
| `frontend-design` | anthropics/skills (Apache 2.0) | distinctive visual design, typography, layout planning, and UI copywriting |
| `omarchy` | basecamp/omarchy (MIT, system) | Linux desktop / Hyprland / Waybar / Omarchy system config |
| `diagnose-crash` | basecamp/omarchy (MIT, system) | diagnose a segfault or abort from a systemd-coredump core dump |
| `figma` | figma/mcp-server-guide + openai/skills curated (Figma Developer Terms), patched locally | umbrella router for design-to-code, screens, design systems, diagrams, specs, and new files; playbooks live under `references/`; terms in `LICENSE.txt` |
| `research` | lingzhi227/agent-research-skills (license unverified), adapted locally | umbrella router for deep research, literature search/review, GitHub research, novelty assessment, self-review, and paper revision; guides and scripts live under `references/` |
| `swarm` | backnotprop/pstack (MIT), adapted locally | fan out N parallel workers for coverage, races, gauntlets, or exploration and return one consolidated report |

the root [README](../README.md#skills) lists every skill, and
[ATTRIBUTION.md](../agents/skills/ATTRIBUTION.md) covers adapted ones. they are vendored
here so opencode, pi, and T3 Code all read one copy.

to add another: vendor the skill folder into `agents/skills/<name>/` and run the symlink
setup from the root README. no per-harness copy is needed. if the skill ships supporting
files, keep them inside the skill folder.

## codex connectors

the apps connected to the Codex desktop app (Google Drive, Gmail, Google
Calendar, Figma, Notion, Linear, GitHub, Slack, Vercel, ...) are exposed to
opencode and T3 Code through
[`@wileai/codex-connectors-mcp`](https://github.com/wileai/codex-connectors-mcp),
a third-party MIT MCP bridge. it talks to the local `codex app-server` and
reuses the existing `~/.codex` login, so no per-vendor OAuth setup is needed.

registered in `opencode.json`:

```json
"codex-connectors": {
  "type": "local",
  "command": ["npx", "-y", "@wileai/codex-connectors-mcp@0.2.0"],
  "enabled": true,
  "environment": {
    "CODEX_CONNECTORS_MODE": "compact",
    "CODEX_CONNECTORS_WRITES": "allow"
  }
}
```

`compact` mode exposes five tools: list apps and tools, read one tool schema,
call a tool, web search, and Computer Use status. all connected app tools stay
callable through the dispatcher, which keeps the tool catalog out of context.
set `CODEX_CONNECTORS_MODE=direct` to expose every connector tool individually.

`CODEX_CONNECTORS_WRITES=allow` lets opencode's own permission system handle
writes. the package default (`ask`) needs MCP form elicitation, which opencode
does not provide.

verify the bridge without starting opencode:

```bash
npx -y @wileai/codex-connectors-mcp@0.2.0 --help
```

notes:

- connector tools that act on an account require `link_id`. call
  `codex_connector_schema` first when a connector has more than one account.
- `CODEX_CONNECTORS_ALLOW` narrows access to a comma list of connector names.
- restart opencode/T3 after changing the bridge or its environment.

## plugins

global plugins live in the `plugin` array in `opencode.json`. both the terminal
CLI/TUI and the desktop app read this file (the desktop runs the same server), so
every plugin below applies to both. npm and git plugins install automatically at
startup into `~/.cache/opencode/`.

| plugin | purpose |
|---|---|
| `@prevalentware/opencode-goal-plugin` | Codex-style `/goal` long-running goal mode (auto-continue off; max 25 turns) |
| `opencode-antigravity-auth@2.1.2` | Antigravity sign-in; account files stay local (gitignored) |
| `opencode-background-agents` | async background subagent delegation with context persistence |
| `opencode-token-tracker` | real-time token/cost tracking, toasts, and the `opencode-tokens` CLI |
| `opencode-autotitle` | AI session titles on the cheapest available model |
| `opencode-snip` | prefixes shell calls with `snip` to cut tool-output tokens 60-90% |
| `opencode-mystatus` | check AI subscription quotas (OpenAI, Z.ai, Antigravity, ...) |
| `./vendor/i-have-adhd/.opencode/plugins/i-have-adhd.mjs` | ADHD/focus output mode: `/i-have-adhd` command + optional always-on |

install / reinstall:

```bash
# npm plugins install at startup; to (re)install or update them explicitly:
opencode plugin -g @prevalentware/opencode-goal-plugin
opencode plugin -g opencode-background-agents
opencode plugin -g opencode-token-tracker
opencode plugin -g opencode-autotitle
opencode plugin -g opencode-snip
opencode plugin -g opencode-mystatus

# i-have-adhd (local) is declared directly in opencode.json;
# clone it as shown in setup above.

# optional: activate opencode-snip (the plugin no-ops without it)
curl -fsSL https://raw.githubusercontent.com/edouard-claude/snip/master/install.sh | sh
```

plugin notes:

- `opencode-snip` disables itself until the `snip` binary is on `PATH`.
- `opencode-token-tracker` also installs an `opencode-tokens` CLI.
- i-have-adhd always-on: `touch ~/.config/opencode/.i-have-adhd-always` (gitignored).
- Excalidraw+ MCP: reads its bearer key from `secrets/excalidraw-api-key` (gitignored, `chmod 600`); create the file on a new machine or the server authenticates with an empty token.
- Cloudflare MCP: only `cloudflare-docs` is enabled by default; `cloudflare` stays in config with `enabled: false` until authenticated/needed (keeps the tool-schema prefix smaller).
- Research MCPs (`paper-search`, `arxiv`, `open-access-papers`, `orcid`): kept `enabled: false` by default to avoid loading research tool schemas into non-research sessions. `paper-search` pins `--with mcp<2` because `paper-search-mcp` imports `mcp.server.fastmcp` from MCP v1; `open-access-papers` is the local server in `../mcp/open-access-papers/` (OpenAlex metadata and open-access locations, Europe PMC full text); `orcid` connects to the hosted Streamable HTTP endpoint for `cyanheads/orcid-mcp-server` (`https://orcid.caseyjhand.com/mcp`) so it works without requiring Node >= 24 or Bun >= 1.4.4 locally.
- TUI-only plugins (sidebars/statuslines) do not render in the desktop app and are intentionally excluded.
- skills live in `../agents/skills/` and are shared by opencode, pi, and T3 Code; see the skills section above.

## notes

- theme values: `system`, `tokyonight`, `everforest`, `ayu`, `catppuccin(-macchiato)`,
  `gruvbox`, `kanagawa`, `nord`, `matrix`, `one-dark`, plus the custom `codex` theme above.
- `opencode.json`/`tui.json` are validated strictly — changes are best confirmed via
  the `^`+`^` config check or a `~/.config/opencode` restart before committing.
