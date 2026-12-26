# git

global git configuration.

## setup

```bash
ln -sf ~/.dotfiles/git/.gitconfig ~/.gitconfig
ln -sf ~/.dotfiles/git/ignore ~/.config/git/ignore
```

## features

- **Git LFS** – Large file storage filter enabled
- **Credentials** – GitHub and Gist use `gh auth git-credential`; other hosts use `git credential store`
- **Auto-push** – Every commit pushes the current branch (needs git 2.54+). Skipped on `main`/`master`, detached HEAD, and repos without a remote. New branches get their upstream set automatically. Disable per repo with `git config hook.auto-push.enabled false`.

## defaults

layered on top of omarchy's `~/.config/git/config` (rebase pulls, histogram diffs, rerere, branch sort). this file is read after it, so it wins on conflicts.

- `init.defaultBranch = main`
- `merge.conflictStyle = zdiff3` → conflicts show the base version too
- `rebase.autoStash` → `git pull` works with a dirty tree
- `rebase.autoSquash` → `git commit --fixup <sha>` + `git rebase -i` folds it in
- `rebase.updateRefs` → rebasing a stacked branch moves the branches below it
- `fetch.prune` → deleted remote branches disappear locally
- `push.followTags` → annotated tags go up with the branch
- `help.autocorrect = 10` → typo'd subcommands run the fix after 1s (Ctrl-C to cancel)

## aliases

- `wta <branch>` → Create and add a new worktree at `../<branch>`
- `wtr <branch>` → Remove the worktree at `../<branch>`
- `wtl` → List all worktrees

## global gitignore

files ignored across all repos:

- `.claude/settings.local.json` – Local Claude AI settings
- `.worktrees/` – Worktree directories
