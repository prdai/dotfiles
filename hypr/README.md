# hypr

hyprland config overrides for an omarchy-based setup.

## setup

```bash
ln -sf ~/.dotfiles/hypr ~/.config/hypr
```

## structure

Hyprland itself is configured in omarchy's lua format. The companion tools still use `.conf` files.

| file | purpose |
|------|---------|
| `hyprland.lua` | entry point: loads omarchy defaults first, then the overrides below |
| `monitors.lua`, `input.lua`, `looknfeel.lua` | display scale, keyboard/touchpad, gaps/borders/animations |
| `bindings.lua` | keybinding overrides on top of omarchy's defaults |
| `autostart.lua` | apps launched at login, one per workspace |
| `windows.lua` | pins those apps to their workspaces however they are opened |
| `hypridle.conf`, `hyprlock.conf`, `hyprsunset.conf`, `xdph.conf` | idle, lock screen, night light, screen sharing |

## key bindings

| Key | Action |
|-----|--------|
| `Super+Space` | Vicinae launcher |
| `Super+Alt+Space` | Omarchy menu |
| `Super+N` | Notification history |
| `Super+Tab` | Previous workspace |
| `Super+Shift+Tab` | Focus next window |
| `Super+Shift+S` | Screenshot |
| `Super+H` | Toggle dictation |
| `Super+.` | Emoji picker |
| `Super+Shift+W` | Typora |
| `Super+Shift+F` | Yazi |

Closing the lid keeps omarchy's clamshell display handling but skips the lock screen.

## workspace assignments

| Workspace | App |
|-----------|-----|
| 1 | Ghostty |
| 2 | Zen Browser |
| 3 | Obsidian |
| 4 | T3 Code |
| 5 | Spotify |
| 6 | Slack |

Spotify and Slack differ from the macOS layout in `aerospace/`, which puts them on 7 and 8.
