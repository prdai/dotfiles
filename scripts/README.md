# scripts

small utility scripts used by this dotfiles setup.

## files

- `obsidian-sync.sh` → auto-commit/pull/push for `~/Documents/obsidian-vault` on login/logout.
- `ask-model.sh` → one-shot, read-only call to any model in the agent lineup (Claude Code, Codex, Gemini CLI, or opencode, picked by model id); prompt on stdin.

## usage

```bash
~/.dotfiles/scripts/obsidian-sync.sh login
~/.dotfiles/scripts/obsidian-sync.sh logout
echo "review this diff" | ~/.dotfiles/scripts/ask-model.sh gpt-6.2-sol
echo "review this diff" | ~/.dotfiles/scripts/ask-model.sh opencode-go/kimi-k3.1-pro
```

## Upstream main sync

`git-sync-upstream.py` scans `~/Storage` and fast-forwards local and origin `main` to `upstream/main`. It requires Python 3 and Git. Repositories need both `origin` and `upstream`, with an existing `main` on each remote and locally. Linked worktrees are deduplicated. Bare repositories and symlinked directories are not scanned.

It preserves branches with commits absent from upstream, skips dirty main worktrees and active Git operations, and never force-pushes. Feature branches stay as they are. Per-repository failures are logged while other repositories continue. Each Git command has a 90-second timeout; the service has a 30-minute limit.

Install a stable copy and enable the Linux user timer:

```bash
mkdir -p ~/.local/lib/git-sync-upstream ~/.config/systemd/user
cp ~/.dotfiles/scripts/git-sync-upstream.py ~/.local/lib/git-sync-upstream/
cp ~/.dotfiles/systemd/user/git-sync-upstream.{service,timer} ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now git-sync-upstream.timer
```

The timer starts 2 minutes after user-manager startup, then 15 minutes after each completed run. It runs while the user manager is active and needs network access and noninteractive Git authentication. Re-copy the script and units after changing them.

```bash
python3 ~/.local/lib/git-sync-upstream/git-sync-upstream.py --dry-run
systemctl --user start git-sync-upstream.service
journalctl --user -u git-sync-upstream.service -n 50
systemctl --user list-timers git-sync-upstream.timer

# Disable one repository, or the whole timer
git config syncUpstream.enabled false
systemctl --user disable --now git-sync-upstream.timer
```

The dry run lists eligible repositories without fetching or changing branches; it does not check whether their histories can fast-forward. Pass a directory argument to scan a different root.
