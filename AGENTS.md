# Agent instructions

Repo-local rules for `prdai/dotfiles`. Global agent rules live in `agents/AGENTS.md`.

## External references

| Need | File |
|---|---|
| Global agent rules | `agents/AGENTS.md` |
| Setup and symlink commands | `README.md` |
| Contribution conventions | `CONTRIBUTING.md` |
| Tailscale peer discovery and SSH | `agents/skills/tailscale-remote/SKILL.md` |
| T3 Code config and launcher | `t3code/README.md` |

## Platform scope

| Scope | Paths |
|---|---|
| Cross-platform | `agents/`, `claude/`, `mcp/`, `opencode/`, `pi/`, `t3code/userdata/`, `nvim/`, `tmux/`, `ghostty/`, `kitty/`, `lazygit/`, `git/`, `fish/`, `btop/`, `yazi/`, `obsidian/`, `scripts/`, `wallpapers/`, `.idea/`, `.vscode/` |
| Linux only | `bash/`, `hypr/`, `waybar/`, `swaync/`, `vicinae/`, `omarchy/`, `fcitx5/`, `lact/`, `systemd/`, `t3code/t3code-nightly`, `t3code/*.desktop` |
| macOS only | `aerospace/`, `zshrc/` |
| Repo-local only | `skills/` (do not symlink into global agent config) |
| Archived | `wezterm/` (unmaintained) |

## Multi-device sync (Tailscale)

When dotfiles changes land on `main`, sync relevant devices using `agents/skills/tailscale-remote/SKILL.md`:

- Pre-authorized scope: safe `~/.dotfiles` sync below overrides `tailscale-remote`'s ask-first gate for persistent remote files.
- Run only after changes are merged to `main`, never from unmerged feature branches or uncommitted edits. Also fast-forward local `~/.dotfiles` when working in a separate worktree and local `~/.dotfiles` is clean on `main`.
- Discover online peers via `tailscale status --json` and connect with non-interactive SSH (`BatchMode=yes`, `ConnectTimeout=3`). If Tailscale is stopped or no peers are online, report that and stop.
- Match each peer's OS against the Platform scope table above; skip macOS peers for Linux-only changes and Linux peers for macOS-only changes.
- On each matching peer with `~/.dotfiles`, verify `git -C ~/.dotfiles symbolic-ref --short HEAD` is `main` and `git -C ~/.dotfiles status --porcelain` is empty, then run `git -C ~/.dotfiles pull --ff-only`.
- Already-symlinked files (such as `agents/AGENTS.md` and existing tool configs) update from the pull alone. When adding a new skill under `agents/skills/`, adding a new config directory, or changing non-symlinked targets (such as `t3code` desktop entries), run the matching idempotent link/install commands from `README.md` or the directory's `README.md`.
- Ask first before touching a peer whose `~/.dotfiles` is dirty, off `main`, or cannot fast-forward; overwriting non-symlink regular files; running `sudo`; restarting services; or applying unmerged changes.
- Report every peer's status: synced, skipped (offline, OS mismatch, dirty, off `main`, no `~/.dotfiles`), or failed with the error.

## Editing agent config

Keep diffs to `agents/AGENTS.md` and `agents/skills/` minimal so loaded instructions do not waste context tokens; avoid duplicating rules across files.
