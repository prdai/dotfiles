# ghostty

my main terminal emulator.

## config

- **Font**: JetBrainsMonoNL Nerd Font Propo, 14pt
- **Theme**: Spacegray Eighties Dull
- **Opacity**: 50% background, 50% cursor
- **Cursor**: Block, blinking
- **Background blur**: Enabled
- **Cursor shader**: `ghostty-shaders/cursor_sweep.glsl`
- **Titlebar**: Transparent (macOS)
- **Shell integration**: zsh
- **Startup command**: Attaches to the `main` tmux session, or creates it. `/usr/local/bin` and `/opt/homebrew/bin` are added to `PATH` first when they exist
- **Working directory**: New tabs and windows start in `$HOME`
- **Auto-update**: Enabled
- **Close**: No confirmation prompt; closing the last window quits the app (tmux session survives and reattaches)

## key bindings

**leader**: `Ctrl+a`

**tabs**
- `Ctrl+a t` → New tab
- `Ctrl+a w` → Close tab
- `Ctrl+1-9` → Switch to tab 1-9

**clipboard**
- `Ctrl+Shift+c` → Copy
- `Ctrl+Shift+v` → Paste

**font size**
- `Ctrl+minus/equal` → Decrease/increase
- `Ctrl+0` → Reset

## notes

- Quick terminal centered
- GTK titlebar disabled (Linux)
