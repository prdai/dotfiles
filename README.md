# dotfiles

my personal dev configs for arch + macos.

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
cp ~/.dotfiles/t3code/userdata/*.json ~/.t3/userdata/

# reload shell
source ~/.bashrc   # or: source ~/.zshrc
```

## what's inside

| path | purpose |
|------|---------|
| `aerospace/` | aerospace tiling window manager config for macos |
| `agents/` | shared agent rules (AGENTS.md: model lineup, routing, review rounds) + vendored skills, referenced by Claude Code, opencode, pi, and T3 Code |
| `bash/` | bash config, aliases, prompt, helper functions |
| `claude/` | Claude Code config: Opus 5.5 main model, CLAUDE.md importing the shared rules, `reviewer` subagent |
| `btop/` | btop system monitor config |
| `fish/` | fish environment setup snippets |
| `ghostty/` | primary terminal emulator config |
| `git/` | global git config + global ignore |
| `hypr/` | hyprland overrides layered on omarchy defaults |
| `kitty/` | alternate terminal emulator config |
| `lazygit/` | lazygit config + custom commit keybinding |
| `nvim/` | neovim config (lsp, keymaps, plugins) |
| `obsidian/` | obsidian vimrc settings |
| `opencode/` | opencode agentic CLI/TUI config + codex desktop theme |
| `scripts/` | utility scripts: obsidian vault sync, `ask-model.sh` read-only model calls, `t3-coworktree.sh` copy-on-write T3 worktrees |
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
