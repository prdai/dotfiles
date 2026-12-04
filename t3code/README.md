# t3code

config for [T3 Code](https://github.com/pingdotgg/t3code), the desktop GUI for AI coding agents.

## why the launcher exists

T3 Code ships as an AppImage, which needs `libfuse.so.2`. Ubuntu 24.04 ships
fuse3 only, so launching the AppImage directly fails with
`dlopen(): error loading libfuse.so.2`. `t3code-nightly` runs the newest
`~/Applications/T3-Code-*-nightly.*-x86_64.AppImage` with
`APPIMAGE_EXTRACT_AND_RUN=1`, which extracts to a temp dir and runs without FUSE.

## app install

Get a nightly AppImage from the releases page and put it in `~/Applications/`
under a versioned name (`T3-Code-<version>-nightly.<date>.<build>-x86_64.AppImage`,
a symlink is fine). Install the launcher, then fill the desktop entry templates
(`__T3_LAUNCHER__`, `__T3_ICON__`) into `~/.local/share/applications/`:

```bash
install -m 755 "$HOME/.dotfiles/t3code/t3code-nightly" "$HOME/Applications/t3code-nightly"
launcher="$HOME/Applications/t3code-nightly"
icon="$HOME/.local/share/icons/com.t3tools.T3Code.desktop.png"
for f in t3code.desktop t3code-url-handler.desktop; do
  sed -e "s|__T3_LAUNCHER__|$launcher|g" -e "s|__T3_ICON__|$icon|g" \
    "$HOME/.dotfiles/t3code/$f" > "$HOME/.local/share/applications/$f"
done
update-desktop-database "$HOME/.local/share/applications"
```

## autostart

`hypr/autostart.lua` opens T3 Code on workspace 4 at login by launching
`~/.local/share/applications/t3code.desktop` through uwsm. Autostart checks the
path exists, so a missing entry is skipped with a log line.

## desktop config

T3 Code keeps desktop and server config under `~/.t3/userdata/`. The canonical
copies live in `t3code/userdata/`:

| file | purpose |
|---|---|
| `settings.json` | default model, providers, provider instances |
| `client-settings.json` | desktop preferences: fonts, diffs, slash-menu skills |
| `keybindings.json` | custom keybindings |

T3 Code rewrites these files atomically (temp file + rename), so a symlink would
be replaced on the first in-app change. Apply them by copying:

```bash
cp ~/.dotfiles/t3code/userdata/*.json ~/.t3/userdata/
```

To capture in-app changes back into the repo, pretty-print them on the way back
(T3 Code writes some as a single line):

```bash
for f in settings.json client-settings.json keybindings.json; do
  jq . ~/.t3/userdata/$f > ~/.dotfiles/t3code/userdata/$f
done
```

## goal mode in t3 code

T3 Code runs the OpenCode config at `~/.config/opencode/opencode.json`. Configs
merge, so the global `plugin` list is preserved even though T3 Code starts the
server with `OPENCODE_CONFIG_CONTENT={}`: the goal, memory, background-agent,
token-tracker, autotitle, snip, mystatus, and i-have-adhd plugins are all active
in T3 Code sessions.

T3 Code v0.0.42 lists only `/compact` as an OpenCode provider command, so plugin
commands like `/goal` do not appear in its slash menu yet (command-catalog support
is on T3 Code `main`, unreleased). Until a release ships it, the `goal` skill in
`../agents/skills/goal/` exposes goal mode from T3 Code's slash menu: type
`/goal` and pick the goal skill, or use `$goal`. All skills under
`../agents/skills/` are surfaced by T3 Code's slash menu (`/` or `$`). After
adding or changing skills, run **Settings > Providers > Refresh provider status**.

## files

- `userdata/` -> canonical T3 Code desktop config
- `t3code-nightly` -> FUSE-free launcher for the newest nightly AppImage
- `t3code.desktop` -> main launcher template
- `t3code-url-handler.desktop` -> `t3code://` scheme handler template
