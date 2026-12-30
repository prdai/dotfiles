# dotfiles

my personal dev configs for arch + macos.

## skills

```sh
npx skills add prdai/dotfiles
```

Use `--list` to browse the available skills or install one by name.

```sh
npx skills add prdai/dotfiles --skill coding-style
```

From a local checkout, run `npx skills add .` in the repo root.

| skill | purpose |
|-------|---------|
| [agent-commit-provenance](agents/skills/agent-commit-provenance/SKILL.md) | Attribute agent-assisted commits. |
| [agent-email](agents/skills/agent-email/SKILL.md) | Work with the configured DearAgent inbox. |
| [agents-md](agents/skills/agents-md/SKILL.md) | Maintain concise agent instructions. |
| [apple-design](agents/skills/apple-design/SKILL.md) | Design web interactions with gestures, springs, and reduced motion. |
| [arena](agents/skills/arena/SKILL.md) | Compare parallel implementations and combine the best parts. |
| [artifacts](agents/skills/artifacts/SKILL.md) | Build interactive HTML artifacts and publish them to Postplan. |
| [better-ui](agents/skills/better-ui/SKILL.md) | Refine UI geometry, depth, icons, and hit areas. |
| [cloudflare-tunnel](agents/skills/cloudflare-tunnel/SKILL.md) | Share local services through Cloudflare Tunnel. |
| [coding-style](agents/skills/coding-style/SKILL.md) | Follow the coding and review conventions used in these repos. |
| [combank-expenses](skills/combank-expenses/SKILL.md) | Turn ComBank transaction SMS into a private expense breakdown. |
| [council](agents/skills/council/SKILL.md) | Review critical decisions with multiple models. |
| [doc-coauthoring](agents/skills/doc-coauthoring/SKILL.md) | Draft and refine documents with the author. |
| [emil-design-eng](agents/skills/emil-design-eng/SKILL.md) | Refine component interactions and animation. |
| [figma](agents/skills/figma/SKILL.md) | Create, review, or implement Figma designs. |
| [frontend-design](agents/skills/frontend-design/SKILL.md) | Guide visual design, typography, and aesthetic direction for web UI. |
| [gdocs-web-editing](agents/skills/gdocs-web-editing/SKILL.md) | Edit Google Docs through the browser. |
| [goal](agents/skills/goal/SKILL.md) | Track and resume a long-running objective. |
| [karpathy-guidelines](agents/skills/karpathy-guidelines/SKILL.md) | Keep code changes scoped and verifiable. |
| [leaving-pr-comments](agents/skills/leaving-pr-comments/SKILL.md) | Format agent-authored GitHub comments. |
| [no-comments](agents/skills/no-comments/SKILL.md) | Audit code comments and trim redundant ones. |
| [omarchy](agents/skills/omarchy/SKILL.md) | Customize the Omarchy desktop. |
| [orchestrator](agents/skills/orchestrator/SKILL.md) | Route subagent work and manage shared context. |
| [pr-review-loop](agents/skills/pr-review-loop/SKILL.md) | Follow pull request feedback and CI through review. |
| [research](agents/skills/research/SKILL.md) | Route academic literature, GitHub research, novelty, and paper review workflows. |
| [stop-slop](agents/skills/stop-slop/SKILL.md) | Remove formulaic language from prose. |
| [swarm](agents/skills/swarm/SKILL.md) | Fan out parallel workers and return one consolidated report. |
| [tailscale-remote](agents/skills/tailscale-remote/SKILL.md) | Offload commands and ephemeral workspaces to idle Tailscale peers over SSH. |
| [writing-style](agents/skills/writing-style/SKILL.md) | Follow the writing style used in public project updates. |

## setup

