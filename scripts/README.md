# scripts

small utility scripts used by this dotfiles setup.

## files

- `obsidian-sync.sh` → auto-commit/pull/push for `~/Documents/obsidian-vault` on login/logout.
- `ask-model.sh` → one-shot, read-only call to any model in the agent lineup (Claude Code, Codex, Gemini CLI, or opencode, picked by model id), with an optional reasoning effort argument; prompt on stdin.

## usage

```bash
~/.dotfiles/scripts/obsidian-sync.sh login
~/.dotfiles/scripts/obsidian-sync.sh logout
echo "review this diff" | ~/.dotfiles/scripts/ask-model.sh gpt-6.2-sol
echo "review this diff" | ~/.dotfiles/scripts/ask-model.sh gpt-6.2-sol medium
echo "review this diff" | ~/.dotfiles/scripts/ask-model.sh opencode-go/kimi-k3.1-pro high
```
