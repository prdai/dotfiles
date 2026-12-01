# lazygit

git ui with nvim integration.

## setup

```bash
ln -sf ~/.dotfiles/lazygit ~/.config/lazygit
```

## config

- **Editor**: nvim
- **Pager**: delta
- **Theme**: Green borders
- **Icons**: Nerd Fonts v3

## custom keys

- `C` (files view) → Commit with message prompt (message is shell-quoted, so apostrophes are fine)

> needs `delta` for the diff pager: `sudo pacman -S git-delta`