```bash
git clone https://github.com/prdai/dotfiles.git ~/.dotfiles

# shell
ln -sf ~/.dotfiles/bash/bashrc ~/.bashrc                  # arch linux / bash
ln -sf ~/.dotfiles/fish ~/.config/fish                    # fish shell
ln -sf ~/.dotfiles/zshrc/.zshrc ~/.zshrc                  # macos / zsh

# editors + tools
ln -sf ~/.dotfiles/nvim ~/.config/
ln -sf ~/.dotfiles/lazygit ~/.config/
ln -sf ~/.dotfiles/opencode ~/.config/
ln -sf ~/.dotfiles/.idea/.ideavimrc ~/.ideavimrc
ln -sf ~/.dotfiles/.idea/.editorconfig ~/.editorconfig

# terminals
ln -sf ~/.dotfiles/ghostty ~/.config/
ln -sf ~/.dotfiles/kitty ~/.config/

# multiplexer
ln -sf ~/.dotfiles/tmux ~/.config/

# linux desktop stack (hyprland / omarchy)
ln -sf ~/.dotfiles/hypr ~/.config/
ln -sf ~/.dotfiles/waybar ~/.config/
ln -sf ~/.dotfiles/swaync ~/.config/
ln -sf ~/.dotfiles/vicinae ~/.config/
ln -sf ~/.dotfiles/btop ~/.config/
ln -sf ~/.dotfiles/yazi ~/.config/

# macos window manager
ln -sf ~/.dotfiles/aerospace ~/.config/

# git
ln -sf ~/.dotfiles/git/.gitconfig ~/.gitconfig
ln -sf ~/.dotfiles/git/ignore ~/.config/git/ignore

# agent skills: repo skills are the source, omarchy system skills stay uncommitted
mkdir -p ~/.agents/skills
for s in ~/.dotfiles/agents/skills/*/; do
  ln -sfn "${s%/}" ~/.agents/skills/"$(basename "$s")"
done
ln -sfn /usr/share/omarchy/default/agents/skills/omarchy ~/.agents/skills/omarchy
ln -sfn /usr/share/omarchy/default/agents/skills/diagnose-crash ~/.agents/skills/diagnose-crash
ln -sfn ~/.agents/skills ~/.claude/skills
# codex keeps its managed .system dir, so link skills individually
for s in ~/.agents/skills/*/; do
  ln -sfn "${s%/}" ~/.codex/skills/"$(basename "$s")"
done

# claude code: main agent; ~/.claude also holds state, so link files, not the dir
mkdir -p ~/.claude
ln -sf ~/.dotfiles/claude/settings.json ~/.claude/settings.json
ln -sf ~/.dotfiles/claude/CLAUDE.md ~/.claude/CLAUDE.md
ln -sfn ~/.dotfiles/claude/agents ~/.claude/agents

# t3 code desktop config (app + launcher: see t3code/README.md)
mkdir -p ~/.t3/userdata
for f in settings.json client-settings.json keybindings.json; do
  ln -sfn ~/.dotfiles/t3code/userdata/$f ~/.t3/userdata/$f
done

# reload shell
source ~/.bashrc   # or: source ~/.zshrc
```

## what's inside

| path | purpose |
|------|---------|
| `aerospace/` | aerospace tiling window manager config for macos |
| `agents/` | shared agent rules (AGENTS.md: workflow, model routing, review rounds) + vendored skills, referenced by Claude Code, opencode, pi, and T3 Code |
| `bash/` | bash config, aliases, prompt, helper functions |
| `claude/` | Claude Code config: Opus 5.5 main model, CLAUDE.md importing the shared rules, `reviewer` subagent |
| `btop/` | btop system monitor config |
| `fcitx5/` | fcitx5 config that unbinds `Ctrl+Space` so it does not collide with the tmux prefix |
| `fish/` | fish environment setup snippets |
| `ghostty/` | primary terminal emulator config |
| `git/` | global git config + global ignore |
| `hypr/` | hyprland overrides layered on omarchy defaults |
| `kitty/` | alternate terminal emulator config |
| `lact/` | LACT daemon config for Linux NVIDIA GPU fan curve |
| `lazygit/` | lazygit config + custom commit keybinding |
| `mcp/` | local MCP servers: `open-access-papers/` (OpenAlex metadata + Europe PMC open-access full text) |
| `nvim/` | neovim config (lsp, keymaps, plugins) |
| `obsidian/` | obsidian vimrc settings |
| `omarchy/` | omarchy desktop config: bar layout, branding, menu entries, hooks, wallpapers |
| `opencode/` | opencode agentic CLI/TUI config + codex desktop theme |
| `pi/` | pi coding agent config: extensions, subagents, themes |
| `scripts/` | utility scripts: obsidian vault sync, `ask-model.sh` read-only model calls |
| `skills/` | installable skills that stay out of the global agent config |
| `swaync/` | sway notification center config/theme/icons |
| `systemd/` | user services (currently obsidian sync service) |
| `t3code/` | T3 Code desktop config + AppImage launcher templates |
| `tmux/` | tmux config + plugin setup |
| `vicinae/` | vicinae launcher config |
| `wallpapers/` | wallpaper assets |
| `waybar/` | waybar modules + styling |
| `yazi/` | terminal file manager config + vendored plugins/flavor |
| `wezterm/` | archived terminal config (kept for reference) |
| `zshrc/` | zsh config, aliases, prompt, helper functions |
| `.idea/` | ideavim/editorconfig for jetbrains |
| `.vscode/` | vscode settings + vim-aligned keybinding notes |

> **note:** wezterm config is no longer maintained. ghostty is the active terminal setup.

check each `*/README.md` for directory-specific notes.

for contribution workflow and docs tone, see [`CONTRIBUTING.md`](./CONTRIBUTING.md).
