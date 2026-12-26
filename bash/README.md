# bash

my linux shell config.

## setup

```bash
ln -sf ~/.dotfiles/bash/bashrc ~/.bashrc
source ~/.bashrc
```

## aliases

**safety & enhanced defaults**
- `cp` → `cp -iv` (interactive + verbose)
- `mv` → `mv -iv`
- `rm` → `rm -i`
- `mkdir` → `mkdir -pv`

**navigation**
- `..`, `...`, `....` → Go up directories

**files**
- `ls`, `ll`, `la` → eza with colors and git status
- `tree`, `treeb` → eza tree (2-level / 1-level)
- `mkd` → `mkdir -p`
- `rmf` → `rm -rf`

**git**
- `g` → git
- `gs`, `ga`, `gc`, `gd` → status, add, commit, diff
- `gca`, `gcb`, `gb`, `gl` → amend, checkout branch, branch, log
- `gpl`, `gpr`, `gf` → pull, push origin, fetch

**python**
- `py` → python
- `py3` → python3
- `pipi` → pip install
- `rc`, `rcf`, `rf` → ruff check / check+fix / format

**system**
- `c` → clear
- `cl` → clear + ls
- `e` → exit
- `pi` → `pi --approve`
- `reload` → source ~/.bashrc
- `update` → `omarchy-update`
- `df`, `free`, `top` → human-readable disk/mem, btop

**config shortcuts**
- `cvc` → open nvim config
- `cbc` → open `~/.dotfiles/bash/bashrc`

**apps**
- `openapps` → open Chrome, Spotify, GitHub Desktop, VS Code

## functions

- `show_system_info` → System info on shell start, from the first of fastfetch, hyfetch, neofetch or macchina, with a plain fallback
- `y` → Run yazi and cd to the directory it exits in
- `load_env [file]` → Load .env vars (default `.env`)
- `run_mongo_container` → Start a fresh MongoDB Docker container on port 27017
- `transcribe [file]` → Audio to text using FFmpeg + Whisper (`-m`, `-l`, `-t`, `-f` flags)
- `extract <archive>` → Extract any archive format automatically

## git prompt

- `?` → Untracked files
- `*` → Modified files
- `+` → Staged files
- `-` → Deleted files

## features

- Vi mode (`set -o vi`)
- Auto-cd, cdspell, dirspell, globstar, checkwinsize
- History written after every command (`history -a`), so tmux panes don't clobber each other; dedup, 100k/200k
- fzf keys: `Ctrl-R` fuzzy history, `Ctrl-T` file picker, `Alt-C` cd into subdir
- zoxide: `z <dir>` jumps to frecent directories, `zi` picks one with fzf
- `TERM` is left to the terminal/tmux (no `xterm-256color` override)
- Shells that start in `$HOME` move to `~/Storage` when it exists; override with `DEFAULT_START_DIR`
- NVM, pnpm and bun integrations
- Local overrides via `~/.bash_local` and `~/.bash_private`
